# v1.8.0 — time-resolved inhibition evidence and stimulus/response confounds

**Completed offline retrospective benchmark. Primary hypothesis failed.** No claim of intent isolation, safety, device control, or clinical effectiveness. [Protocol](v180-protocol.md).

## Source, partitions, and verification

NEMAR [nm000465 v1.0.2](https://doi.org/10.82901/nemar.nm000465), CC0-1.0, Diesburg, Greenlee & Wessel [eLife](https://doi.org/10.7554/eLife.70270). Only good intracranial DBS LFP channels were used. The three previous participants (109,110,112; 530 trials) were recovered from verified v1.7 asset hashes, and three additional metadata-eligible participants (113,114,115; 522 trials) were included. Six files (835,687,164 bytes of signal payloads), whole asset SHA-256, channel map and trial/trigger alignment validated. All six selected participants passed the coverage criterion. 1,052 valid trials: 678 correct Go, 226 successful stop, 148 failed stop. 34+32 early labels, 25+23 tune events, 27+25 separate audit events and 87+82 suffix events in the two cohorts. First two thirds of each recording train; third is chronological early/tune/audit/test split. There are no actual independent dates. New cohort is distinct participants in the same study, not an independent acquisition domain. No other longitudinal dataset was rerun (recovered archive did not contain raw feature arrays). Compare only within common cohort/partitions; v1.7's post-stop anchor and different fitting protocol make its counts contextual, not a controlled method comparison.

## Common cue, fixed-time candidate test

One score per trial; the primary averages two independently trained 100-ms stage probabilities at Go+200 ms, subtracting the same event's pre-Go baseline. No test response time, stop timing, cue direction or label enters features or gating. Causal neural inputs do not prove intended command, as Go/Stop cues generate different activity. All 169 suffix events were eligible at the same fixed deadline; all responding events had reported button RT >=300 ms (100-ms buffer); successful stop had no reported press. This does NOT establish pre-muscle movement or lack of sensory response. Movement onset/EMG not recorded in this benchmark.

Candidate thresholds selected on tune (abstain if tune infeasible); audited scores separate. Each endpoint's errors <=1% and target recall >=10%, with independent exact one-sided binomial audit and multiplicity correction across nine methods, five endpoints and six participants (alpha = 0.05/270). Assuming independent Bernoulli trials, even zero errors require 856 negative events **per audited endpoint** at this alpha for a <=1% upper confidence bound; temporal dependence may invalidate nominal coverage, not make it stronger.

| Candidate | Reused Go recall | Reused all-event errors | New Go recall | New all-event errors |
|---|---:|---:|---:|---:|
| Pre-Go baseline-only | 15/51 | 13/87 | 24/50 | 19/82 |
| Stationary raw 200 ms | 21/51 | 6/87 | 32/50 | 21/82 |
| Stationary relative 200 ms | 7/51 | 1/87 | 29/50 | 21/82 |
| Dynamic raw 200 ms | 19/51 | 7/87 | 17/50 | 17/82 |
| Relative single [0,100) | 11/51 | 10/87 | 7/50 | 10/82 |
| Relative single [100,200) | 10/51 | 8/87 | 24/50 | 14/82 |
| Relative single [200,300) | 5/51 | 7/87 | 34/50 | 20/82 |
| Relative single [300,400) | 6/51 | 5/87 | 15/50 | 16/82 |
| **Dynamic relative 200 ms (primary)** | **4/51** | **3/87** | **17/50** | **14/82** |

Primary reused recall 7.84%, all-event errors 3.45% (1/23 successful-stop errors and 2/13 failed-stop); new recall 34%, all-event errors 17.07% (11/20 successful-stop errors and 3/12 failed-stop). On new participants negative-only error rate is 14/32 (43.75%). All independent gates fail (0/6 for primary, 0/6 for each comparator); gated recall zero. Tune feasible on 1/3 reused and 3/3 new, proving tune feasibility does not transfer reliably. Strict paired empirical improvement (joint endpoint budget and recall, no increased counts vs baseline) over stationary raw 0/6; versus stationary relative 1/6 (new participant 114, observed 6/21 targets with zero errors across 28 events; very small test count and independent gate FAILED). No audit release or fixed-risk claim, nor post-test winner selection.

## Equal-duration time windows and confounds

Participant-macro target/background AUC, relative one-window classifiers. Same complete 400-ms + 100-ms-buffer subset held constant for all four windows (reused 83/87 events: 49 Go, 23 success, 11 fail; new 81/82: 49 Go, 20 success, 12 fail).

| Go-relative 100 ms window | Reused all | Reused matched pre-button | New all | New matched pre-button |
|---|---:|---:|---:|---:|
| [0,100) | .594 | .596 | .449 | .442 |
| [100,200) | .586 | .576 | .524 | .523 |
| [200,300) | .399 | .388 | .561 | .572 |
| [300,400) | .485 | .468 | .406 | .405 |

No reproducible monotonic rise or stable optimal window across cohorts. Dynamic primary score AUC .612 reused versus .665 stationary raw; .481 new versus .483 stationary raw. The pre-Go control score AUC .531/.436. Go vs failed-stop (both responding) on equal 100-ms paired retrospective pre-button [-200,-100) and post-button [0,100) windows: reused .638/.423 (64 responder pairs), new .668/.661 (62 pairs). AUC does not establish whether the model exploits cue, effort, preparation, motor execution, or response-associated processes. Pre/post button model requires future response time and is not used for decoding. Supplementary exploratory independent phase classifier (added after primary evaluation; verified primary outputs unchanged): pre vs post AUC .541 reused, .576 new, limited phase separability. These are button-associated phase proxies, not measured muscle onset.

## Same stop cue, success vs failure

Corrected stop-relative 100-ms features, separate binary success/failed model; failed trials require >=100-ms buffer before recorded press after end of feature window. Success trials without press still may move. Unmatched macro AUC .431 reused/.506 new. Stratify by direction and 100-ms corrected SSD bin: 20 within-stratum positive/negative comparisons over two assessable reused participants, macro AUC .600; 13 over three new participants, macro AUC .583. These are pair comparisons, not independent trial counts. Raw TTL-corrected timing disagreement maximum .959 s across six. In strict <=50-ms agreement subset, only two matched pairs from one reused participant, no matched pairs on new participants. Therefore no adequate verification of robust suppression-specific evidence. Auditory stimulus/dynamics and movement confounds NOT eliminated; stop cue correction follows authors' behavioral SSD, not independently verified acoustic onset.

## Reproduction

Install requirements-research.txt. Private archived source manifest + locked alignment and full hash metadata; no raw EEG, trial-feature matrices, fitted weights or individual predictions published. Run:
```
python -m neuroimplant.temporal --root DATA_ROOT --source-manifest PRIVATE_SOURCE_MANIFEST --old-lock PRIVATE_V170_LOCK --lock NEW_PRIVATE_LOCK --cache PRIVATE_FEATURE_DIR --output RESULTS.json
```
Omit --source-manifest for reevaluation of existing locked cache. Use OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 in recorded environment. Primary outputs of initial and supplementary runs identical. Full source extraction and result replay and tests reported in archive. Local 136 tests discovered, 135 passed, one legacy H1 real-file reference test skipped (raw NWB not recovered); six new cases passed. Both v0.1 synthetic smoke tests independently run. No deployment.

## Next direction

v1.9.0: same-stimulus and pre-response intent evidence, controlled nuisance-stratified validation, independent verified cue and EMG/kinematic onset labels if available, cross-recording generalization, and explicit exposure requirements for rare stop outcomes. Prioritize reliable signal/ground truth over more complicated rejection. Keep 1% risk and nonzero recall constraints. No paper summary phase.
