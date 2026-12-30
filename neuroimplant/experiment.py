"""Chronological, session-disjoint offline pilot runner."""
import argparse
import json
from pathlib import Path
import numpy as np
from .data import load_manifest, synthetic
from .models import Ridge, predictions
from .metrics import evaluate, events, choose_gate

LEVELS = (0., .1, .2, .4, .6)


def mask(c, level, seed):
    rng = np.random.default_rng(seed)
    idx = rng.permutation(c)
    alive = np.ones(c, bool)
    alive[idx[:round(c*level)]] = False
    return alive


def run(meta, splits, seed=7, prefix=100):
    train = splits["train"]
    scale = np.concatenate([s.y[s.valid] for s in train]).std(0).clip(.01)
    baseline = Ridge().fit(train)
    ensemble = [Ridge(augmentation=6, seed=seed+i).fit(train) for i in range(5)]

    def collect(sessions, level, seed_offset):
        all_y, all_base, all_aug, all_adapt, all_score = [], [], [], [], []
        for i, s in enumerate(sessions):
            if not 0 <= prefix < len(s.x)-2:
                raise ValueError("Calibration prefix is too long for session")
            alive = mask(s.x.shape[1], level, seed+i+seed_offset)
            eval_part = s.take(slice(prefix, None))
            x, y = eval_part.x[eval_part.valid], eval_part.y[eval_part.valid]
            p = baseline.predict(x, alive)
            aug, sd = predictions(ensemble, x, alive)
            score = np.linalg.norm(sd / scale, axis=1)
            # Few-shot supervised calibration with no test suffix access.
            if prefix:
                cal = s.take(slice(0, prefix))
                cx = np.where(alive, cal.x, baseline.mean)
                from .data import Session
                # Same labeled prefix budget and same availability for baseline.
                calibrated = Ridge(alpha=30).fit([Session(cal.key, cx, cal.y, cal.valid)], reference=baseline)
                adapted = calibrated.predict(x, alive)
            else:
                adapted = p.copy()
            for bucket, value in zip((all_y, all_base, all_aug, all_adapt, all_score),
                                     (y, p, aug, adapted, score)):
                bucket.append(value)
        return tuple(np.concatenate(a) for a in (all_y, all_base, all_aug, all_adapt, all_score))

    # Development threshold set separately per outage level (known masks).
    output = []
    for level in LEVELS:
        vy, vb, va, _, vs = collect(splits["validation"], level, 10000)
        budget = float(events(vy, vb, scale)[2].mean())
        threshold = choose_gate(vy, va, vs, scale, budget)
        y, base, aug, adapt, score = collect(splits["test"], level, 20000)
        yes = np.ones(len(y), bool)
        output.append({
            "simulated_known_channel_loss": level,
            "development_bad_per_bin_budget": budget,
            "gate_threshold": threshold if np.isfinite(threshold) else "accept_all",
            "fixed_ridge": evaluate(y, base, yes, scale),
            "few_shot_ridge": evaluate(y, adapt, yes, scale),
            "augmented_ensemble": evaluate(y, aug, yes, scale),
            "gated_ensemble": evaluate(y, aug, score <= threshold, scale),
        })
    return {
        "data": {"kind": meta["kind"], "source": meta["source"]},
        "seed": seed, "calibration_prefix_bins": prefix,
        "split_ids": {k: [s.key for s in v] for k,v in splits.items()},
        "warning": "Offline exploratory pilot, not official FALCON score or clinical safety evidence. Known simulated channel outages.",
        "results": output,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, help="Explicit session NPZ manifest; default synthetic")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--prefix", type=int, default=100)
    p.add_argument("--output", type=Path, default=Path("results/pilot.json"))
    a = p.parse_args()
    meta, splits = load_manifest(a.manifest) if a.manifest else synthetic(a.seed)
    report = run(meta, splits, a.seed, a.prefix)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print(f"{meta['kind']} offline pilot: {a.output}")
    for r in report["results"]:
        print(f"loss={r['simulated_known_channel_loss']:.0%} fixed R2={r['fixed_ridge']['raw_r2_pooled']} augmented R2={r['augmented_ensemble']['raw_r2_pooled']} gated bad/bin={r['gated_ensemble']['bad_per_bin']}")


if __name__ == "__main__":
    main()
