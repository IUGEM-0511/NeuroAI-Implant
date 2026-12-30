"""Pinned AJILE12 expansion via verified public metadata and range-selected clips."""
import argparse,csv,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import ecog_prepare as e
from . import risk as r
from .falcon_reference import digest
from urllib.request import Request,urlopen
import time,hashlib
ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/"benchmarks/ajile-v070-lock.json"
CANDIDATES=("sub-02","sub-03","sub-08","sub-04","sub-06","sub-09")
DAYS=("3","4","5","6")
N=24

def plan(path,limit):
    rows=list(csv.DictReader(Path(path).open(),delimiter="\t"))
    reaches=sorted((float(x["onset"]),float(x["duration"])) for x in rows if x["trial_type"]=="reach_onset")
    sleep=sorted((float(x["onset"]),float(x["onset"])+float(x["duration"])) for x in rows if x["trial_type"]=="coarse_label" and x["coarse_label"]=="Sleep/rest")
    other=sorted((float(x["onset"]),float(x["onset"])+float(x["duration"])) for x in rows if x["trial_type"]=="coarse_label" and x["coarse_label"] in ("Talk","Other activity"))
    excluded=[(float(x["onset"]),float(x["onset"])+float(x["duration"])) for x in rows if x["trial_type"]=="nan_segment" or (x["trial_type"]=="coarse_label" and x["coarse_label"].startswith("Blocklist"))]
    pos=[round((t-1.2)*500) for t,d in reaches if d>=.8 and t>=1.2 and t+.8<=limit and not e.intersects(t-1.2,t+.8,excluded+sleep) and sum(abs(t-s)<2.4 for s,_ in reaches)==1]
    def negatives(intervals):
        out=[]
        for a,b in intervals:
            if b-a<12:continue
            t=(a+b)/2-1
            if t>=0 and t+2<=limit and not e.intersects(t,t+2,excluded) and not e.intersects(t-5,t+7,[(s,s+d) for s,d in reaches]):out.append(round(t*500))
        return out
    return {r.REST:negatives(sleep),r.OTHER:negatives(other),r.LEFT:pos}

def metadata(inventory,root):
    raw=json.loads(Path(inventory).read_text());selected=[];eligibility=[]
    for person in CANDIDATES:
        days=[]
        for day in DAYS:
            assets=[{k:a[k] for k in ("path","size","checksum_algorithm","checksum","url")} for a in raw if a["path"].startswith(f"{person}/ses-{day}/") and a["path"].endswith(("_events.tsv","_events.json","_channels.tsv","_ieeg.vhdr","_scans.tsv","_ieeg.json","_ieeg.eeg"))]
            if len(assets)!=7:raise ValueError("Asset count")
            for a in assets:
                if not a["path"].endswith(".eeg"):e.get_small(root,a)
            def asset(s):return next(a for a in assets if a["path"].endswith(s))
            header=(root/"raw"/asset(".vhdr")["path"]).read_text()
            n=int(re.search(r"NumberOfChannels=(\d+)",header).group(1))
            if not all(a in header for a in ("SamplingInterval=2000","BinaryFormat=IEEE_FLOAT_32","DataOrientation=MULTIPLEXED")):raise ValueError("Unexpected layout")
            channels=list(csv.DictReader((root/"raw"/asset("_channels.tsv")["path"]).open(),delimiter="\t"))
            sig=asset(".eeg");p=plan(root/"raw"/asset("_events.tsv")["path"],sig["size"]/(n*4*500))
            days.append({"day":day,"assets":assets,"channels":n,"signal":sig["path"],"eligible":{str(k):len(v) for k,v in p.items()},"names":[x["name"] for x in channels],"good":[i for i,x in enumerate(channels) if x["type"]=="ECOG" and x["status"]=="good"],"_plan":p})
        ok=all(d["names"]==days[0]["names"] and d["channels"]==days[0]["channels"] and min(d["eligible"].values())>=N for d in days) and bool(days[0]["good"])
        eligibility.append({"subject":person,"eligible":ok,"days":[{"day":d["day"],"counts":d["eligible"]} for d in days]})
        if ok and len(selected)<2:
            for d in days:
                pp=d.pop("_plan");d["clips"]=[{"id":f'{person}-d{d["day"]}-{i:03}',"first_sample":s,"category":c} for i,(s,c) in enumerate(sorted((s,c) for c,ls in pp.items() for s in e.evenly(ls,N)))]
            selected.append({"subject":person,"days":days})
        print("metadata",person,ok,[d["eligible"] for d in days],flush=True)
    if not selected:raise ValueError("No eligible subjects")
    return {"dataset":"nm000358","version":"v1.0.2","license":"CC-BY-4.0","whole_recordings_verified":False,"eligibility":eligibility,"subjects":selected}
def fetch(root,asset,clip,n):
    a=clip["first_sample"]*n*4;b=a+1000*n*4-1
    path=root/"clips"/(clip["id"]+".bin");path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and "sha256" in clip and digest(path)==clip["sha256"] and path.stat().st_size==b-a+1:return clip
    for attempt in range(4):
        try:
            q=Request(asset["url"],headers={"Range":f"bytes={a}-{b}"})
            with urlopen(q,timeout=60) as resp:
                if resp.status!=206 or resp.headers.get("Content-Range")!=f'bytes {a}-{b}/{asset["size"]}':raise ValueError("Range mismatch")
                raw=resp.read(b-a+2)
            h=hashlib.sha256(raw).hexdigest()
            if len(raw)!=b-a+1 or ("sha256" in clip and h!=clip["sha256"]):raise ValueError("Hash/size")
            path.write_bytes(raw);return clip|{"sha256":h,"bytes":len(raw)}
        except Exception:
            if attempt==3:raise
            time.sleep(attempt+1)
def retrieve(root,lock):
    jobs=[]
    for s in lock["subjects"]:
        for d in s["days"]:
            asset=next(a for a in d["assets"] if a["path"]==d["signal"])
            for a in d["assets"]:
                if a["path"]!=d["signal"]:e.get_small(root,a)
            jobs.extend((asset,c,d["channels"]) for c in d["clips"])
    out={}
    with ThreadPoolExecutor(max_workers=16) as pool:
        for i,c in enumerate(pool.map(lambda x:fetch(root,*x),jobs),1):
            out[c["id"]]=c
            if i%48==0:print("ranges",i,len(jobs),flush=True)
    for s in lock["subjects"]:
        for d in s["days"]:d["clips"]=[out[c["id"]] for c in d["clips"]]
    return lock
def prepare(root,lock):
    dst=root/"prepared";dst.mkdir(parents=True,exist_ok=True);days=[]
    for subj in lock["subjects"]:
        good=subj["days"][0]["good"]
        for d in subj["days"]:
            xx=[];cats=[];tr=[];rejected=[]
            for i,c in enumerate(d["clips"]):
                p=root/"clips"/(c["id"]+".bin")
                if digest(p)!=c["sha256"] or p.stat().st_size!=c["bytes"]:raise ValueError("Clip changed")
                x=np.fromfile(p,dtype="<f4").reshape(1000,d["channels"])[:,good]
                if not np.isfinite(x).all():rejected.append(c["id"]);continue
                v=e.spectral(x);cat=np.full(10,-1,np.int8);cat[7:]=c["category"];t=np.full(10,-1,np.int32);t[7:]=i
                xx.append(v);cats.append(cat);tr.append(t)
            x=np.concatenate(xx);cat=np.concatenate(cats);trial=np.concatenate(tr);off=np.arange(0,len(x)+1,10)
            if not all((cat==c).any() for c in (r.REST,r.OTHER,r.LEFT)):raise ValueError("Missing label")
            key=f'{subj["subject"]}-E{d["day"]}';p=dst/(key+".npz")
            np.savez_compressed(p,x=x,category=cat,trial=trial,offsets=off)
            days.append({"id":key,"file":p.name,"sha256":digest(p),"offsets":off.tolist(),"dimensions":x.shape[1],"counts":np.bincount(cat+1,minlength=6).tolist(),"rejected":rejected})
            print(key,"clips",len(xx),"bad",len(rejected),flush=True)
    (dst/"manifest.json").write_text(json.dumps({"dataset":"AJILE12-v070","lock_sha256":digest(LOCK),"window_bins":10,"days":days},indent=2)+"\n")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("data/nm000358-v070"));p.add_argument("--inventory",type=Path);a=p.parse_args()
    if a.inventory:
        if LOCK.exists():raise ValueError("Lock exists")
        lock=metadata(a.inventory,a.root)
        (a.root/"clip-plan.json").write_text(json.dumps(lock,indent=2)+"\n")
        lock=retrieve(a.root,lock);LOCK.write_text(json.dumps(lock,indent=2)+"\n")
    else:
        lock=json.loads(LOCK.read_text());retrieve(a.root,lock)
    prepare(a.root,lock)
if __name__=="__main__":main()
