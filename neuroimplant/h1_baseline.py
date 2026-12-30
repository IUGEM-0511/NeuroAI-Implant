"""Reproduce the CPU FALCON H1 public ridge demo from exact upstream code.

The locked upstream repository remains outside our distributed source tree.
No hidden evaluation labels, no physical actuation, no clinical claims.
"""
from pathlib import Path
import argparse
import ast
from collections import defaultdict
from importlib.metadata import version
import json
import inspect
import platform
import sys
import types
import pickle

import numpy as np
import scipy.signal as signal
from sklearn.metrics import r2_score
from .falcon_reference import DEFAULT_LOCK, UPSTREAM_COMMIT, verify

def upstream_cpu(root):
    """Load only actual, hash-verified upstream CPU functions; skip Torch imports."""
    ref = Path(root).resolve() / "reference"
    sys.path.insert(0, str(ref))
    # The upstream filtering file also imports Torch for unrelated models.
    # Extract only the original constant and causal filter, unchanged.
    tree = ast.parse((ref/"decoder_demos/filtering.py").read_text())
    nodes = [n for n in tree.body if
             (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id=="NEURAL_TAU_MS" for t in n.targets))
             or (isinstance(n, ast.FunctionDef) and n.name=="apply_exponential_filter")]
    if len(nodes) != 2:
        raise RuntimeError("Unexpected pinned filter source")
    filtering = types.ModuleType("filtering")
    filtering.__dict__.update(np=np, signal=signal)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(ref/"decoder_demos/filtering.py"), "exec"), filtering.__dict__)
    sys.modules["filtering"] = filtering
    from falcon_challenge.config import FalconConfig, FalconTask
    from falcon_challenge.dataloaders import load_nwb
    from decoder_demos.sklearn_decoder import prepare_train_test, fit_and_eval_decoder, SKLearnDecoder

    for fn in (FalconConfig, load_nwb, prepare_train_test, SKLearnDecoder):
        if not Path(inspect.getsourcefile(fn)).resolve().is_relative_to(ref):
            raise RuntimeError("Installed upstream module shadows the pinned reference; use a clean environment")

    # Exact upstream regression metric, without unrelated evaluator dependencies.
    tree = ast.parse((ref/"falcon_challenge/evaluator.py").read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name=="FalconEvaluator")
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name=="compute_metrics_regression")
    fn.decorator_list = []
    ns = dict(np=np,r2_score=r2_score,pickle=pickle)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(ref/"falcon_challenge/evaluator.py"),"exec"),ns)
    return FalconConfig(task=FalconTask.h1), load_nwb, prepare_train_test, fit_and_eval_decoder, SKLearnDecoder, filtering.apply_exponential_filter, ns["compute_metrics_regression"]

def group_of(path):
    name = Path(path).parent.name
    if name.endswith("held-in-calib"): return "held_in_calib"
    if name.endswith("held-in-minival"): return "held_in_minival"
    if name.endswith("held-out-calib"): return "held_out_calib"
    raise ValueError(f"Unknown H1 split: {name}")

def score_days(rows, metric):
    """Rows are (tag, target, mask, full prediction). Group sets within days."""
    days = defaultdict(list)
    for tag, y, mask, p in rows:
        if p.shape != y.shape or mask.shape != (len(y),):
            raise ValueError("Prediction/target shape mismatch")
        days[tag.split("_")[0]].append((tag,y,mask,p))
    pred, y, mask, lens, per_day = [], [], [], {}, {}
    for day, items in sorted(days.items()):
        ys, ps = [], []
        lens[day] = []
        for _, yi, mi, pi in sorted(items,key=lambda a:a[0]):
            pred.append(pi); y.append(yi[mi]); mask.append(mi); lens[day].append(len(mi))
            ys.append(yi[mi]); ps.append(pi[mi])
        yy, pp = np.concatenate(ys), np.concatenate(ps)
        per_day[day] = {"r2_variance_weighted":float(r2_score(yy,pp,multioutput="variance_weighted")),
                        "eligible_bins":len(yy),"files":len(items)}
    official = metric(np.concatenate(pred),np.concatenate(y),np.concatenate(mask),lens)
    return {"mean_r2":float(official["R2 Mean"]),"sd_r2":float(official["R2 Std."]),
            "days":per_day,"eligible_bins":int(sum(x["eligible_bins"] for x in per_day.values()))}

def run(root, lock_path, out):
    root, out = Path(root), Path(out)
    lock = json.loads(Path(lock_path).read_text())
    if lock["reference_commit"] != UPSTREAM_COMMIT or lock["dandiset"] != "000954":
        raise ValueError("Unexpected locked source identity")
    verify(root,lock)
    cfg, load, prepare, fit, Decoder, filt, metric = upstream_cpu(root)
    files = defaultdict(list)
    stats = []
    for item in lock["assets"]:
        path = root/"raw"/item["path"]
        kind = group_of(path)
        tag = cfg.hash_dataset(path.stem)
        x,y,change,mask = load(path,dataset=cfg.task)
        if x.shape != (len(y),cfg.n_channels) or y.shape != (len(x),cfg.out_dim):
            raise ValueError(f"Invalid shape {tag}: {x.shape}, {y.shape}")
        if change.shape != (len(x),) or mask.shape != (len(x),) or not mask.any():
            raise ValueError(f"Invalid trial or evaluation mask: {tag}")
        if not np.isfinite(x).all() or not np.isfinite(y[mask]).all():
            raise ValueError(f"Nonfinite eligible data: {tag}")
        # Reserved data are verified but not retained for model fit or scoring.
        stats.append({"split":kind,"tag":tag,"total_bins":len(x),
                      "eligible_bins":int(mask.sum()),"channels":x.shape[1],"outputs":y.shape[1]})
        if kind == "held_out_calib" and int(tag.split("_")[0][1:]) >= 10:
            continue
        files[kind].append((tag,path,x,y,mask))
    train = sorted(files["held_in_calib"], key=lambda s:s[1].name)
    mini = sorted(files["held_in_minival"], key=lambda s:s[1].name)
    novel = sorted(files["held_out_calib"], key=lambda s:s[1].name)
    assert len(train)==13 and len(mini)==13 and len(novel)==8 and len(stats)==40
    print("All 40 files validated; fitting official CPU ridge on 13 early calibration files",flush=True)
    z = np.concatenate([s[2] for s in train]); t = np.concatenate([s[3] for s in train])
    valid = np.concatenate([s[4] for s in train])
    tx,ty,vx,vy,mu,std,_,_ = prepare(z,t,~valid,history=0,mask_still_times=True)
    split_score, model = fit(tx,ty,vx,vy)
    print("Official internal validation score",split_score,"alpha",model.best_params_,flush=True)
    # Exactly match upstream fit_sklearn_decoder payload: raw calibration stats per file.
    raw_means, raw_stds = {}, {}
    for tag,_,x,_,_ in train:
        raw_means[tag] = x.mean(0)
        raw_stds[tag] = x.std(0)
        raw_stds[tag][raw_stds[tag]==0] = 1
    payload = {"decoder": model, "task":cfg.task, "history":0,
               "x_mean":raw_means,"x_std":raw_stds}
    out.parent.mkdir(parents=True,exist_ok=True)
    model_path = root/"reproduced-local-model.pkl"
    with model_path.open("wb") as f: pickle.dump(payload,f)  # locally generated only
    upstream = Decoder(cfg,str(model_path),batch_size=1)
    max_error = 0.
    mini_rows = []
    for tag,path,x,y,mask in mini:
        p = model.predict((filt(x)-raw_means[tag])/raw_stds[tag])
        # Check vectorized full-file predictions against exact streaming demo.
        upstream.reset([path])
        check = np.concatenate([upstream.predict(x[i:i+1]) for i in range(min(64,len(x)))])
        error = float(np.max(np.abs(check-p[:len(check)])))
        max_error = max(max_error,error)
        if not np.allclose(check,p[:len(check)],rtol=1e-10,atol=1e-10):
            raise ValueError(f"Streaming parity failed {tag}: {error}")
        mini_rows.append((tag,y,mask,p))
    mini_report = score_days(mini_rows,metric)
    print("Public minival mean R2",mini_report["mean_r2"],"stream parity max abs",max_error,flush=True)
    # New recording days: no data or labels from evaluated days used for normalization or fitting.
    novel_rows = [(tag,y,mask,model.predict((filt(x)-mu)/std)) for tag,_,x,y,mask in novel]
    novel_report = score_days(novel_rows,metric)
    print("New-day exploratory calibration mean R2",novel_report["mean_r2"],flush=True)
    report = {
        "data_kind":"human","dandiset":"000954","version":"draft",
        "reference_commit":lock["reference_commit"],"data_bytes":sum(a["size"] for a in lock["assets"]),
        "file_count":len(stats),"channels":cfg.n_channels,"output_dimensions":cfg.out_dim,
        "bin_ms":cfg.bin_size_ms,
        "software":{"python":platform.python_version(),**{p:version(p) for p in
            ["numpy","scipy","scikit-learn","pynwb","h5py","hydra-core"]}},
        "protocol":"public held-in minival local replay; S6-S9 exploratory new-day calibration; S10-S12 reserved",
        "training":{"calibration_files":len(train),"days":6,"train_bins_after_mask":len(tx),
                    "internal_validation_bins_after_mask":len(vx),
                    "internal_validation_uniform_avg_r2":float(split_score),
                    "best_alpha":float(model.best_params_["alpha"])},
        "upstream_readme_reference":{"internal_validation_r2_approx":0.26,"held_in_minival_r2_approx":0.195},
        "streaming_parity":{"files_checked":len(mini),"bins_per_file":64,"maximum_absolute_difference":max_error},
        "public_held_in_minival":mini_report,"exploratory_new_day_calibration":novel_report,
        "reserved_days":["S10","S11","S12"],"files":stats,
        "limitations":["Not an EvalAI result; public minival on familiar recording days.",
                       "New-day scores use public calibration recordings, not official held-out eval.",
                       "Single participant, open-loop attempted movement; no safety or clinical efficacy claim.",
                       "The upstream demo concatenates training files before filtering and uses default GridSearchCV; do not treat internal split as day-independent."],
    }
    out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    print(out,flush=True)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path("data/h1-v020"))
    p.add_argument("--lock",type=Path,default=DEFAULT_LOCK)
    p.add_argument("--output",type=Path,default=Path("results/h1-v020-baseline.json"))
    a=p.parse_args()
    run(a.root,a.lock,a.output)

if __name__=="__main__":
    main()
