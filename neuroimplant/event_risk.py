"""Offline v0.7 state-specific hard negatives, prototypes, and event-risk research."""
import argparse,itertools,json
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from sklearn.linear_model import LogisticRegression
from scipy.special import softmax
from . import risk as r, two_stage as t, ecog_expand as ec
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/"docs/v070-protocol.md"
WINDOW_FIXED={"kind":"v060_fixed","budget":"window"}
WINDOW_ADAPT={"kind":"v060_adaptive","budget":"window"}
BASE={"kind":"v060_fixed","budget":"joint"}
ADAPT={"kind":"v060_adaptive","budget":"joint"}
COMPARATORS=(WINDOW_FIXED,WINDOW_ADAPT,BASE,ADAPT)
CANDIDATES=tuple({"kind":"new","hard":h,"prototype":p,"temporal":m,"quality":q} for h,p,m,q in itertools.product((False,True),(False,True),("single","fixed3","hybrid"),(False,True)))
V060=(t.BASE,t.DIRECT,{"kind":"two_fixed3","weight":.5},{"kind":"adaptive","weight":.5,"gate":.5,"rise":.1})
def labels(cat,binary):
    if binary:return np.where(cat<0,-1,np.where(cat==r.REST,0,np.where(cat==r.OTHER,1,2)))
    return np.where(cat<0,-1,np.where(cat==r.REST,0,np.where(cat==r.DELAY,1,np.where(cat==r.OTHER,2,3))))
def event_metrics(y,cat,tr,act):
    target=y>0;wrong=(act>0)&(act!=y);correct=(act>0)&(act==y)
    ids=np.unique(tr);pos=np.unique(tr[target]);negative=np.setdiff1d(ids,pos)
    err=np.unique(tr[wrong]);side=np.unique(tr[wrong&target])
    nerr=np.intersect1d(err,negative)
    ok=np.unique(tr[correct])
    return {"scored":len(ids),"target":len(pos),"negative":len(negative),"correct":len(ok),"any_error":len(err),"negative_error":len(nerr),"wrong_side":len(side),
            "target_recall":r.rate(len(ok),len(pos)),"any_error_rate":r.rate(len(err),len(ids)),"negative_error_rate":r.rate(len(nerr),len(negative)),"wrong_side_rate":r.rate(len(side),len(pos))}
def metrics(y,cat,tr,act):
    out=r.metrics(y,cat,tr,act);out["events"]=event_metrics(y,cat,tr,act);return out
def first_cumsum(tr,mask):
    """Count unique event IDs that satisfy predicate in the accepted score prefix."""
    add=np.zeros(len(tr),int);indices=np.flatnonzero(mask)
    if len(indices):
        _,first=np.unique(tr[indices],return_index=True);add[indices[first]]=1
    return np.cumsum(add)
def threshold(y,cat,tr,cand,score,budget):
    if not (y>0).any() or not (y==0).any() or (tr<0).any():raise ValueError("Missing calibration class/trial")
    alltr=np.unique(tr);targettr=np.unique(tr[y>0]);negtr=np.setdiff1d(alltr,targettr)
    if not len(negtr):raise ValueError("No negative calibration events")
    idx=np.flatnonzero(cand>0);idx=idx[np.argsort(-score[idx],kind="stable")]
    if not len(idx):return 2.
    ss=score[idx];ends=np.flatnonzero(np.r_[ss[1:]!=ss[:-1],True]);yy=y[idx];cc=cand[idx];tt=tr[idx]
    wrong=cc!=yy;right=cc==yy;false=yy==0;side=(yy>0)&wrong
    def count(mask):return np.cumsum(mask)[ends]
    def events(mask):return first_cumsum(tt,mask)[ends]
    w,ok,n,s,rest=count(wrong),count(right),count(false),count(side),count(cat[idx]==r.REST)
    we,ce,ne,se=events(wrong),events(right),events(wrong&np.isin(tt,negtr)),events(side)
    cap=(w<=budget*len(y)+1e-9)&(n<=budget*(y==0).sum()+1e-9)&(s<=.05*(y>0).sum()+1e-9)&(rest<=.05*(cat==r.REST).sum()+1e-9)&(we<=budget*len(alltr)+1e-9)&(ne<=budget*len(negtr)+1e-9)&(se<=.05*len(targettr)+1e-9)
    good=np.flatnonzero(cap&(ce>0))
    if not len(good):return 2.
    best=min(good,key=lambda i:(-ce[i],-ok[i],we[i],w[i],-ss[ends[i]]))
    return float(ss[ends[best]])

def quality(d,mu,sd):
    z=(d.x-mu)/sd;flag=(d.x>mu+5*sd)&(d.x>3*mu+.15)
    for a,b in zip(d.offsets,d.offsets[1:]):
        if b-a<3:continue
        cs=np.vstack([np.zeros((1,len(mu))),np.cumsum(d.x[a:b],axis=0,dtype=float)])
        low=((cs[3:]-cs[:-3])/3<=.1*mu)&(mu>.02)
        flag[a+2:b]|=low
    return np.clip(z,-5,5)*np.where(flag,.15,1.),flag.mean(1)
@dataclass
class Model:
    clf:object
    correction:np.ndarray
    centroids:np.ndarray

def raw(m,z,prototype):
    a=m.clf.decision_function(z)
    if a.ndim==1:a=np.column_stack([np.zeros(len(z)),a])
    a=a+m.correction
    if prototype:
        dist=np.mean(z*z,axis=1)[:,None]+np.mean(m.centroids*m.centroids,axis=1)[None,:]-2*z@m.centroids.T/z.shape[1]
        a-=2*dist
    return a
def train(z,y,hard):
    counts=np.bincount(y)
    if len(counts)<2 or (counts==0).any():raise ValueError("Missing class")
    w=1/counts[y].astype(float);w/=w.mean()
    def model(weights):
        clf=LogisticRegression(C=.1,max_iter=500,solver="lbfgs").fit(z,y,sample_weight=weights)
        if clf.n_iter_.max()>=500:raise ValueError("Solver failed")
        return Model(clf,-np.log([weights[y==c].mean() for c in range(len(counts))]),np.stack([z[y==c].mean(0) for c in range(len(counts))]))
    base=model(w)
    if not hard:return base
    p=softmax(raw(base,z,False),1)[:,-1]
    for c in range(len(counts)-1):
        idx=np.flatnonzero(y==c);n=max(1,int(np.ceil(len(idx)/4)));sel=idx[np.argsort(-p[idx],kind="stable")[:n]];w[sel]*=3
    w/=w.mean();return model(w)
@dataclass
class Fit:
    old:object
    mean:np.ndarray
    sd:np.ndarray
    models:dict
    temps:dict
    thresholds:dict
    risk:dict
    binary:bool
def newprob(f,d,h,p,q):
    z,frac=quality(d,f.mean,f.sd) if q else ((d.x-f.mean)/f.sd,np.zeros(len(d.x)))
    state,dir=f.models[h];st,dt=f.temps[h,p,q]
    s=softmax(raw(state,z,p)/st,1)
    if f.binary:
        active=s[:,-1,None];direction=None
    else:
        direction=softmax(raw(dir,z,p)/dt,1);active=s[:,-1,None]*direction
    joint=np.column_stack([1-active.sum(1),active])
    return joint,s[:,-1],frac,s,direction
def temporal(p,e,off,kind):
    if kind=="single":return p
    fixed=r.causal_mean(p,off,3)
    if kind=="fixed3":return fixed
    if kind=="hybrid":return .5*fixed+.5*t.adaptive(p,e,off,.5,.1)
    raise ValueError(kind)
def scores(f,d,configs):
    old,_=t.scores(f.old,d,V060);cache={};out={}
    for c in configs:
        k=r.config_id(c)
        if c["kind"]!="new":
            out[k]=old[r.config_id(V060[2 if c["kind"]=="v060_fixed" else 3])];continue
        h,p,q,kind=c["hard"],c["prototype"],c["quality"],c["temporal"]
        a=(h,p,q)
        if a not in cache:cache[a]=newprob(f,d,*a)
        joint,e,frac,_,_=cache[a]
        pp=temporal(joint,e,d.offsets,kind)
        cand=pp[:,1:].argmax(1)+1;score=pp[np.arange(len(pp)),cand]
        if q:cand=np.where(frac>.35,0,cand);score=score-.25*frac
        out[k]=(cand,score)
    return out,cache
def fit(source,cal,pm,rm,configs,binary=False):
    if (pm&rm).any() or (pm&(cal.y<0)).any() or (rm&(cal.y<0)).any():raise ValueError("Bad calibration split")
    old=t.fit(source,cal,pm,rm,V060,binary)
    mu=source.x.mean(0,dtype=float);sd=source.x.std(0,dtype=float).clip(.01);z=(source.x-mu)/sd
    y=labels(source.category,binary);v=y>=0;cy=labels(cal.category,binary)
    models={};temps={}
    for h in sorted({c["hard"] for c in configs if c["kind"]=="new"}):
        models[h]=(train(z[v],y[v],h),None if binary else train(z[source.y>0],source.y[source.y>0]-1,False))
    for h,p,q in sorted({(c["hard"],c["prototype"],c["quality"]) for c in configs if c["kind"]=="new"}):
        zz=quality(cal,mu,sd)[0] if q else (cal.x-mu)/sd
        a,di=models[h]
        st=r.temp_fit(raw(a,zz,p)[pm],cy[pm]);mask=pm&(cal.y>0)
        dt=1. if binary else r.temp_fit(raw(di,zz,p)[mask],cal.y[mask]-1)
        temps[h,p,q]=(st,dt)
    f=Fit(old,mu,sd,models,temps,{},{},binary)
    sc,_=scores(f,cal,configs)
    for c in configs:
        k=r.config_id(c);cand,score=sc[k];f.thresholds[k]={};f.risk[k]={}
        for b in r.BUDGETS:
            if c.get("budget")=="window":
                th=old.thresholds[r.config_id(V060[2 if c["kind"]=="v060_fixed" else 3])][str(b)]
            else:th=threshold(cal.y[rm],cal.category[rm],cal.trial[rm],cand[rm],score[rm],b)
            f.thresholds[k][str(b)]=th
            f.risk[k][str(b)]=metrics(cal.y[rm],cal.category[rm],cal.trial[rm],r.decisions(cand[rm],score[rm],th))
    return f
def evaluate(f,d,configs,budgets=r.BUDGETS,diag=True):
    v=d.y>=0;sc,cache=scores(f,d,configs);out={}
    for k,(cand,score) in sc.items():
        out[k]={str(b):metrics(d.y[v],d.category[v],d.trial[v],r.decisions(cand[v],score[v],f.thresholds[k][str(b)])) for b in budgets}
    diagnostic={}
    if diag:
        for key,(joint,e,frac,state,direction) in cache.items():
            a={"state_confusion":t.matrix(labels(d.category,f.binary)[v],state[v].argmax(1),state.shape[1]),"mean_flagged_fraction":float(frac.mean())}
            if direction is not None:
                tgt=d.y>0;a["direction_confusion"]=t.matrix(d.y[tgt]-1,direction[tgt].argmax(1),2)
            diagnostic[str(key)]=a
    return {"metrics":out,"diagnostics":diagnostic}
def case(f,d,configs,stress=False):
    out={"id":d.key,"clean":evaluate(f,d,configs),"thresholds":f.thresholds,"risk_calibration":f.risk,"stress":[]}
    if stress:
        for kind,sev,seed in r.SCENARIOS:
            dd,n=r.corruption(d,f.old.baseline,kind,sev,seed)
            out["stress"].append({"kind":kind,"severity":sev,"seed":seed,"metrics":evaluate(f,dd,configs,(r.PRIMARY,),False)["metrics"]})
    return out
def aggregate(ms):
    a=r.aggregate(ms)
    fields=("scored","target","negative","correct","any_error","negative_error","wrong_side")
    a["events"]={k:r.avg([m["events"][k] for m in ms]) for k in ("target_recall","any_error_rate","negative_error_rate","wrong_side_rate")}|{"counts":{k:sum(m["events"][k] for m in ms) for k in fields}}
    return a
def summary(rows,configs):
    out={}
    for c in configs:
        k=r.config_id(c)
        out[k]={"clean":{str(b):aggregate([x["clean"]["metrics"][k][str(b)] for x in rows]) for b in r.BUDGETS}}
        if rows[0]["stress"]:
            stress=[s for x in rows for s in x["stress"]]
            out[k]["stress"]=aggregate([s["metrics"][k][str(r.PRIMARY)] for s in stress])
            out[k]["by_severity"]={str(v):aggregate([s["metrics"][k][str(r.PRIMARY)] for s in stress if s["severity"]==v]) for v in (.1,.25,.5)}
    return out
def primary(s,c):return s[r.config_id(c)]["clean"][str(r.PRIMARY)]
def caps(m):
    e=m["events"]
    return t.caps(m) and e["any_error_rate"]<=.01+1e-12 and e["negative_error_rate"]<=.01+1e-12 and e["wrong_side_rate"]<=.05+1e-12
def guard(base,m):
    b,e=base["events"],m["events"]
    return caps(m) and e["target_recall"]>b["target_recall"] and e["any_error_rate"]<=b["any_error_rate"]+1e-12 and m["error_rate"]<=base["error_rate"]+1e-12
def choose(s):
    base=primary(s,BASE)
    rows=[{"config":c,"summary":primary(s,c),"caps":caps(primary(s,c)),"guard":guard(base,primary(s,c))} for c in CANDIDATES]
    yes=[q for q in rows if q["guard"]];cap=[q for q in rows if q["caps"]];pool=yes or cap or rows
    def key(q):
        m=q["summary"];e=m["events"]
        return ((-e["target_recall"],e["any_error_rate"],m["error_rate"]) if yes or cap else (e["any_error_rate"],m["error_rate"],-e["target_recall"]))+(r.config_id(q["config"]),)
    return {"selected":min(pool,key=key)["config"],"guard":bool(yes),"fallback":None if yes else ("caps" if cap else "min_error"),"candidates":rows}
def person(path,m,k,configs,stress=False):
    data=r.load(path,m,k);source,cal,test,counts=r.split_person(data);pm,rm=r.split_cal(cal)
    return case(fit(source,cal,pm,rm,configs),test,configs,stress)
def seal(path):
    paths=[Path(__file__),PROTOCOL,ROOT/"neuroimplant/two_stage.py",ROOT/"neuroimplant/risk.py",ROOT/"neuroimplant/ecog_expand.py",ROOT/"neuroimplant/ecog_prepare.py",r.LOCK,ROOT/"requirements-research.txt"]
    return {str(p.relative_to(ROOT)):digest(p) for p in paths}|{"manifest":digest(path)}
def develop(path,out):
    m=r.read_manifest(path,"nm001425");configs=COMPARATORS+CANDIDATES;rows=[]
    for k in r.DEV:
        rows.append(person(path,m,k,configs));print("develop",k,flush=True)
    s=summary(rows,configs);obj={"phase":"develop","seal":seal(path),"summary":s,"cases":rows,**choose(s)}
    write(out,obj);print("freeze",obj["selected"],obj["guard"],obj["fallback"],digest(out),flush=True)
def stratified(cal):
    a=np.zeros(len(cal.x),bool);b=a.copy()
    for c in (r.REST,r.OTHER,r.LEFT):
        ids=np.unique(cal.trial[cal.category==c]);mid=len(ids)//2
        if not mid:raise ValueError("Too few calibration trials")
        a|=np.isin(cal.trial,ids[:mid]);b|=np.isin(cal.trial,ids[mid:])
    return a,b
def external(path,configs):
    m=json.loads(Path(path).read_text());lock=json.loads(ec.LOCK.read_text())
    if m["dataset"]!="AJILE12-v070" or m["lock_sha256"]!=digest(ec.LOCK):raise ValueError("Invalid manifest")
    rows=[]
    for subj in lock["subjects"]:
        source,cal,*tests=[r.load(path,m,subj["subject"]+"-E"+d) for d in ec.DAYS]
        pm,rm=stratified(cal);f=fit(source,cal,pm,rm,configs,True)
        for d in tests:rows.append(case(f,d,configs));print("external",d.key,flush=True)
    return {"summary":summary(rows,configs),"cases":rows,"manifest_sha256":digest(path),"lock_sha256":digest(ec.LOCK)}
def final(path,sel,sha,out,ext):
    if digest(sel)!=sha:raise ValueError("Changed selection")
    s=json.loads(Path(sel).read_text())
    if s["seal"]!=seal(path) or s["phase"]!="develop" or s["selected"] not in CANDIDATES:raise ValueError("Broken freeze")
    c=s["selected"];ab=[c|{"quality":not c["quality"]},c|{"temporal":"single"},c|{"temporal":"fixed3"},c|{"temporal":"hybrid"},c|{"hard":False,"prototype":False}]
    configs=tuple({r.config_id(q):q for q in (*COMPARATORS,c,*ab)}.values())
    m=r.read_manifest(path,"nm001425");rows=[]
    for k in r.TEST:
        rows.append(person(path,m,k,configs,True));print("reuse",k,flush=True)
    summ=summary(rows,configs);obj={"phase":"final","selection_sha256":sha,"seal":s["seal"],"configs":configs,"reuse":{"summary":summ,"cases":rows},"reuse_guard":guard(primary(summ,BASE),primary(summ,c))}
    if ext:
        x=external(ext,configs);obj["external"]=x;obj["external_guard"]=guard(primary(x["summary"],BASE),primary(x["summary"],c))
    write(out,obj);print("final guards",obj["reuse_guard"],obj.get("external_guard"),digest(out),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("phase",choices=("develop","final"));p.add_argument("--manifest",type=Path,default=Path("data/mosaic-v050/prepared/manifest.json"));p.add_argument("--selection",type=Path,default=Path("results/v070-selection.json"));p.add_argument("--expected-sha");p.add_argument("--output",type=Path,default=Path("results/v070-final.json"));p.add_argument("--external",type=Path)
    a=p.parse_args()
    if a.phase=="develop":develop(a.manifest,a.selection)
    else:
        if not a.expected_sha:p.error("Expected SHA required")
        final(a.manifest,a.selection,a.expected_sha,a.output,a.external)
if __name__=="__main__":main()
