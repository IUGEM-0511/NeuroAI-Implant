# v1.4.0 — coverage constraints and non-target prototype uncertainty

Offline research only. **Primary hypothesis not supported; zero strict audit releases.** No prospective or clinical safety claim. Wrist movement, instructed typing and handwriting labels are proxies, not subjective control intent. Prior suffixes are reused developmental evidence; new AJILE participant separate.

## Equal-budget acquisition on matched data

28 previously evaluated dates/sessions, 1146 test events, 392 targets. Fixed, one seeded random permutation, predicted-class stratification (not true labels), v1.3 soft active and minimum-deficit constrained acquisition use the same completed early pool and equal whole-event annotations. Low/mid/full budgets are quarter/half/all early pool, rounded down with at least one. Additional threshold and independent audit labels are identical across arms. Acquisition is retrospective, not online.

| Budget | Queried events each | Fixed | Random | Predicted stratified | v1.3 soft active | Coverage constrained |
|---|---:|---:|---:|---:|---:|---:|
| low | 76 | 3/28 (24) | 3/28 (26) | 3/28 (28) | 2/28 (24) | 3/28 (28) |
| mid | 161 | 7/28 (40) | 7/28 (39) | 4/28 (37) | 8/28 (40) | 5/28 (38) |
| full | 326 | 11/28 (45) | 11/28 (45) | 11/28 (45) | 11/28 (45) | 11/28 (45) |

Each cell is count of dates meeting >=2 event phases of every required background class plus estimable source class dispersion (parentheses: total background class-date combinations with >=2). Constrained did not outperform fixed/random/soft active at middle budget. Its low-budget class-date coverage equals predicted-stratified, full pool coverage identical by construction.

## New participant held-out auxiliary

One previously unused participant in AJILE12 (NEMAR nm000358 v1.0.2; DANDI 000055; CC BY 4.0), three dates, 216 valid two-second clips (72/day, no nonfinite rejects), one final suffix with 36 events (16 reach targets). Eligibility frozen on metadata before signal evaluation. Range sizes and SHA-256 and source metadata checked; whole-recordings not downloaded or hashed. Natural wrist movement and coarse sleep/rest and ordinary activity, not deliberate control-intent labels.

| Budget | Queried events each | Fixed | Random | Predicted stratified | v1.3 soft active | Coverage constrained |
|---|---:|---:|---:|---:|---:|---:|
| low | 3 | 0/1 (1) | 0/1 (1) | 0/1 (1) | 0/1 (1) | 0/1 (1) |
| mid | 7 | 1/1 (2) | 1/1 (2) | 1/1 (2) | 1/1 (2) | 1/1 (2) |
| full | 14 | 1/1 (2) | 1/1 (2) | 1/1 (2) | 1/1 (2) | 1/1 (2) |

All methods issued zero correct or error events on new suffix (0/16 recall, 0/36 any-error), including direct. Cannot infer safety or success because all rejected. Target radius missing (two target calibration events); seven labels per selector at middle budget met background coverage but not target support. Independent gate failed.

## Combined descriptive outcomes (not a pooled certificate)

| Budget | Queried events each | Fixed | Random | Predicted stratified | v1.3 soft active | Coverage constrained |
|---|---:|---:|---:|---:|---:|---:|
| low | 79 | 3/29 (25) | 3/29 (27) | 3/29 (29) | 2/29 (25) | 3/29 (29) |
| mid | 168 | 8/29 (42) | 8/29 (41) | 5/29 (39) | 9/29 (42) | 6/29 (40) |
| full | 340 | 12/29 (47) | 12/29 (47) | 12/29 (47) | 12/29 (47) | 12/29 (47) |

13 participant/task instances, 29 suffixes, 1,182 test events and 408 targets; early pool 340, tuning 474, audit 361 events. At full budget, 17/29 early pools lack two event phases of a required background class; all 12 fully covered pools have estimable source variation. Changing acquisition order alone cannot resolve those 17 cases. Two exposures do not establish independence or adequate risk exposure.

| Budget | Updated background class-dates | Mean RMS SE | Mean max leave-one-out RMS perturbation | Mean update weight |
|---|---:|---:|---:|---:|
| low | 29 | 0.384 | 0.312 | 0.170 |
| mid | 40 | 0.343 | 0.255 | 0.242 |
| full | 47 | 0.261 | 0.153 | 0.357 |

A class with <2 phases or missing source dispersion is not updated; target remains frozen. RMS standard error and leave-one-event-out change characterize local mean instability, not post-selection confidence intervals. Mean estimates decline with budget but over differing sets of class-dates, not paired significance. No trusted update accepted at any budget or method.

| Method | Target recall | Any-error events | Date-macro phase AUC | Tune feasible | Independent audit pass |
|---|---:|---:|---:|---:|---:|
| direct | 80/408 (19.61%) | 71/1182 (6.01%) | 0.716 | 11/29 | 0/29 |
| proto | 75/408 (18.38%) | 65/1182 (5.50%) | 0.736 | 11/29 | 0/29 |
| proto_novel | 19/408 (4.66%) | 12/1182 (1.02%) | 0.567 | 2/29 | 0/29 |
| constrained_mid_raw | 79/408 (19.36%) | 68/1182 (5.75%) | 0.738 | 12/29 | 0/29 |
| constrained_low_candidate | 19/408 (4.66%) | 12/1182 (1.02%) | 0.566 | 2/29 | 0/29 |
| constrained_mid_candidate | 19/408 (4.66%) | 12/1182 (1.02%) | 0.566 | 2/29 | 0/29 |
| constrained_full_candidate | 19/408 (4.66%) | 12/1182 (1.02%) | 0.566 | 2/29 | 0/29 |
| constrained_mid_trusted | 19/408 (4.66%) | 12/1182 (1.02%) | 0.567 | 2/29 | 0/29 |

All 15 novelty-gated candidates (five strategies x three budgets) have identical aggregate operating counts (19/408 correct, 12/1182 error), as does source+novelty. No paired strict superiority at any level. Mid raw ablation (79/408 vs 19/408 with novelty; 68/1182 vs 12/1182) shows the large recall cost. Error rate 1.02% still above 1% cap; class-specific criteria also fail. All 34 arms pass 0/29 audits, strict gated recall zero. Primary audit upper limits 35.15%–90.49%; at assigned per-endpoint alpha, 810–1035 independent zero-error events per risk endpoint would be required to bound risk to 1%. Hypothetical requirements depend on independence; correlated nonstationary signals cannot simply be pooled.

## Novelty failure and challenge interpretation

Source-only class conditional radius uses 90% split-conformal finite-sample order statistic of maximum phase distance. At least nine calibration phases needed. Ten of 13 source task-instances lack target radius (23/29 test suffixes, 283/408 targets automatically unsupported). On six suffixes with radius, 12/125 target phases fully unsupported. Across all suffixes, 295/408 target and 1417/1468 background event/category phases fully rejected by novelty mask, not classifier recall/error (supported phases may still be rejected by thresholding). Nineteen leave-one-known-background-radius-out challenges all occurred in instances missing target radius, so 1,180/1,180 omitted-background phases AND 239/239 repeated target phases unsupported by construction. **Challenge is degenerate; no evidence of discrimination of genuinely unknown activity.** No source task-instance has both target and calibrated background radius. No changes to gate after test. Obtain adequate source class calibration and genuinely independent unknown context.

## New independent data search

- [Kunz et al., Cell 2025](https://doi.org/10.1016/j.cell.2025.06.015), [Dryad](https://doi.org/10.5061/dryad.gf1vhhn1j), [NEMAR nm001428 v1.0.0](https://nemar.org/dataset/nm001428), CC0. Four BrainGate2 participants, 21 session dates, 174 BrainVision recordings, inner/attempted speech, counting and memory. Verified release manifest (1,101 assets, 174 event TSVs), README, participants and dataset description, five sampled event files. Two same-person/task combinations have >=3 session folders (keyword task and sentence data); interleaved/isolated verbal behavior each occurs in only one session per participant. Sampled event files contain generic task-only trial_type plus cue_or_sentence and go cue, no separate verified attempted/inner/permission state column. Further original MAT condition mapping and within-person/date validation required. Promising **auxiliary speech-intent** research, not arm movement or spontaneous no-command safety; no neural features downloaded or scored.
- [DANDI 001535](https://dandiarchive.org/dandiset/001535) original imagined-movement source has one NWB file; [NEMAR nm001003](https://nemar.org/dataset/nm001003) derivative preserves trials with dummy dates/times. No reliable date grouping demonstrated; excluded. [NEMAR nm001446](https://nemar.org/dataset/nm001446) useful for yield/drift but no verified long-term control/no-control labels; previous manifest access issue unresolved. Non-human data not substituted for humans. No qualifying independent long-rest + non-target + deliberate motor-control dataset identified.

## Reproduction

See [frozen protocol](v140-protocol.md). With authorized recordings, previous prepared manifests, and private v1.4 lock/spec:

```sh
python -m pip install . -r requirements-research.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest discover -s tests -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.coverage_prepare --root data/nm000358-v140 --lock benchmarks/ajile-v140-lock.json --output data/nm000358-v140/prepared --download
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.coverage --input-spec data/v140-input-spec.json --output results/v140-final.json
```

113 local tests (9 new) passed; two synthetic smoke tests passed; full report and new feature manifest reproduced byte-identically. Published code and aggregate report only; private archive holds detailed outcomes, manifests, range provenance and discovery summary, no raw signals or learned weights. Single random seed, pseudo-stratification, source-only novelty and nonstationarity limit interpretation. No paper conclusion.

Next v1.5.0: target-support recovery, calibration evidence sufficiency, disjoint larger source calibration, budget-aware minimum exposures, unknown-context evaluation only with nondegenerate target support, and independent long-term intent datasets. Keep 1%/10% endpoints and fresh audit. Do not lower evidentiary bar to manufacture recall.
