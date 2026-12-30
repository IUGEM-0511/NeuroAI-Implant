# v0.4.0 — channel quality monitoring and fault robustness

## Scope and status

Implemented causal raw-count channel fault detection, synthetic corruption, dynamic weighting, matched static clipping and oracle-mask diagnostic comparators, and 20 s source-prior adaptation under new-day shift. The frozen H1-developed method passed the prespecified independent M2 macro improvement and clean-performance guard. This is preliminary offline replication across a different dataset and task, **not independent human validation**, verified hardware failure detection, clinical safety, or official FALCON leaderboard performance.

### Inputs and audit

- H1: DANDI 000954, one human, 176 channels, seven outputs; source S0–S5, development S6–S9; S10–S12 already scored in v0.3, reused here (11,649 eligible suffix bins). 
- M2: DANDI 000953, [published version 0.261228.1506](https://dandiarchive.org/dandiset/000953/0.261228.1506), six held-out **calibration** NWB files (1,859,296,651 bytes), SHA-256 verified from the DANDI API. One macaque, 96 channels, two finger-velocity outputs. The earlier target dates 2020-10-19/20/27/28 had only 194–302 bins per day, too short for a 1,000-bin prefix. This generated a precondition error before M2 target scoring; no M2 test R² was obtained. The amended cohort used all six longer labeled public held-out calibration files (the original and amended asset locks and seals are preserved). Source 2020-10-30 (5,277 bins), targets 2020-11-18 (2,517), 2020-11-19 (3,045), 2020-11-24 (4,564). 7,126 eligible suffix bins across three later days. Source decoder weights fit from M2 source day; H1's selected algorithm/hyperparameters held fixed; no claim of transfer of human weights to macaque.
- [Frozen protocol](v040-protocol.md), [initial protocol](v040-initial-protocol.md), [amendment record](../benchmarks/v040-amendment.json), [M2 input lock](../benchmarks/m2-v040-lock.json), [initial input lock](../benchmarks/m2-v040-initial-lock.json).
- [Full selection artifact](../benchmarks/v040-selection.json.gz), decompressed SHA-256 `a5f3589d66b04bf19f3ea3349fbb8d96b9f26f1456cbb037a9ccadd7092e7387`. Development replay byte-identical after amendment, all candidate scores and selected configuration unchanged.
- [Aggregate machine-readable results](../benchmarks/v040-summary.json), [full final results (gzip)](../benchmarks/v040-final.json.gz).

## Algorithm and experimental conditions

At 50 Hz, use an assumed clean 20 s calibration prefix to fit prior-centered ridge and target rate statistics. Filter each run independently and use v0.3's 20 s supervised transfer recipe. Every 0.5 s, use the previous 2 s of raw counts to flag a large drop or rise in rate/variance (selected min expected count 4, high ratio 3). Downweight flagged aligned feature deviations to 15% of original, moving toward the mapped prefix mean. Apply a static ±5 SD cap to feature deviations (floor 0.1). Not given the injected fault mask. The detector waits for past data, may flag natural physiology and cannot identify already-failed channels from a compromised reference. Oracle comparator is only given synthetic mask, not labels for fitting.

36 matched corruption scenarios per date: 4 types × 3 severities × 3 random seeds. All data prior to prefix and nonselected channels are unchanged. Faults start just after the prefix; intermittent mixed corruption cycles 5 s on/off. Noise is additive Poisson with rate max(1, 3× target prefix mean) per bin; strong synthetic noise, not calibrated to actual electrode electronics. No temporal bin treated as an independent statistical replication. Static clipping alone is an important comparator.

16 detector/weight/clip candidate combinations tested on four H1 development dates. Seven passed clean guard (mean delta >= -0.005 R² and worst day >= -0.02). Selected candidate: window 100 bins, min_count 4, ratio 3, bad_weight 0.15, clip true. Dev corrupted macro R² moved from -0.92994 plain to 0.04703; clean mean delta -0.00277, worst day -0.01956. A more aggressive hard weighting scored slightly higher on corrupted data (0.04854) but failed the worst-day clean guard, so was rejected. No hyperparameter changes based on external performance.

## Main results (equal-day variance-weighted R², higher is better)

| Data (dates) | Clean plain | Clean dynamic | All faults plain | Static clip | Dynamic + clip | Oracle mask | Corrupt days improved |
|---|---:|---:|---:|---:|---:|---:|---:|
| H1 reused human (3) | 0.11398 | 0.11519 | -0.87685 | -0.10489 | 0.07016 | 0.08298 | 3/3 |
| M2 independent macaque (3) | 0.17802 | 0.18189 | -3.01767 | -0.16256 | 0.10047 | 0.12663 | 3/3 |

Large aggregate R² deltas are driven mainly by severe artificial additive noise, which makes the plain decoder fail badly; these deltas do not represent percentage accuracy or an expected hardware benefit. More realistic pure loss gains are modest. Negative R² means worse than the constant target mean under that score. On clean new-day M2, unadapted source-only mean R² was -0.25824 vs 0.17802 with the matched adaptation; prefix drift indices were 3.226, 4.209, 1.754 (descriptive, no M2-specific threshold). The dynamic method outscored plain and static clipping across the four macro fault types, but does not beat every individual seed/day.

### Independent M2 breakdown

| Fault (all severities and seeds) | Plain R² | Clip R² | Dynamic R² | Delta vs plain | Detection precision | Detection recall |
|---|---:|---:|---:|---:|---:|---:|
| Loss | 0.09944 | 0.10326 | 0.12092 | +0.02148 | 96.19% | 42.14% |
| Noise | -5.91097 | -0.40551 | 0.08303 | +5.99400 | 98.30% | 96.69% |
| Mixed | -4.24631 | -0.29458 | 0.09731 | +4.34362 | 97.62% | 68.55% |
| Intermittent | -2.01283 | -0.05339 | 0.10061 | +2.11344 | 70.25% | 55.02% |
| All | -3.01767 | -0.16256 | 0.10047 | +3.11814 | 93.31% | 67.08% |

Detection metrics pool suffix sample-channel flags against injected fault labels, including onset/recovery. H1 reused precision 94.89%, recall 80.38%, F1 87.04%; M2 F1 78.05%. Clean flag rates are 0.50% H1 and 0.69% M2, not clinically known false-positive rates.

| M2 fraction of channels selected | Plain | Dynamic | Delta |
|---|---:|---:|---:|
| 10% | -2.17886 | 0.14594 | +2.32480 |
| 25% | -2.88489 | 0.09557 | +2.98045 |
| 50% | -3.98926 | 0.05990 | +4.04915 |

These severity averages include extreme synthetic noise. For 50% **pure loss**, M2 dynamic R² 0.0793, macro delta +0.0081, only one of three dates improved. This is a meaningful unresolved weakness.

### Clean guard and independent days

| M2 date | Clean plain | Clean dynamic | Clean delta | Corrupt plain | Corrupt dynamic |
|---|---:|---:|---:|---:|---:|
| 2020-11-18 | 0.25170 | 0.25114 | -0.00057 | -2.77862 | 0.13738 |
| 2020-11-19 | 0.19612 | 0.20675 | +0.01063 | -2.57364 | 0.13278 |
| 2020-11-24 | 0.08622 | 0.08779 | +0.00157 | -3.70074 | 0.03124 |

M2 mean clean delta +0.00388, worst -0.00057; H1 reused mean +0.00121, worst -0.00351. Both passed the prespecified clean guard, not an assertion of equivalence/no degradation for every date. Independent M2 dynamic method restored corrupted R² to 0.10047 (below 0.18189 when clean); H1 reused 0.07016 (below 0.11519 clean). No proof of full recovery, patient/participant-generalizable benefit, permanent failure detection, or safe command execution.

## Reproduce

Python 3.12; exact requirements from repository; CPU, preferably one BLAS thread. H1 assets and upstream CPU code from v0.2, M2 raw assets from new lock. M2 download ~1.86 GB; prepared arrays and raw data are not committed.

```bash
python -m pip install . -r requirements-research.txt
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_prepare
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p results
gzip -dc benchmarks/v040-selection.json.gz > results/v040-selection.json
python -m neuroimplant.robust develop --selection results/v040-selection-replay.json
cmp results/v040-selection.json results/v040-selection-replay.json
python -m neuroimplant.m2_prepare
python -m neuroimplant.robust final --selection results/v040-selection.json \
  --expected-sha a5f3589d66b04bf19f3ea3349fbb8d96b9f26f1456cbb037a9ccadd7092e7387 \
  --output results/v040-final-replay.json
gzip -dc benchmarks/v040-final.json.gz | cmp - results/v040-final-replay.json
python -m unittest discover -s tests -v
```

Checks: 28 unit tests; causal detector (future perturbation cannot change earlier flags), run resets, sparse channels, deterministic faults, unchanged prefix and unaffected samples, label isolation for target fitting, and exact clean fallback. Full selection/final replay verified locally on same environment. Numerical portability between BLAS/OS versions is not assumed to be byte-identical.

## Priorities for v0.5

Measure intent error vs recall at fixed risk/coverage with valid task labels and appropriately separated held-out data. Robust continuous R² does not establish fewer erroneous movement commands. Address intermittent and low-rate channel failure detection, preexisting faults during calibration, realistic noise severity, and independent human recordings. The M2 dates have now been evaluated; they cannot be reused as untouched tests. Keep device interface out of scope.
