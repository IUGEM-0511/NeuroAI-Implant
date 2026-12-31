"""v1.9 offline same-cue evidence and adaptive causal windows."""
import argparse,json,math
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from . import temporal as t,risk as r,sequential as s,fewshot as f,contrastive as c,calibration as cal
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parents[1]
STOP_METHODS=('fixed100','fixed200','stationary_raw','adaptive')
EMG_METHODS=('fixed100','fixed200','fixed400','adaptive')
def model(x,y,weights=None):
    x=np.asarray(x,float);y=np.asarray(y)
    if len(x)==0 or len(set(y))<2 or not np.isfinite(x).all():return None
    if weights is not None:
        weights=np.asarray(weights,float)
        if not np.isfinite(weights).all() or (weights<=0).any():raise ValueError('weights')
        mu=np.average(x,axis=0,weights=weights);sd=np.sqrt(np.average((x-mu)**2,axis=0,weights=weights)).clip(.01)
    else:mu=x.mean(0);sd=x.std(0).clip(.01)
    reg=LogisticRegression(C=.1,class_weight='balanced' if weights is None else None,max_iter=500,solver='lbfgs')
    reg.fit(((x-mu)/sd).clip(-5,5),y,sample_weight=weights)
    if max(reg.n_iter_)>=500:raise ValueError('solver convergence')
    return mu,sd,reg

def window_choice(y,score_map,background,default=200):
    """Maximize worst class-specific validation AUC, with deterministic early tie break."""
    y=np.asarray(y);out={}
    for win,p in score_map.items():
        aucs=[c.auc(p[y==r.LEFT],p[y==k]) for k in background]
        out[str(win)]=None if any(a is None or not np.isfinite(a) for a in aucs) else min(aucs)
    valid=[(v,-int(w),int(w)) for w,v in out.items() if v is not None]
    return (max(valid)[2] if valid else default),out

def stop_scores(a,y,ids):
    sc,_,_,_=t.model_scores(a,y,ids)
    return {'fixed100':sc['single100'],'fixed200':sc[t.PRIMARY],'stationary_raw':sc['stationary_raw']}

def risk_eval(y,scores,tune,audit,test,classes,alpha):
    out={}
    for name,sc in scores.items():
        if not np.isfinite(sc).all():raise ValueError('bad score')
        td=t.one_data(y[tune],'tune');ad=t.one_data(y[audit],'audit');ts=t.one_data(y[test],'test')
        pol,th,_=c.operating(td,sc[tune],classes)
        au,_=f.evaluate(ad,sc[audit],th,classes);bounds=f.bounds(au,alpha);gate=f.audit_gate(pol,au,bounds)
        obs,_=f.evaluate(ts,sc[test],th,classes)
        dq,_=f.evaluate(ts,sc[test],pol['threshold'],classes)
        need=cal.zero_needed(s.BUDGET,alpha)
        evidence={k:{'events':n,'errors':v,'nominal_upper':bounds[k],'minimum_zero_error_n':need,
                     'zero_error_exposure_shortfall':max(0,need-n),'zero_error_n_sufficient':n>=need} for k,(v,n) in au.items() if k!='recall'}
        out[name]={'policy':pol,'threshold':th,'audit':au,'audit_bounds':bounds,'evidence':evidence,
            'gate':gate,'test':obs,'gated_test':obs if gate else f.zero_counts(obs),'diagnostic_test':dq,'empirical_pass':s.observed_pass(obs),
            'auc':c.auc(sc[test][y[test]==r.LEFT],sc[test][y[test]!=r.LEFT])}
    return out

def overlap_weights(y,groups,pos,neg):
    """Training-only common-support balancing. Each stratum and outcome gets equal mass."""
    y=np.asarray(y);w=np.zeros(len(y));n=0;support=[]
    for group in sorted(set(groups)):
        ix=np.array([g==group for g in groups]);a=ix&(y==pos);b=ix&(y==neg)
        if not a.any() or not b.any():continue
        w[a]=.5/a.sum();w[b]=.5/b.sum();n+=1;support.append(group)
    if n:w*=np.count_nonzero(w)/w.sum()
    return w,support

def finite_feature(a,k):return np.isfinite(a[k]).all(1)
def binary_metrics(y,score,groups,pos,neg,agree,support):
    if not np.isfinite(score).all():return {'auc':None,'matched':{'auc':None,'pairs':0,'strata':0},'strict':{'auc':None,'pairs':0,'strata':0},'supported':{'auc':None,'pairs':0,'strata':0}}
    supp=np.asarray([g in support for g in groups],bool)
    return {'auc':c.auc(score[y==pos],score[y==neg]),
        'matched':t.matched_auc(y,score,groups,pos,neg),
        'strict':t.matched_auc(y[agree],score[agree],[groups[i] for i in np.flatnonzero(agree)],pos,neg),
        'supported':t.matched_auc(y[supp],score[supp],[groups[i] for i in np.flatnonzero(supp)],pos,neg)}

def same_stop(a,y,events,train,test):
    pos,neg=r.OTHER,5;classes=(pos,neg)
    valid=np.isin(y,classes)&finite_feature(a,'stop_relative')
    tr=train[valid[train]];te=test[valid[test]]
    group=lambda i:(events[i]['direction'],int(events[i]['ssd_ms']//100))
    tg=[group(i) for i in tr];eg=[group(i) for i in te];w,support=overlap_weights(y[tr],tg,pos,neg);keep=w>0
    allx=a['stop_relative'];nuis=np.array([[events[i]['direction'],events[i]['ssd_ms']] for i in np.r_[tr,te]],float).reshape(-1,2)
    pooled=model(allx[tr],y[tr]);matched=model(allx[tr[keep]],y[tr[keep]],w[keep]);nm=model(nuis[:len(tr)],y[tr])
    predictions={'pooled':t.predict(pooled,allx[te],classes)[:,0],'weighted':t.predict(matched,allx[te],classes)[:,0],
                 'nuisance_only':t.predict(nm,nuis[len(tr):],classes)[:,0]}
    agree=np.array([abs(events[i]['raw_stop_sample']-events[i]['stop_sample'])<=100 for i in te],bool)
    supp=np.asarray([g in support for g in eg],bool)
    return dict(train=t.counts(y,tr),balanced_train=t.counts(y,tr[keep]),test=t.counts(y,te),supported_test=t.counts(y,te[supp]),
                strict_test=t.counts(y,te[agree]),training_strata=len(support),
                methods={k:binary_metrics(y[te],v,eg,pos,neg,agree,support) for k,v in predictions.items()})

def responder_control(a,y,events,train,test):
    pos,neg=r.LEFT,5;keys=('response_pre','response_post')
    valid=np.isin(y,[pos,neg])
    for k in keys:valid &= finite_feature(a,k)
    tr=train[valid[train]];te=test[valid[test]]
    group=lambda i:(events[i]['direction'],int(events[i]['rt_ms']//200))
    gg=[group(i) for i in te];out={}
    for k in keys:
        p=t.predict(model(a[k][tr],y[tr]),a[k][te],(pos,neg))[:,0]
        out[k]=dict(auc=c.auc(p[y[te]==pos],p[y[te]==neg]) if np.isfinite(p).all() else None,
                    matched=t.matched_auc(y[te],p,gg,pos,neg))
    return {'train':t.counts(y,tr),'test':t.counts(y,te),'methods':out}

def stop_person(row,a,alpha):
    events=[q for p in row['parts'] for q in p];y=np.array([q['category'] for q in events]);n0,n1,n2=map(len,row['parts']);off=n0+n1
    early=min(16,int(.2*n2));b=int(.35*n2);q=int(.5*n2)
    fit=np.arange(off+early);sel=np.arange(n0,off);tune=np.arange(off+early,off+b);audit=np.arange(off+b,off+q);test=np.arange(off+q,len(y))
    historical=stop_scores(a,y,np.arange(n0));win,choice=window_choice(y[sel],{w:historical['fixed'+str(w)][sel] for w in (100,200)},[r.OTHER,5])
    sc=stop_scores(a,y,fit);sc['adaptive']=sc['fixed'+str(win)]
    result=risk_eval(y,sc,tune,audit,test,[r.OTHER,5],alpha)
    rt=np.array([q['rt_ms'] if q['rt_ms'] is not None else np.inf for q in events])
    return {'subject':row['subject'],'cohort':row['cohort'],'split':{'fit':len(fit),'selection':len(sel),'tune':len(tune),'audit':len(audit),'test':len(test)},
            'selected_ms':win,'historical_worst_auc':choice,'test_counts':t.counts(y,test),'prebutton_buffer_eligible':t.counts(y,test[rt[test]>=win+100]),
            'methods':result,'same_stop':same_stop(a,y,events,fit,test),'responder_control':responder_control(a,y,events,fit,test),
            'strict_vs_fixed200':f.strict_empirical(result['adaptive']['test'],result['fixed200']['test'])}

def stop_run(lock,cache):
    m=json.loads(lock.read_text());alpha=.05/(len(STOP_METHODS)*len(m['entries'])*5);rows=[]
    for p in m['entries']:
        path=cache/p['cache']
        if digest(path)!=p['cache_sha256']:raise ValueError('changed cache')
        with np.load(path,allow_pickle=False) as a:rows.append(stop_person(p,{k:a[k] for k in a.files},alpha))
        print('stop',p['subject'],rows[-1]['selected_ms'],rows[-1]['methods']['adaptive']['test'],flush=True)
    def summary(x):
        return dict(subjects=len(x),selected={str(w):sum(q['selected_ms']==w for q in x) for w in (100,200)},
          methods={k:dict(test=s.rates([p['methods'][k] for p in x],'test'),gated_test=s.rates([p['methods'][k] for p in x],'gated_test'),gate_passes=sum(p['methods'][k]['gate'] for p in x),
                          tune_feasible=sum(p['methods'][k]['policy']['risk_recall_feasible'] for p in x),auc=r.avg([p['methods'][k]['auc'] for p in x])) for k in STOP_METHODS},
          same_stop={k:{v:{'macro_auc':r.avg([p['same_stop']['methods'][k][v]['auc'] for p in x]),'pairs':sum(p['same_stop']['methods'][k][v]['pairs'] for p in x),'assessable':sum(p['same_stop']['methods'][k][v]['auc'] is not None for p in x)} for v in ('matched','strict','supported')}|{'unmatched_auc':r.avg([p['same_stop']['methods'][k]['auc'] for p in x])} for k in ('pooled','weighted','nuisance_only')},
          responder={k:{'macro_auc':r.avg([p['responder_control']['methods'][k]['matched']['auc'] for p in x]),'pairs':sum(p['responder_control']['methods'][k]['matched']['pairs'] for p in x)} for k in ('response_pre','response_post')},
          strict_vs_fixed200=sum(p['strict_vs_fixed200'] for p in x))
    return {'alpha':alpha,'subjects':rows,'summaries':{k:summary([p for p in rows if p['cohort']==k]) for k in ('reused','new')}}
