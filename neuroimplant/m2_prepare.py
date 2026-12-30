"""Fetch checksum-locked public M2 subset and bin using the pinned FALCON loader."""
from pathlib import Path
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .falcon_reference import fetch,digest,verify,DEFAULT_LOCK
from .h1_baseline import upstream_cpu

ROOT=Path(__file__).resolve().parent.parent
LOCK=ROOT/"benchmarks/m2-v040-lock.json"
DATES=("2020-10-30","2020-11-18","2020-11-19","2020-11-24")

def lock_info():
    m=json.loads(LOCK.read_text())
    if (m["dandiset"],m["version"],m["kind"])!=("000953","0.261228.1506","macaque") or len(m["assets"])!=6:
        raise ValueError("Unexpected M2 lock")
    return m

def download(root):
    root=Path(root)
    m=lock_info()
    u=f'https://api.dandiarchive.org/api/dandisets/{m["dandiset"]}/versions/{m["version"]}/assets/'
    with ThreadPoolExecutor(max_workers=5) as p:
        list(p.map(lambda a:fetch(u+a["asset_id"]+"/download/",root/"raw"/a["path"],a["size"],a["sha256"]),m["assets"]))

def prepare(root,h1root,out):
    root,h1root,out=map(Path,(root,h1root,out))
    m=lock_info()
    verify(h1root,json.loads(DEFAULT_LOCK.read_text()))
    _,loader,*_=upstream_cpu(h1root)
    from falcon_challenge.config import FalconTask
    groups={d:[] for d in DATES}
    for a in m["assets"]:
        path=root/"raw"/a["path"]
        if path.stat().st_size!=a["size"] or digest(path)!=a["sha256"]:
            raise ValueError("Changed M2 source asset")
        match=re.search(r"_ses-(\d{4}-\d{2}-\d{2})-Run\d_",path.name)
        if match is None or "held-out-calib" not in a["path"]:raise ValueError("Unexpected M2 asset")
        groups[match.group(1)].append((path,a))
    if [len(groups[d]) for d in DATES]!=[2,1,1,2]: raise ValueError("Unexpected date/run partition")
    out.mkdir(parents=True,exist_ok=True)
    manifest={"kind":"macaque","dandiset":m["dandiset"],"version":m["version"],"bin_ms":20,
        "lock_sha256":digest(LOCK),"source":[DATES[0]],"test":list(DATES[1:]),"days":[]}
    for day,items in groups.items():
        xs,ys,vs,offsets=[],[],[],[0]
        for path,a in sorted(items,key=lambda z:z[0].name):
            x,y,_,v=loader(path,dataset=FalconTask.m2)
            if x.shape!=(len(y),96) or y.shape!=(len(x),2) or v.shape!=(len(x),) or not v.any() or not np.isfinite(x).all() or not np.isfinite(y[v]).all():
                raise ValueError(f"Invalid M2 shape/data: {path}")
            xs.append(x);ys.append(y);vs.append(v);offsets.append(offsets[-1]+len(x))
        dest=out/f"{day}.npz"
        np.savez_compressed(dest,x=np.concatenate(xs),y=np.concatenate(ys),valid=np.concatenate(vs),segment_offsets=np.array(offsets))
        manifest["days"].append({"id":day,"file":dest.name,"sha256":digest(dest),"segment_offsets":offsets,"assets":[a["asset_id"] for _,a in items]})
        print("M2",day,offsets,"eligible",sum(int(v.sum()) for v in vs),flush=True)
    p=out/"manifest.json"
    p.write_text(json.dumps(manifest,indent=2)+"\n")
    return p

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("data/m2-v040"));p.add_argument("--h1-root",type=Path,default=Path("data/h1-v020"));p.add_argument("--output",type=Path,default=Path("data/m2-v040/prepared"))
    a=p.parse_args();download(a.root);prepare(a.root,a.h1_root,a.output)
if __name__=="__main__":main()
