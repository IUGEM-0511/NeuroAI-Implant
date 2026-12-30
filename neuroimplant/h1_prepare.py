"""Prepare the locked H1 public data into day-disjoint NPZs for later research.

Do not train or score the reserved test days in v0.2. This produces no predictions.
"""
from pathlib import Path
from collections import defaultdict
import argparse
import json
import numpy as np

from .data import Session, load_manifest
from .falcon_reference import DEFAULT_LOCK, UPSTREAM_COMMIT, verify, digest
from .h1_baseline import upstream_cpu, group_of

def assign_day(day):
    if not day.startswith("S") or not day[1:].isdigit() or not 0 <= int(day[1:]) < 13:
        raise ValueError(f"Unexpected day {day}")
    n = int(day[1:])
    if n < 6: return "train"
    if n < 10: return "validation"
    if n < 13: return "test"
    raise ValueError(f"Unexpected day {day}")

def prepare(root, out, lock_path=DEFAULT_LOCK):
    root, out = Path(root), Path(out)
    lock = json.loads(Path(lock_path).read_text())
    if lock["reference_commit"] != UPSTREAM_COMMIT or lock["dandiset"] != "000954":
        raise ValueError("Unexpected locked source identity")
    verify(root, lock)
    cfg, loader, *_ = upstream_cpu(root)
    groups = defaultdict(list)
    for a in lock["assets"]:
        file = root/"raw"/a["path"]
        if group_of(file) == "held_in_minival":
            continue  # Same-day official minival is never mixed into cross-day train/test.
        tag = cfg.hash_dataset(file.stem)
        day = tag.split("_")[0]
        groups[day].append((tag, file, a))
    if set(groups) != {f"S{i}" for i in range(13)}:
        raise ValueError("Unexpected recording-day count")
    manifest = {"kind":"human", "source":"FALCON H1 / DANDI:000954 (CC BY 4.0)",
                "dataset_snapshot":lock["version"],"retrieved_utc":lock["retrieved_utc"],
                "reference_commit":lock["reference_commit"],"bin_ms":cfg.bin_size_ms,
                "note":"Chronological day-disjoint exploratory split; test days reserved in v0.2. Reset temporal filters on segment_offsets.",
                "train":[],"validation":[],"test":[]}
    out.mkdir(parents=True,exist_ok=True)
    for day in sorted(groups,key=lambda d:int(d[1:])):
        xs, ys, valid, trial, offsets, raw_assets = [], [], [], [], [0], []
        for tag,file,a in sorted(groups[day],key=lambda row:row[0]):
            x,y,change,mask = loader(file,dataset=cfg.task)
            s=Session(tag,x,y,mask)
            if x.shape[1] != cfg.n_channels or y.shape[1]!=cfg.out_dim:
                raise ValueError("Unexpected H1 feature layout")
            xs.append(s.x); ys.append(s.y); valid.append(s.valid); trial.append(change)
            offsets.append(offsets[-1]+len(x))
            raw_assets.append({"tag":tag,"asset_id":a["asset_id"],"path":a["path"],"sha256":a["sha256"]})
        split=assign_day(day)
        p=out/f"{day}.npz"
        np.savez_compressed(p,x=np.concatenate(xs), y=np.concatenate(ys), valid=np.concatenate(valid),
                            trial_change=np.concatenate(trial),segment_offsets=np.array(offsets,dtype=np.int64))
        manifest[split].append({"id":day,"file":p.name,"sha256":digest(p),"segment_offsets":offsets,
                                "raw_assets":raw_assets})
    dest=out/"manifest.json"
    dest.write_text(json.dumps(manifest,indent=2)+"\n")
    # Round-trip contract validation only, no model fitting/scoring reserved labels.
    _, splits=load_manifest(dest)
    for name, sessions in splits.items():
        print(name,[s.key for s in sessions],sum(len(s.x) for s in sessions),"bins")
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("data/h1-v020"))
    p.add_argument("--output",type=Path,default=Path("data/h1-v020/prepared"))
    p.add_argument("--lock",type=Path,default=DEFAULT_LOCK)
    a=p.parse_args()
    prepare(a.root,a.output,a.lock)

if __name__=="__main__":
    main()
