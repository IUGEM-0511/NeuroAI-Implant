"""Prepare explicit event/rest clips from a pinned public longitudinal ECoG derivative.

Partial ranges are checked by Content-Range and locked with SHA256; the full
large recording checksum is provenance only, not falsely reported as verified.
"""
import argparse,csv,hashlib,json,re,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen,Request
import numpy as np
from .risk_prepare import verify_asset,REST,LEFT
from .falcon_reference import digest,fetch
ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/"benchmarks/ajile-v060-lock.json"
DAYS=tuple(str(i) for i in range(3,8))
N=32
RATE=500
CHANNELS=64
BINS=100
SAMPLES=1000

def get_small(root,a):
    p=root/"raw"/a["path"]
    if not p.exists():
        b=urlopen(a["url"],timeout=60).read();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    verify_asset(p,a)

def intersects(a,b,intervals):return any(max(a,c)<min(b,d) for c,d in intervals)
def evenly(items,n=N):
    if len(items)<n:raise ValueError(f"Need {n} candidates; found {len(items)}")
    return [items[i] for i in np.linspace(0,len(items)-1,n).round().astype(int)]
def clip_plan(events):
    """Uniform rank sampling over eligible annotated events, not neural data."""
    rows=list(csv.DictReader(Path(events).open(),delimiter="\t"))
    reaches=sorted((float(r["onset"]),float(r["duration"])) for r in rows if r["trial_type"]=="reach_onset")
    sleep=sorted((float(r["onset"]),float(r["onset"])+float(r["duration"])) for r in rows if r["trial_type"]=="coarse_label" and r["coarse_label"]=="Sleep/rest")
    excluded=[(float(r["onset"]),float(r["onset"])+float(r["duration"])) for r in rows if r["trial_type"]=="nan_segment" or (r["trial_type"]=="coarse_label" and r["coarse_label"].startswith("Blocklist"))]
    positive=[]
    for t,d in reaches:
        a,b=t-1.2,t+.8
        if d>=.8 and a>=0 and b<=86400 and not intersects(a,b,excluded+sleep) and sum(abs(t-s)<2.4 for s,_ in reaches)==1:
            positive.append(round(a*RATE))
    negative=[]
    for a,b in sleep:
        if b-a<12:continue
        t=(a+b)/2-1.
        if t>=0 and t+2<=86400 and not intersects(t,t+2,excluded) and not intersects(t-5,t+7,[(s,s+d) for s,d in reaches]):negative.append(round(t*RATE))
    return sorted([(i,LEFT) for i in evenly(positive)]+[(i,REST) for i in evenly(negative)])

def fetch_range(root,asset,clip):
    """Retrieve only selected 2s range of a public asset."""
    a=clip["first_sample"]*CHANNELS*4;b=a+SAMPLES*CHANNELS*4-1
    path=root/"clips"/f'{clip["id"]}.bin';path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and "sha256" in clip and digest(path)==clip["sha256"] and path.stat().st_size==b-a+1:return clip
    for attempt in range(4):
        try:
            req=Request(asset["url"],headers={"Range":f"bytes={a}-{b}"})
            with urlopen(req,timeout=60) as r:
                if r.status!=206 or r.headers.get("Content-Range")!=f'bytes {a}-{b}/{asset["size"]}':raise ValueError("Range identity mismatch")
                data=r.read(b-a+2)
            if len(data)!=b-a+1:raise ValueError("Short range")
            h=hashlib.sha256(data).hexdigest()
            if "sha256" in clip and h!=clip["sha256"]:raise ValueError("Range hash mismatch")
            path.write_bytes(data);return clip|{"sha256":h,"bytes":len(data)}
        except Exception:
            if attempt==3:raise
            time.sleep(1+attempt)

def inventory(manifest,root):
    raw=json.loads(Path(manifest).read_text());root=Path(root)
    assets=[{k:a[k] for k in ("path","size","checksum_algorithm","checksum","url")} for a in raw if a["path"].startswith("sub-07/") and a["path"].endswith(("_events.tsv","_events.json","_channels.tsv","_ieeg.vhdr","_scans.tsv","_ieeg.json","_ieeg.eeg"))]
    days=[]
    for day in DAYS:
        items=[a for a in assets if f"/ses-{day}/" in a["path"]]
        if len(items)!=7:raise ValueError("Unexpected asset count")
        for a in items:
            if not a["path"].endswith(".eeg"):get_small(root,a)
        sig=next(a for a in items if a["path"].endswith(".eeg"))
        events=root/"raw"/next(a["path"] for a in items if a["path"].endswith("_events.tsv"))
        plan=[{"id":f"d{day}-{i:03}","first_sample":s,"category":c} for i,(s,c) in enumerate(clip_plan(events))]
        days.append({"day":day,"assets":items,"signal":sig["path"],"clips":plan})
    return {"dataset":"nm000358","version":"v1.0.2","source":"DANDI 000055 / AJILE12","subject":"sub-07","full_recordings_verified":False,
            "license":"CC-BY-4.0","sample_rate":RATE,"source_day":"3","calibration_day":"4","test_days":["5","6","7"],"days":days}
def retrieve(root,lock):
    root=Path(root);jobs=[]
    for d in lock["days"]:
        sig=next(a for a in d["assets"] if a["path"]==d["signal"])
        for a in d["assets"]:
            if a["path"]!=d["signal"]:get_small(root,a)
        jobs.extend((d,sig,c) for c in d["clips"])
    with ThreadPoolExecutor(max_workers=12) as p:
        rr=[]
        for i,r in enumerate(p.map(lambda j:fetch_range(root,j[1],j[2]),jobs)):
            rr.append(r)
            if (i+1)%32==0:print("ranges",i+1,"/",len(jobs),flush=True)
    byid={r["id"]:r for r in rr}
    for d in lock["days"]:d["clips"]=[byid[c["id"]] for c in d["clips"]]
    return lock
def spectral(x):
    """Per-window no-future FFT; nonnegative log bandpowers in uV^2."""
    w=x.reshape(-1,BINS,x.shape[1]).astype(float)
    w-=w.mean(1,keepdims=True);h=np.hanning(BINS)
    p=np.abs(np.fft.rfft(w*h[None,:,None],axis=1))**2/np.sum(h*h)
    freq=np.fft.rfftfreq(BINS,1/RATE)
    return np.concatenate([np.log1p(p[:,(freq>=a)&(freq<=b)].mean(1)) for a,b in ((15,30),(70,150))],axis=1).astype(np.float32)
def prepare(root,out,lock):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=True)
    src=lock["days"][0]
    def channels(d):
        p=root/"raw"/next(a["path"] for a in d["assets"] if a["path"].endswith("_channels.tsv"))
        return list(csv.DictReader(p.open(),delimiter="\t"))
    source=channels(src)
    ids=[i for i,r in enumerate(source) if r["status"]=="good" and r["type"]=="ECOG"]
    if len(source)!=CHANNELS or not ids:raise ValueError("Bad source layout")
    names=[r["name"] for r in source];ds=[]
    for d in lock["days"]:
        if [r["name"] for r in channels(d)]!=names:raise ValueError("Changed channel order")
        h=(root/"raw"/next(a["path"] for a in d["assets"] if a["path"].endswith(".vhdr"))).read_text()
        if not all(s in h for s in ("NumberOfChannels=64","SamplingInterval=2000","BinaryFormat=IEEE_FLOAT_32","DataOrientation=MULTIPLEXED")):raise ValueError("Unexpected header")
        xx=[];cats=[];trs=[];rejected=[]
        for j,c in enumerate(d["clips"]):
            p=root/"clips"/f'{c["id"]}.bin'
            if digest(p)!=c["sha256"] or p.stat().st_size!=c["bytes"]:raise ValueError("Changed clip")
            raw=np.fromfile(p,dtype="<f4").reshape(SAMPLES,CHANNELS)[:,ids]
            if not np.isfinite(raw).all():
                rejected.append(c["id"]);continue
            x=spectral(raw);cat=np.full(len(x),-1,np.int8);cat[7:10]=c["category"]
            tr=np.full(len(x),-1,np.int32);tr[7:10]=j
            xx.append(x);cats.append(cat);trs.append(tr)
        if len(xx)<2:raise ValueError("No valid clips")
        x=np.concatenate(xx);cat=np.concatenate(cats);trial=np.concatenate(trs)
        if not (cat==REST).any() or not (cat==LEFT).any():raise ValueError("Missing class")
        p=out/f'E{d["day"]}.npz';off=np.arange(0,len(x)+1,10)
        np.savez_compressed(p,x=x,category=cat,trial=trial,offsets=off)
        ds.append({"id":"E"+d["day"],"file":p.name,"sha256":digest(p),"offsets":off.tolist(),"dimensions":x.shape[1],
                   "category_counts":np.bincount(cat+1,minlength=6).tolist(),"rejected":rejected})
        print("AJILE E"+d["day"],"valid",len(xx),"rejected",len(rejected),"rest",sum(cat==REST),"move",sum(cat==LEFT),flush=True)
    p=out/"manifest.json";p.write_text(json.dumps({"dataset":"AJILE12","version":lock["version"],"window_bins":10,
        "lock_sha256":digest(LOCK),"source_channels":[names[i] for i in ids],"days":ds},indent=2)+"\n")
    return p
def main():
    pa=argparse.ArgumentParser(description=__doc__);pa.add_argument("--root",type=Path,default=Path("data/nm000358-v060"))
    pa.add_argument("--inventory",type=Path);a=pa.parse_args()
    if a.inventory:
        if LOCK.exists():raise ValueError("Lock exists")
        lock=inventory(a.inventory,a.root)
        (a.root/"clip-plan.json").write_text(json.dumps(lock,indent=2)+"\n")
        lock=retrieve(a.root,lock);LOCK.write_text(json.dumps(lock,indent=2)+"\n")
    else:
        lock=json.loads(LOCK.read_text());retrieve(a.root,lock)
    prepare(a.root,a.root/"prepared",lock)
if __name__=="__main__":main()
