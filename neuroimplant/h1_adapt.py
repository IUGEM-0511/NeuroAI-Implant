"""v0.3: locked chronological H1 calibration benchmark, offline research only."""
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import numpy as np
from scipy.signal import lfilter
from sklearn.metrics import r2_score
from .falcon_reference import digest, DEFAULT_LOCK

ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/"docs/h1-v030-protocol.md"
BUDGETS=(0,2,5,10,20,30)
MAX_BINS=1500
BIN_MS=20
SOURCE_GRID=(0.0001,0.001,0.01,0.1,1.)
TARGET_GRID=(0.001,0.01,0.1,1.,10.)
SPLITS={"train":[f"S{i}" for i in range(6)],
        "validation":[f"S{i}" for i in range(6,10)],
        "test":[f"S{i}" for i in range(10,13)]}

@dataclass(frozen=True)
class Day:
    key:str
    x:np.ndarray
    y:np.ndarray
    valid:np.ndarray
    offsets:tuple

def filter_segments(x, offsets):
    """Official H1 12-bin causal exponential kernel, fresh zero state per segment."""
    x=np.asarray(x,dtype=float)
    if x.ndim!=2 or offsets[0]!=0 or offsets[-1]!=len(x) or any(a>=b for a,b in zip(offsets,offsets[1:])):
        raise ValueError("Bad segment layout")
    k=np.exp(-np.arange(12)*20/240)
    k/=k.sum()
    return np.concatenate([lfilter(k,[1.],x[a:b],axis=0) for a,b in zip(offsets,offsets[1:])])

def manifest_info(path):
    path=Path(path)
    m=json.loads(path.read_text())
    locked=json.loads(DEFAULT_LOCK.read_text())
    if m["kind"]!="human" or m["bin_ms"]!=BIN_MS or m["reference_commit"]!=locked["reference_commit"]:
        raise ValueError("Unexpected H1 prepared data identity")
    lookup={a["asset_id"]:a for a in locked["assets"]}
    seen=set()
    for split,days in SPLITS.items():
        if [d["id"] for d in m[split]]!=days:
            raise ValueError("Wrong chronological split")
        for d in m[split]:
            for a in d["raw_assets"]:
                ref=lookup[a["asset_id"]]
                if (a["asset_id"] in seen or a["sha256"]!=ref["sha256"] or a["path"]!=ref["path"]
                        or not a["tag"].startswith(d["id"]+"_") or "minival" in a["path"]):
                    raise ValueError("Unexpected or repeated raw asset")
                seen.add(a["asset_id"])
    if len(seen)!=27:
        raise ValueError("Expected 27 calibration files")
    return m

def load_split(path,m,split):
    """Only open the explicitly requested phase's data, after digest checks."""
    result=[]
    for d in m[split]:
        p=Path(path).parent/d["file"]
        if digest(p)!=d["sha256"]:
            raise ValueError(f"Changed prepared asset {p}")
        with np.load(p,allow_pickle=False) as a:
            x,y,v,offsets=a["x"],a["y"],a["valid"],tuple(int(i) for i in a["segment_offsets"])
        if offsets!=tuple(d["segment_offsets"]) or x.shape!=(len(y),176) or y.shape!=(len(x),7) or v.shape!=(len(x),) or v.dtype!=bool:
            raise ValueError("Invalid prepared array shape/metadata")
        if not np.isfinite(x).all() or not np.isfinite(y[v]).all() or not v.any():
            raise ValueError("Nonfinite eligible data")
        if split!="train" and (len(x)<=MAX_BINS or not v[MAX_BINS:].any()):
            raise ValueError("Insufficient matched suffix")
        result.append(Day(d["id"],filter_segments(x,offsets),y.astype(float),v,offsets))
    return result

def ridge(x,y,lam,prior=None):
    """Per-row ridge; optional anchored weight and intercept (including bias)."""
    if not len(x) or lam<=0:
        raise ValueError("Ridge requires eligible prefix data and positive lambda")
    if prior is None:
        mx,my=x.mean(0),y.mean(0)
        z,t=x-mx,y-my
        w=np.linalg.solve(z.T@z+len(z)*lam*np.eye(z.shape[1]), z.T@t)
        return w,my-mx@w
    w0,b0=prior
    z=np.column_stack([x,np.ones(len(x))])
    residual=y-x@w0-b0
    delta=np.linalg.solve(z.T@z+len(z)*lam*np.eye(z.shape[1]),z.T@residual)
    return w0+delta[:-1],b0+delta[-1]

@dataclass(frozen=True)
class Source:
    mean:np.ndarray
    std:np.ndarray
    cov:np.ndarray
    w:np.ndarray
    b:np.ndarray

def fit_source(days,alpha):
    x=np.concatenate([d.x for d in days])
    mu=x.mean(0)
    std=x.std(0).clip(.01)
    z=(x-mu)/std
    cov=(z.T@z)/len(z)
    v=np.concatenate([d.valid for d in days])
    y=np.concatenate([d.y for d in days])
    w,b=ridge(z[v],y[v],alpha)
    return Source(mu,std,cov,w,b)

def r2(y,p,v):
    return float(r2_score(y[v],p[v],multioutput="variance_weighted"))

def drift(z):
    if len(z)<2: raise ValueError("Need at least two bins to estimate shift")
    return float(np.sqrt(np.mean(z.mean(0)**2))+np.sqrt(np.mean(np.log(z.std(0).clip(.1))**2)))

def thresholds(days,src):
    ans={}
    for sec in BUDGETS[1:]:
        n=sec*50
        vals=[]
        for day in days:
            z=(day.x-src.mean)/src.std
            for a,b in zip(day.offsets,day.offsets[1:]):
                for st in range(a,b-n+1,n):
                    vals.append(drift(z[st:st+n]))
        ans[str(sec)]={"q95":float(np.quantile(vals,.95)),"source_windows":len(vals),
                       "source_median":float(np.median(vals))}
    return ans

def sym_power(c,power):
    vals,vec=np.linalg.eigh(c)
    return (vec*vals.clip(1e-6)**power)@vec.T

def transform(z,prefix,source_cov,mode, strength=1., shrink=.9, flagged=False):
    """Alignment from prefix only; all transforms row-wise, no suffix fit."""
    if mode=="frozen" or (mode=="gated_diag" and not flagged):
        return z
    if len(prefix)<2:
        raise ValueError("Alignment needs a nonzero calibration budget")
    mu=prefix.mean(0)
    if mode=="mean":
        mapped=z-mu
    elif mode in ("diag","gated_diag"):
        mapped=(z-mu)*np.clip(1/prefix.std(0).clip(.1),.25,4.)
    elif mode=="coral":
        centered=prefix-mu
        cov=centered.T@centered/len(prefix)
        eye=np.eye(z.shape[1])
        a=sym_power((1-shrink)*cov+shrink*eye,-.5)@sym_power((1-shrink)*source_cov+shrink*eye,.5)
        mapped=(z-mu)@a
    else: raise ValueError(mode)
    return z+strength*(mapped-z)

def configs():
    frozen={"family":"frozen","mode":"frozen"}
    align=[{"mode":m,"strength":s} for m in ("mean","diag","gated_diag") for s in (.5,1.)]
    align += [{"mode":"coral","strength":s,"shrink":h} for s in (.5,1.) for h in (.5,.9)]
    res=[frozen]+[{"family":"unsupervised",**a} for a in align]
    res += [{"family":"local","mode":"frozen","lam":l} for l in TARGET_GRID]
    transfer=[{"mode":"frozen"}]+[a for a in align if a["mode"] in ("diag","coral")]
    res += [{"family":"transfer","lam":l,**a} for l in TARGET_GRID for a in transfer]
    return res

def cid(c):
    return json.dumps(c,sort_keys=True,separators=(",",":"))

def evaluate(day,src,sec,c,threshold,cache=None):
    n=sec*50
    z=(day.x-src.mean)/src.std
    pre=z[:n]
    ds=drift(pre) if n else None
    flagged=(ds>threshold) if n else False
    key=(c["mode"],c.get("strength",1.),c.get("shrink",.9))
    if cache is not None and key in cache:
        z=cache[key]
    else:
        z=transform(z,pre,src.cov,*key,flagged=flagged)
        if cache is not None: cache[key]=z
    v=day.valid[:n]
    w,b=src.w,src.b
    fallback=c["family"] in ("local","transfer") and not v.any()
    if fallback:
        # No eligible calibration labels: independently defined source-only fallback.
        z=(day.x-src.mean)/src.std
    elif c["family"] in ("local","transfer"):
        w,b=ridge(z[:n][v],day.y[:n][v],c["lam"],(w,b) if c["family"]=="transfer" else None)
    # No calibration suffix labels are read until scoring.
    p=z[MAX_BINS:]@w+b
    vtest=day.valid[MAX_BINS:]
    return {"r2":r2(day.y[MAX_BINS:],p,vtest),"scored_bins":int(vtest.sum()),
            "prefix_bins":n,"eligible_calibration_bins":int(v.sum()),
            "labels_used":int(v.sum()) if c["family"] in ("local","transfer") else 0,
            "drift_score":ds,"drift_flag":bool(flagged),"no_label_fallback":bool(fallback)}

def merge(rows):
    a=np.array([d["r2"] for d in rows.values()])
    return {"mean_r2":float(a.mean()),"sd_r2":float(a.std()),"days":rows}

def select(srcdays,devdays):
    alpha_scores=[]
    for alpha in SOURCE_GRID:
        src=fit_source(srcdays,alpha)
        rows={d.key:evaluate(d,src,0,{"family":"frozen","mode":"frozen"},None) for d in devdays}
        alpha_scores.append({"alpha":alpha,**merge(rows)})
    best_alpha=max(alpha_scores,key=lambda r:r["mean_r2"])["alpha"]
    src=fit_source(srcdays,best_alpha)
    drift_t=thresholds(srcdays,src)
    picks={}
    development={}
    for s in BUDGETS:
        key=str(s)
        candidates=[{"family":"frozen","mode":"frozen"}] if not s else configs()
        cache={d.key:{} for d in devdays}
        rows=[]
        for c in candidates:
            # All candidate families get the exact same evaluated suffix.
            if c["family"] in ("local","transfer") and any(not d.valid[:s*50].any() for d in devdays): continue
            rr={d.key:evaluate(d,src,s,c,drift_t[key]["q95"] if s else None,cache[d.key]) for d in devdays}
            rows.append({"config":c,**merge(rr)})
        rows.sort(key=lambda r:(-r["mean_r2"],cid(r["config"])))
        local={}
        for r in rows:
            family=r["config"]["family"]
            if family not in local: local[family]=r
        picks[key]={**{f:r["config"] for f,r in local.items()},"overall":rows[0]["config"]}
        development[key]={"selected_by_family":local,"selected_overall":rows[0],"all_candidates":rows}
        print("development",s,"seconds",[(f,round(r["mean_r2"],5)) for f,r in local.items()],flush=True)
    return {"source_alpha":best_alpha,"source_grid":alpha_scores,"drift_thresholds":drift_t,
            "picks":picks,"development":development}

def seal(manifest):
    return {"manifest_sha256":digest(manifest),"code_sha256":digest(__file__),
            "protocol_sha256":digest(PROTOCOL),"data_lock_sha256":digest(DEFAULT_LOCK),
            "budgets_seconds":list(BUDGETS),"matched_suffix_start_bin":MAX_BINS}

def write(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

def develop(manifest,selection):
    m=manifest_info(manifest)
    srcdays=load_split(manifest,m,"train")
    dev=load_split(manifest,m,"validation")
    result={"phase":"development_only","seal":seal(manifest),"train_days":SPLITS["train"],
            "development_days":SPLITS["validation"],"reserved_days":SPLITS["test"],
            **select(srcdays,dev)}
    write(selection,result)
    print("Frozen selection saved",selection,"SHA256",digest(selection),flush=True)
    return result

def test(manifest,selection,out,expected_sha):
    if digest(selection)!=expected_sha: raise ValueError("Selection file differs from frozen SHA")
    locked=json.loads(Path(selection).read_text())
    if locked["phase"]!="development_only" or locked["seal"]!=seal(manifest):
        raise ValueError("Model selection or input/code/protocol identity changed")
    m=manifest_info(manifest)
    src=fit_source(load_split(manifest,m,"train"),locked["source_alpha"])
    # No development search happens here. Only now load final held-out data.
    testdays=load_split(manifest,m,"test")
    answer={}
    for s in BUDGETS:
        k=str(s)
        chosen=locked["picks"][k]
        t=locked["drift_thresholds"][k]["q95"] if s else None
        result={}
        for name,c in chosen.items():
            rows={d.key:evaluate(d,src,s,c,t) for d in testdays}
            result[name]={"config":c,**merge(rows)}
        base=result["frozen"]["days"]
        for name,r in result.items():
            deltas={d.key:r["days"][d.key]["r2"]-base[d.key]["r2"] for d in testdays}
            r["paired_delta_vs_frozen"]=deltas
            r["mean_delta_vs_frozen"]=float(np.mean(list(deltas.values())))
            r["days_better_than_frozen"]=sum(v>0 for v in deltas.values())
        answer[k]=result
        print("final",s,"seconds",[(n,round(r["mean_r2"],5)) for n,r in result.items()],flush=True)
    report={"phase":"frozen_final_local_holdout","selection_sha256":expected_sha,
            "seal":locked["seal"],"source_alpha":locked["source_alpha"],
            "test_days":SPLITS["test"],"budgets":answer,
            "limitations":"Single participant, three day clusters, public calibration data; not official EvalAI or clinical control evaluation."}
    write(out,report)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase",choices=["develop","test"])
    p.add_argument("--manifest",type=Path,default=Path("data/h1-v020/prepared/manifest.json"))
    p.add_argument("--selection",type=Path,default=Path("results/h1-v030-selection.json"))
    p.add_argument("--output",type=Path,default=Path("results/h1-v030-final.json"))
    p.add_argument("--selection-sha")
    a=p.parse_args()
    if a.phase=="develop": develop(a.manifest,a.selection)
    else:
        if not a.selection_sha: p.error("--selection-sha required for final test")
        test(a.manifest,a.selection,a.output,a.selection_sha)
if __name__=="__main__":main()
