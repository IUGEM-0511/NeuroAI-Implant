"""Offline v1.2 target/background contrastive evidence; no device control."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize
from scipy.stats import rankdata
from . import risk as r,sequential as s,fewshot as f
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
METHODS=('legacy','direct','prox16','contrast','hardneg','trusted')
PRIMARY='trusted'
SCALES=(1.,.5,.25)
MIN_COVERAGE=2
MAX_SHIFT=1.
def logits(model,temp,d,delta):
    return f.source_logit(model,temp,d)+f.features(model,d)@delta[:-1]+delta[-1]
def phase_rows(model,temp,d,reference):
    """One row per labelled event/category phase, training only."""
    x=f.features(model,d);z=logits(model,temp,d,reference)
    p=r.causal_mean(expit(z)[:,None],d.offsets,3)[:,0]
    X=[];Z=[];C=[];H=[]
    for a,b in zip(d.offsets,d.offsets[1:]):
        for cat in sorted(set(d.category[a:b])-{ -1 }):
            m=d.category[a:b]==cat
            X.append(np.r_[x[a:b][m].mean(0),1.]);Z.append(z[a:b][m].mean());C.append(int(cat));H.append(p[a:b][m].max())
    return np.asarray(X),np.asarray(Z),np.asarray(C),np.asarray(H)
def phase_weights(cat,score,hard):
    target=cat==r.LEFT;neg=np.unique(cat[~target])
    w=np.zeros(len(cat));mine=np.zeros(len(cat),bool)
    if not target.any() or not len(neg):return w,mine
    w[target]=.5/target.sum()
    for c in neg:
        m=cat==c
        sel=m&(score>=np.quantile(score[m],.75))
        if hard:mine|=sel
        v=np.where(mine[m],3.,1.);w[m]=.5/len(neg)*v/v.sum()
    return w,mine
def fit_delta(model,temp,d,reference,hard,local=False):
    X,Z,C,H=phase_rows(model,temp,d,reference);target=C==r.LEFT
    pos=np.where(target)[0];neg=np.where(~target)[0];zero=np.zeros_like(reference)
    if not len(pos) or not len(neg):return zero,{'updated':False,'reason':'missing binary class','hard':0,'high_score_hard':0}
    w,mine=phase_weights(C,H,hard)
    # All pairs. Compute rank gradient via row/column sums, not materialized pair-feature arrays.
    pw=(w[pos]/w[pos].sum())[:,None]*(w[neg]/w[neg].sum())[None,:]
    pen=np.r_[np.full(len(zero)-1,.5 if local else .25),.1 if local else .05]
    def loss(delta):
        z=Z+X@delta;y=target.astype(float)
        diff=z[pos,None]-z[None,neg]
        pair=-(pw*expit(-diff))*.5
        g=w*(expit(z)-y);g[pos]+=pair.sum(1);g[neg]-=pair.sum(0)
        return float(w@(np.logaddexp(0,z)-y*z)+.5*(pw*np.logaddexp(0,-diff)).sum()+.5*np.dot(pen,delta**2)),X.T@g+pen*delta
    opt=minimize(loss,zero,jac=True,method='L-BFGS-B',options={'maxiter':500,'ftol':1e-12,'gtol':1e-7})
    info={'positive_phases':int(len(pos)),'negative_phases':int(len(neg)),'hard':int(mine.sum()),'high_score_hard':int((mine&(H>=.5)).sum())}
    if not opt.success or not np.isfinite(opt.x).all():return zero,info|{'updated':False,'reason':'optimizer failure'}
    return opt.x,info|{'updated':True,'delta_norm':float(np.linalg.norm(opt.x))}
def coverage(d,classes):
    out={'recall':0,**{'state_'+str(k):0 for k in classes}}
    for a,b in zip(d.offsets,d.offsets[1:]):
        cats=d.category[a:b]
        out['recall']+=int((cats==r.LEFT).any())
        for k in classes:out['state_'+str(k)]+=int((cats==k).any())
    return out
def operating(d,sc,classes):
    p=s.choose(d,sc,classes)
    th=p['threshold'] if p['risk_recall_feasible'] else 2.
    q,_=f.evaluate(d,sc,th,classes)
    return p,th,q
def trust_eligible(candidate,base):
    return f.strict_empirical(candidate,base)
def select_update(model,temp,adapt,tune,ref,classes,baseline):
    """No audit/test parameter available; fixed fallback is the unadapted model."""
    p,th,base=baseline
    ca,ct=coverage(adapt,classes),coverage(tune,classes)
    info={'accepted':False,'adapt_coverage':ca,'tune_coverage':ct,'candidates':[]}
    if min(ca.values())<MIN_COVERAGE or min(ct.values())<MIN_COVERAGE:
        return ref,p,th,info|{'reason':'insufficient class coverage'}
    delta,fit=fit_delta(model,temp,adapt,ref,True,True);info['fit']=fit
    if not fit['updated']:return ref,p,th,info|{'reason':'local fit failed'}
    za=f.features(model,adapt);zt=f.features(model,tune)
    best=None
    for scale in SCALES:
        correction=scale*delta
        shift=float(max(np.abs(za@correction[:-1]+correction[-1]).max(),np.abs(zt@correction[:-1]+correction[-1]).max()))
        row={'scale':scale,'max_shift':shift}
        if shift>MAX_SHIFT+1e-12:
            info['candidates'].append(row|{'eligible':False,'reason':'logit shift'});continue
        candidate=ref+correction
        cp,ch,cq=operating(tune,f.score(model,temp,tune,candidate,False),classes)
        ok=trust_eligible(cq,base) and cp['risk_recall_feasible']
        info['candidates'].append(row|{'eligible':ok,'counts':cq,'reason':'eligible' if ok else 'no paired tune gain within risk'})
        if ok:
            rank=(cq['recall'][0],-scale)
            if best is None or rank>best[0]:best=(rank,candidate,cp,ch,scale)
    if best is None:return ref,p,th,info|{'reason':'no trusted candidate'}
    return best[1],best[2],best[3],info|{'accepted':True,'reason':'paired tune gain','scale':best[4]}
def auc(pos,neg):
    if not len(pos) or not len(neg):return None
    a=np.r_[pos,neg];n=len(pos);m=len(neg)
    return float((rankdata(a,method='average')[:n].sum()-n*(n+1)/2)/(n*m))
def discrimination(d,sc,classes):
    ph={k:[] for k in [r.LEFT,*classes]}
    for a,b in zip(d.offsets,d.offsets[1:]):
        for k in ph:
            m=d.category[a:b]==k
            if m.any():ph[k].append(float(sc[a:b][m].max()))
    return {'all_background':auc(ph[r.LEFT],[x for k in classes for x in ph[k]]),
            **{'state_'+str(k):auc(ph[r.LEFT],ph[k]) for k in classes}}
def fingerprint(model,temp,d,hard,th,classes):
    return hashlib.sha256(('v120:'+f.fingerprint(model,temp,d,hard,th,classes)).encode()).hexdigest()
def run_person(days,key,required_classes=()):
    src,prob=s.split(days[0],.75);old_tune,_=s.split(days[1],.5)
    model=r.fit(src);v=prob.y>=0;temp=r.temp_fit(r.logits(model,prob)[0][v],prob.y[v])
    if len(model.logprior)!=2:raise ValueError('not binary')
    classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,old_tune.category[old_tune.y==0]))|set(required_classes))
    zero=np.zeros(src.x.shape[1]+1)
    cd,ci=fit_delta(model,temp,src,zero,False);hd,hi=fit_delta(model,temp,src,zero,True)
    old_p,old_th,_=operating(old_tune,f.score(model,temp,old_tune,zero,True),classes)
    rows=[];alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)))
    needed=math.ceil(math.log(alpha)/math.log1p(-s.BUDGET))
    for day in days[2:]:
        adapt,tune,audit,test=f.partition(day)
        pd,pi=f.update(model,temp,adapt)
        base=operating(tune,f.score(model,temp,tune,hd,False),classes)
        td,tp,tt,ti=select_update(model,temp,adapt,tune,hd,classes,base)
        methods={}
        for name,delta,hard in [('legacy',zero,True),('direct',zero,False),('prox16',pd,False),('contrast',cd,False),('hardneg',hd,False),('trusted',td,False)]:
            if name=='legacy':p,th=old_p,old_th
            elif name=='hardneg':p,th=base[:2]
            elif name=='trusted':p,th=tp,tt
            else:p,th,_=operating(tune,f.score(model,temp,tune,delta,hard),classes)
            asc=f.score(model,temp,audit,delta,hard);q,_=f.evaluate(audit,asc,th,classes);lim=f.bounds(q,alpha)
            gate=f.audit_gate(p,q,lim)
            tsc=f.score(model,temp,test,delta,hard);obs,_=f.evaluate(test,tsc,th,classes)
            diag,_=f.evaluate(test,tsc,p['threshold'],classes)
            methods[name]={'policy':p,'operating_threshold':th,'fingerprint':fingerprint(model,temp,delta,hard,th,classes),
                           'audit':q,'audit_bounds':lim,'audit_alpha':alpha,'zero_error_required_per_risk_endpoint':needed,
                           'gate':gate,'test':obs,'gated_test':obs if gate else f.zero_counts(obs),'diagnostic_test':diag,
                           'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs),'ranking':discrimination(test,tsc,classes)}
        primary=methods[PRIMARY]['test']
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('adapt','tune','audit','test'),(adapt,tune,audit,test))},
                     'trust':ti,'prox_update':pi,'methods':methods,'strict_vs_hardneg':f.strict_empirical(primary,methods['hardneg']['test']),
                     'strict_vs_direct':f.strict_empirical(primary,methods['direct']['test'])})
        print(key,day.key,'direct',methods['direct']['test']['recall'], 'hardneg',methods['hardneg']['test']['recall'],
              'trusted',primary['recall'],primary['all'],ti['reason'],gate,flush=True)
    return {'person':key,'classes':classes,'source_contrast':ci,'source_hardneg':hi,'dates':rows}
def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'trusted_updates':sum(d['trust']['accepted'] for d in rows),
         'coverage_pass':sum(d['trust']['reason']!='insufficient class coverage' for d in rows),
         'strict_vs_hardneg':sum(d['strict_vs_hardneg'] for d in rows),'strict_vs_direct':sum(d['strict_vs_direct'] for d in rows),
         'methods':{}}
    for name in METHODS:
        rr=[d['methods'][name] for d in rows];aucv=[m['ranking']['all_background'] for m in rr if m['ranking']['all_background'] is not None]
        out['methods'][name]={'test':s.rates(rr,'test'),'gated_test':s.rates(rr,'gated_test'),'diagnostic_test':s.rates(rr,'diagnostic_test'),
           'gate_passes':sum(d['gate'] for d in rr),'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in rr),
           'empirical_pass':sum(d['empirical_pass'] for d in rr),'breach_dates':sum(d['empirical_breach'] for d in rr),
           'all_background_auc_macro':r.avg(aucv),'auc_dates':len(aucv),'mean_audit_ucb':r.avg([d['audit_bounds']['all'] for d in rr]),
           'missing_endpoint_dates':sum(any(n==0 for _,n in d['audit'].values()) for d in rr)}
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-spec',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    spec=json.loads(a.input_spec.read_text())
    paths=(Path(__file__),ROOT/'docs/v120-protocol.md',ROOT/'neuroimplant/typing_prepare.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/sequential.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'requirements-research.txt')
    out={'seal':{str(q.relative_to(ROOT)):digest(q) for q in paths},'spec_sha256':digest(a.input_spec),'primary':PRIMARY,'methods':list(METHODS),'people':[],'input_hashes':{}}
    for item in spec:
        p=ROOT/item['manifest'];lock=ROOT/item['lock'];m=json.loads(p.read_text())
        if m['dataset']!=item['dataset'] or m['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][item['key']]={'manifest':digest(p),'lock':digest(lock)}
        ds=[s.load(p,m,k) for k in item['days']]
        report=run_person(ds,item['key'],item.get('required_classes',[]));report['cohort']=item['cohort'];out['people'].append(report)
    groups=sorted(set(x['cohort'] for x in out['people']))
    out['summary']={k:summarize([x for x in out['people'] if x['cohort']==k]) for k in groups};out['summary']['all']=summarize(out['people'])
    write(a.output,out);print('saved',a.output,digest(a.output),flush=True)
if __name__=='__main__':main()
