"""Offline v0.8 nuisance-pair representations and class/direction event rejection."""
import argparse,itertools,json
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from scipy.special import softmax
from . import risk as r,event_risk as er,two_stage as t,ecog_states as ec
from .falcon_reference import digest
from .h1_adapt import write
ROOT=Path(__file__).resolve().parent.parent
PROTOCOL=ROOT/"docs/v080-protocol.md"
OLD_SINGLE={"kind":"v070","temporal":"single","quality":False}
OLD_FIXED={"kind":"v070","temporal":"fixed3","quality":False}
OLD_QUALITY={"kind":"v070","temporal":"single","quality":True}
BASES=(OLD_SINGLE,OLD_FIXED,OLD_QUALITY)
CANDIDATES=tuple({"kind":"hier","residual":p,"temporal":m,"quality":q,"drift":d,"risk":"class"} for p,m,q,d in itertools.product((0.,.8),("single","fixed3"),(False,True),(False,True)))
def oldcfg(c):return {"kind":"new","hard":True,"prototype":False,"temporal":c["temporal"],"quality":c["quality"]}
def olddata(d):
    return r.Data(d.x,np.where(d.category==ec.INACTIVE,r.REST,d.category),d.trial,d.offsets,d.key)
def negative_classes(cat,y):
    return np.unique(cat[y==0]).tolist()
def model_classes(y):
    return np.unique(y).tolist()
def residual_basis(z,cat,y):
    means=np.stack([z[cat==c].mean(0) for c in negative_classes(cat,y)])
    u,s,v=np.linalg.svd(means-means.mean(0),full_matrices=False)
    return v[s>max(s[0]*1e-8,1e-10)] if len(s) else v[:0]
def project(z,basis,amount):
    return z-amount*((z@basis.T)@basis) if amount else z
def drift_values(z,off,k=5):
    out=np.empty(len(z))
    for a,b in zip(off,off[1:]):
        cs=np.vstack([np.zeros((1,z.shape[1])),np.cumsum(z[a:b],axis=0,dtype=float)])
        hi=np.arange(1,b-a+1);lo=np.maximum(0,hi-k)
        out[a:b]=np.sqrt(np.mean(((cs[hi]-cs[lo])/(hi-lo)[:,None])**2,axis=1))
    return out
def class_metrics(y,cat,tr,act):
    m=er.metrics(y,cat,tr,act);out={}
    for c in negative_classes(cat,y):
        mask=(cat==c)&(y==0);err=mask&(act>0);ids=np.unique(tr[mask]);wrong=np.unique(tr[err])
        out[str(c)]={"windows":int(mask.sum()),"wrong_windows":int(err.sum()),"window_rate":float(err.sum()/mask.sum()),
                     "events":len(ids),"wrong_events":len(wrong),"event_rate":float(len(wrong)/len(ids))}
    m["negative_classes"]=out;return m
def within(m,b,classes=True):
    e=m["events"]
    ok=(m["error_rate"]<=b+1e-12 and m["negative_false_rate"]<=b+1e-12 and m["wrong_side_rate"]<=.05+1e-12
        and (m["rest"]["false_rate"] is None or m["rest"]["false_rate"]<=.05+1e-12)
        and e["any_error_rate"]<=b+1e-12 and e["negative_error_rate"]<=b+1e-12 and e["wrong_side_rate"]<=.05+1e-12)
    if classes:ok=ok and all(x["window_rate"]<=b+1e-12 and x["event_rate"]<=b+1e-12 for x in m["negative_classes"].values())
    return ok
def actions(cand,score,th):
    # thresholds indexed by target direction (1-based); zero always reject.
    return np.where((cand>0)&(score>=np.asarray([2.,*th])[cand]),cand,0)
def class_threshold(y,cat,tr,cand,score,budgets,n_dir):
    # Finite, deterministic quantile grid, same scores/ties for all budgets.
    grid=[]
    for j in range(1,n_dir+1):
        s=score[cand==j]
        # Include fine upper tail (rare events) along with broad quantiles.
        if len(s):g=np.unique(np.quantile(s,[0,.25,.5,.7,.8,.9,.95,.97,.98,.99,.995,1.],method="nearest")).tolist()+[2.]
        else:g=[2.]
        grid.append(g)
    best={b:None for b in budgets};keys={}
    for th in itertools.product(*grid):
        m=class_metrics(y,cat,tr,actions(cand,score,th));e=m["events"]
        if not e["correct"]:continue
        key=(-e["correct"],-m["correct"],e["any_error"],m["wrong"],tuple(-x for x in th))
        for b in budgets:
            if within(m,b) and (b not in keys or key<keys[b]):keys[b]=key;best[b]=th
    return {str(b):list(best[b] or (2.,)*n_dir) for b in budgets}
@dataclass
class Repr:
    target:object
    nuisance:object
    pairs:list
    direction:object
    temps:dict
@dataclass
class Fit:
    mean:np.ndarray
    sd:np.ndarray
    basis:np.ndarray
    classes:list
    models:dict
    drift_cut:float
    old:object
    binary:bool
    thresholds:dict
    calibration:dict
def pmodel(m,z,temp):return softmax(er.raw(m,z,False)/temp,axis=1)
def build(source,cal,pm,rm,configs,binary):
    mu=source.x.mean(0,dtype=float);sd=source.x.std(0,dtype=float).clip(.01)
    z=(source.x-mu)/sd;cy=source.y;classes=negative_classes(source.category,cy)
    basis=residual_basis(z,source.category,cy);cz=(cal.x-mu)/sd
    dist=drift_values(cz,cal.offsets);cut=float(np.quantile(dist[pm],.95))
    models={}
    for p in sorted({c["residual"] for c in configs if c["kind"]=="hier"}):
        x=project(z,basis,p);v=cy>=0;neg=cy==0;target=cy>0
        target_m=er.train(x[v],target[v].astype(int),False)
        nc=np.searchsorted(classes,source.category[neg]);nuisance=er.train(z[neg],nc,False)
        pairs=[]
        for cl in classes:
            mask=target|(source.category==cl)
            pairs.append(er.train(x[mask],target[mask].astype(int),False))
        direction=None if binary else er.train(x[target],cy[target]-1,False)
        temps={}
        for q in sorted({c["quality"] for c in configs if c["kind"]=="hier" and c["residual"]==p}):
            zz=er.quality(cal,mu,sd)[0] if q else cz;xx=project(zz,basis,p);ct=cal.y>0
            at=r.temp_fit(er.raw(target_m,xx,False)[pm],ct[pm].astype(int))
            nm=pm&(cal.y==0);nt=r.temp_fit(er.raw(nuisance,zz,False)[nm],np.searchsorted(classes,cal.category[nm]))
            pt=[];fallback=[]
            for cl,m in zip(classes,pairs):
                mask=pm&(ct|(cal.category==cl))
                if (ct&mask).any() and ((cal.category==cl)&mask).any():pt.append(r.temp_fit(er.raw(m,xx,False)[mask],ct[mask].astype(int)))
                else:pt.append(at);fallback.append(cl)
            dt=1. if binary else r.temp_fit(er.raw(direction,xx,False)[pm&ct],cal.y[pm&ct]-1)
            temps[q]=(at,nt,pt,dt,fallback)
        models[p]=Repr(target_m,nuisance,pairs,direction,temps)
    oc=[oldcfg(c) for c in configs if c["kind"]=="v070"]
    old=er.fit(olddata(source),olddata(cal),pm,rm,oc,binary)
    return Fit(mu,sd,basis,classes,models,cut,old,binary,{}, {})
def prob(f,d,p,q):
    z,frac=er.quality(d,f.mean,f.sd) if q else ((d.x-f.mean)/f.sd,np.zeros(len(d.x)))
    x=project(z,f.basis,p);m=f.models[p];at,nt,pt,dt,_=m.temps[q]
    target=pmodel(m.target,x,at)[:,1]
    nuisance=pmodel(m.nuisance,z,nt)
    pair=np.stack([pmodel(a,x,b)[:,1] for a,b in zip(m.pairs,pt)],axis=1)
    score=target*np.exp(.5*np.sum(nuisance*np.log(pair.clip(1e-12)),axis=1))
    dirs=np.ones((len(x),1)) if f.binary else pmodel(m.direction,x,dt)
    active=score[:,None]*dirs
    joint=np.column_stack([1-active.sum(1),active])
    state=np.column_stack([(1-target)[:,None]*nuisance,target])
    return joint,frac,state
def scores(f,d,configs):
    old,oldcache=er.scores(f.old,olddata(d),[oldcfg(c) for c in configs if c["kind"]=="v070"])
    drift=drift_values((d.x-f.mean)/f.sd,d.offsets)>f.drift_cut
    cache={};out={}
    for c in configs:
        key=r.config_id(c)
        if c["kind"]=="v070":out[key]=old[r.config_id(oldcfg(c))];continue
        p,q=c["residual"],c["quality"];a=p,q
        if a not in cache:cache[a]=prob(f,d,*a)
        joint,frac,_=cache[a]
        pp=r.causal_mean(joint,d.offsets,3) if c["temporal"]=="fixed3" else joint
        cand=pp[:,1:].argmax(1)+1;sc=pp[np.arange(len(pp)),cand].copy()
        if q:cand=np.where(frac>.35,0,cand);sc-=.15*frac
        if c["drift"]:sc-=.10*drift
        out[key]=(cand,sc)
    return out,cache,drift
def fit(source,cal,pm,rm,configs,binary=False):
    if (pm&rm).any() or (cal.y[pm]<0).any() or (cal.y[rm]<0).any():raise ValueError("Calibration split")
    f=build(source,cal,pm,rm,configs,binary);out,_,_=scores(f,cal,configs);nd=1 if binary else 2
    yy,cat,tr=cal.y[rm],cal.category[rm],cal.trial[rm]
    for c in configs:
        key=r.config_id(c);cand,sc=out[key];a,b=cand[rm],sc[rm]
        if c["kind"]=="v070":th={k:[v]*nd for k,v in f.old.thresholds[r.config_id(oldcfg(c))].items()}
        elif c["risk"]=="global":th={str(bu):[er.threshold(yy,cat,tr,a,b,bu)]*nd for bu in r.BUDGETS}
        else:th=class_threshold(yy,cat,tr,a,b,r.BUDGETS,nd)
        f.thresholds[key]=th;f.calibration[key]={k:class_metrics(yy,cat,tr,actions(a,b,v)) for k,v in th.items()}
    return f
def evaluate(f,d,configs,budgets=r.BUDGETS,diag=True):
    v=d.y>=0;out,cache,drift=scores(f,d,configs);results={}
    for k,(cand,sc) in out.items():
        results[k]={str(b):class_metrics(d.y[v],d.category[v],d.trial[v],actions(cand[v],sc[v],f.thresholds[k][str(b)])) for b in budgets}
    diagnostics={}
    if diag:
        true=np.where(d.y[v]>0,len(f.classes),np.searchsorted(f.classes,d.category[v]))
        for key,(_,frac,state) in cache.items():
            diagnostics[str(key)]={"state_confusion":t.matrix(true,state[v].argmax(1),len(f.classes)+1),"mean_quality_flag_fraction":float(frac[v].mean())}
    return {"metrics":results,"state_order":f.classes+["target"],"diagnostics":diagnostics,"drift_fraction":float(drift[v].mean())}
def case(f,d,configs,stress=False):
    out={"id":d.key,"clean":evaluate(f,d,configs),"thresholds":f.thresholds,"risk_calibration":f.calibration,"drift_cut":f.drift_cut,"pair_temperature_fallback":{str(p):{str(q):a[-1] for q,a in m.temps.items()} for p,m in f.models.items()},"stress":[]}
    if stress:
        for kind,sev,seed in r.SCENARIOS:
            dd,n=r.corruption(d,f.old.old.baseline,kind,sev,seed)
            out["stress"].append({"kind":kind,"severity":sev,"seed":seed,"metrics":evaluate(f,dd,configs,(r.PRIMARY,),False)["metrics"]})
    return out
def aggregate(ms):
    a=er.aggregate(ms);classes=sorted(set().union(*(m["negative_classes"] for m in ms)))
    a["negative_classes"]={}
    for c in classes:
        xs=[m["negative_classes"][c] for m in ms if c in m["negative_classes"]]
        a["negative_classes"][c]={k:sum(x[k] for x in xs) for k in ("windows","wrong_windows","events","wrong_events")}|{k:r.avg([x[k] for x in xs]) for k in ("window_rate","event_rate")}
    return a
def summarize(rows,configs):
    out={}
    for c in configs:
        k=r.config_id(c);out[k]={"clean":{str(b):aggregate([row["clean"]["metrics"][k][str(b)] for row in rows]) for b in r.BUDGETS}}
        if rows[0]["stress"]:
            ss=[s for row in rows for s in row["stress"]];out[k]["stress"]=aggregate([s["metrics"][k][str(r.PRIMARY)] for s in ss])
    return out
def primary(s,c):return s[r.config_id(c)]["clean"][str(r.PRIMARY)]
def guard(base,m):
    e,b=m["events"],base["events"]
    return within(m,r.PRIMARY) and e["target_recall"]>b["target_recall"] and e["any_error_rate"]<=b["any_error_rate"]+1e-12 and m["error_rate"]<=base["error_rate"]+1e-12
def select(s):
    base=primary(s,OLD_FIXED);rows=[{"config":c,"summary":primary(s,c),"guard":guard(base,primary(s,c)),"caps":within(primary(s,c),r.PRIMARY)} for c in CANDIDATES]
    good=[x for x in rows if x["guard"]];caps=[x for x in rows if x["caps"]];pool=good or caps or rows
    def key(x):
        m=x["summary"];e=m["events"]
        return ((-e["target_recall"],e["any_error_rate"],m["error_rate"]) if good or caps else (e["any_error_rate"],m["error_rate"],-e["target_recall"]))+(r.config_id(x["config"]),)
    return {"selected":min(pool,key=key)["config"],"guard":bool(good),"fallback":None if good else ("caps" if caps else "min_error"),"candidates":rows}
def person(path,m,k,config,stress=False):
    source,cal,test,_=r.split_person(r.load(path,m,k));pm,rm=r.split_cal(cal)
    return case(fit(source,cal,pm,rm,config),test,config,stress)
def seal(path):
    files=[Path(__file__),PROTOCOL,ROOT/"neuroimplant/event_risk.py",ROOT/"neuroimplant/risk.py",ROOT/"neuroimplant/two_stage.py",ROOT/"neuroimplant/ecog_states.py",ROOT/"neuroimplant/ecog_expand.py",ROOT/"neuroimplant/ecog_prepare.py",r.LOCK,ROOT/"requirements-research.txt"]
    return {str(p.relative_to(ROOT)):digest(p) for p in files}|{"mosaic_manifest":digest(path)}
def develop(path,out):
    m=r.read_manifest(path,"nm001425");cs=BASES+CANDIDATES;rows=[]
    for k in r.DEV:rows.append(person(path,m,k,cs));print("development",k,flush=True)
    s=summarize(rows,cs);obj={"phase":"development","seal":seal(path),"summary":s,"cases":rows,**select(s)}
    write(out,obj);print("freeze",obj["selected"],obj["guard"],obj["fallback"],digest(out),flush=True)
def load_aux(path,m,k):
    d=next(a for a in m["days"] if a["id"]==k);p=Path(path).parent/d["file"]
    if digest(p)!=d["sha256"]:raise ValueError("Bad auxiliary hash")
    with np.load(p,allow_pickle=False) as a:x=a["x"];cat=a["category"];tr=a["trial"];off=tuple(a["offsets"].tolist())
    if (x.shape!=(len(cat),d["dimensions"]) or tr.shape!=cat.shape or list(off)!=d["offsets"] or off[0]!=0 or off[-1]!=len(x) or any(a>=b for a,b in zip(off,off[1:])) or not np.isin(cat,[-1,0,2,3,5]).all() or not np.array_equal(cat<0,tr<0) or not np.isfinite(x).all() or (x<0).any()):raise ValueError("Bad auxiliary arrays")
    return r.Data(x,cat,tr,off,k)
def stratified(d):
    a=np.zeros(len(d.x),bool);b=a.copy()
    for cl in (0,2,3,5):
        ids=np.unique(d.trial[d.category==cl]);mid=len(ids)//2
        if mid<1:raise ValueError("too few cal clips")
        a|=np.isin(d.trial,ids[:mid]);b|=np.isin(d.trial,ids[mid:])
    return a,b
def external(path,configs):
    m=json.loads(Path(path).read_text())
    if m["dataset"]!="AJILE12-v080" or m["lock_sha256"]!=digest(ec.LOCK):raise ValueError("Bad external manifest")
    rows=[]
    for s,days in ec.SUBJECTS.items():
        src,cal,te=[load_aux(path,m,s+"-E"+d) for d in days];pm,rm=stratified(cal)
        rows.append(case(fit(src,cal,pm,rm,configs,True),te,configs));print("external",te.key,flush=True)
    return {"summary":summarize(rows,configs),"cases":rows,"manifest_sha256":digest(path),"lock_sha256":digest(ec.LOCK)}
def final(path,selection,sha,out,ext):
    if digest(selection)!=sha:raise ValueError("selection hash")
    s=json.loads(Path(selection).read_text())
    if s["phase"]!="development" or s["seal"]!=seal(path) or s["selected"] not in CANDIDATES:raise ValueError("broken freeze")
    c=s["selected"];ab=[c|{"risk":"global"},c|{"residual":.8-c["residual"]},c|{"quality":not c["quality"]},c|{"drift":not c["drift"]},c|{"temporal":"fixed3" if c["temporal"]=="single" else "single"}]
    cs=tuple({r.config_id(x):x for x in (*BASES,c,*ab)}.values());m=r.read_manifest(path,"nm001425");rows=[]
    for k in r.TEST:rows.append(person(path,m,k,cs,True));print("reuse",k,flush=True)
    summ=summarize(rows,cs);obj={"phase":"final","selection_sha256":sha,"seal":s["seal"],"configs":cs,"reuse":{"summary":summ,"cases":rows},"reuse_guard":guard(primary(summ,OLD_FIXED),primary(summ,c))}
    if ext:
        ee=external(ext,cs);obj["external"]=ee;obj["external_guard"]=guard(primary(ee["summary"],OLD_FIXED),primary(ee["summary"],c))
    write(out,obj);print("final",obj["reuse_guard"],obj.get("external_guard"),digest(out),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("phase",choices=("develop","final"));p.add_argument("--manifest",type=Path,default=Path("data/mosaic-v050/prepared/manifest.json"));p.add_argument("--selection",type=Path,default=Path("results/v080-selection.json"));p.add_argument("--expected-sha");p.add_argument("--output",type=Path,default=Path("results/v080-final.json"));p.add_argument("--external",type=Path);a=p.parse_args()
    if a.phase=="develop":develop(a.manifest,a.selection)
    else:
        if not a.expected_sha:p.error("expected SHA required")
        final(a.manifest,a.selection,a.expected_sha,a.output,a.external)
if __name__=="__main__":main()
