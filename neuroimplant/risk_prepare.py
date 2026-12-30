"""Prepare checksum-locked human cue/phase windows; no training or score."""
import argparse,csv,hashlib,json,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import numpy as np
import h5py
from .falcon_reference import digest,fetch,DEFAULT_LOCK
from .h1_adapt import manifest_info

ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/"benchmarks/mosaic-v050-lock.json"
SUBJECTS=("T5","T11","T12","T15","T16","T17")
WIN=10
UNSCORED=-1
REST,DELAY,OTHER,LEFT,RIGHT=range(5)
ACTIVE={"Reach","Orient","Shape","Grasp","Carry","Orient2","Release"}

def verify_asset(p,a):
    if not p.is_file() or p.stat().st_size!=a["size"]:raise ValueError(f"Missing/size mismatch {p}")
    if a["checksum_algorithm"]=="sha256":actual=digest(p)
    elif a["checksum_algorithm"]=="git":
        b=p.read_bytes();actual=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
    else:raise ValueError("Unsupported checksum")
    if actual!=a["checksum"]:raise ValueError(f"Checksum mismatch {p}")

def download(root,only=None):
    root=Path(root);m=json.loads(LOCK.read_text())
    if (m["dataset"],m["version"],m["license"])!=("nm001425","v1.0.0","CC0-1.0"):raise ValueError("Unexpected source")
    def get(a):
        p=root/"raw"/a["path"]
        if not p.exists():
            if a["checksum_algorithm"]=="sha256":fetch(a["url"],p,a["size"],a["checksum"])
            else:
                b=urlopen(a["url"],timeout=45).read();p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        verify_asset(p,a)
    assets=[a for a in m["assets"] if only is None or not a["path"].startswith("sub-") or a["path"].split("/")[0][4:] in only]
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(get,assets))

def bin_index(t):
    n=round(float(t)*50)
    if abs(float(t)*50-n)>.002:raise ValueError(f"Timestamp not 20 ms aligned {t}")
    return int(n)

def mosaic_category(label):
    if label=="do_nothing":return REST
    if label in ("left_hand_close","left_hand_open"):return LEFT
    if label in ("right_hand_close","right_hand_open"):return RIGHT
    return OTHER

def pack_segment(x,start,end,intervals):
    """Fixed-clock windows; annotate only when entire window is inside exact interval."""
    if not 0<=start<end<=len(x):raise ValueError("Bad block bounds")
    n=(end-start)//WIN
    starts=start+WIN*np.arange(n)
    feat=x[start:start+n*WIN].reshape(n,WIN,x.shape[1]).mean(axis=1,dtype=np.float64).astype(np.float32)
    if not np.isfinite(feat).all() or (feat<0).any():raise ValueError("Unexpected spike counts")
    cat=np.full(n,UNSCORED,np.int8);trial=np.full(n,-1,np.int32)
    for a,b,c,tr in intervals:
        if not start<=a<=b<=end:raise ValueError(f"Bad annotation interval {(a,b,start,end)}")
        ix=np.flatnonzero((starts>=a)&(starts+WIN<=b))
        if (cat[ix]!=UNSCORED).any():raise ValueError("Overlapping annotations")
        cat[ix]=c;trial[ix]=tr
    return feat,cat,trial

def write_day(out,key,segments,block_names):
    off=[0]
    for x,_,_ in segments:off.append(off[-1]+len(x))
    if any(a>=b for a,b in zip(off,off[1:])):raise ValueError("Empty segment")
    p=out/f"{key}.npz"
    np.savez_compressed(p,x=np.concatenate([r[0] for r in segments]),category=np.concatenate([r[1] for r in segments]),
             trial=np.concatenate([r[2] for r in segments]),offsets=np.array(off))
    counts=np.bincount(np.concatenate([r[1] for r in segments])+1,minlength=6)
    d={"id":key,"file":p.name,"sha256":digest(p),"blocks":block_names,"offsets":off,"dimensions":segments[0][0].shape[1],"category_counts":counts.tolist()}
    print(key,"blocks",len(segments),"counts [unscored,rest,delay,other,left,right]",counts.tolist(),flush=True)
    return d

def prepare_mosaic(root,out,subjects=SUBJECTS):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=True)
    data=[]
    for key in subjects:
        folder=root/"raw"/f"sub-{key}"/"ses-01"/"ieeg"
        prefix=folder/f"sub-{key}_ses-01_task-mosaic"
        vh=Path(str(prefix)+"_ieeg.vhdr").read_text()
        if not all(s in vh for s in ("DataOrientation=MULTIPLEXED","SamplingInterval=20000.000000","BinaryFormat=IEEE_FLOAT_32")):raise ValueError("Unexpected header")
        dim=int(re.search(r"NumberOfChannels=(\d+)",vh).group(1))
        x=np.memmap(Path(str(prefix)+"_ieeg.eeg"),dtype="<f4",mode="r").reshape(-1,dim)
        with Path(str(prefix)+"_events.tsv").open() as f:rows=list(csv.DictReader(f,delimiter="\t"))
        groups={}
        for i,r in enumerate(rows):groups.setdefault(r["block_num"],[]).append((i,r))
        segments=[];names=[]
        for block,items in groups.items():
            intervals=[];begin=bin_index(items[0][1]["onset"])
            end=min(len(x),bin_index(float(items[-1][1]["onset"])+float(items[-1][1]["duration"])))
            last=begin
            for i,r in items:
                a=bin_index(r["onset"]);g=bin_index(r["go_cue_onset"]);b=bin_index(float(r["onset"])+float(r["duration"]))
                if a<last or not a<g<b or a<begin:raise ValueError("Bad cue sequence")
                last=b
                if a+10<g-10:intervals.append((a+10,g-10,DELAY,i))
                if g+40<=min(b,end):intervals.append((g+10,g+40,mosaic_category(r["trial_type"]),i))
            segments.append(pack_segment(x,begin,end,intervals));names.append(block)
        data.append(write_day(out,key,segments,names))
    p=out/"manifest.json"
    p.write_text(json.dumps({"dataset":"nm001425","version":"v1.0.0","lock_sha256":digest(LOCK),"window_bins":WIN,"days":data},indent=2)+"\n")
    return p

def prepare_h1(root,prepared,out):
    root,prepared,out=map(Path,(root,prepared,out));out.mkdir(parents=True,exist_ok=True)
    m=manifest_info(prepared/"manifest.json");data=[]
    for split in ("train","validation","test"):
        for d in m[split]:
            p=prepared/d["file"]
            if digest(p)!=d["sha256"]:raise ValueError("Changed H1 prepared")
            with np.load(p,allow_pickle=False) as z:x=z["x"];valid=z["valid"];off=z["segment_offsets"]
            seg=[];names=[];tr=0
            for i,a in enumerate(d["raw_assets"]):
                path=root/"raw"/a["path"]
                if digest(path)!=a["sha256"]:raise ValueError("Changed H1 raw")
                begin,end=int(off[i]),int(off[i+1]);xx=x[begin:end];vv=valid[begin:end]
                with h5py.File(path) as f:
                    g=f["intervals/epochs"];t0=float(f["acquisition/OpenLoopKinematics/starting_time"][()])
                    times=g["start_time"][:],g["stop_time"][:];tags=g["tags"][:]
                intervals=[]
                for st,et,tag in zip(*times,tags):
                    name=tag.decode();c=LEFT if name in ACTIVE else DELAY if name.startswith("Presentation") else UNSCORED
                    a0=max(0,int(np.ceil((st-t0)*50-1e-6))+5);b0=min(len(xx),int(np.floor((et-t0)*50+1e-6))-5)
                    if c!=UNSCORED and b0>a0:intervals.append((a0,b0,c,tr))
                    tr+=1
                feat,cat,trial=pack_segment(xx,0,len(xx),intervals)
                ok=vv[:len(feat)*WIN].reshape(-1,WIN).all(1);cat[~ok]=UNSCORED;trial[~ok]=-1
                seg.append((feat,cat,trial));names.append(str(i))
            data.append(write_day(out,d["id"],seg,names))
    p=out/"manifest.json";p.write_text(json.dumps({"dataset":"H1","lock_sha256":digest(DEFAULT_LOCK),"source_manifest_sha256":digest(prepared/"manifest.json"),"window_bins":WIN,"days":data},indent=2)+"\n")
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mosaic-root",type=Path,default=Path("data/mosaic-v050"))
    p.add_argument("--h1-root",type=Path,default=Path("data/h1-v020"));p.add_argument("--h1-prepared",type=Path,default=Path("data/h1-v020/prepared"))
    p.add_argument("--h1-output",type=Path,default=Path("data/h1-v050/prepared"));a=p.parse_args()
    download(a.mosaic_root);prepare_mosaic(a.mosaic_root,a.mosaic_root/"prepared");prepare_h1(a.h1_root,a.h1_prepared,a.h1_output)
if __name__=="__main__":main()
