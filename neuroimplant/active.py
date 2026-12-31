"""Coverage-aware retrospective active calibration, offline research only."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from scipy.special import expit, softmax
from . import risk as r,sequential as s,fewshot as f,contrastive as c
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parents[1]
METHODS=('direct','hardneg','proto','fixed_candidate','active_candidate','fixed_trusted','active_trusted')
PRIMARY='active_trusted'

def source_centers(model,temp,d,ref):
    X,_,C,_=c.phase_rows(model,temp,d,ref);X=X[:,:-1];pool=X.mean(0)
    return {int(k):(X[C==k].sum(0)+4*pool)/((C==k).sum()+4) for k in sorted(set(C))}

def distances(x,centers):
    keys=sorted(centers)
    return keys,np.stack([np.mean((x-centers[k])**2,axis=1) for k in keys],axis=1)

def margin(x,centers):
    keys,d=distances(x,centers);i=keys.index(r.LEFT)
    bg=[j for j in range(len(keys)) if j!=i]
    if not bg:return np.zeros(len(x))
    return np.clip(d[:,bg].min(1)-d[:,i],-1,1)

def correction(x,source,updated):
    start=margin(x,source)
    return start+np.clip(margin(x,updated)-start,-.5,.5)

def score(model,temp,d,ref,source,updated):
    z=c.logits(model,temp,d,ref)+correction(f.features(model,d),source,updated)
    return r.causal_mean(expit(z)[:,None],d.offsets,3)[:,0]

def acquisition_features(model,temp,d,ref,source):
    keys,dist=distances(f.features(model,d),source)
    prob=softmax(-dist,axis=1);target=prob[:,keys.index(r.LEFT)]
    p=expit(c.logits(model,temp,d,ref))
    af=np.stack([prob[a:b].max(0) for a,b in zip(d.offsets,d.offsets[1:])])
    hard=np.array([(p[a:b]*(1-target[a:b])).max() for a,b in zip(d.offsets,d.offsets[1:])])
    return keys,af,hard

def query_active(keys,affinity,hard,budget,oracle):
    if not 0<budget<=len(affinity):raise ValueError('invalid budget')
    counts={k:0 for k in keys};selected=[]
    for _ in range(budget):
        weights=np.array([1/(1+counts[k]) for k in keys])
        gain=(affinity@weights)/len(keys)+.5*hard
        gain[selected]=-np.inf
        idx=int(np.argmax(gain));selected.append(idx)
        for k in set(oracle(idx)):
            if k in counts:counts[k]+=1
    return selected

def selected_data(pool,indices):
    return r.join([r.subset(pool,i,i+1) for i in sorted(indices)],pool.key)

def choose(model,temp,pool,ref,source,budget,active):
    def oracle(i):
        a,b=pool.offsets[i:i+2];return set(map(int,pool.category[a:b]))-{-1}
    if active:
        keys,af,hard=acquisition_features(model,temp,pool,ref,source)
        ids=query_active(keys,af,hard,budget,oracle)
    else:ids=list(range(budget))
    return ids,selected_data(pool,ids)

def update_centers(model,temp,d,ref,source):
    X,_,C,H=c.phase_rows(model,temp,d,ref);X=X[:,:-1]
    updated=dict(source);changed=[]
    for k in source:
        n=int((C==k).sum())
        if k!=r.LEFT and n>=2:
            updated[k]=(8*source[k]+X[C==k].sum(0))/(8+n);changed.append(int(k))
    return updated,{'updated_classes':changed,'target_phases':int((C==r.LEFT).sum()),
                    'hard_background_phases':int(((C!=r.LEFT)&(H>=.5)).sum())}

def trusted(candidate_policy,candidate_counts,base_counts,updated,tune_coverage):
    return bool(updated and min(tune_coverage.values())>0 and candidate_policy['risk_recall_feasible'] and f.strict_empirical(candidate_counts,base_counts))

def fingerprint(model,temp,ref,source,updated,th,classes,kind):
    h=hashlib.sha256((kind+':'+f.fingerprint(model,temp,ref,False,th,classes)).encode())
    for centers in (source,updated):
        for k,v in sorted(centers.items()):
            h.update(str(k).encode()+np.asarray(v,dtype='<f8').tobytes())
    return h.hexdigest()

def run_person(days,key,required_classes=()):
    src,prob=s.split(days[0],.75);old_tune,_=s.split(days[1],.5)
    model=r.fit(src);v=prob.y>=0;temp=r.temp_fit(r.logits(model,prob)[0][v],prob.y[v])
    if len(model.logprior)!=2:raise ValueError('not binary')
    classes=sorted(set(map(int,days[0].category[days[0].y==0]))|set(map(int,old_tune.category[old_tune.y==0]))|set(required_classes))
    zero=np.zeros(src.x.shape[1]+1);ref,hi=c.fit_delta(model,temp,src,zero,True)
    source=source_centers(model,temp,src,ref);rows=[]
    alpha=.05/(len(METHODS)*(len(days)-2)*len(s.endpoint_names(classes)))
    needed=math.ceil(math.log(alpha)/math.log1p(-s.BUDGET))
    for day in days[2:]:
        pool,tune,audit,test=f.partition(day);A=len(pool.offsets)-1;B=min(8,max(1,A//2))
        base=c.operating(tune,score(model,temp,tune,ref,source,source),classes)
        centers={'proto':source};infos={}
        for mode in ('fixed','active'):
            ids,sel=choose(model,temp,pool,ref,source,B,active=mode=='active')
            upd,info=update_centers(model,temp,sel,ref,source)
            cp,ch,cq=c.operating(tune,score(model,temp,tune,ref,source,upd),classes)
            cov=c.coverage(sel,classes);ok=trusted(cp,cq,base[2],info['updated_classes'],c.coverage(tune,classes))
            infos[mode]=info|{'indices':ids,'coverage':cov,'accepted':ok,'background_covered_ge2':sum(v>=2 for k,v in cov.items() if k!='recall'),'tune_counts':cq}
            centers[mode+'_candidate']=upd;centers[mode+'_trusted']=upd if ok else source
        methods={}
        for name in METHODS:
            if name in ('direct','hardneg'):
                delta=zero if name=='direct' else ref
                scorer=lambda d:f.score(model,temp,d,delta,False)
                ident=lambda th:fingerprint(model,temp,delta,{}, {},th,classes,name)
            else:
                updated=centers[name]
                scorer=lambda d:score(model,temp,d,ref,source,updated)
                ident=lambda th:fingerprint(model,temp,ref,source,updated,th,classes,'proto')
            policy,th,_=c.operating(tune,scorer(tune),classes)
            au,_=f.evaluate(audit,scorer(audit),th,classes);lim=f.bounds(au,alpha);gate=f.audit_gate(policy,au,lim)
            ts=scorer(test);obs,_=f.evaluate(test,ts,th,classes);diag,_=f.evaluate(test,ts,policy['threshold'],classes)
            methods[name]={'policy':policy,'operating_threshold':th,'fingerprint':ident(th),'audit':au,'audit_bounds':lim,'audit_alpha':alpha,
                           'zero_error_required_per_risk_endpoint':needed,'gate':gate,'test':obs,
                           'gated_test':obs if gate and not name.endswith('_candidate') else f.zero_counts(obs),'diagnostic_test':diag,
                           'empirical_pass':s.observed_pass(obs),'empirical_breach':s.violation(obs),'ranking':c.discrimination(test,ts,classes)}
        rows.append({'date':day.key,'fold_events':{k:len(x.offsets)-1 for k,x in zip(('pool','tune','audit','test'),(pool,tune,audit,test))},'budget':B,'selection':infos,'methods':methods,
                     'strict_active_vs_fixed':f.strict_empirical(methods[PRIMARY]['test'],methods['fixed_trusted']['test']),
                     'strict_candidate_vs_fixed':f.strict_empirical(methods['active_candidate']['test'],methods['fixed_candidate']['test'])})
        print(key,day.key,'budget',B,'coverage',[infos[k]['background_covered_ge2'] for k in ('fixed','active')],'trusted',infos['active']['accepted'],'recall',methods[PRIMARY]['test']['recall'],'gate',methods[PRIMARY]['gate'],flush=True)
    return {'person':key,'classes':classes,'source_prototype_classes':sorted(source),'source_hardneg':hi,'dates':rows}

def summarize(people):
    rows=[d for p in people for d in p['dates']]
    if not rows:return {}
    out={'people':len(people),'dates':len(rows),'total_selected_each':sum(d['budget'] for d in rows),
         'total_pool_events':sum(d['fold_events']['pool'] for d in rows),'total_tune_events':sum(d['fold_events']['tune'] for d in rows),'total_audit_events':sum(d['fold_events']['audit'] for d in rows),
         'strict_active_vs_fixed':sum(d['strict_active_vs_fixed'] for d in rows),'strict_candidate_vs_fixed':sum(d['strict_candidate_vs_fixed'] for d in rows),'selection':{},'methods':{}}
    for mode in ('active','fixed'):
        sel=[d['selection'][mode] for d in rows]
        out['selection'][mode]={'covered_background_class_dates_ge2':sum(q['background_covered_ge2'] for q in sel),'target_phases':sum(q['target_phases'] for q in sel),'hard_background_phases':sum(q['hard_background_phases'] for q in sel),
                                'no_target_dates':sum(not q['target_phases'] for q in sel),'updated_dates':sum(bool(q['updated_classes']) for q in sel),'updated_without_target_dates':sum(bool(q['updated_classes']) and not q['target_phases'] for q in sel),'accepted_dates':sum(q['accepted'] for q in sel)}
    for name in METHODS:
        rr=[d['methods'][name] for d in rows]
        out['methods'][name]={'test':s.rates(rr,'test'),'gated_test':s.rates(rr,'gated_test'),'diagnostic_test':s.rates(rr,'diagnostic_test'),
            'gate_passes':sum(d['gate'] for d in rr),'tune_feasible':sum(d['policy']['risk_recall_feasible'] for d in rr),'empirical_pass':sum(d['empirical_pass'] for d in rr),'breach_dates':sum(d['empirical_breach'] for d in rr),
            'all_background_auc_macro':r.avg([d['ranking']['all_background'] for d in rr]),'mean_audit_ucb':r.avg([d['audit_bounds']['all'] for d in rr]),'missing_endpoint_dates':sum(any(n==0 for _,n in d['audit'].values()) for d in rr)}
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-spec',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    spec=json.loads(a.input_spec.read_text())
    paths=[Path(__file__),ROOT/'docs/v130-protocol.md',ROOT/'neuroimplant/active_prepare.py',ROOT/'neuroimplant/contrastive.py',ROOT/'neuroimplant/fewshot.py',ROOT/'neuroimplant/sequential.py',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'requirements-research.txt']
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
