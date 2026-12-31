# v1.2.0 — contrastive target/background evidence and trustworthy personalization

Offline retrospective software study only. No clinical safety, autonomous control or true subjective intent claims. **Primary risk-constrained improvement did not pass.**

## Matched comparison on previously scored suffixes

20 actual recording dates, 1,002 tasks/behavior proxy events (288 targets), same partitions and endpoints as v1.1.0. Baseline operating counts exactly reproduce v1.1.0. Descriptive pooled rates, not a pooled certificate.

| Method | Target recall | Any-error events | Mean phase AUC | Tune feasible | Empirical pass | Audit pass |
|---|---:|---:|---:|---:|---:|---:|
| Frozen legacy | 44/288 (15.28%) | 10/1002 (1.00%) | 0.615 | 9/20 | 3/20 | 0/20 |
| v1.1 direct current | 56/288 (19.44%) | 50/1002 (4.99%) | 0.761 | 8/20 | 0/20 | 0/20 |
| v1.1 proximal up to 16 trials | 30/288 (10.42%) | 42/1002 (4.19%) | 0.787 | 8/20 | 0/20 | 0/20 |
| Source contrastive | 54/288 (18.75%) | 47/1002 (4.69%) | 0.789 | 7/20 | 0/20 | 0/20 |
| Source hard negatives | 54/288 (18.75%) | 48/1002 (4.79%) | 0.780 | 7/20 | 0/20 | 0/20 |
| Trusted restricted update (primary) | 54/288 (18.75%) | 48/1002 (4.79%) | 0.780 | 7/20 | 0/20 | 0/20 |

The contrastive model improves date-macro target-versus-background phase ranking AUC over direct source evidence (0.789 vs 0.761); difference from v1.1 proximal 0.787 is small and not a statistical significance claim. Hard-negative weighting alone does not outperform the contrastive variant. All empirical error rates of new methods are above 1%. No strict audit passes. A positive ranking score is not a calibrated intent probability. The fixed legacy error rate rounds to 1.00% and class-specific violations remain.

## Independent new instructed typing auxiliary validation

NEMAR nm001436 v1.0.1, CC0, https://doi.org/10.82901/nemar.nm001436. Two previously unused intracortical BCI participants, ten sequential sessions (five per person; actual calendar dates suppressed), 240 selected whole trial identities represented by 1.2-second cue-centered threshold-crossing windows, 384 channels at 100 Hz. The selected byte ranges and public metadata checksums were checked, not entire source files. All 240 clips valid; six later sessions contributed 72 held-out mixed preparation/attempt event windows. Each trial has pre-go preparation and post-go instructed attempt, not verified onset or continuous execution. Source contains explicit DO_NOTHING, but metadata review of 781 typing-event rows found only four such labels concentrated in a single early single-key session, not the selected longitudinal sentence sessions. Required rest/ordinary-activity endpoints absent, and negative-only event denominator is zero because each selected event contains a target phase. This auxiliary dataset cannot test long-rest safety. Do not interpret sentence content or unlabelled gaps as other intent or idle.

| Method | Target recall | Any-error events | Mean phase AUC | Tune feasible | Empirical pass | Audit pass |
|---|---:|---:|---:|---:|---:|---:|
| Frozen legacy | 0/72 (0.00%) | 0/72 (0.00%) | 0.496 | 0/6 | 0/6 | 0/6 |
| v1.1 direct current | 6/72 (8.33%) | 6/72 (8.33%) | 0.519 | 1/6 | 0/6 | 0/6 |
| v1.1 proximal up to 16 trials | 9/72 (12.50%) | 8/72 (11.11%) | 0.486 | 3/6 | 0/6 | 0/6 |
| Source contrastive | 8/72 (11.11%) | 16/72 (22.22%) | 0.554 | 2/6 | 0/6 | 0/6 |
| Source hard negatives | 6/72 (8.33%) | 15/72 (20.83%) | 0.538 | 2/6 | 0/6 | 0/6 |
| Trusted restricted update (primary) | 6/72 (8.33%) | 15/72 (20.83%) | 0.538 | 2/6 | 0/6 | 0/6 |

New typing ranking AUC 0.554 for contrastive and 0.538 for hard negatives is close to chance. Contrastive yields 8/72 target detections but 16/72 preparation-phase errors; hard-negative fallback 6/72 and 15/72. No improvement in paired risk/recall. This result is independent of prior scoring, not statistically powered for generalization.

## All cohorts (heterogeneous tasks; descriptive only)

10 participant/task instances, 26 test session/date suffixes, 1074 test events, 360 target events. Combined numbers are not independent cross-task risk estimates.

| Method | Target recall | Any-error events | Mean phase AUC | Tune feasible | Empirical pass | Audit pass |
|---|---:|---:|---:|---:|---:|---:|
| Frozen legacy | 44/360 (12.22%) | 10/1074 (0.93%) | 0.587 | 9/26 | 3/26 | 0/26 |
| v1.1 direct current | 62/360 (17.22%) | 56/1074 (5.21%) | 0.705 | 9/26 | 0/26 | 0/26 |
| v1.1 proximal up to 16 trials | 39/360 (10.83%) | 50/1074 (4.66%) | 0.718 | 11/26 | 0/26 | 0/26 |
| Source contrastive | 62/360 (17.22%) | 63/1074 (5.87%) | 0.735 | 9/26 | 0/26 | 0/26 |
| Source hard negatives | 60/360 (16.67%) | 63/1074 (5.87%) | 0.724 | 9/26 | 0/26 | 0/26 |
| Trusted restricted update (primary) | 60/360 (16.67%) | 63/1074 (5.87%) | 0.724 | 9/26 | 0/26 | 0/26 |

## Class separation, update restrictions, and evidence sufficiency

Source hard-negative mining selected 104 background event/category phases (top quartile per represented class, ties included), of which only 5 had reference target score >=0.5. These are scores, not validated confidence. The scarcity (5/104) of mined negatives above 0.5 means this benchmark mainly tests relative hard negatives, not abundant high-confidence false detections. The source contrastive and hard-negative correction uses weighted state BCE plus class-stratified target-vs-background pairwise logistic loss; only training labels used. The trusted update compares bounded candidate corrections to fixed source on the same tune fold, requiring >=2 distinct exposed events per target and each background on adapt AND tune. It also requires higher target recall and no additional error in any endpoint, and maximal observed logit shift <=1.0. See frozen protocol.

Coverage passed 1/26 suffixes, accepted 0/26 updates. Rejection reasons: insufficient class coverage: 25, no trusted candidate: 1. Thus the trusted result is the fixed hard-negative fallback, NOT a demonstration that adaptive updates are reliable.

Strict matched no-increased-risk superiority vs hard-negative / direct: 0/26 / 0/26. Primary current-audit all-event UCB best 30.29%, and 16/26 missing an audit endpoint. Required zero-error n 637–862 per risk endpoint under nominal independent stationary Bernoulli model. Correlation or drift invalidates naive binomial certification. Audit uses no model or threshold selection; no reuse of old certificate for altered model, and audit failure does not trigger retry. All gates withheld all commands; zero gated recall is not a useful decoder.

## Independent data search and limitations

The long-term cursor dataset nm001438 (https://doi.org/10.82901/nemar.nm001438) contains prior-project participant and trial outcome labels, no explicit rest in task-cursor event dictionary. The long-term brain-to-text dataset nm001439 (https://doi.org/10.82901/nemar.nm001439) is also the previously exposed individual and sentence tasks. The multi-participant array monitoring dataset nm001446 (https://doi.org/10.82901/nemar.nm001446) has cursor block/trial annotations; full manifest access returned HTTP 413, so no endpoint coverage or neural outcomes verified. No new independent source was identified and verified that simultaneously provides longitudinal explicit control-intent cues, everyday non-target activity and long-rest labels meeting the experiment needs. Existing AJILE coarse behavior remains a proxy. No raw signals, transcript text, subject/session-level results, detailed provenance or model weights newly public.

## Reproduction

Public code and this aggregate document accompany the frozen protocol. Restore private input spec to data/v120-input-spec.json, typing source lock to benchmarks/typing-v120-lock.json, the prior frozen preparation locks and data as specified by previous versions (including private v1.1 lock). Initial byte range retrieval and checksum verification succeeded; feature re-extraction from those same verified ranges and the complete model rerun matched byte for byte (no second network download). 96 local tests and two synthetic smoke runs passed. Result SHA256: `e1a2728376a1cded1d14bb361c38a4871bf8f190be46932d32b8344d5d266f6f`.

```sh

pip install . -r requirements-research.txt

export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1

python -m unittest discover -s tests -v

python -m neuroimplant.typing_prepare --root data/nm001436-v120 --lock benchmarks/typing-v120-lock.json --output data/nm001436-v120/prepared --download

python -m neuroimplant.contrastive --input-spec data/v120-input-spec.json --output results/v120-final.json

python -m neuroimplant.typing_prepare --root data/nm001436-v120 --lock benchmarks/typing-v120-lock.json --output data/nm001436-v120/rebuilt

cmp data/nm001436-v120/{prepared,rebuilt}/manifest.json

 # Repeat after replacing prepared directory with identical rebuilt feature directory.

python -m neuroimplant.contrastive --input-spec data/v120-input-spec.json --output results/v120-final-replay.json

cmp results/v120-final{,-replay}.json

```

## Next v1.3.0

Prioritize evidence coverage before larger models: label-budget accounting for target and difficult non-target states; independently reserve rest, ordinary activity, cue/preparation and negative-only events; improve background prototypes with class-conditional source evidence and compare fixed vs adapt only when coverage permits. Design acquisition/session protocol with prospective stratified cue/rest exposures and statistically powered audit; use offline simulations only to study sample-size planning, not as substitute for human data. Seek new independent longitudinal recordings with explicit negative-only and rest periods. No paper conclusion phase.
