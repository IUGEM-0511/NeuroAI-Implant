# NeuroAI-Implant

**v0.2.0 — real human intracortical data, public FALCON H1 baseline replay**

Independent open-source software research for intracortical brain-computer interfaces (iBCI), separate from [NeuroAI EEG](https://github.com/IUGEM-0511/NeuroAI). We study retrospective neural decoding using public recordings; no implantation, stimulation or physical device control.

## Research questions

1. Can decoding retain performance on new days with little or no repeated calibration?
2. Can the decoder tolerate unavailable and degraded electrode channels?
3. Can valid intent recall improve without increasing erroneous-command risk at a prespecified operating point?

No hypothesis has yet been demonstrated by a new model on real human data. This is research software, not a medical device or clinical safety guarantee.

## v0.2.0 evidence

Downloaded and verified all 40 public H1 NWB files (102.26 MB) from DANDI 000954 draft. Official pinned loader read 176 channels, seven outputs, 20 ms bins. The official reference ridge demo public held-in minival local replay achieved variance-weighted day-mean R² **0.193678**, near the upstream README's 0.195. Its internal split score was 0.191391 rather than the example 0.26; discrepancy unresolved. A frozen, training-normalization-only model on four new public calibration days achieved -0.104606 mean R². These are different evaluation tracks, not a paired or leaderboard comparison. Three later days are reserved and were not scored. No claim of clinical control safety or novel superiority.

- [Real-data results and limitations](docs/h1-v020-results.md)
- [Locked experiment protocol](docs/h1-v020-protocol.md)
- [Machine-readable aggregate results](benchmarks/h1-v020-baseline.json)
- [Source/data checksum lock](benchmarks/h1-v020-lock.json)

## Reproduce (CPU, Python 3.12)

```bash
python -m pip install -r requirements-research.txt
python -m pip install .
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_baseline
python -m neuroimplant.h1_prepare
python -m unittest discover -s tests -v
```

Only public labeled H1 files and the exact official reference commit are retrieved. SHA-256 hashes are checked before running; no raw recordings or human-trained models are committed. Public minival uses calibration normalization from the same day, so this is not zero-shot or a remote EvalAI test. The importer builds a day-separated manifest with train S0–S5, development S6–S9, reserved test S10–S12 and segment boundaries. Do not tune on reserved days. FALCON H1 is one-participant open-loop data, not evidence of generalization across people or safe closed-loop operation.

The earlier v0.1 synthetic pilot remains runnable for software checks:

```bash
python -m neuroimplant.experiment --prefix 0
python -m neuroimplant.experiment --prefix 100
```

See [v0.1 synthetic report](docs/synthetic-pilot.md) and [exploratory research principles](docs/protocol.md). The generic v0.1 runner is for pilot experiments, not the official evaluation or locked held-out test.

## Roadmap

- v0.1.0: reproducible scaffold, synthetic tests.
- v0.2.0: real H1 reference loader, pinned provenance, official public minival baseline, chronological split. **Completed locally** (official internal score mismatch documented).
- v0.3.0: zero-/few-shot cross-day adaptation with controlled calibration budgets.
- v0.4.0: known/unknown channel failures, drift and robustness ablations.
- v0.5.0: risk-coverage, calibration, error/recall evidence and paired uncertainty.
- v0.6.0: independent replication, official evaluator integration, paper-ready methods/results/limitations.

Research success is falsifiable evidence, not version count or a promise to beat existing methods.

## Attribution and license

[Data: FALCON H1](https://dandiarchive.org/dandiset/000954), CC BY 4.0; [benchmark](https://snel-repo.github.io/falcon/); [upstream code](https://github.com/snel-repo/falcon-challenge) MIT. Project code MIT. Third-party datasets and code retain their separate licenses. Respect participant privacy and research ethics; do not attempt re-identification.
