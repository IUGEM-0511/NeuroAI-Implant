"""Offline v0.5 cue-based selective command recognition; no device interface."""
import argparse,itertools,json
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from scipy.special import softmax,logsumexp
from scipy.optimize import minimize_scalar
from sklearn.linear_model import LogisticRegression
from .falcon_reference import DEFAULT_LOCK,digest
from .risk_prepare import LOCK,ROOT,SUBJECTS,REST,DELAY,OTHER,LEFT,RIGHT
from .h1_adapt import write

PROTOCOL=ROOT/"docs/v050-protocol.md"
DEV=("T5","T11","T15")
TEST=("T12","T16","T17")
BUDGETS=(.005,.01,.02,.05)
PRIMARY=.01
BASE={"kind":"baseline","k":1,"penalty":0.}
QUALITY={"kind":"quality","k":1,"penalty":.5}
CANDIDATES=tuple({"kind":"quality","k":k,"penalty":p} for k,p in itertools.product((2,3,5),(0.,.5)))
SCENARIOS=tuple(itertools.product(("loss","noise","mixed"),(.1,.25,.5),(41,42,43)))

@dataclass(frozen=True)
class Data:
    x:np.ndarray
    category:np.ndarray
    trial:np.ndarray
    offsets:tuple
    key:str
    @property
    def y(self):
        return np.where(self.category==LEFT,1,np.where(self.category==RIGHT,2,np.where(self.category<0,-1,0))).astype(int)

def read_manifest(path,kind):
    m=json.loads(Path(path).read_text())
    if m["dataset"]!=kind or m["window_bins"]!=10 or m["lock_sha256"]!=digest(LOCK if kind=="nm001425" else DEFAULT_LOCK):
        raise ValueError("Unexpected manifest")
    expected=list(SUBJECTS) if kind=="nm001425" else [f"S{i}" for i in range(13)]
    if [d["id"] for d in m["days"]]!=expected:raise ValueError("Unexpected identities")
    return m

def load(path,m,key):
    d=next(d for d in m["days"] if d["id"]==key)
    p=Path(path).parent/d["file"]
    if digest(p)!=d["sha256"]:raise ValueError("Changed input")
    with np.load(p,allow_pickle=False) as a:x=a["x"];cat=a["category"];trial=a["trial"];off=tuple(a["offsets"].tolist())
    if (x.ndim!=2 or x.shape[1]!=d["dimensions"] or cat.shape!=(len(x),) or trial.shape!=cat.shape
        or list(off)!=d["offsets"] or off[0]!=0 or off[-1]!=len(x) or any(a>=b for a,b in zip(off,off[1:]))
        or not np.isfinite(x).all() or (x<0).any() or not np.isin(cat,[-1,0,1,2,3,4]).all()
        or not np.array_equal(trial<0,cat<0)):raise ValueError("Bad arrays")
    return Data(x,cat,trial,off,key)

def subset(data,start,end,key=None):
    """Whole, contiguous recording blocks only."""
    a,b=data.offsets[start],data.offsets[end]
    return Data(data.x[a:b],data.category[a:b],data.trial[a:b],tuple(i-a for i in data.offsets[start:end+1]),key or data.key)

def join(days,key):
    offsets=[0];trials=[];next_id=0
    for d in days:
        t=d.trial.copy();t[t>=0]+=next_id
        next_id=max(next_id,int(t.max())+1)
        trials.append(t)
        offsets.extend([offsets[-1]+i for i in d.offsets[1:]])
    return Data(np.concatenate([d.x for d in days]),np.concatenate([d.category for d in days]),np.concatenate(trials),tuple(offsets),key)

def split_person(d):
    n=len(d.offsets)-1;fit=max(2,n//2);cal=max(1,(n-fit)//2)
    if fit+cal>=n:raise ValueError("Not enough blocks")
    return subset(d,0,fit),subset(d,fit,fit+cal),subset(d,fit+cal,n),(fit,cal,n-fit-cal)

def split_cal(d):
    ids=np.unique(d.trial[d.trial>=0]);mid=len(ids)//2
    if mid<1:raise ValueError("Too few calibration trials")
    a=np.isin(d.trial,ids[:mid]);b=np.isin(d.trial,ids[mid:])
    return a,b

@dataclass(frozen=True)
class Model:
    mean:np.ndarray
    std:np.ndarray
    logprior:np.ndarray
    decoder:object

def fit(d):
    v=d.y>=0
    x=d.x[v].astype(float);y=d.y[v]
    # Source reference includes all recorded training windows, including unscored history.
    mu=d.x.mean(0,dtype=float);sd=d.x.std(0,dtype=float).clip(.01)
    counts=np.bincount(y)
    if len(counts)<2 or (counts==0).any():raise ValueError("Training lacks classes")
    classifier=LogisticRegression(C=.1,class_weight="balanced",max_iter=500,solver="lbfgs")
    classifier.fit((x-mu)/sd,y)
    if int(np.max(classifier.n_iter_))>=500:raise ValueError("Logistic solver did not converge")
    return Model(mu,sd,np.log(counts/counts.sum()),classifier)

def quality_flags(x,offsets,mean,sd):
    """Causal window-level rate monitor, 10 historical 200 ms windows."""
    flags=np.zeros(x.shape,bool)
    for a,b in zip(offsets,offsets[1:]):
        z=x[a:b].astype(float)
        if len(z)<=10:continue
        c=np.vstack([np.zeros((1,z.shape[1])),np.cumsum(z,axis=0)])
        ix=np.arange(10,len(z))
        avg=(c[ix]-c[ix-10])/10
        low=(avg<=.1*mean)&(mean*100>=4)
        high=(avg>3*mean+.15)&((avg-mean)>4*sd/np.sqrt(10))
        flags[a+ix]=low|high
    return flags

def logits(m,d,quality=False):
    if not np.isfinite(d.x).all() or (d.x<0).any():raise ValueError("Invalid input")
    z=(d.x-m.mean)/m.std
    if quality:
        f=quality_flags(d.x,d.offsets,m.mean,m.std)
        z=np.clip(z,-5,5)*np.where(f,.15,1.)
        fraction=f.mean(1)
    else:fraction=np.zeros(len(z))
    s=m.decoder.decision_function(z)
    if s.ndim==1:s=np.column_stack([np.zeros(len(z)),s])
    return s+m.logprior,fraction

def temp_fit(z,y):
    if len(y)<1 or np.any(y<0):raise ValueError("Invalid calibration targets")
    def nll(t):
        logits=z/t
        return float(np.mean(logsumexp(logits,axis=1)-logits[np.arange(len(y)),y]))
    result=minimize_scalar(nll,bounds=(.1,10.),method="bounded",options={"xatol":1e-9})
    if not result.success:raise ValueError("Temperature fit failed")
    return float(result.x)

def ece(score,outcome):
    n=len(score);total=0.
    for i in range(10):
        mask=(score>=i/10)&((score<(i+1)/10) if i<9 else (score<=1))
        if mask.any():total+=mask.sum()/n*abs(score[mask].mean()-outcome[mask].mean())
    return float(total)

def calibration_metrics(p,y):
    ii=np.arange(len(y));pred=p.argmax(1)
    one=np.eye(p.shape[1])[y]
    active=p[:,1:].argmax(1)+1
    return {"nll":float(-np.log(p[ii,y].clip(1e-15)).mean()),"brier":float(np.sum((p-one)**2,1).mean()),
            "top_ece":ece(p.max(1),pred==y),"active_ece":ece(p[ii,active],active==y),"windows":len(y)}

def causal_mean(p,offsets,k):
    out=np.empty_like(p)
    for a,b in zip(offsets,offsets[1:]):
        seg=p[a:b];cs=np.vstack([np.zeros((1,p.shape[1])),np.cumsum(seg,axis=0)])
        e=np.arange(1,len(seg)+1);s=np.maximum(e-k,0)
        out[a:b]=(cs[e]-cs[s])/(e-s)[:,None]
    return out

def policy(p,fraction,offsets,config):
    q=causal_mean(p,offsets,config["k"])
    cand=q.argmax(1)
    # No-command argmax or excessive flagged fraction -> force rejection.
    cand=np.where(fraction>.35,0,cand)
    score=q[np.arange(len(q)),cand]-config["penalty"]*fraction
    return cand,score

def decisions(cand,score,t):return np.where((cand>0)&(score>=t),cand,0)

def rate(n,d):return float(n/d) if d else None

def metrics(y,cat,tr,action):
    if np.any(y<0):raise ValueError("Unscored input to metric")
    positive=y>0;negative=y==0;accepted=action>0;correct=accepted&(action==y)
    wrong=accepted&(action!=y);false=wrong&negative;side=wrong&positive
    counts={"windows":len(y),"targets":int(positive.sum()),"negatives":int(negative.sum()),"outputs":int(accepted.sum()),
            "correct":int(correct.sum()),"wrong":int(wrong.sum()),"false":int(false.sum()),"wrong_side":int(side.sum())}
    out=counts|{"error_rate":rate(counts["wrong"],len(y)),"negative_false_rate":rate(counts["false"],counts["negatives"]),
            "wrong_side_rate":rate(counts["wrong_side"],counts["targets"]),"recall":rate(counts["correct"],counts["targets"]),
            "coverage":rate(counts["outputs"],len(y)),"precision":rate(counts["correct"],counts["outputs"])}
    for name,c in (("rest",REST),("delay",DELAY),("other",OTHER)):
        v=cat==c;n=int(v.sum());e=int((v&accepted).sum())
        out[name]={"windows":n,"outputs":e,"false_rate":rate(e,n)}
    trials=np.unique(tr);target_trials=np.unique(tr[positive]);ok=np.unique(tr[correct]);wrong_trials=np.unique(tr[wrong])
    out["events"]={"scored":len(trials),"target":len(target_trials),"correct":len(ok),"any_error":len(wrong_trials),
                    "target_recall":rate(len(ok),len(target_trials)),"any_error_rate":rate(len(wrong_trials),len(trials))}
    return out

def fit_threshold(y,cat,cand,score,budget):
    """Risk-constrained threshold search only on calibration labels; ties atomic."""
    if not (y>0).any() or not (y==0).any():raise ValueError("Need both positive and negative risk calibration samples")
    eligible=np.flatnonzero(cand>0)
    if not len(eligible):return 2.
    order=eligible[np.argsort(-score[eligible],kind="stable")]
    ss=score[order];end=np.flatnonzero(np.r_[ss[1:]!=ss[:-1],True])
    yy=y[order];cc=cand[order]
    right=np.cumsum(cc==yy)[end];wrong=np.cumsum(cc!=yy)[end]
    neg=np.cumsum(yy==0)[end];side=np.cumsum((yy>0)&(cc!=yy))[end]
    rest=np.cumsum(cat[order]==REST)[end]
    ok=(wrong<=budget*len(y)+1e-9)&(neg<=budget*(y==0).sum()+1e-9)&(side<=.05*(y>0).sum()+1e-9)&(rest<=.05*(cat==REST).sum()+1e-9)
    good=np.flatnonzero(ok)
    if not len(good) or right[good].max()==0:return 2.
    idx=sorted(good,key=lambda j:(-right[j],wrong[j],-ss[end[j]]))[0]
    return float(ss[end[idx]])

def config_id(c):return json.dumps(c,sort_keys=True,separators=(",",":"))

@dataclass
class Fitted:
    model:Model
    temps:dict
    thresholds:dict
    calibration:dict
    metadata:dict

def fit_policies(source,probcal,riskcal,configs,pmask=None,rmask=None,metadata=None):
    m=fit(source)
    pmask=(probcal.y>=0) if pmask is None else pmask
    rmask=(riskcal.y>=0) if rmask is None else rmask
    temps={};thresholds={};calibration={}
    for kind in ("baseline","quality"):
        z,_=logits(m,probcal,kind=="quality")
        temps[kind]=temp_fit(z[pmask],probcal.y[pmask])
    for kind in ("baseline","quality"):
        cs=[c for c in configs if c["kind"]==kind]
        if not cs:continue
        z,f=logits(m,riskcal,kind=="quality")
        p=softmax(z/temps[kind],axis=1)
        for c in cs:
            k=config_id(c);cand,score=policy(p,f,riskcal.offsets,c)
            thresholds[k]={};calibration[k]={}
            for budget in BUDGETS:
                t=fit_threshold(riskcal.y[rmask],riskcal.category[rmask],cand[rmask],score[rmask],budget)
                thresholds[k][str(budget)]=t
                calibration[k][str(budget)]=metrics(riskcal.y[rmask],riskcal.category[rmask],riskcal.trial[rmask],decisions(cand[rmask],score[rmask],t))
    return Fitted(m,temps,thresholds,calibration,metadata or {})

def person_fit(d,configs):
    train,cal,test,counts=split_person(d);a,b=split_cal(cal)
    f=fit_policies(train,cal,cal,configs,a,b,{"block_counts":{"fit":counts[0],"calibration":counts[1],"test":counts[2]},
                                             "fit_windows":int((train.y>=0).sum()),"probability_windows":int(a.sum()),"risk_windows":int(b.sum())})
    return f,test

def apply(f,d,configs,budgets=BUDGETS,cal_metrics=True):
    v=d.y>=0;results={};reliability={}
    for kind in ("baseline","quality"):
        cs=[c for c in configs if c["kind"]==kind]
        if not cs:continue
        z,frac=logits(f.model,d,kind=="quality")
        p=softmax(z/f.temps[kind],axis=1)
        if cal_metrics:
            reliability[kind]={"unscaled":calibration_metrics(softmax(z[v],axis=1),d.y[v]),"scaled":calibration_metrics(p[v],d.y[v]),
                               "temperature":f.temps[kind],"mean_flagged_fraction":float(frac.mean())}
        for c in cs:
            k=config_id(c);cand,score=policy(p,frac,d.offsets,c)
            results[k]={str(b):metrics(d.y[v],d.category[v],d.trial[v],decisions(cand[v],score[v],f.thresholds[k][str(b)])) for b in budgets}
    return {"metrics":results,"reliability":reliability}

def corruption(d,m,kind,severity,seed):
    rng=np.random.default_rng(seed);n=d.x.shape[1]
    ids=rng.choice(n,size=int(np.floor(severity*n+.5)),replace=False)
    if kind=="loss":loss,noise=ids,ids[:0]
    elif kind=="noise":loss,noise=ids[:0],ids
    else:loss,noise=ids[:(len(ids)+1)//2],ids[(len(ids)+1)//2:]
    x=d.x.copy();x[:,loss]=0
    x[:,noise]+=rng.poisson(10*np.maximum(1.,3*m.mean[noise]),(len(x),len(noise))).astype(np.float32)/10
    return Data(x,d.category,d.trial,d.offsets,d.key),len(ids)

def run_case(f,d,configs,stress=True):
    clean=apply(f,d,configs)
    rows=[]
    if stress:
        for kind,severity,seed in SCENARIOS:
            x,n=corruption(d,f.model,kind,severity,seed)
            rows.append({"kind":kind,"severity":severity,"seed":seed,"dimensions":n,"metrics":apply(f,x,configs,(PRIMARY,),False)["metrics"]})
    drift=float(np.sqrt(np.mean(((d.x.mean(0)-f.model.mean)/f.model.std)**2))+
        np.sqrt(np.mean(np.log((d.x.std(0)/f.model.std).clip(.1))**2)))
    return {"id":d.key,"metadata":f.metadata,"thresholds":f.thresholds,"risk_calibration":f.calibration,
            "clean":clean,"stress":rows,"descriptive_drift":drift}

def avg(values):
    a=[v for v in values if v is not None]
    return float(np.mean(a)) if a else None

def aggregate(metrics_list):
    # Each list entry is one equally weighted subject/date (or one corruption scenario);
    # additionally return pooled counts without treating windows as independent replicates.
    fields=("error_rate","negative_false_rate","wrong_side_rate","recall","coverage","precision")
    counts=("windows","targets","negatives","outputs","correct","wrong","false","wrong_side")
    return {k:avg([m[k] for m in metrics_list]) for k in fields}|{
        "counts":{k:sum(m[k] for m in metrics_list) for k in counts},
        **{k:{"windows":sum(m[k]["windows"] for m in metrics_list),"outputs":sum(m[k]["outputs"] for m in metrics_list),
               "false_rate":avg([m[k]["false_rate"] for m in metrics_list])} for k in ("rest","delay","other")},
        "events":{k:avg([m["events"][k] for m in metrics_list]) for k in ("target_recall","any_error_rate")}}

def clean_summary(rows,c,b=PRIMARY):
    k=config_id(c);key=str(b)
    return aggregate([r["clean"]["metrics"][k][key] for r in rows])

def guard(base,c):
    return bool(c["recall"]>base["recall"] and c["error_rate"]<=PRIMARY+1e-12 and c["error_rate"]<=base["error_rate"]+1e-12
             and c["negative_false_rate"]<=PRIMARY+1e-12 and c["wrong_side_rate"]<=.05+1e-12
             and (c["rest"]["false_rate"] is None or c["rest"]["false_rate"]<=.05+1e-12))

def selection(rows):
    base=clean_summary(rows,BASE)
    trials=[]
    for c in CANDIDATES:
        s=clean_summary(rows,c)
        trials.append({"config":c,"summary":s,"passes_guard":guard(base,s)})
    ok=[t for t in trials if t["passes_guard"]]
    if ok:best=sorted(ok,key=lambda t:(-t["summary"]["recall"],t["summary"]["error_rate"],config_id(t["config"])))[0]
    else:best=sorted(trials,key=lambda t:(t["summary"]["error_rate"],-t["summary"]["recall"],config_id(t["config"])))[0]
    return {"baseline":base,"candidates":trials,"selected":best["config"],"development_guard_passed":bool(ok)}

def seal(mpath,hpath):
    return {str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),Path(ROOT/"neuroimplant/risk_prepare.py"),
               Path(ROOT/"neuroimplant/h1_adapt.py"),Path(ROOT/"neuroimplant/falcon_reference.py"),LOCK,DEFAULT_LOCK,PROTOCOL,ROOT/"requirements-research.txt")}|{
               "mosaic_manifest_sha256":digest(mpath),"h1_manifest_sha256":digest(hpath)}

def develop(mpath,hpath,out):
    m=read_manifest(mpath,"nm001425")
    configs=(BASE,QUALITY,*CANDIDATES)
    rows=[]
    for key in DEV:
        d=load(mpath,m,key);f,test=person_fit(d,configs)
        rows.append(run_case(f,test,configs,False))
        print("development",key,flush=True)
    result={"phase":"development","seal":seal(mpath,hpath),"development_subjects":DEV,"reserved_subjects":TEST,
            **selection(rows),"development_cases":rows}
    write(out,result)
    print("Selected",result["selected"],"guard",result["development_guard_passed"],"SHA",digest(out),flush=True)

def summarize(rows,configs):
    clean={}
    for c in configs:
        k=config_id(c)
        clean[k]={str(b):clean_summary(rows,c,b) for b in BUDGETS}
    fault={}
    for c in configs:
        k=config_id(c)
        def agg(subset):
            return aggregate([s["metrics"][k][str(PRIMARY)] for r in rows for s in r["stress"] if subset(s)])
        fault[k]={"all":agg(lambda s:True),"by_type":{kind:agg(lambda s:s["kind"]==kind) for kind in ("loss","noise","mixed")},
                "by_severity":{str(sev):agg(lambda s:s["severity"]==sev) for sev in (.1,.25,.5)}}
    return {"clean":clean,"faults":fault,"cases":rows}

def final(mpath,hpath,selection_path,sha,out):
    if digest(selection_path)!=sha:raise ValueError("Selection changed")
    s=json.loads(Path(selection_path).read_text());c=s["selected"]
    if s["phase"]!="development" or s["seal"]!=seal(mpath,hpath) or c not in CANDIDATES:raise ValueError("Broken freeze")
    m=read_manifest(mpath,"nm001425");h=read_manifest(hpath,"H1")
    configs=(BASE,QUALITY,c)
    rows=[]
    for key in TEST:
        d=load(mpath,m,key);f,test=person_fit(d,configs);rows.append(run_case(f,test,configs))
        print("independent",key,flush=True)
    primary=summarize(rows,configs)
    source=join([load(hpath,h,"S"+str(i)) for i in range(4)],"source")
    cal=load(hpath,h,"S4");risk=load(hpath,h,"S5")
    f=fit_policies(source,cal,risk,configs,metadata={"source":"S0–S3","probability":"S4","risk":"S5"})
    hrows=[]
    for i in range(6,13):
        d=load(hpath,h,"S"+str(i));hrows.append(run_case(f,d,configs))
        print("cross-date",d.key,flush=True)
    cross=summarize(hrows,configs)
    outobj={"phase":"locked final","selection_sha256":sha,"seal":s["seal"],"configs":configs,"primary_budget":PRIMARY,
            "independent_human":primary,"h1_cross_date_proxy":cross,
            "primary_guard_passed":guard(clean_summary(rows,BASE),clean_summary(rows,c)),
            "cross_date_proxy_guard_passed":guard(clean_summary(hrows,BASE),clean_summary(hrows,c))}
    write(out,outobj)
    print("Final macro primary guard",outobj["primary_guard_passed"],"cross-date guard",outobj["cross_date_proxy_guard_passed"],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("phase",choices=("develop","final"))
    p.add_argument("--mosaic-manifest",type=Path,default=Path("data/mosaic-v050/prepared/manifest.json"))
    p.add_argument("--h1-manifest",type=Path,default=Path("data/h1-v050/prepared/manifest.json"))
    p.add_argument("--selection",type=Path,default=Path("results/v050-selection.json"))
    p.add_argument("--expected-sha");p.add_argument("--output",type=Path,default=Path("results/v050-final.json"))
    a=p.parse_args()
    if a.phase=="develop":develop(a.mosaic_manifest,a.h1_manifest,a.selection)
    else:
        if not a.expected_sha:p.error("Expected SHA required")
        final(a.mosaic_manifest,a.h1_manifest,a.selection,a.expected_sha,a.output)
if __name__=="__main__":main()
