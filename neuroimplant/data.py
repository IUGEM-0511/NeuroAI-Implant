"""Explicit, session-disjoint input contract and deterministic synthetic fixtures."""
from dataclasses import dataclass
from pathlib import Path
import json
import hashlib
import numpy as np

@dataclass(frozen=True)
class Session:
    key: str
    x: np.ndarray
    y: np.ndarray
    valid: np.ndarray

    def __post_init__(self):
        if self.x.ndim != 2 or self.y.ndim != 2 or self.valid.ndim != 1:
            raise ValueError("Expected x[T,C], y[T,D], valid[T]")
        if len(self.x) != len(self.y) or len(self.x) != len(self.valid) or len(self.x) < 3:
            raise ValueError("Unequal or insufficient rows")
        if not self.x.shape[1] or not self.y.shape[1] or self.valid.dtype != np.bool_:
            raise ValueError("Invalid dimensions or mask dtype")
        if not np.isfinite(self.x).all() or not np.isfinite(self.y[self.valid]).all():
            raise ValueError("Non-finite signal or eligible target")
        if not self.valid.any():
            raise ValueError("No eligible rows")

    def take(self, sl):
        return Session(self.key, self.x[sl], self.y[sl], self.valid[sl])


def load_manifest(path):
    """Manifest must declare source, session IDs and train/validation/test lists."""
    path = Path(path)
    meta = json.loads(path.read_text())
    if meta.get("kind") not in {"human", "animal", "synthetic"} or not meta.get("source"):
        raise ValueError("Declare kind and source")
    splits, ids, hashes = {}, set(), set()
    for split in ("train", "validation", "test"):
        rows = []
        for item in meta[split]:
            f = path.parent / item["file"]
            digest = hashlib.sha256(f.read_bytes()).hexdigest()
            if item["id"] in ids or digest in hashes:
                raise ValueError("Duplicate session ID or identical input file across manifest")
            if item.get("sha256") != digest:
                raise ValueError(f"SHA-256 missing or mismatched: {f}")
            ids.add(item["id"])
            hashes.add(digest)
            with np.load(f, allow_pickle=False) as a:
                rows.append(Session(item["id"], a["x"].astype(float), a["y"].astype(float), a["valid"]))
        if not rows:
            raise ValueError(f"Empty {split}")
        splits[split] = rows
    shapes = {(s.x.shape[1], s.y.shape[1]) for ss in splits.values() for s in ss}
    if len(shapes) != 1:
        raise ValueError("All sessions must use matching channel and target layouts")
    return meta, splits


def synthetic(seed=7):
    """Toy signal with known latent velocity, cue-idle intervals and session drift."""
    rng = np.random.default_rng(seed)
    w = rng.normal(size=(3, 48)) * 0.7
    splits = {}
    for split, n in (("train", 3), ("validation", 2), ("test", 3)):
        sessions = []
        for i in range(n):
            t = 900
            y = rng.normal(size=(t, 3))
            for j in range(1, t):
                y[j] = .8 * y[j-1] + .6*y[j]
            for j in range(0, t, 90):
                y[j:j+30] = 0
            strength = 0.10 if split == "train" else 0.27
            drift = rng.normal(0, strength, size=w.shape)
            log_rate = np.clip(1.0 + y @ (w + drift) + rng.normal(0, strength, 48), -2, 3)
            x = rng.poisson(np.exp(log_rate)).astype(float)
            sessions.append(Session(f"{split}-{i}", x, y, np.ones(t, bool)))
        splits[split] = sessions
    return {"kind": "synthetic", "source": "deterministic toy generator; not neural recordings", "seed": seed}, splits
