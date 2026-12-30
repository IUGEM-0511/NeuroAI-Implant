"""Locked v0.4.0 offline benchmark of synthetic channel faults on real neural data."""
import argparse
from dataclasses import dataclass
from pathlib import Path
import itertools
import json
import numpy as np
from . import h1_adapt as h1
from . import m2_prepare as m2
from .falcon_reference import digest,DEFAULT_LOCK

ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/"docs/v040-protocol.md"
PREFIX=1000
STEP=25
KINDS=("loss","noise","mixed","intermittent")
SEVERITIES=(.10,.25,.50)
SEEDS=(41,42,43)
SCENARIOS=tuple(itertools.product(KINDS,SEVERITIES,SEEDS))
METHODS=("plain","clip","dynamic","oracle")

@dataclass(frozen=True)
class RawDay:
    key:str
    x:np.ndarray
    y:np.ndarray
    valid:np.ndarray
    offsets:tuple

def checked_day(p,d,channels,outputs):
    if digest(p)!=d["sha256"]:raise ValueError(f"Changed prepared asset {p}")
    with np.load(p,allow_pickle=False) as a:
        x,y,v,off=a["x"].astype(float),a["y"].astype(float),a["valid"],tuple(int(i) for i in a["segment_offsets"])
    if (off!=tuple(d["segment_offsets"]) or off[0]!=0 or off[-1]!=len(x) or any(i>=j for i,j in zip(off,off[1:]))
        or x.shape!=(len(y),channels) or y.shape!=(len(x),outputs) or v.shape!=(len(x),) or v.dtype!=bool
        or not np.isfinite(x).all() or (x<0).any() or not np.isfinite(y[v]).all() or not v.any()):
        raise ValueError("Invalid raw day")
    return RawDay(d["id"],x,y,v,off)

def load_h1(path,split):
    m=h1.manifest_info(path)
    return [checked_day(Path(path).parent/d["file"],d,176,7) for d in m[split]]

def load_m2(path,split):
    m=json.loads(Path(path).read_text())
    if (m["kind"],m["dandiset"],m["version"],m["bin_ms"],m["lock_sha256"])!=("macaque","000953","0.261228.1506",20,digest(m2.LOCK)):
        raise ValueError("Invalid M2 manifest identity")
    if m["source"]!=[m2.DATES[0]] or m["test"]!=list(m2.DATES[1:]) or [d["id"] for d in m["days"]]!=list(m2.DATES):
        raise ValueError("Unexpected M2 partition")
    expected={a["asset_id"]:a["path"] for a in m2.lock_info()["assets"]}
    seen=set()
    for d in m["days"]:
        for asset in d["assets"]:
            if asset in seen or "_ses-"+d["id"]+"-" not in expected[asset]:raise ValueError("Invalid M2 day assignment")
            seen.add(asset)
    if seen!=set(expected):raise ValueError("Incomplete M2 provenance")
    return [checked_day(Path(path).parent/d["file"],d,96,2) for d in m["days"] if d["id"] in m[split]]

def source_fit(days):
    return h1.fit_source([h1.Day(d.key,h1.filter_segments(d.x,d.offsets),d.y,d.valid,d.offsets) for d in days],1.)

@dataclass(frozen=True)
class Target:
    day:RawDay
    src:h1.Source
    prefix:np.ndarray
    ref_mean:np.ndarray
    ref_var:np.ndarray
    center:np.ndarray
    scale:np.ndarray
    w:np.ndarray
    b:np.ndarray
    drift:float
    source_r2:float

def align(src,z,pre):
    return h1.transform(z,pre,src.cov,"diag",strength=.5)

def target_fit(day,src):
    if len(day.x)<=PREFIX or not day.valid[:PREFIX].any() or not day.valid[PREFIX:].any():raise ValueError("Insufficient target prefix/suffix")
    z=(h1.filter_segments(day.x,day.offsets)-src.mean)/src.std
    pre=z[:PREFIX].copy()
    a=align(src,pre,pre)
    v=day.valid[:PREFIX]
    w,b=h1.ridge(a[v],day.y[:PREFIX][v],10.,(src.w,src.b))
    return Target(day,src,pre,day.x[:PREFIX].mean(0),day.x[:PREFIX].var(0),a.mean(0),a.std(0).clip(.1),
                  w,b,h1.drift(pre),h1.r2(day.y[PREFIX:],z[PREFIX:]@src.w+src.b,day.valid[PREFIX:]))

def features(t,x):
    return align(t.src,(h1.filter_segments(x,t.day.offsets)-t.src.mean)/t.src.std,t.prefix)[PREFIX:]

def corrupt(x,kind,severity,seed,prefix=PREFIX):
    """Return independent copy, exact sample-channel fault mask, selected IDs."""
    if kind not in KINDS or not 0<severity<=1 or len(x)<=prefix:raise ValueError("Invalid corruption request")
    rng=np.random.default_rng(seed)
    n=x.shape[1]
    ids=rng.choice(n,size=int(np.floor(severity*n+.5)),replace=False)
    if kind=="loss":loss,noise=ids,ids[:0]
    elif kind=="noise":loss,noise=ids[:0],ids
    else:loss,noise=ids[:(len(ids)+1)//2],ids[(len(ids)+1)//2:]
    rows=np.arange(prefix,len(x))
    if kind=="intermittent":rows=rows[((rows-prefix)//250)%2==0]
    out=x.copy();mask=np.zeros(x.shape,bool)
    mask[np.ix_(rows,ids)]=True
    out[np.ix_(rows,loss)]=0
    rate=np.maximum(1.,3*x[:prefix].mean(0)[noise])
    out[np.ix_(rows,noise)]+=rng.poisson(rate,(len(rows),len(noise)))
    return out,mask,ids

def flags(x,offsets,ref_mean,ref_var,window,min_count,ratio):
    """Flag from complete historical windows; no present/future sample access."""
    if not np.isfinite(x).all() or (x<0).any():raise ValueError("Counts must be finite and nonnegative")
    out=np.zeros(x.shape,bool)
    for start,end in zip(offsets,offsets[1:]):
        seg=x[start:end]
        times=np.arange(window,len(seg),STEP)
        if not len(times):continue
        c=np.vstack((np.zeros((1,x.shape[1])),np.cumsum(seg,axis=0)))
        c2=np.vstack((np.zeros((1,x.shape[1])),np.cumsum(seg*seg,axis=0)))
        rates=(c[times]-c[times-window])/window
        var=np.maximum(0,(c2[times]-c2[times-window])/window-rates*rates)
        low=(rates<=.1*ref_mean)&(window*ref_mean>=min_count)
        high=((rates>ratio*ref_mean+.15)&((rates-ref_mean)>4*np.sqrt((ref_var+.1)/window))) | ((var>ratio*(ref_var+.05))&(rates>ref_mean+.1))
        f=low|high
        for i,t in enumerate(times):out[start+t:min(end,start+t+STEP)]=f[i]
    return out

def candidates():
    return [{"window":w,"min_count":n,"ratio":r,"bad_weight":q,"clip":c}
            for w,(n,r),q,c in itertools.product((50,100),((4,3),(8,4)),(0.,.15),(False,True))]

def config_id(c):return json.dumps(c,sort_keys=True,separators=(",",":"))

def clipped(t,a):
    return np.clip(a,t.center-5*t.scale,t.center+5*t.scale)

def weighted(a,center,flag,bad_weight):
    return np.where(flag,center+bad_weight*(a-center),a)

def score(t,a):
    return h1.r2(t.day.y[PREFIX:],a@t.w+t.b,t.day.valid[PREFIX:])

def detector_stats(flag,mask):
    return {"tp":int((flag&mask).sum()),"fp":int((flag&~mask).sum()),
            "fn":int((~flag&mask).sum()),"tn":int((~flag&~mask).sum())}

def detection_summary(stats):
    c={k:sum(s[k] for s in stats) for k in ("tp","fp","fn","tn")}
    tp,fp,fn,tn=(c[k] for k in ("tp","fp","fn","tn"))
    return c|{"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/(tp+fn) if tp+fn else None,
              "f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,"flag_rate":(tp+fp)/(tp+fp+tn+fn)}

def compute(t,x,mask,configs):
    a=features(t,x)
    fmask=mask[PREFIX:]
    cl=clipped(t,a)
    scores={"plain":score(t,a),"clip":score(t,cl),"oracle":score(t,weighted(a,t.center,fmask,0.))}
    detections={}
    cache={}
    for c in configs:
        k=config_id(c)
        if c["window"]==0:
            scores[k]=scores["plain"]
            detections[k]=detector_stats(np.zeros_like(fmask),fmask)
            continue
        g=(c["window"],c["min_count"],c["ratio"])
        if g not in cache:cache[g]=flags(x,t.day.offsets,t.ref_mean,t.ref_var,*g)[PREFIX:]
        f=cache[g]
        scores[k]=score(t,weighted(cl if c["clip"] else a,t.center,f,c["bad_weight"]))
        detections[k]=detector_stats(f,fmask)
    return scores,detections

def day_run(t,configs):
    day=t.day
    a,b=compute(t,day.x,np.zeros(day.x.shape,bool),configs)
    rows=[]
    for kind,severity,seed in SCENARIOS:
        x,mask,ids=corrupt(day.x,kind,severity,seed)
        r,d=compute(t,x,mask,configs)
        rows.append({"kind":kind,"severity":severity,"seed":seed,"channels":len(ids),"scores":r,"detection":d})
    return {"day":day.key,"source_only_clean_r2":t.source_r2,"prefix_drift":t.drift,"prefix_label_bins":int(day.valid[:PREFIX].sum()),
            "scored_bins":int(day.valid[PREFIX:].sum()),"clean":a,"clean_detection":b,"scenarios":rows}

def mean(a):return float(np.mean(a))

def develop_result(src,devdays):
    cs=candidates()
    rows=[day_run(target_fit(day,src),cs) for day in devdays]
    evaluations=[]
    for c in cs:
        k=config_id(c)
        clean=[d["clean"][k]-d["clean"]["plain"] for d in rows]
        fault=[mean([s["scores"][k] for s in d["scenarios"]]) for d in rows]
        evaluations.append({"config":c,"mean_clean_delta":mean(clean),"worst_clean_delta":float(min(clean)),
                            "macro_corrupted_r2":mean(fault),"clean_by_day":dict(zip([d["day"] for d in rows],clean)),
                            "corrupted_by_day":dict(zip([d["day"] for d in rows],fault)),
                            "passes_clean":bool(mean(clean)>=-.005 and min(clean)>=-.02)})
    qualified=sorted((r for r in evaluations if r["passes_clean"]),key=lambda r:(-r["macro_corrupted_r2"],config_id(r["config"])))
    selected=qualified[0]["config"] if qualified else {"window":0}
    return {"selected":selected,"candidate_scores":evaluations,"full_development_days":rows}

def seal(path):
    return {str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),Path(h1.__file__),Path(m2.__file__),Path(h1.ROOT/"neuroimplant/h1_baseline.py"),
            PROTOCOL,m2.LOCK,DEFAULT_LOCK,ROOT/"requirements-research.txt")} | {"h1_manifest_sha256":digest(path)}

def write(path,obj):h1.write(path,obj)

def develop(manifest,selection):
    src=source_fit(load_h1(manifest,"train"))
    record={"phase":"H1 development only","seal":seal(manifest),"source_days":h1.SPLITS["train"],"development_days":h1.SPLITS["validation"],
            **develop_result(src,load_h1(manifest,"validation"))}
    write(selection,record)
    print("Frozen",record["selected"],"SHA256",digest(selection),flush=True)

def summarize(rows,c):
    k=config_id(c)
    clean_delta={d["day"]:d["clean"][k]-d["clean"]["plain"] for d in rows}
    def aggregate(subset):
        days={}
        for d in rows:
            ss=[s for s in d["scenarios"] if subset(s)]
            vals={m:mean([s["scores"][key] for s in ss]) for m,key in (("plain","plain"),("clip","clip"),("dynamic",k),("oracle","oracle"))}
            vals["delta"]=vals["dynamic"]-vals["plain"]
            days[d["day"]]=vals
        allstats=[s["detection"][k] for d in rows for s in d["scenarios"] if subset(s)]
        return {m:mean([d[m] for d in days.values()]) for m in ("plain","clip","dynamic","oracle","delta")} | {
            "days_improved":sum(d["delta"]>0 for d in days.values()),"by_day":days,"detection":detection_summary(allstats)}
    clean={m:mean([d["clean"][key] for d in rows]) for m,key in (("plain","plain"),("clip","clip"),("dynamic",k))}
    clean.update({"source_only":mean([d["source_only_clean_r2"] for d in rows]),"delta":mean(list(clean_delta.values())),
                  "worst_delta":min(clean_delta.values()),"by_day_delta":clean_delta,
                  "passes_guard":bool(mean(list(clean_delta.values()))>=-.005 and min(clean_delta.values())>=-.02),
                  "detection":detection_summary([d["clean_detection"][k] for d in rows])})
    all_faults=aggregate(lambda s:True)
    return {"clean":clean,"all_faults":all_faults,"by_type":{kind:aggregate(lambda s:s["kind"]==kind) for kind in KINDS},
            "by_severity":{str(v):aggregate(lambda s:s["severity"]==v) for v in SEVERITIES},
            "by_type_severity":{f"{kind}:{v}":aggregate(lambda s:s["kind"]==kind and s["severity"]==v) for kind in KINDS for v in SEVERITIES},
            "passes_preliminary_replication":bool(clean["passes_guard"] and all_faults["delta"]>0),"full_days":rows}

def final(manifest,selection,expected_sha,m2_manifest,out):
    if digest(selection)!=expected_sha:raise ValueError("Changed selection")
    s=json.loads(Path(selection).read_text())
    if s["phase"]!="H1 development only" or s["seal"]!=seal(manifest) or s["selected"] not in candidates()+[{"window":0}]:
        raise ValueError("Selection seal mismatch")
    c=s["selected"]
    human_src=source_fit(load_h1(manifest,"train"))
    human=summarize([day_run(target_fit(d,human_src),[c]) for d in load_h1(manifest,"test")],c)
    external_src=source_fit(load_m2(m2_manifest,"source"))
    external=summarize([day_run(target_fit(d,external_src),[c]) for d in load_m2(m2_manifest,"test")],c)
    obj={"phase":"locked external test plus reused H1 check","selection_sha256":expected_sha,"seal":s["seal"],"m2_manifest_sha256":digest(m2_manifest),
         "selected":c,"m2_source_days":[m2.DATES[0]],"m2_test_days":list(m2.DATES[1:]),"scenarios_per_day":len(SCENARIOS),
         "h1_reused_human":human,"m2_independent_macaque":external}
    write(out,obj)
    for name,group in (("H1 reused",human),("M2 independent",external)):
        print(name,"clean",group["clean"],"fault", {k:group["all_faults"][k] for k in ("plain","clip","dynamic","oracle","delta","days_improved")},"pass",group["passes_preliminary_replication"],flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=("develop","final"))
    p.add_argument("--h1-manifest",type=Path,default=Path("data/h1-v020/prepared/manifest.json"))
    p.add_argument("--m2-manifest",type=Path,default=Path("data/m2-v040/prepared/manifest.json"))
    p.add_argument("--selection",type=Path,default=Path("results/v040-selection.json"))
    p.add_argument("--expected-sha")
    p.add_argument("--output",type=Path,default=Path("benchmarks/v040-final.json"))
    a=p.parse_args()
    if a.phase=="develop":develop(a.h1_manifest,a.selection)
    else:
        if not a.expected_sha:p.error("--expected-sha required for final")
        final(a.h1_manifest,a.selection,a.expected_sha,a.m2_manifest,a.output)
if __name__=="__main__":main()
