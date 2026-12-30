# NeuroAI-Implant

**v0.1.0 — research scaffold, synthetic pilot only**

An independent open-source software research project for intracortical brain-computer interfaces (iBCI). It is separate from the [NeuroAI EEG project](https://github.com/IUGEM-0511/NeuroAI). Our aim is to evaluate robust motor-intent decoding using public retrospective neural recordings, without building or implanting hardware.

## Research questions

1. Can decoding retain performance on new days with little or no repeated calibration?
2. Can the decoder tolerate unavailable and degraded electrode channels?
3. Can valid intent recall improve without increasing erroneous-command risk at a prespecified operating point?

No hypothesis has yet been demonstrated on real human data by this project. This software is for offline research; it is not a medical device, cannot drive physical hardware, and provides no clinical safety guarantee.

## Reproduce the initial pilot (CPU)

```bash
python -m pip install .
python -m unittest discover -s tests -v
python -m neuroimplant.experiment --prefix 0 --output results/zero-shot.json
python -m neuroimplant.experiment --prefix 100 --output results/few-shot.json
```

The runner uses deterministic **synthetic data** unless an explicit manifest is supplied.
It compares frozen ridge, prefix-only supervised ridge, channel-mask augmented ridge ensemble, and a development-calibrated rejection gate under persistent known channel dropout at 0/10/20/40/60%. JSON includes split IDs, seed, coverage, active-intent recall, erroneous-output proxies, R², and RMSE. No physical actuation is implemented.

See [synthetic pilot report](docs/synthetic-pilot.md) for actual results, including negative results. This is a smoke experiment, not a leaderboard comparison.

## Real human data

The initial target is [FALCON H1](https://snel-repo.github.io/falcon/datasets) ([DANDI 000954](https://dandiarchive.org/dandiset/000954), CC BY 4.0). It provides intracortical recordings collected during attempted control of a virtual arm. We will use the official challenge's public labeled data and loader. H1 is open-loop calibration data; near-zero prompted velocity is not evidence of genuine spontaneous rest. We will separately investigate real idle/rest recordings if suitable public data exists.

An optional adapter is included, but **not yet tested on actual NWB files**:
```bash
python -m pip install falcon-challenge dandi
# Download the labeled public H1 assets from DANDI using its official instructions.
# Prepare an explicit chronological day-split plan (see docs and example).
python -m neuroimplant.falcon_h1 data/h1-plan.json data/h1-prepared
python -m neuroimplant.experiment --manifest data/h1-prepared/manifest.json --prefix 100
```
Read the [research protocol](docs/protocol.md) before using real data. This pilot runner is **not** the official FALCON evaluator; official baseline replication and submission are planned. The repository includes no raw human recordings or weights trained on them. Respect original data licenses, attribution, participant privacy, and applicable research ethics policies. Do not attempt participant reidentification.

## Roadmap

- v0.1.0: reproducible software scaffold and synthetic smoke tests.
- v0.2.0: verify H1 loader, asset hashes, chronological day splits; replicate official ridge benchmark.
- v0.3.0: controlled cross-day zero-/few-shot adaptation experiments with calibration budget curves.
- v0.4.0: known and unknown channel failures, drift, dropout robustness and ablation.
- v0.5.0: risk-coverage curves, threshold calibration, event-level metrics, paired session/block uncertainty.
- v0.6.0: independent replication, official evaluator integration, paper-ready methods/results and limitations.

Version numbers may change as evidence dictates. The publication goal is a falsifiable research result, not a promise to outperform existing work.

MIT license for project code; third-party datasets and dependencies retain their own licenses.
