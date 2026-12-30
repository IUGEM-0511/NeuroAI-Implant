# NeuroAI-Implant v0.3.0 — chronological H1 adaptation

## Design and provenance

The [prospective protocol](h1-v030-protocol.md) was written before development scoring. The same real human FALCON H1 data and upstream snapshot as v0.2.0 were used. Training: S0–S5; development: S6–S9; final local holdout: S10–S12. H1 is one participant and open-loop attempted movement, not closed-loop device data. Refer to the [v0.2.0 report](h1-v020-results.md) for data attribution. CORAL-style covariance alignment refers to Sun, Feng & Saenko, [Correlation Alignment for Unsupervised Domain Adaptation](https://arxiv.org/abs/1612.01939); this is an adaptation of published methodology, not a claimed novel algorithm.

All comparison methods use the last portion of each target day beginning at bin 1500 (10,183 eligible bins across the final days). Calibration uses consecutive first bins, not selected easy trials. All budgets use the same scored samples. Source ridge lambda per eligible row was selected on development days as 1.0 (upper edge of the tested grid). Development-only selection was completed before the final data scoring. The 256 candidate-budget evaluations, development outcomes, exact configuration picks and hashes are preserved in [compressed selection artifact](../benchmarks/h1-v030-selection.json.gz). Decompressed SHA-256: `41f49fc94dd3769bb05e92069faeabb2b763581a350971c4fbff7ff29ee8bc51`.

## Development scores (equal-day R²)

| Calibration seconds | Frozen | Unsupervised | Target-only ridge | Prior-centered transfer |
|---:|---:|---:|---:|---:|
| 0 | 0.08057 | — | — | — |
| 2 | 0.08057 | 0.09660 | -0.02426 | 0.08752 |
| 5 | 0.08057 | 0.09800 | -0.03647 | 0.09252 |
| 10 | 0.08057 | 0.09585 | -0.09472 | 0.07382 |
| 20 | 0.08057 | 0.09257 | 0.00224 | 0.08301 |
| 30 | 0.08057 | 0.09719 | -0.01451 | 0.08264 |

The selected overall method for every nonzero budget was unsupervised diagonal alignment (strength 0.5 for 2–20 s, 1.0 for 30 s). This is the pre-selected overall winner, even though some transfer variants subsequently scored better on final days. Transfer choices were anchored ridge with lambda 10, diagonal alignment except the 10 s CORAL configuration.

## Final held-out days (locked configurations)

| Calibration seconds | Frozen | Unsupervised | Target-only ridge | Prior-centered transfer | Transfer delta | Days improved |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.08650 | — | — | — | — | — |
| 2 | 0.08650 | 0.04908 | -0.05150 | 0.04636 | -0.04015 | 0/3 |
| 5 | 0.08650 | 0.09200 | -0.01996 | 0.09652 | +0.01002 | 3/3 |
| 10 | 0.08650 | 0.09667 | -0.07499 | 0.11137 | +0.02487 | 3/3 |
| 20 | 0.08650 | 0.09392 | 0.02599 | 0.11529 | +0.02879 | 3/3 |
| 30 | 0.08650 | 0.09098 | 0.01306 | 0.10178 | +0.01528 | 3/3 |

At the **prespecified 30 s** endpoint, the selected transfer improved mean R² by +0.01528 from 0.08650 to 0.10178. All 3 days improved, and transfer exceeded selected target-only and unsupervised averages. The pre-selected overall method (unsupervised) improved mean by +0.00448 but only 2 of 3 dates. The 20 s result was the largest observed transfer improvement (+0.02879, 3/3); it is a secondary observed result, **not** a post-hoc change to primary budget or algorithm. At 2 s transfer was worse on all three days. The target-only model lagged the frozen model at every tested nonzero budget; strong prior information matters in this design. No claim of statistical significance.

| Day | 30 s eligible labels | Scored bins | Frozen R² | Unsupervised R² | Transfer R² | Paired Δ transfer |
|---|---:|---:|---:|---:|---:|---:|
| S10 | 1471 | 3091 | 0.09358 | 0.10292 | 0.10099 | +0.00741 |
| S11 | 1430 | 3350 | 0.08424 | 0.06357 | 0.09212 | +0.00788 |
| S12 | 1428 | 3742 | 0.08168 | 0.10645 | 0.11222 | +0.03054 |

## Distribution shift indicator

At 30 seconds, the source-window empirical 95th percentile drift threshold is 1.11162 (85 source windows). The target prefix scores for S10/S11/S12 are 1.61241/1.50435/1.80449: all flagged. All three held-out prefixes were also flagged for each shorter nonzero budget. This indicator detects differences under the chosen statistic, but it has no independently annotated drift-ground truth; high scores may also reflect task/phase composition, recording conditions or other factors. A 95th percentile in-sample threshold is not a demonstrated 5% out-of-sample false-positive rate. The gated alignment candidate was not chosen over unconditionally aligned diagonal adaptation.

## Reproducibility

From the repository root, prepare data according to v0.2.0, install the pinned requirements, and run:

```bash
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_prepare
mkdir -p results
gzip -dc benchmarks/h1-v030-selection.json.gz > results/h1-v030-selection.json
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m neuroimplant.h1_adapt test --selection-sha 41f49fc94dd3769bb05e92069faeabb2b763581a350971c4fbff7ff29ee8bc51
```

To reproduce selection separately on training/development only: `python -m neuroimplant.h1_adapt develop --selection results/h1-v030-selection-rebuilt.json`. Run final evaluation only with the original frozen artifact or verify that rebuilt selection hash and manifest match. Numerical changes across platforms may cause bitwise mismatch; do not bypass the lock or alter test-selected parameters.

Results: [full aggregate final report](../benchmarks/h1-v030-final.json). This execution passed all 22 local tests (8 new adaptation tests), a second final replay produced byte-identical JSON, and independently rebuilt prepared-manifest bytes matched the original. Raw neural/kinematic recordings and trained weights are not committed.

## Boundaries and next step

Only 3 day clusters from 1 human participant; thousands of time bins are not independent subjects. R² remains modest; the upstream v0.2 baseline used different training/evaluation and cannot be directly compared to these scores. These retrospective public calibration recordings cannot demonstrate clinically safe controls or robust electrode failure performance. All S10–S12 outcomes have now been examined; future versions must not present these as unseen confirmatory data. Lock future protocols and obtain a separate dataset or official hidden-test evaluation. Consider channel robustness with matched baseline comparisons in v0.4.0, and safety/recall in v0.5.0.
