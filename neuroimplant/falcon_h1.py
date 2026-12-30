"""Optional importer of labeled FALCON H1 NWB sessions via the official toolkit.

This adapter does not download data and is not the official leaderboard evaluator.
Supply only public labeled data, never hidden challenge labels.
"""
import argparse
from pathlib import Path
import hashlib
import json
from importlib.metadata import version
import numpy as np
from .data import Session

def convert(plan, output):
    from falcon_challenge.config import FalconTask
    from falcon_challenge.dataloaders import load_nwb
    plan, output = Path(plan), Path(output)
    spec = json.loads(plan.read_text())
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"kind": "human", "source": "FALCON H1 / DANDI:000954 (CC BY 4.0)",
                "dataset_snapshot": spec["dataset_snapshot"],
                "falcon_challenge_version": version("falcon-challenge")}
    if not manifest["dataset_snapshot"]:
        raise ValueError("Record a snapshot/version or retrieval date and asset identifiers")
    seen_days, seen_files, seen_raw = set(), set(), set()
    for split in ("train", "validation", "test"):
        manifest[split] = []
        for item in spec[split]:
            day = item["day"]
            if day in seen_days:
                raise ValueError("List one grouped session per day; each day belongs to one split")
            seen_days.add(day)
            if not item["nwb_files"]:
                raise ValueError("Missing NWB files")
            xs, ys, masks, provenance = [], [], [], []
            for name in item["nwb_files"]:
                f = (plan.parent / name).resolve()
                sha = hashlib.sha256(f.read_bytes()).hexdigest()
                if f in seen_files or sha in seen_raw:
                    raise ValueError("Duplicate raw NWB file")
                seen_files.add(f); seen_raw.add(sha)
                x, y, _, valid = load_nwb(f, dataset=FalconTask.h1)
                x, y, valid = np.asarray(x), np.asarray(y), np.asarray(valid, dtype=bool)
                session = Session(day, x, y, valid)
                if y.shape[1] != 7:
                    raise ValueError("Unexpected H1 feature layout; verify dataset and toolkit")
                xs.append(session.x); ys.append(session.y); masks.append(session.valid)
                provenance.append({"file": name, "sha256": sha})
            name = f"{split}-{len(manifest[split]):03d}.npz"
            dest = output / name
            np.savez_compressed(dest, x=np.concatenate(xs), y=np.concatenate(ys), valid=np.concatenate(masks))
            manifest[split].append({"id": day, "file": name,
                "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(), "raw_assets": provenance})
        if not manifest[split]:
            raise ValueError(f"Empty split {split}")
    (output/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    convert(args.plan, args.output)
