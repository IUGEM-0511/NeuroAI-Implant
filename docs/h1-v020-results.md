# NeuroAI-Implant v0.2.0 — human H1 baseline results

## Scope

The project downloaded all **40 public NWB assets (102,258,934 bytes)** in DANDI 000954 draft on 2026-12-30 UTC, validated size/hash and loaded every file using the pinned official FALCON NWB loader. The acquisition contains 176 binned neural channels, seven kinematic outputs and 20 ms bins. Across all public files: 191,401 bins, 186,414 eligible. H1 is an open-loop attempted movement dataset from one participant, not a closed-loop clinical safety evaluation. The date-like names are dataset identifiers, not actual patient dates.

Dataset attribution: Ye, Joel; Collinger, Jennifer L.; Gaunt, Robert; FALCON Benchmark H1: Human 7DoF Reach and Grasp Motor BCI, DANDI 000954 (draft), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [repository](https://dandiarchive.org/dandiset/000954). See the [FALCON benchmark dataset description](https://snel-repo.github.io/falcon/datasets) and [paper](https://proceedings.neurips.cc/paper_files/paper/2024/file/8c2e6bb15be1894b8fb4e0f9bcad1739-Paper-Datasets_and_Benchmarks_Track.pdf). Upstream MIT-licensed [reference commit](https://github.com/snel-repo/falcon-challenge/tree/770c9b9597b8f58bf67b5a9ec6401ef705a2cb0f) is pinned with per-source SHA-256; no raw recordings, participant-derived models, or upstream code are uploaded. Only public asset IDs, checksums and aggregate metrics are included.

## Actual results

| Experiment | Files / recording days | Eligible bins evaluated | R² |
| --- | ---:| ---:| ---:|
| Official internal 80/20 train/calibration validation, uniform-output R² | 13 files pooled, 6 early days | 14,004 after training mask | 0.191391 |
| Official public held-in minival replay, equal-day mean variance-weighted R² | 13 / 6 | 20,325 | 0.193678 (SD 0.040461) |
| Exploratory fixed training-normalization model, new-day public calibration | 8 / 4 | 19,101 | -0.104606 (SD 0.145644) |

The official README gives approximate internal 0.26 and public minival 0.195. Our minival difference is -0.001322 (near reproduction, not exact equality); internal split differs by -0.068609. We sorted files chronologically for deterministic training, whereas the upstream CLI uses unsorted glob iteration, and used the locked draft data/runtime above. These are possible contributors, but the discrepancy is **not resolved**. No official leaderboard result is claimed. Best fitted ridge alpha = 8858.667904100832, selected by upstream GridSearchCV. 57,088 eligible moving training bins after training exclusions; internal validation 14,004. The v0.2 runner checks 64 causal replay bins per minival file against the upstream streaming decoder; max absolute difference 2.17e-18.

| Day | Track | Variance-weighted R² |
| --- | --- | ---: |
| S0 | public held-in minival | 0.249311 |
| S1 | public held-in minival | 0.219108 |
| S2 | public held-in minival | 0.215021 |
| S3 | public held-in minival | 0.139815 |
| S4 | public held-in minival | 0.197209 |
| S5 | public held-in minival | 0.141605 |
| S6 | new-day exploratory calibration | 0.033229 |
| S7 | new-day exploratory calibration | -0.083224 |
| S8 | new-day exploratory calibration | -0.021860 |
| S9 | new-day exploratory calibration | -0.346568 |

The tracks use different day and normalization conditions and are not a paired treatment comparison. Negative R² indicates more squared error than a constant target-mean reference on that day, not negative accuracy. The new-day result highlights the challenge but does not isolate the cause of distribution drift or prove that adaptation will improve it.

S10–S12 (six public calibration files, 14,887 bins) were checked for schema and provenance, prepared into a separate test group, and **not scored** or used for fitting or normalization. The prepared manifest contains chronological train/validation/test day IDs, per-file SHA-256 and segment offsets, and excludes held-in minival. Future code must reset temporal processing at recorded file segment boundaries; the generic v0.1 experimental runner is not a locked confirmatory protocol. Use the reserved test group only once the new algorithms and decision criteria are finalized.

## Verification and reproduction

From the repository root in a clean Python 3.12 environment:

```bash
python -m pip install -r requirements-research.txt
python -m pip install .
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_baseline
python -m neuroimplant.h1_prepare
python -m unittest discover -s tests -v
```

The downloader rejects any changes in size or SHA-256; DANDI draft is mutable and future downloads may require the original archived assets. The CPU replay imports the official NWB loader and sklearn baseline, extracts only the exact original causal filter and static regression scoring function from verified upstream sources to avoid unrelated Torch dependencies, and locally reproduces day-level evaluation. No full Docker/remote EvalAI evaluation was conducted. See [protocol](h1-v020-protocol.md) and machine-readable [metrics](../benchmarks/h1-v020-baseline.json).

14 local tests passed, including the real-data integration check; a second full replay generated a byte-identical JSON report; CI without the public raw assets skips the full-data test. No new model superiority, electromagnetic electrode failure detection, or clinical command-safety has been demonstrated. The v0.3 focus is controlled adaptation with explicit calibration budgets and development-only selection.
