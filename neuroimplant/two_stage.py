"""Offline two-stage state / direction and causal evidence research (v0.6)."""
import argparse,itertools,json
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from scipy.special import softmax
from sklearn.linear_model import LogisticRegression
from . import risk as r
from . import ecog_prepare as ec
from .falcon_reference import digest
from .h1_adapt import write

ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/"docs/v060-protocol.md"
BASE={"kind":"v050"}
DIRECT={"kind":"direct"}
CANDIDATES=tuple({"kind":"adaptive","weight":w,"gate":g,"rise":s} for w,g,s in itertools.product((.5,1.),(.3,.5),(.1,.2)))
def ablations(w):
    return ({"kind":"two_single","weight":w},{"kind":"two_fixed3","weight":w})

def state_labels(cat):
    return np.where(cat<0,-1,np.where(cat==r.REST,0,np.where(cat==r.DELAY,1,2)))

def train(x,y,mu,sd,w):
    counts=np.bincount(y);weights=counts.astype(float)**(-w)
    weights/=np.average(weights,weights=counts)
    if (counts==0).any() or len(counts)<2:raise ValueError("Missing class")
    clf=LogisticRegression(C=.1,max_iter=500,solver="lbfgs")
    clf.fit((x-mu)/sd,y,sample_weight=weights[y])
    if clf.n_iter_.max()>=500:raise ValueError("Non-convergence")
    return r.Model(mu,sd,-np.log(weights),clf)

def predict(m,d,t=1.):
    z,_=r.logits(m,d)
    return softmax(z/t,axis=1)

@dataclass
class Stages:
    state:object
    direction:object
    st:float
    dt:float

def stages(source,cal,pm,w,binary):
    mu=source.x.mean(0,dtype=float);sd=source.x.std(0,dtype=float).clip(.01)
    y=source.y if binary else state_labels(source.category)
    v=y>=0
    a=train(source.x[v],y[v],mu,sd,w)
    cy=cal.y if binary else state_labels(cal.category)
    z,_=r.logits(a,cal);st=r.temp_fit(z[pm],cy[pm])
    if binary:return Stages(a,None,st,1.)
    v=y==2;b=train(source.x[v],source.y[v],mu,sd,w)
    cv=pm&(cy==2);z,_=r.logits(b,cal)
    return Stages(a,b,st,r.temp_fit(z[cv],cal.y[cv]))

def factor(s,d):
    state=predict(s.state,d,s.st)
    if s.direction is None:return state,state[:,1],None,state
    direction=predict(s.direction,d,s.dt)
    active=state[:,2,None]*direction[:,1:]
    joint=np.column_stack([1-active.sum(1),active])
    return joint,state[:,2],direction,state

def adaptive(p,execution,offsets,gate,rise):
    """Only current/past evidence; no label/cue input. Never crosses blocks."""
    out=np.empty_like(p)
    best=p[:,1:].argmax(1)
    for a,b in zip(offsets,offsets[1:]):
        start=a
        for i in range(a,b):
            if i==a or best[i]!=best[i-1] or execution[i]<gate or execution[i-1]<gate or execution[i]-execution[i-1]>=rise:
                start=i
            j=max(start,i-2)
            out[i]=p[i] if j==i else .75*p[i]+.25*p[j:i].mean(0)
    return out

def policy(p,e,off,c):
    kind=c["kind"]
    if kind=="two_fixed3":p=r.causal_mean(p,off,3)
    if kind=="adaptive":p=adaptive(p,e,off,c["gate"],c["rise"])
    cand=p.argmax(1) if kind=="v050" else p[:,1:].argmax(1)+1
    return cand,p[np.arange(len(p)),cand]

@dataclass
class Fit:
    baseline:object
    temp:float
    stages:dict
    thresholds:dict
    calibration:dict
    binary:bool

def scores(f,d,configs):
    p=predict(f.baseline,d,f.temp);cache={w:factor(s,d) for w,s in f.stages.items()}
    out={}
    for c in configs:
        pp,e=(p,1-p[:,0]) if c["kind"] in ("v050","direct") else cache[c["weight"]][:2]
        out[r.config_id(c)]=policy(pp,e,d.offsets,c)
    return out,cache

def fit(source,cal,pm,rm,configs,binary=False):
    if np.any(pm&rm) or np.any(pm&(cal.y<0)) or np.any(rm&(cal.y<0)):raise ValueError("Calibration overlap/unlabelled")
    base=r.fit(source);z,_=r.logits(base,cal);t=r.temp_fit(z[pm],cal.y[pm])
    ss={w:stages(source,cal,pm,w,binary) for w in sorted({c["weight"] for c in configs if "weight" in c})}
    f=Fit(base,t,ss,{},{},binary)
    a,_=scores(f,cal,configs)
    for k,(cand,score) in a.items():
        f.thresholds[k]={};f.calibration[k]={}
        for b in r.BUDGETS:
            th=r.fit_threshold(cal.y[rm],cal.category[rm],cand[rm],score[rm],b)
            f.thresholds[k][str(b)]=th
            f.calibration[k][str(b)]=r.metrics(cal.y[rm],cal.category[rm],cal.trial[rm],r.decisions(cand[rm],score[rm],th))
    return f

def matrix(y,p,n):
    return np.bincount(y*n+p,minlength=n*n).reshape(n,n).tolist()

def evaluate(f,d,configs,budgets=r.BUDGETS,diagnostics=True):
    v=d.y>=0;a,cache=scores(f,d,configs);out={}
    for k,(cand,score) in a.items():
        out[k]={str(b):r.metrics(d.y[v],d.category[v],d.trial[v],r.decisions(cand[v],score[v],f.thresholds[k][str(b)])) for b in budgets}
    diag={}
    if diagnostics:
        for w,(p,e,direction,state) in cache.items():
            y=d.y if f.binary else state_labels(d.category)
            info={"state_confusion":matrix(y[v],state[v].argmax(1),state.shape[1]),"joint_calibration":r.calibration_metrics(p[v],d.y[v])}
            if direction is not None:
                ex=y==2;info["direction_confusion_given_labelled_execution"]=matrix(d.y[ex],direction[ex].argmax(1),3)
            diag[str(w)]=info
    return {"metrics":out,"diagnostics":diag}

def case(f,d,configs,stress=False):
    row={"id":d.key,"clean":evaluate(f,d,configs),"thresholds":f.thresholds,"risk_calibration":f.calibration,"stress":[]}
    if stress:
        for kind,sev,seed in r.SCENARIOS:
            dd,n=r.corruption(d,f.baseline,kind,sev,seed)
            row["stress"].append({"kind":kind,"severity":sev,"seed":seed,"dimensions":n,"metrics":evaluate(f,dd,configs,(r.PRIMARY,),False)["metrics"]})
    return row

def person(path,m,k,configs,stress=False):
    d=r.load(path,m,k);source,cal,test,counts=r.split_person(d);pm,rm=r.split_cal(cal)
    result=case(fit(source,cal,pm,rm,configs),test,configs,stress)
    result["split"]={"blocks":counts,"fit_scored":int((source.y>=0).sum()),"probability":int(pm.sum()),"risk":int(rm.sum())}
    return result

def summary(rows,configs):
    out={}
    for c in configs:
        k=r.config_id(c)
        out[k]={"clean":{str(b):r.aggregate([x["clean"]["metrics"][k][str(b)] for x in rows]) for b in r.BUDGETS}}
        if rows[0]["stress"]:
            stress=[s for x in rows for s in x["stress"]]
            out[k]["stress"]=r.aggregate([s["metrics"][k][str(r.PRIMARY)] for s in stress])
            out[k]["by_severity"]={str(s):r.aggregate([q["metrics"][k][str(r.PRIMARY)] for q in stress if q["severity"]==s]) for s in (.1,.25,.5)}
    return out

def primary(s,c):return s[r.config_id(c)]["clean"][str(r.PRIMARY)]

def caps(m):
    return m["error_rate"]<=r.PRIMARY+1e-12 and m["negative_false_rate"]<=r.PRIMARY+1e-12 and m["wrong_side_rate"]<=.05+1e-12 and (m["rest"]["false_rate"] is None or m["rest"]["false_rate"]<=.05+1e-12)

def choose(s):
    base,direct=primary(s,BASE),primary(s,DIRECT)
    rows=[{"config":c,"summary":primary(s,c),"passes_both":r.guard(base,primary(s,c)) and r.guard(direct,primary(s,c)),"caps":caps(primary(s,c))} for c in CANDIDATES]
    ok=[x for x in rows if x["passes_both"]];limited=[x for x in rows if x["caps"]]
    pool=ok or limited or rows
    best=min(pool,key=lambda x:((-x["summary"]["recall"],x["summary"]["error_rate"]) if (ok or limited) else (x["summary"]["error_rate"],-x["summary"]["recall"]))+(r.config_id(x["config"]),))
    return {"selected":best["config"],"development_guard_passed":bool(ok),"fallback":None if ok else ("absolute_caps" if limited else "minimum_error"),"candidates":rows}

def seal(path):
    files=[Path(__file__),PROTOCOL,ROOT/"neuroimplant/risk.py",ROOT/"neuroimplant/risk_prepare.py",ROOT/"neuroimplant/ecog_prepare.py",ROOT/"requirements-research.txt",r.LOCK]
    return {str(a.relative_to(ROOT)):digest(a) for a in files}|{"mosaic_manifest":digest(path)}

def develop(path,out):
    m=r.read_manifest(path,"nm001425");configs=(BASE,DIRECT,*ablations(.5),*ablations(1.),*CANDIDATES)
    rows=[]
    for k in r.DEV:
        rows.append(person(path,m,k,configs));print("development",k,flush=True)
    s=summary(rows,configs);result={"phase":"dev","seal":seal(path),"summary":s,"cases":rows,**choose(s)}
    write(out,result);print("freeze",result["selected"],result["development_guard_passed"],result["fallback"],digest(out),flush=True)

def external_masks(cal):
    pm=np.zeros(len(cal.x),bool);rm=pm.copy()
    for label in (0,1):
        ids=np.unique(cal.trial[cal.y==label]);mid=len(ids)//2
        if mid==0:raise ValueError("Too few external trials")
        pm|=np.isin(cal.trial,ids[:mid]);rm|=np.isin(cal.trial,ids[mid:])
    return pm,rm

def external(path,configs):
    m=json.loads(Path(path).read_text())
    if m["dataset"]!="AJILE12" or m["lock_sha256"]!=digest(ec.LOCK) or [d["id"] for d in m["days"]]!=["E3","E4","E5","E6","E7"]:raise ValueError("Unexpected external identity")
    source,cal,*tests=[r.load(path,m,"E"+str(i)) for i in range(3,8)]
    pm,rm=external_masks(cal);f=fit(source,cal,pm,rm,configs,True)
    rows=[]
    for d in tests:rows.append(case(f,d,configs));print("external",d.key,flush=True)
    return {"split":{"source":"E3","probability_risk":"E4 disjoint within class","test":["E5","E6","E7"],"probability":int(pm.sum()),"risk":int(rm.sum())},"manifest_sha256":digest(path),"lock_sha256":digest(ec.LOCK),"summary":summary(rows,configs),"cases":rows}

def final(path,selection,sha,out,external_path):
    if digest(selection)!=sha:raise ValueError("Selection changed")
    s=json.loads(Path(selection).read_text())
    if s["phase"]!="dev" or s["seal"]!=seal(path) or s["selected"] not in CANDIDATES:raise ValueError("Broken freeze")
    c=s["selected"];configs=(BASE,DIRECT,*ablations(c["weight"]),c);m=r.read_manifest(path,"nm001425")
    rows=[]
    for k in r.TEST:
        rows.append(person(path,m,k,configs,True));print("reuse",k,flush=True)
    summ=summary(rows,configs)
    obj={"phase":"frozen reuse and external","selection_sha256":sha,"seal":s["seal"],"configs":configs,"reuse":{"summary":summ,"cases":rows},"reuse_guard_vs_v050":r.guard(primary(summ,BASE),primary(summ,c)),"reuse_guard_vs_direct":r.guard(primary(summ,DIRECT),primary(summ,c))}
    if external_path is not None:obj["external"]=external(external_path,configs)
    write(out,obj);print("final guards",obj["reuse_guard_vs_v050"],obj["reuse_guard_vs_direct"],digest(out),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("phase",choices=("develop","final"))
    p.add_argument("--manifest",type=Path,default=Path("data/mosaic-v050/prepared/manifest.json"))
    p.add_argument("--selection",type=Path,default=Path("results/v060-selection.json"))
    p.add_argument("--expected-sha");p.add_argument("--output",type=Path,default=Path("results/v060-final.json"))
    p.add_argument("--external",type=Path)
    a=p.parse_args()
    if a.phase=="develop":develop(a.manifest,a.selection)
    else:
        if not a.expected_sha:p.error("freeze SHA is required")
        final(a.manifest,a.selection,a.expected_sha,a.output,a.external)
if __name__=="__main__":main()
