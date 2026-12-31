"""Retrospective fixed-policy longitudinal risk confidence sequences."""
import argparse,json,math
from pathlib import Path
import numpy as np
from scipy.special import betaln,xlogy,xlog1py,logsumexp,softmax
from scipy.optimize import brentq
from scipy.stats import beta
from . import risk as r,calibration as c
from .falcon_reference import digest
from .h1_adapt import write
from . import longitudinal_prepare as lp
ROOT=Path(__file__).resolve().parent.parent
ALPHA=.05;BUDGET=.01;RECALL=.10
def log_mixture(k,n,p):
    return float(betaln(k+.5,n-k+.5)-betaln(.5,.5)-xlogy(k,p)-xlog1py(n-k,-p))
def cs_upper(k,n,alpha):
    if not 0<=k<=n or not 0<alpha<1:raise ValueError('bad CS arguments')
    if n==0 or k==n:return 1.
    target=-math.log(alpha)
    if k==0:return float(-np.expm1((betaln(.5,n+.5)-betaln(.5,.5)+math.log(alpha))/n))
    hi=np.nextafter(1.,0.)
    if log_mixture(k,n,hi)<=target:return 1.
    return float(brentq(lambda p:log_mixture(k,n,p)-target,k/n,hi,xtol=1e-13))
def cs_lower(k,n,alpha):
    return 1-cs_upper(n-k,n,alpha)
def epoch_alpha(m,start):
    return ALPHA/(m*(start+1)*(start+2))
def effective(counts,ages,rho):
    """Kish n under ordered-date weights and design-effect sensitivity."""
    ns=np.asarray([n for k,n in counts],float);ks=np.asarray([k for k,n in counts],float)
    w=np.exp2(-np.asarray(ages,float)/2);tot=float(w@ns)
    if tot==0:return 0.,None
    den=float((w*w)@(ns*(1+rho*np.maximum(ns-1,0))))
    return tot*tot/den,float(w@ks/tot)
def discounted(counts,ages,recall):
    out={}
    for rho in (0.,.05,.10):
        ne,p=effective(counts,ages,rho)
        lo,hi=(0.,1.) if ne==0 else (float(beta.ppf(ALPHA,p*ne+.5,(1-p)*ne+.5)),float(beta.ppf(1-ALPHA,p*ne+.5,(1-p)*ne+.5)))
        out[str(rho)]={'n_eff':ne,'weighted_rate':p,'heuristic_bound':lo if recall else hi}
    return out
def evidence(counts,m,start,current_index,reset_start):
    # counts is list of (date index, event counts dict)
    out={}
    for k in counts[-1][1]:
        rc=k=='recall';cp=c.lower if rc else c.upper;cs=cs_lower if rc else cs_upper
        ns=[d[k] for _,d in counts];total=tuple(sum(v[i] for v in ns) for i in (0,1))
        reset=[d[k] for idx,d in counts if idx>=reset_start];rr=tuple(sum(v[i] for v in reset) for i in (0,1))
        now=ns[-1];age=[current_index-idx for idx,_ in counts]
        out[k]={'current':list(now),'pooled':list(total),'reset':list(rr),'dates':sum(n>0 for _,n in ns),
                'current_cp':cp(*now,ALPHA/m),'pooled_cp':cp(*total,ALPHA/m),
                'pooled_cs':cs(*total,ALPHA/m),'reset_cs':cs(*rr,epoch_alpha(m,reset_start)),
                'discounted':discounted(ns,age,rc)}
    return out
def score(model,temp,d):
    z,_=r.logits(model,d);p=r.causal_mean(softmax(z/temp,axis=1),d.offsets,3)
    cand=p.argmax(1);return np.where(cand==1,p[:,1],0.)
def endpoint_names(classes):
    return ['all','negative',*['state_'+str(x) for x in classes],'recall']
def event_arrays(d,sc,threshold,classes):
    """Each row is a complete scored trial, each column an endpoint."""
    keys=endpoint_names(classes);n=len(d.offsets)-1
    ks=np.zeros((n,len(keys)),int);ns=ks.copy();correct_windows=0;wrong_windows=0
    for i,(a,b) in enumerate(zip(d.offsets,d.offsets[1:])):
        v=d.y[a:b]>=0;y=d.y[a:b][v];cat=d.category[a:b][v];tr=d.trial[a:b][v]
        if not len(y) or len(np.unique(tr))!=1:raise ValueError('non-single-trial block')
        cmd=(sc[a:b][v]>0)&(sc[a:b][v]>=threshold)
        wrong=cmd&(y==0);correct=cmd&(y==1);target=(y==1).any()
        ks[i,0]=wrong.any();ns[i,0]=1
        ns[i,1]=not target;ks[i,1]=wrong.any() and not target
        for j,cl in enumerate(classes,2):
            v=(cat==cl)&(y==0);ns[i,j]=v.any();ks[i,j]=(v&wrong).any()
        ns[i,-1]=target;ks[i,-1]=correct.any()
        correct_windows+=int(correct.sum());wrong_windows+=int(wrong.sum())
    return ks,ns,keys,correct_windows,wrong_windows
def count(ar,a=0,b=None):
    k,n,keys,*_=ar
    return {x:(int(p),int(q)) for x,p,q in zip(keys,k[a:b].sum(0),n[a:b].sum(0))}
def observed_pass(counts,require_exposure=True):
    k,n=counts['recall']
    return n>0 and k>=RECALL*n-1e-10 and all((n>0 or not require_exposure) and k<=BUDGET*n+1e-10 for name,(k,n) in counts.items() if name!='recall')
def violation(counts):
    return any(k>BUDGET*n+1e-10 for name,(k,n) in counts.items() if name!='recall')
def choose(d,sc,classes,protect=True):
    grid=np.r_[2.,np.unique(sc[sc>0])[::-1]]
    best=None;diagnostic=None;bestth=2.;di=2.
    for t in grid:
        ar=event_arrays(d,sc,t,classes);q=count(ar);kc,nc=q['recall'];r_ok=nc>0 and kc>=RECALL*nc-1e-10
        risk_ok=not violation(q)
        rank=(kc,ar[-2],-q['all'][0],-ar[-1],float(t))
        if risk_ok and (not protect or r_ok) and (best is None or rank>best):
            best=rank;bestth=float(t)
        if r_ok:
            worst=max((k/n if n else 0.) for name,(k,n) in q.items() if name!='recall')
            dr=(-worst,-q['all'][0],kc,ar[-2],float(t))
            if diagnostic is None or dr>diagnostic:diagnostic=dr;di=float(t)
    th=bestth if best is not None else di if protect and diagnostic is not None else 2.
    q=count(event_arrays(d,sc,th,classes))
    return {'threshold':th,'risk_recall_feasible':best is not None and observed_pass(q,False),
            'empirical_risk_feasible':best is not None,'all_background_observed':all(n>0 for name,(k,n) in q.items() if name!='recall'),
            'diagnostic_fallback':best is None,'tune':q}
def event_features(d,model):
    z=((d.x-model.mean)/model.std).clip(-5,5)
    return np.asarray([z[a:b].mean(0) for a,b in zip(d.offsets,d.offsets[1:])])
def drift_test(ref,cur,seed=131):
    if len(ref)<2 or len(cur)<2:return {'p':None,'distance':None,'flag':False}
    both=np.concatenate([ref,cur]);n=len(ref);rng=np.random.default_rng(seed)
    def dist(a,b):return float(np.mean((a.mean(0)-b.mean(0))**2))
    obs=dist(ref,cur);ge=0
    for i in range(199):
        ix=rng.permutation(len(both));ge+=dist(both[ix[:n]],both[ix[n:]])>=obs-1e-15
    p=(ge+1)/200
    return {'p':p,'distance':obs,'flag':p<=.05}
def alarm(counts,m):
    out={};alts=np.array([.05,.1,.2,.5])
    for name,(k,n) in counts.items():
        if name=='recall':continue
        l=float(logsumexp(k*np.log(alts/BUDGET)+(n-k)*np.log((1-alts)/(1-BUDGET)))-math.log(len(alts)))
        out[name]=l
    return {'log_e':out,'flag':any(v>=math.log(m/ALPHA) for v in out.values())}
def passes(ev,policy,method):
    return policy['risk_recall_feasible'] and all((v[method]>=RECALL if k=='recall' else v[method]<=BUDGET) for k,v in ev.items())
def load(path,m,key):
    a=next(x for x in m['days'] if x['id']==key);p=path.parent/a['file']
    if digest(p)!=a['sha256']:raise ValueError('input hash')
    with np.load(p,allow_pickle=False) as f:x,cat,tr,off=[f[k] for k in ('x','category','trial','offsets')]
    if x.ndim!=2 or x.shape!=(len(cat),a['dimensions']) or cat.shape!=tr.shape or list(off)!=a['offsets'] or off[0]!=0 or off[-1]!=len(x) or not np.isfinite(x).all() or (x<0).any() or not np.isin(cat,[-1,0,1,2,3,5]).all():raise ValueError('invalid data')
    if not np.array_equal(cat<0,tr<0):raise ValueError('unscored trial mismatch')
    return r.Data(x,cat,tr,tuple(off.tolist()),key)
def split(d,fraction):
    n=len(d.offsets)-1;k=int(n*fraction)
    if not 0<k<n:raise ValueError('insufficient trials')
    return r.subset(d,0,k),r.subset(d,k,n)
def run_person(days,key):
    src,prob=split(days[0],.75);tune,audit=split(days[1],.5)
    model=r.fit(src);v=prob.y>=0;temp=r.temp_fit(r.logits(model,prob)[0][v],prob.y[v])
    classes=[int(x) for x in sorted(set(days[0].category[days[0].y==0])|set(tune.category[tune.y==0]))]
    m=len(endpoint_names(classes));ts=score(model,temp,tune)
    policy=choose(tune,ts,classes);reference=choose(tune,ts,classes,False)
    th=policy['threshold'];bt=reference['threshold'];history=[(1,count(event_arrays(audit,score(model,temp,audit),th,classes)))]
    prev=event_features(audit,model);start=1;rows=[]
    for idx,d in enumerate(days[2:],2):
        prefix,test=split(d,.25);pr=event_arrays(prefix,score(model,temp,prefix),th,classes)
        # Compare prefix and preceding available day only; test suffix unavailable at decision.
        drift=drift_test(prev,event_features(prefix,model),131+idx);n=len(prefix.offsets)-1
        looks=[];label_flag=False
        for look in sorted(set(range(5,n+1,5))|{n}):
            current=count(pr,0,look);al=alarm(current,m);label_flag=label_flag or al['flag']
            drift_known=look==n and drift['flag']
            if label_flag or drift_known:start=idx
            ev=evidence(history+[(idx,current)],m,1,idx,start)
            looks.append({'prefix_events':look,'evidence':ev,'label_alarm':al,'reset_start':start})
        ev=looks[-1]['evidence'];te=event_arrays(test,score(model,temp,test),th,classes)
        obs=count(te);base=count(event_arrays(test,score(model,temp,test),bt,classes))
        flags={x:passes(ev,policy,x) for x in ('current_cp','pooled_cp','pooled_cs','reset_cs')}
        row=dict(date=d.key,prefix_events=n,prefix=count(pr),test=obs,reference_test=base,
                 empirical_pass=observed_pass(obs),empirical_breach=violation(obs),drift=drift,label_alarm=label_flag,reset_start=start,
                 gate=flags,looks=looks,final_evidence=ev,correct_windows=te[-2],wrong_windows=te[-1])
        rows.append(row);print(key,d.key,'test',obs['recall'],obs['all'],'gate',flags['reset_cs'],'drift',drift['flag'],flush=True)
        # Only after evaluating the suffix, labels become available for the next date.
        history.append((idx,{k:(count(pr)[k][0]+obs[k][0],count(pr)[k][1]+obs[k][1]) for k in obs}))
        prev=event_features(d,model)
    return {'person':key,'classes':classes,'source_trials':len(src.offsets)-1,'probability_trials':len(prob.offsets)-1,'tune_trials':len(tune.offsets)-1,'initial_audit':history[0][1],'temp':temp,'policy':policy,'reference':reference,'dates':rows}
def rates(rows,field):
    a={}
    for name in sorted(set().union(*(x[field] for x in rows))):
        vals=[x[field][name] for x in rows if name in x[field]];k=sum(v[0] for v in vals);n=sum(v[1] for v in vals)
        a[name]={'k':k,'n':n,'rate':r.rate(k,n),'date_macro':r.avg([r.rate(*v) for v in vals])}
    return a
def summarize(people):
    rows=[x for p in people for x in p['dates']]
    if not rows:return {}
    return {'people':len(people),'test_dates':len(rows),'test':rates(rows,'test'),'reference':rates(rows,'reference_test'),
            'tune_feasible':sum(p['policy']['risk_recall_feasible'] for p in people),'empirical_pass_dates':sum(x['empirical_pass'] for x in rows),'empirical_breach_dates':sum(x['empirical_breach'] for x in rows),
            'gate_passes':{k:sum(x['gate'][k] for x in rows) for k in rows[0]['gate']},
            'drift_flags':sum(x['drift']['flag'] for x in rows),'label_flags':sum(x['label_alarm'] for x in rows),
            'risk_breach_with_alert':sum(x['empirical_breach'] and (x['drift']['flag'] or x['label_alarm']) for x in rows),
            'risk_breach_without_alert':sum(x['empirical_breach'] and not (x['drift']['flag'] or x['label_alarm']) for x in rows),
            'alert_without_breach':sum(not x['empirical_breach'] and (x['drift']['flag'] or x['label_alarm']) for x in rows),
            'all_event_bounds':{key:r.avg([x['final_evidence']['all'][key] for x in rows]) for key in ('current_cp','pooled_cp','pooled_cs','reset_cs')}}
def synthetic():
    rng=np.random.default_rng(10010);out={}
    for p in (.01,.05):
        x=rng.binomial(1,p,(1000,300));k=np.cumsum(x,axis=1)[:,4::5];n=np.arange(5,301,5)
        lm=betaln(k+.5,n-k+.5)-betaln(.5,.5)-xlogy(k,p)-xlog1py(n-k,-p)
        # Two-sided full mixture CS with single endpoint alpha .05.
        out[str(p)]={'streams':len(x),'ever_excluded_true_rate':int((lm>math.log(1/ALPHA)).any(1).sum())}
    x=rng.binomial(1,np.r_[np.full(200,.01),np.full(100,.1)]);k=0;det=None
    for i,v in enumerate(x[200:],1):
        k+=int(v)
        if det is None and alarm({'all':(k,i)},1)['flag']:det=i
    return {'stationary':out,'shift_example':{'pre_events':200,'post_events':100,'pre_errors':int(x[:200].sum()),'post_errors':int(x[200:].sum()),'alarm_post_events':det}}
def main():
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,default=ROOT/'data');p.add_argument('--hand',type=Path);p.add_argument('--new-ajile',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    groups=[('reuse07',a.data_root/'nm000358-v060/prepared/manifest.json','AJILE12',ROOT/'benchmarks/ajile-v060-lock.json',['E'+str(i) for i in range(3,8)]),
            ('reuse02',a.data_root/'nm000358-v070/prepared/manifest.json','AJILE12-v070',ROOT/'benchmarks/ajile-v070-lock.json',['sub-02-E'+str(i) for i in range(3,7)]),
            ('reuse04',a.data_root/'nm000358-v080/prepared/manifest.json','AJILE12-v080',ROOT/'benchmarks/ajile-v080-lock.json',['sub-04-E'+str(i) for i in (4,5,6)]),
            ('reuse09',a.data_root/'nm000358-v080/prepared/manifest.json','AJILE12-v080',ROOT/'benchmarks/ajile-v080-lock.json',['sub-09-E'+str(i) for i in (3,4,6)])]
    if a.new_ajile:groups.append(('new08',a.new_ajile,'AJILE12-v0100',lp.AJILE,['sub-08-E'+str(i) for i in (3,4,5,6)]))
    if a.hand:groups.append(('handwriting',a.hand,'Willett-singleletters-v0100',lp.HAND,None))
    seal={str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),ROOT/'docs/v0100-protocol.md',ROOT/'neuroimplant/risk.py',ROOT/'neuroimplant/calibration.py',ROOT/'neuroimplant/longitudinal_prepare.py',ROOT/'requirements-research.txt')}
    out={'seal':seal,'input_hashes':{},'people':[],'skipped':[],'synthetic':synthetic()}
    for key,path,ds,lock,ids in groups:
        mm=json.loads(path.read_text())
        if mm['dataset']!=ds or mm['lock_sha256']!=digest(lock):raise ValueError('manifest identity')
        out['input_hashes'][key]={'manifest':digest(path),'lock':digest(lock)}
        days=[load(path,mm,i) for i in (ids or [a['id'] for a in mm['days']])]
        try:out['people'].append(run_person(days,key))
        except ValueError as e:out['skipped'].append({'person':key,'reason':str(e)});print('skip',key,e,flush=True)
    out['summary']={name:summarize([p for p in out['people'] if pred(p['person'])]) for name,pred in [('reuse_ajile',lambda x:x.startswith('reuse')),('new_ajile',lambda x:x=='new08'),('new_handwriting',lambda x:x=='handwriting'),('all',lambda x:True)]}
    write(a.output,out);print('saved',a.output,digest(a.output),flush=True)
if __name__=='__main__':main()
