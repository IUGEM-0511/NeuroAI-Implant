"""v1.1 offline target-evidence recovery with disjoint few-shot and risk folds."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from scipy.stats import fisher_exact
from . import risk as r,sequential as s,calibration as c
from . import longitudinal_prepare as lp,fewshot_prepare as fp
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parent.parent
METHODS=('legacy','hard_current','direct_current','prox4','prox8','prox16')
PRIMARY='prox16'
def source_logit(model,temp,d):
    z,_=r.logits(model,d);return (z[:,1]-z[:,0])/temp
def features(model,d):
    return ((d.x-model.mean)/model.std).clip(-5,5)
def update(model,temp,d):
    v=d.y>=0;y=d.y[v].astype(float);n=d.x.shape[1];zero=np.zeros(n+1)
    tr=d.trial[v];counts=np.unique(tr,return_counts=True)[1]
    info={'events':int(len(counts)),'target_events':int(len(np.unique(tr[y==1]))),'target_windows':int(y.sum()),'negative_windows':int(len(y)-y.sum()),'updated':False}
    if not len(y) or not (y==1).any() or not (y==0).any():return zero,info|{'reason':'missing binary class'}
    _,inv,ns=np.unique(tr,return_inverse=True,return_counts=True)
    wt=1/ns[inv];wt[y==1]*=.5/wt[y==1].sum();wt[y==0]*=.5/wt[y==0].sum()
    x=np.column_stack([features(model,d)[v],np.ones(len(y))]);base=source_logit(model,temp,d)[v]
    pen=np.r_[np.full(n,.25),.05]
    def loss(delta):
        z=base+x@delta;value=float(wt@(np.logaddexp(0,z)-y*z)+.5*np.dot(pen,delta**2))
        grad=x.T@(wt*(expit(z)-y))+pen*delta
        return value,grad
    f=minimize(loss,zero,jac=True,method='L-BFGS-B',options={'maxiter':500,'ftol':1e-12,'gtol':1e-7})
    if not f.success or not np.isfinite(f.x).all():return zero,info|{'reason':'optimizer failure'}
    return f.x,info|{'updated':True,'delta_norm':float(np.linalg.norm(f.x[:-1])),'intercept_delta':float(f.x[-1])}
def score(model,temp,d,delta,hard):
    if hard and not np.any(delta):return s.score(model,temp,d)
    z=source_logit(model,temp,d)+features(model,d)@delta[:-1]+delta[-1]
    p=r.causal_mean(expit(z)[:,None],d.offsets,3)[:,0]
    return np.where(p>.5,p,0.) if hard else p
def fingerprint(model,temp,delta,hard,th,classes):
    h=hashlib.sha256()
    h.update(json.dumps({'hard':hard,'threshold':float(th),'classes':classes,'score':'sigmoid-causal3-clip5-v110'},sort_keys=True).encode())
    for a in (model.mean,model.std,model.logprior,model.decoder.coef_,model.decoder.intercept_,[temp],delta):
        x=np.asarray(a,dtype='<f8');h.update(str(x.shape).encode());h.update(x.tobytes())
    return h.hexdigest()
def partition(d):
    n=len(d.offsets)-1;a=min(16,int(.2*n));b=int(.35*n);q=int(.5*n)
    if not 0<a<b<q<n:raise ValueError('too few complete trials for disjoint folds')
    return tuple(r.subset(d,i,j) for i,j in ((0,a),(a,b),(b,q),(q,n)))
def bounds(q,alpha):
    return {k:(c.lower(v[0],v[1],alpha) if k=='recall' else c.upper(v[0],v[1],alpha)) for k,v in q.items()}
def audit_gate(policy,q,lim):
    return policy['risk_recall_feasible'] and all(n>0 for k,n in q.values()) and all(v>=s.RECALL if k=='recall' else v<=s.BUDGET for k,v in lim.items())
def combine(counts):
    if not counts:raise ValueError('no counts')
    return {k:tuple(sum(q[k][i] for q in counts) for i in (0,1)) for k in counts[0]}
def risk_shift(prior,now):
    ps={}
    if prior:
        for k,(x,n) in now.items():
            if k=='recall':continue
            a,b=prior[k]
            ps[k]=float(fisher_exact([[x,n-x],[a,b-a]],alternative='greater').pvalue) if n and b else None
    limit=.05/(len(now)-1)
    flag=any(p is not None and p<=limit for p in ps.values())
    ev=s.alarm(now,len(now))
    return {'fisher_p':ps,'fisher_flag':flag,'fisher_available':any(p is not None for p in ps.values()),'eprocess_flag':ev['flag'],'eprocess_log_e':ev['log_e'],'flag':flag or ev['flag']}
def inherit(old,ident,policy,now,neural,risk):
    if not policy['risk_recall_feasible']:return [],'infeasible'
    if any(n==0 for _,n in now.values()):return [],'missing audit endpoint'
    if old is None:return [],'no prior compatible policy'
    if old['id']!=ident:return [],'policy changed'
    if neural['p'] is None or neural['flag']:return [],'neural shift / unverified'
    if risk['flag']:return [],'risk alarm'
    if not old['rows']:return [],'no retained evidence'
    return old['rows'],'exact policy, no flags'
def zero_counts(q):
    return {k:(0,n) for k,(_,n) in q.items()}
def evaluate(d,sc,th,classes):
    ar=s.event_arrays(d,sc,th,classes);return s.count(ar),{'correct_windows':ar[-2],'wrong_windows':ar[-1]}
def strict_empirical(candidate,base):
    if not s.observed_pass(candidate):return False
    if candidate['recall'][0]<=base['recall'][0]:return False
    return all(candidate[k][0]<=base[k][0] for k in candidate if k!='recall')
def run_person(days,key):
    src,prob=s.split(days[0],.75);old_tune,old_audit=s.split(days[1],.5)
    model=r.fit(src);v=prob.y>=0;temp=r.temp_fit(r.logits(model,prob)[0][v],prob.y[v])
    classes=[int(x) for x in sorted(set(days[0].category[days[0].y==0])|set(old_tune.category[old_tune.y==0]))]
    zero=np.zeros(src.x.shape[1]+1);old_policy=s.choose(old_tune,score(model,temp,old_tune,zero,True),classes)
    old_th=old_policy['threshold'] if old_policy['risk_recall_feasible'] else 2.
    old_id=fingerprint(model,temp,zero,True,old_th,classes)
    old_count,_=evaluate(old_audit,score(model,temp,old_audit,zero,True),old_th,classes)
    history={'legacy':{'id':old_id,'rows':[(1,old_count)] if old_policy['risk_recall_feasible'] and all(v[1]>0 for v in old_count.values()) else []}}
    previous=s.event_features(old_audit,model);rows=[];nd=len(days)-2;alpha=.05/(len(METHODS)*nd*len(s.endpoint_names(classes)))
    for idx,d in enumerate(days[2:],2):
        adapt,tune,audit,test=partition(d);adapt_n=len(adapt.offsets)-1
        neural=s.drift_test(previous,s.event_features(audit,model),511+idx);methods={}
        for name in METHODS:
            hard=name in ('legacy','hard_current');delta=zero;info={'events':0,'target_events':0,'updated':False,'reason':'fixed model'}
            if name.startswith('prox'):
                budget=int(name[4:]);small=r.subset(adapt,0,min(budget,adapt_n));delta,info=update(model,temp,small)
            policy=old_policy if name=='legacy' else s.choose(tune,score(model,temp,tune,delta,hard),classes)
            diag_th=policy['threshold'];th=diag_th if policy['risk_recall_feasible'] else 2.
            ident=fingerprint(model,temp,delta,hard,th,classes);old=history.get(name)
            au,_=evaluate(audit,score(model,temp,audit,delta,hard),th,classes)
            current=bounds(au,alpha);gate=audit_gate(policy,au,current)
            prior=combine([q for _,q in old['rows']]) if old and old['id']==ident and old['rows'] else None
            rd=risk_shift(prior,au);retained,reason=inherit(old,ident,policy,au,neural,rd);pooled=combine([q for _,q in retained]+[au])
            pooled_cs={k:(s.cs_lower(*v,alpha) if k=='recall' else s.cs_upper(*v,alpha)) for k,v in pooled.items()}
            ts=score(model,temp,test,delta,hard)
            obs,window=evaluate(test,ts,th,classes);diag,dw=evaluate(test,ts,diag_th,classes)
            # Ranking diagnostics (complete target trials with any candidate score >0; no threshold tuning on test).
            candidate_events=s.count(s.event_arrays(test,ts,np.nextafter(0.,1.),classes))['recall']
            methods[name]={'policy':policy,'operating_threshold':th,'fingerprint':ident,'update':info,'audit':au,'audit_bounds':current,'audit_alpha':alpha,
                           'gate':gate,'risk_shift':rd,'inherit_reason':reason,'inherited_dates':len(retained),'inherited_events':sum(q['all'][1] for _,q in retained),'compatible_counts':pooled,'compatible_cs':pooled_cs,
                           'test':obs,'diagnostic_test':diag,'gated_test':obs if gate else zero_counts(obs),'windows':window,'diagnostic_windows':dw,
                           'candidate_target_events':candidate_events,'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs)}
            # Completed date counterfactual outcomes become available only NEXT date. Never discard errors from a retained epoch.
            history[name]={'id':ident,'rows':retained+[(idx,combine([au,obs]))] if policy['risk_recall_feasible'] and all(v[1]>0 for v in au.values()) else []}
        previous=s.event_features(audit,model)
        base=methods['direct_current']['test'];hard=methods['hard_current']['test'];main=methods[PRIMARY]['test']
        rows.append({'date':d.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('adapt','tune','audit','test'),(adapt,tune,audit,test))},
                     'neural_drift':neural,'methods':methods,'primary_guard_direct':strict_empirical(main,base),'primary_guard_hard':strict_empirical(main,hard)})
        print(key,d.key,'legacy',methods['legacy']['test']['recall'],'direct',base['recall'],'prox',main['recall'],main['all'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'person':key,'classes':classes,'source_trials':len(src.offsets)-1,'probability_trials':len(prob.offsets)-1,'legacy_policy':old_policy,'initial_audit':old_count,'dates':rows}
def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'neural_flags':sum(d['neural_drift']['flag'] for d in rows),
         'primary_guard_direct':sum(d['primary_guard_direct'] for d in rows),'primary_guard_hard':sum(d['primary_guard_hard'] for d in rows),'methods':{}}
    for name in METHODS:
        rr=[d['methods'][name] for d in rows]
        out['methods'][name]={'test':s.rates(rr,'test'),'diagnostic_test':s.rates(rr,'diagnostic_test'),'gated_test':s.rates(rr,'gated_test'),
            'gate_passes':sum(d['gate'] for d in rr),'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in rr),'empirical_pass':sum(d['empirical_pass'] for d in rr),
            'updates':sum(d['update']['updated'] for d in rr),'inherited_dates':sum(bool(d['inherited_dates']) for d in rr),'inherited_events':sum(d['inherited_events'] for d in rr),
            'candidate_target_events':[sum(d['candidate_target_events'][i] for d in rr) for i in (0,1)],
            'risk_flags':sum(d['risk_shift']['flag'] for d in rr),'breach_dates':sum(d['empirical_breach'] for d in rr),
            'breach_with_risk_alert':sum(d['empirical_breach'] and d['risk_shift']['flag'] for d in rr),
            'breach_with_neural_alert':sum(d['empirical_breach'] and row['neural_drift']['flag'] for d,row in zip(rr,rows)),
            'mean_audit_ucb':r.avg([d['audit_bounds']['all'] for d in rr]),'mean_compatible_ucb':r.avg([d['compatible_cs']['all'] for d in rr])}
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT/'data');p.add_argument('--new-ajile',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    g=[('reuse07','nm000358-v060','AJILE12','ajile-v060-lock.json',['E'+str(i) for i in range(3,8)]),
       ('reuse02','nm000358-v070','AJILE12-v070','ajile-v070-lock.json',['sub-02-E'+str(i) for i in range(3,7)]),
       ('reuse04','nm000358-v080','AJILE12-v080','ajile-v080-lock.json',['sub-04-E'+str(i) for i in (4,5,6)]),
       ('reuse09','nm000358-v080','AJILE12-v080','ajile-v080-lock.json',['sub-09-E'+str(i) for i in (3,4,6)]),
       ('reuse08','nm000358-v0100','AJILE12-v0100','ajile-v0100-lock.json',['sub-08-E'+str(i) for i in (3,4,5,6)]),
       ('handwriting','nm001426-v0100','Willett-singleletters-v0100','handwriting-v0100-lock.json',None)]
    groups=[(k,a.data_root/d/'prepared/manifest.json',ds,ROOT/'benchmarks'/l,ids) for k,d,ds,l,ids in g]
    new=json.loads(fp.LOCK.read_text())
    for person in new['subjects']:
        k=person['subject'];groups.append(('new'+k.split('-')[-1],a.new_ajile,'AJILE12-v110',fp.LOCK,[k+'-E'+d['day'] for d in person['days']]))
    seal={str(f.relative_to(ROOT)):digest(f) for f in (Path(__file__),ROOT/'docs/v110-protocol.md',ROOT/'neuroimplant/fewshot_prepare.py',ROOT/'neuroimplant/sequential.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'requirements-research.txt')}
    out={'seal':seal,'methods':list(METHODS),'primary':PRIMARY,'input_hashes':{},'people':[],'skipped':[]}
    for k,path,ds,lock,ids in groups:
        m=json.loads(path.read_text())
        if m['dataset']!=ds or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][k]={'manifest':digest(path),'lock':digest(lock)}
        days=[s.load(path,m,i) for i in (ids or [x['id'] for x in m['days']])]
        try:out['people'].append(run_person(days,k))
        except ValueError as err:out['skipped'].append({'person':k,'reason':str(err)});print('skip',k,err,flush=True)
    out['summary']={name:summarize([p for p in out['people'] if pred(p['person'])]) for name,pred in [('reuse_ajile',lambda k:k.startswith('reuse')),('handwriting_reuse',lambda k:k=='handwriting'),('new_ajile',lambda k:k.startswith('new')),('all',lambda k:True)]}
    write(a.output,out);print('saved',a.output,digest(a.output),flush=True)
if __name__=='__main__':main()
