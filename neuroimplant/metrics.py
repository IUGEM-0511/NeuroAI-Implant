"""Explicit offline failure proxies; never interpret as clinical safety."""
import numpy as np


def events(y, pred, scale, idle=.1, err=1.0):
    target = y / scale
    output = pred / scale
    active = np.linalg.norm(target, axis=1) > idle
    emitted = np.linalg.norm(output, axis=1) > idle
    dist = np.linalg.norm(target-output, axis=1)
    # Wrong movement: an emitted command despite cue-idle, or large error.
    bad = emitted & (~active | (dist > err))
    good = emitted & active & (dist <= err)
    return active, emitted, bad, good


def evaluate(y, pred, accept, scale):
    active, emitted, bad, good = events(y, pred, scale)
    actual = accept & emitted
    idle = ~active
    n = len(y)
    def ratio(a, b):
        return float(a / b) if b else None
    sst = ((y-y.mean(0))**2).sum()
    return {
        "eligible_bins": n,
        "active_bins": int(active.sum()),
        "cue_idle_bins": int(idle.sum()),
        "accepted_commands": int(actual.sum()),
        "bad_commands": int((accept & bad).sum()),
        "coverage": float(accept.mean()),
        "command_rate": float(actual.mean()),
        "bad_per_bin": ratio((accept & bad).sum(), n),
        "bad_per_command": ratio((accept & bad).sum(), actual.sum()),
        "cue_idle_command_rate": ratio((actual & idle).sum(), idle.sum()),
        "valid_active_recall": ratio((accept & good).sum(), active.sum()),
        "raw_r2_pooled": None if not sst else float(1-((pred-y)**2).sum()/sst),
        "gated_rmse": float(np.sqrt(np.mean((np.where(actual[:, None], pred, 0)-y)**2))),
    }


def choose_gate(y, pred, score, scale, risk_budget):
    """Development-only gate selection; does not guarantee test-set risk."""
    if not 0 <= risk_budget <= 1:
        raise ValueError("risk budget must be in [0,1]")
    active, emitted, bad, good = events(y, pred, scale)
    # Reject all is always a candidate; maximize useful active recall at the bound.
    best, max_good = -1.0, -1
    for threshold in np.r_[-1.0, np.quantile(score, np.linspace(0, 1, 101)), np.inf]:
        accept = score <= threshold
        risk = (accept & bad).mean()
        useful = int((accept & good).sum())
        if risk <= risk_budget and useful > max_good:
            best, max_good = float(threshold), useful
    return best
