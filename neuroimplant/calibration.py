"""v0.9 offline uncertainty-aware risk calibration; no hardware interface."""
import argparse,itertools,json,math
from pathlib import Path
import numpy as np
from scipy.special import softmax
from scipy.stats import beta
from . import risk as r,event_risk as er,hierarchical as h,ecog_states as ec
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/'docs/v090-protocol.md'
BASE={'alignment':0.,'quality':False,'dynamic':False,'classes':False}
CANDIDATES=tuple(dict(alignment=a,quality=q,dynamic=d,classes=True) for a,q,d in itertools.product((0.,.5),(False,True),(False,True)))
Q=(0,.25,.5,.7,.8,.9,.95,.97,.98,.99,.995,1)
def upper(k,n,alpha=.05):
    if not 0<=k<=n or not 0<alpha<1:raise ValueError('invalid binomial counts')
    return 1. if n==0 or k==n else float(beta.ppf(1-alpha,k+1,n-k))
def lower(k,n,alpha=.05):
    if not 0<=k<=n or not 0<alpha<1:raise ValueError('invalid binomial counts')
    return 0. if k==0 else float(beta.ppf(alpha,k,n-k+1))
def zero_needed(b,alpha=.05):
    return math.ceil(math.log(alpha)/math.log1p(-b))
def split_audit(d,rm):
    groups={}
    for t in np.unique(d.trial[rm]):
        v=rm&(d.trial==t);p=d.y[v];c=d.category[v]
        group=('target',int(p.max())) if p.max()>0 else ('negative',int(c.min()))
        groups.setdefault(group,[]).append(t)
    a=[];b=[]
    for ts in groups.values():
        mid=len(ts)//2;a+=ts[:mid];b+=ts[mid:]
    return rm&np.isin(d.trial,a),rm&np.isin(d.trial,b)
def align(z,amount):
    z=np.asarray(z,float)
    if not amount:return z.copy()
    mu=np.zeros(z.shape[1]);second=np.ones(z.shape[1]);out=np.empty_like(z)
    for i,v in enumerate(z):
        scale=np.sqrt(np.maximum(second-mu*mu,.0)).clip(.5,2.)
        out[i]=(1-amount)*v+amount*((v-mu.clip(-2,2))/scale) if i>=20 else v
        c=v.clip(-5,5);mu=.98*mu+.02*c;second=.98*second+.02*c*c
    return out
def raw(m,d,c):
    z=(d.x-m.mean)/m.std
    _,fraction=er.quality(d,m.mean,m.std)
    drift=h.drift_values(z,d.offsets)
    a=align(z,c['alignment'])
    if c['quality']:
        # er.quality downweights using raw signal flags; derive factors without dividing by z.
        v=np.asarray(d.x,float);flags=(v>m.mean+5*m.std)&(v>3*m.mean+.15)
        for start,end in zip(d.offsets,d.offsets[1:]):
            if end-start<3:continue
            cs=np.vstack([np.zeros((1,len(m.mean))),np.cumsum(v[start:end],axis=0)])
            flags[start+2:end]|=((cs[3:]-cs[:-3])/3<=.1*m.mean)&(m.mean>.02)
        a=a.clip(-5,5)*np.where(flags,.15,1.)
    s=m.decoder.decision_function(a)
    if s.ndim==1:s=np.column_stack([np.zeros(len(s)),s])
    return s+m.logprior,fraction,drift
def scores(m,d,c,temp,drift_limit):
    z,f,dr=raw(m,d,c);p=r.causal_mean(softmax(z/temp,axis=1),d.offsets,3)
    cand=p.argmax(1);score=p[np.arange(len(p)),cand]
    if c['quality']:
        cand=np.where(f>.35,0,cand);score=score-.15*f
    return cand,score,(f>.10)|(dr>drift_limit),softmax(z/temp,axis=1)
def act(cand,score,degraded,th):
    return np.where((cand>0)&(score>=np.where(degraded,th[1],th[0])),cand,0)
def endpoints(y,cat,tr,action,degraded,classes,dynamic,b):
    ids=np.unique(tr);pos=np.unique(tr[y>0]);neg=np.setdiff1d(ids,pos)
    err=(action>0)&(action!=y);false=(action>0)&(y==0);side=err&(y>0)
    def row(mask,exposure,cap):
        return (int(len(np.intersect1d(np.unique(tr[mask]),exposure))),int(len(exposure)),cap)
    e={'all':row(err,ids,b),'negative':row(err,neg,b),'direction':row(side,pos,.05)}
    for c in classes:
        v=(cat==c)&(y==0);e['state_'+str(c)]=row(false&v,np.unique(tr[v]),b)
    if dynamic:
        ids_d=np.unique(tr[degraded]); neg_d=np.intersect1d(neg,ids_d)
        e['degraded_all']=row(err&degraded,ids_d,b/2)
        e['degraded_negative']=row(err&degraded,neg_d,b/2)
    return e
def uncertainty(e):
    a=.05/len(e)
    return {k:{'errors':x,'events':n,'cap':b,'ucb95':upper(x,n),'family_ucb95':upper(x,n,a),'zero_errors_required':zero_needed(b,a)} for k,(x,n,b) in e.items()}
def certificate(e):
    return all(v['family_ucb95']<=v['cap'] for v in e.values())
def ok(y,cat,tr,a,dg,classes,dynamic,b):
    err=(a>0)&(a!=y);neg=y==0;side=err&~neg
    def cap(e,v,b):return int((e&v).sum())<=b*int(v.sum())+1e-10
    return (cap(err,np.ones(len(y),bool),b) and cap(err,neg,b) and cap(side,~neg,.05)
        and (not (cat==r.REST).any() or cap(err,cat==r.REST,.05))
        and all(cap(err,(cat==cl)&neg,b) for cl in classes)
        and (not dynamic or (cap(err,dg,b/2) and cap(err,dg&neg,b/2)))
        and all(k<=n*c+1e-10 for k,n,c in endpoints(y,cat,tr,a,dg,classes,dynamic,b).values()))
def grid(score,cand):
    x=score[cand>0]
    return sorted(set([2.]+(np.quantile(x,Q,method='nearest').tolist() if len(x) else [])),reverse=True)
def tune(y,cat,tr,ca,sc,dg,classes,dynamic,b):
    if not (y>0).any() or not (y==0).any():return (2.,2.)
    gs=grid(sc,ca); pairs=((t,t) for t in gs) if not dynamic else ((a,b) for a in grid(sc[~dg],ca[~dg]) for b in (grid(sc[dg],ca[dg]) if dg.any() else [2.]) if b>=a)
    best=None;th=(2.,2.)
    for t in pairs:
        a=act(ca,sc,dg,t)
        if not ok(y,cat,tr,a,dg,classes,dynamic,b):continue
        e=er.event_metrics(y,cat,tr,a); correct=int(((a>0)&(a==y)).sum()); err=int(((a>0)&(a!=y)).sum())
        rank=(e['correct'],correct,-e['any_error'],-err,t[0],t[1])
        if best is None or rank>best:best=rank;th=t
    return th
def stats(y,cat,tr,a,dg,classes,dynamic,b,interval=True):
    m=h.class_metrics(y,cat,tr,a);e=m['events']
    m['recall_lcb95']=lower(e['correct'],e['target']);m['degraded_windows']=int(dg.sum())
    m['caps_met']=ok(y,cat,tr,a,dg,classes,dynamic,b)
    if interval:m['uncertainty']=uncertainty(endpoints(y,cat,tr,a,dg,classes,dynamic,b))
    return m
def fit(source,cal,pm,rm,cs,budgets):
    model=r.fit(source);tm,am=split_audit(cal,rm)
    if not pm.any() or not tm.any() or not am.any():raise ValueError('empty calibration fold')
    assert not np.intersect1d(cal.trial[pm],cal.trial[tm|am]).size
    allclasses=sorted(set(source.category[source.y==0])|set(cal.category[cal.y==0]))
    allclasses=[int(x) for x in allclasses]
    ref={};policies={}
    for c in cs:
        z,frac,dr=raw(model,cal,c);temp=r.temp_fit(z[pm],cal.y[pm]);lim=float(np.quantile(dr[pm],.95))
        ca,sc,dg,_=scores(model,cal,c,temp,lim);classes=allclasses if c['classes'] else []
        record={'config':c,'temp':temp,'drift_limit':lim,'classes':classes,'budgets':{}}
        for b in budgets:
            th=tune(cal.y[tm],cal.category[tm],cal.trial[tm],ca[tm],sc[tm],dg[tm],classes,c['dynamic'],b)
            a=act(ca,sc,dg,th)
            t=stats(cal.y[tm],cal.category[tm],cal.trial[tm],a[tm],dg[tm],classes,c['dynamic'],b)
            au=stats(cal.y[am],cal.category[am],cal.trial[am],a[am],dg[am],classes,c['dynamic'],b)
            if c==BASE:ref[b]=t['events']['target_recall'] or 0.
            floor=.8*ref[b]
            record['budgets'][str(b)]={'threshold':th,'tune':t,'audit':au,'gate':certificate(au['uncertainty']),'recall_floor':floor,'floor_met':(t['events']['target_recall'] or 0.)>=floor-1e-12}
        policies[r.config_id(c)]=record
    return model,policies,dict(probability=int(len(np.unique(cal.trial[pm]))),tune=int(len(np.unique(cal.trial[tm]))),audit=int(len(np.unique(cal.trial[am]))))
def evaluate(model,policies,d,budgets,interval=True):
    v=d.y>=0;out={}
    for k,p in policies.items():
        c=p['config'];ca,sc,dg,probs=scores(model,d,c,p['temp'],p['drift_limit']);ca,sc,dg=ca[v],sc[v],dg[v];y,cat,tr=d.y[v],d.category[v],d.trial[v]
        out[k]={}
        for b in budgets:
            q=p['budgets'][str(b)];a=act(ca,sc,dg,q['threshold'])
            m=stats(y,cat,tr,a,dg,p['classes'],c['dynamic'],b,interval)
            m['gate']=q['gate'];m['gated_events']=er.event_metrics(y,cat,tr,a if q['gate'] else np.zeros_like(a))
            m['calibration']=r.calibration_metrics(probs[v],y)
            out[k][str(b)]=m
    return out
def case(src,cal,te,pm,rm,cs,budgets,stress=False,other=None):
    model,policies,folds=fit(src,cal,pm,rm,cs,budgets)
    out={'key':te.key,'folds':folds,'policies':policies,'test':evaluate(model,policies,te,budgets),'stress':[]}
    if other is not None:out['task_shift']=evaluate(model,policies,other,(r.PRIMARY,))
    if stress:
        for kind,severity,seed in r.SCENARIOS:
            damaged,_=r.corruption(te,model,kind,severity,seed)
            out['stress'].append({'kind':kind,'severity':severity,'seed':seed,'test':evaluate(model,policies,damaged,(r.PRIMARY,),False)})
    return out
def aggregate(ms):
    a=h.aggregate(ms)
    e={k:sum(m['events'][k] for m in ms) for k in ('scored','target','negative','correct','any_error','negative_error','wrong_side')}
    a['pooled_events']=e|{'recall':r.rate(e['correct'],e['target']),'error':r.rate(e['any_error'],e['scored'])}
    ge={k:sum(m['gated_events'][k] for m in ms) for k in ('scored','target','correct','any_error')}
    a['gated_events']=ge|{'recall':r.rate(ge['correct'],ge['target']),'error':r.rate(ge['any_error'],ge['scored'])}
    a['gate_passes']=sum(m['gate'] for m in ms)
    a['calibration']={key:r.avg([m['calibration'][key] for m in ms]) for key in ('nll','brier','top_ece','active_ece')}
    return a
def summary(rows,cs,budgets,field='test'):
    return {r.config_id(c):{str(b):aggregate([row[field][r.config_id(c)][str(b)] for row in rows]) for b in budgets} for c in cs}
def select(s,rows):
    base=s[r.config_id(BASE)][str(r.PRIMARY)];be=base['events']
    def val(c):return s[r.config_id(c)][str(r.PRIMARY)]
    candidates=[]
    for c in CANDIDATES:
        x=val(c);e=x['events'];k=r.config_id(c)
        caps=all(row['test'][k][str(r.PRIMARY)]['caps_met'] for row in rows)
        good=caps and e['target_recall']>be['target_recall'] and e['any_error_rate']<=be['any_error_rate'] and x['error_rate']<=base['error_rate']
        candidates.append((c,caps,good))
    good=[x for x in candidates if x[2]];caps=[x for x in candidates if x[1]]
    def rank(x):
        m=val(x[0]);e=m['events']
        return (-e['target_recall'],e['any_error_rate'],m['error_rate'],r.config_id(x[0])) if good or caps else (e['any_error_rate'],m['error_rate'],-e['target_recall'],r.config_id(x[0]))
    return min(good or caps or candidates,key=rank)[0],bool(good),bool(caps)
def mosaic(path,keys,cs,budgets,stress=False):
    m=r.read_manifest(path,'nm001425');rows=[]
    for k in keys:
        src,cal,te,_=r.split_person(r.load(path,m,k));pm,rm=r.split_cal(cal)
        rows.append(case(src,cal,te,pm,rm,cs,budgets,stress));print('Mosaic',k,flush=True)
    return rows
def auxiliary(path,cs,budgets):
    m=json.loads(Path(path).read_text())
    if m['dataset']!='AJILE12-v080' or m['lock_sha256']!=digest(ec.LOCK):raise ValueError('bad auxiliary manifest')
    rows=[]
    for s,days in ec.SUBJECTS.items():
        src,cal,te=[h.load_aux(path,m,s+'-E'+d) for d in days];pm,rm=h.stratified(cal)
        rows.append(case(src,cal,te,pm,rm,cs,budgets));print('AJILE',te.key,flush=True)
    return rows
def seal(path):
    return {str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),PROTOCOL,ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/hierarchical.py',ROOT/'neuroimplant/event_risk.py',ROOT/'neuroimplant/miller_prepare.py',ROOT/'requirements-research.txt',ROOT/'benchmarks/miller-v090-lock.json')}|{'manifest':digest(path)}
def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['develop','final']);p.add_argument('--mosaic',type=Path,required=True);p.add_argument('--aux',type=Path);p.add_argument('--miller',type=Path);p.add_argument('--selection',type=Path);p.add_argument('--selection-sha');p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.stage=='develop':
        cs=(BASE,*CANDIDATES);rows=mosaic(a.mosaic,r.DEV,cs,(r.PRIMARY,));s=summary(rows,cs,(r.PRIMARY,));selected,guard,caps=select(s,rows)
        result={'seal':seal(a.mosaic),'selected':selected,'strict_improvement':guard,'caps_feasible':caps,'summary':s,'cases':rows}
    else:
        if digest(a.selection)!=a.selection_sha:raise ValueError('selection hash')
        sel=json.loads(a.selection.read_text())
        if sel['seal']!=seal(a.mosaic) or sel['selected'] not in CANDIDATES:raise ValueError('broken freeze')
        c=sel['selected'];cs=tuple({r.config_id(i):i for i in (BASE,CANDIDATES[0],c,c|{'alignment':.5-c['alignment']},c|{'quality':not c['quality']},c|{'dynamic':not c['dynamic']})}.values())
        rows=mosaic(a.mosaic,r.TEST,cs,r.BUDGETS,True);aux=auxiliary(a.aux,cs,r.BUDGETS)
        result={'selected':c,'selection_sha256':a.selection_sha,'mosaic':{'summary':summary(rows,cs,r.BUDGETS),'cases':rows,'stress':summary([x for row in rows for x in row['stress']],cs,(r.PRIMARY,))},'ajile':{'summary':summary(aux,cs,r.BUDGETS),'cases':aux}}
        if a.miller:
            from .miller_prepare import evaluate_external
            result['miller']=evaluate_external(a.miller,cs,r.BUDGETS)
    write(a.output,result);print('saved',a.output,digest(a.output),flush=True)
if __name__=='__main__':main()
