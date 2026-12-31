"""Public AJILE12 metadata-selected state clips, with independent Inactive annotation."""
import argparse,csv,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from . import ecog_prepare as e, ecog_expand as ex
from .falcon_reference import digest
ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/"benchmarks/ajile-v080-lock.json"
SUBJECTS={"sub-04":("4","5","6"),"sub-09":("3","4","6")}
INACTIVE=5
COUNTS={0:(12,16),2:(12,16),3:(12,16),5:(6,8)}
ORDINARY={"Talk","TV","Computer/phone","Talk, Computer/phone","Talk, TV","Computer/phone, TV","TV, Computer/phone","Talk, TV, Computer/phone","Talk, Computer/phone, TV","TV, Talk, Computer/phone"}
def plan(path,length):
    rows=list(csv.DictReader(Path(path).open(),delimiter="\t"))
    reach=sorted((float(x["onset"]),float(x["duration"])) for x in rows if x["trial_type"]=="reach_onset")
    coarse=[(float(x["onset"]),float(x["onset"])+float(x["duration"]),x["coarse_label"]) for x in rows if x["trial_type"]=="coarse_label"]
    sl=[(a,b) for a,b,c in coarse if c=="Sleep/rest"]
    excl=[(a,b) for a,b,c in coarse if c.startswith("Blocklist")]+[(float(x["onset"]),float(x["onset"])+float(x["duration"])) for x in rows if x["trial_type"]=="nan_segment"]
    pos=[round((t-1.2)*500) for t,d in reach if d>=.8 and t>=1.2 and t+.8<=length and not e.intersects(t-1.2,t+.8,excl+sl) and sum(abs(t-s)<2.4 for s,_ in reach)==1]
    out={0:[],2:[],3:pos,5:[]}
    for a,b,c in coarse:
        k=0 if c=="Sleep/rest" else 5 if c=="Inactive" else 2 if c in ORDINARY else None
        t=(a+b)/2-1
        if k is not None and b-a>=12 and t>=0 and t+2<=length and not e.intersects(t,t+2,excl) and not e.intersects(t-5,t+7,[(s,s+d) for s,d in reach]):out[k].append(round(t*500))
    return out
def inventory(root,source):
    raw=json.loads(Path(source).read_text());subjects=[]
    for s,dates in SUBJECTS.items():
        days=[]
        for day in dates:
            assets=[{k:a[k] for k in ("path","size","checksum_algorithm","checksum","url")} for a in raw if a["path"].startswith(f"{s}/ses-{day}/") and a["path"].endswith(("_events.tsv","_events.json","_channels.tsv","_ieeg.vhdr","_scans.tsv","_ieeg.json","_ieeg.eeg"))]
            if len(assets)!=7:raise ValueError("Asset count")
            for a in assets:
                if not a["path"].endswith(".eeg"):e.get_small(root,a)
            def asset(s):return next(a for a in assets if a["path"].endswith(s))
            header=(root/"raw"/asset(".vhdr")["path"]).read_text();n=int(re.search(r"NumberOfChannels=(\d+)",header).group(1))
            if not all(q in header for q in ("SamplingInterval=2000","BinaryFormat=IEEE_FLOAT_32","DataOrientation=MULTIPLEXED")):raise ValueError("Signal format")
            channels=list(csv.DictReader((root/"raw"/asset("_channels.tsv")["path"]).open(),delimiter="\t"))
            sig=asset(".eeg");p=plan(root/"raw"/asset("_events.tsv")["path"],sig["size"]/(n*4*500))
            q={str(k):len(v) for k,v in p.items()}
            if any(len(p[k])<lo for k,(lo,hi) in COUNTS.items()):raise ValueError(f"Insufficient metadata {s} {day} {q}")
            clips=[{"id":f"{s}-d{day}-{i:03}","first_sample":x,"category":k} for i,(x,k) in enumerate(sorted((x,k) for k,ls in p.items() for x in e.evenly(ls,min(COUNTS[k][1],len(ls)))))]
            days.append({"day":day,"assets":assets,"channels":n,"signal":sig["path"],"eligible":q,"names":[x["name"] for x in channels],"good":[i for i,x in enumerate(channels) if x["type"]=="ECOG" and x["status"]=="good"],"clips":clips})
            print("metadata",s,day,q,"clips",len(clips),flush=True)
        if not all(d["names"]==days[0]["names"] and d["channels"]==days[0]["channels"] for d in days) or not days[0]["good"]:raise ValueError("Channel alignment")
        subjects.append({"subject":s,"days":days})
    return {"dataset":"nm000358","version":"v1.0.2","license":"CC-BY-4.0","whole_recordings_verified":False,"subjects":subjects}
def prepare(root,lock):
    dst=root/"prepared";dst.mkdir(parents=True,exist_ok=True);days=[]
    for s in lock["subjects"]:
        good=s["days"][0]["good"]
        for d in s["days"]:
            xx=[];cc=[];tt=[];bad=[]
            for i,c in enumerate(d["clips"]):
                p=root/"clips"/(c["id"]+".bin")
                if digest(p)!=c["sha256"] or p.stat().st_size!=c["bytes"]:raise ValueError("Clip hash")
                x=np.fromfile(p,dtype="<f4").reshape(1000,d["channels"])[:,good]
                if not np.isfinite(x).all():bad.append(c["id"]);continue
                cat=np.full(10,-1,np.int8);cat[7:]=c["category"];tr=np.full(10,-1,np.int32);tr[7:]=i
                xx.append(e.spectral(x));cc.append(cat);tt.append(tr)
            x=np.concatenate(xx);cat=np.concatenate(cc);tr=np.concatenate(tt);off=np.arange(0,len(x)+1,10);key=f'{s["subject"]}-E{d["day"]}'
            p=dst/(key+".npz");np.savez_compressed(p,x=x,category=cat,trial=tr,offsets=off)
            days.append({"id":key,"file":p.name,"sha256":digest(p),"counts":np.bincount(cat+1,minlength=7).tolist(),"dimensions":x.shape[1],"offsets":off.tolist(),"rejected":bad})
            print(key,"valid",len(xx),"rejected",len(bad),flush=True)
    (dst/"manifest.json").write_text(json.dumps({"dataset":"AJILE12-v080","lock_sha256":digest(LOCK),"days":days},indent=2)+"\n")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("data/nm000358-v080"));p.add_argument("--inventory",type=Path);a=p.parse_args()
    if a.inventory:
        if LOCK.exists():raise ValueError("LOCK exists")
        lock=inventory(a.root,a.inventory);(a.root/"clip-plan.json").write_text(json.dumps(lock,indent=2)+"\n")
        lock=ex.retrieve(a.root,lock);LOCK.write_text(json.dumps(lock,indent=2)+"\n")
    else:lock=json.loads(LOCK.read_text());ex.retrieve(a.root,lock)
    prepare(a.root,lock)
if __name__=="__main__":main()
