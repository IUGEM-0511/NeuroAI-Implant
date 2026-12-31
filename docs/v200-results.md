# v2.0.0 — robust onset proxies and independent timing evidence

**Outcome: improved diagnostic label conservatism and affine-invariance, but dynamic-drift robustness, sufficient label coverage, and risk-constrained decoding were not demonstrated.** Offline research only. No physical device/control, clinical risk, subjective intent ground truth or chronic stability claims. Read [protocol](v200-protocol.md). The v1.9 suffix outcomes were previously seen; the reused EMG analysis is exploratory. Additional studies independently acquired but do not provide jointly recorded EMG, hand motion and ECoG with independently calibrated device delay.

## 1. Reused EMG label reliability
Verified pinned Kang et al. [nm000608 v1.0.5](https://doi.org/10.82901/nemar.nm000608), CC-BY-4.0, [paper](https://doi.org/10.1371/journal.pone.0191480). One 270.8-s 19-channel ECoG + one surface EMG record. All 1,339 fixed slots, five chronological partitions as v1.9. No ECoG information to label detectors. Same-file multiplexed ECoG/EMG and source sampling rate validate sample-axis representation, not latency of physical movement. No released manual onset or independently measured actual motion.

| Partition | v1.9 target slots | Demeaned fixed target slots | Three detector onset counts | Consensus onset clusters | Consensus target slots | Quiet | Active | Unknown | Known coverage |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Fit | 8 | 5 | 7/5/6 | 3 | 1 | 31 | 197 | 218 | 51.23% |
| Select | 1 | 1 | 2/2/2 | 0 | 0 | 13 | 67 | 142 | 36.04% |
| Tune | 0 | 0 | 1/1/1 | 0 | 0 | 8 | 5 | 134 | 8.84% |
| Audit | 0 | 0 | 2/1/1 | 0 | 0 | 19 | 9 | 119 | 19.05% |
| Test | 0 | 0 | 5/5/4 | 3 | 1 | 59 | 85 | 231 | 38.56% |

Six unambiguous agreement clusters (median uncertainty 50 ms in fit, 100 ms in test), two target slots satisfying the conservative deadline and prior quiet evidence. 495/1,339 known slots (36.97%). Agreement interval includes 50-ms quantization; not a confidence interval for physical onset. Coverage gate fails every partition, no neural model fitted. Later target coverage has not been reliably restored. Fixed and adaptive methods have different label definitions; counts are not sensitivity improvement or matched-label decoder comparison.

Synthetic split-constant gain factors .25,4,2,.5,8 and DC offset 100–500 uV preserve all 1,339 consensus slot labels and all six agreement intervals. This is invariance to the particular idealized within-split constant scaling/offset, not real-time drift compensation. Supplemental within-partition stress, prespecified after primary QC but before running stress; no change to primary labels or thresholds:

| Perturbation | Identical slots | Matched consensus onset starts (<=100 ms) | Test target slots |
|---|---:|---:|---:|
| Split-constant gain and DC | 1339/1339 (100%) | 6/6 | 1 |
| Linear gain 0.5 to 2 | 1182/1339 (88.27%) | 5/6 | 0 |
| Midpoint gain 1 to 4 | 1242/1339 (92.76%) | 5/6 | 0 |

Both dynamic stresses lost one consensus start and the sole test target. No actual new movement/signal truth generated. Drift within baseline history contaminates normalization.

## 2. Independent ECoG plus TTL and CyberGlove timing screen
Verified Taquet et al. [nm000531 v1.0.15](https://doi.org/10.82901/nemar.nm000531), CC-BY-4.0, [upstream ECoG+TTL](https://doi.org/10.6084/m9.figshare.22056560.v1), [glove](https://doi.org/10.6084/m9.figshare.22009292.v1), [paper](https://doi.org/10.1371/journal.pone.0283460). One participant, full 5,729,000 samples (5,729 s) of one ECoG and one TTL channel, 45,832,000-byte payload; four unstimulated-labelled glove tables separately verified, median spacing 11.111 ms. At TTL thresholds 0.4 and 0.5 V all 36 exported start and end markers within 1 ms of nearest threshold-crossing edge; 0.6 V has 34/36 starts and 33/36 ends within 2 ms, max 6 ms. Nearest-edge checks verify internal marker existence only (not unique mapping, external clock or motion onset). ECoG extrema fraction 14.13%, consistent with source clipping warning. Source notes 37 glove windows vs 36 TTL windows, no complete correspondence, no TTL on force tables, no stimulation condition per TTL window. Do not infer a mapping from signal correlation or file order. No neural fitting. This participant is a timing screen, not a decoding validation.

## 3. Independent measured motion proxy with sEEG
Verified Ottenhoff et al. [nm000479 v1.0.13](https://doi.org/10.82901/nemar.nm000479), CC-BY-4.0, [paper](https://doi.org/10.1016/j.celrep.2025.116328), [OSF](https://doi.org/10.17605/osf.io/e23v9). Two distinct smallest manifest signal files: sub-07 session 1 run 1 and sub-16 session 1 run 1. Not based on model performance or label counts. Two full verified neural recordings totaling 61,438,464 bytes, 260.5625 s; 110 good SEEG contacts across separate participants (never pool channels). Source markers and Leap Motion timestamps are relative to first EEG sample, source reports no EEG gaps. The actual LSL physical device offsets are not independently calibrated. Events are target/task markers, NOT hand movement onset. Only behavioral measured palm coordinate differences used to produce onset labels, fixed physical speed thresholds; require at least two differences per bin, no interpolation across gaps.

| Alignment check | sub-07 | sub-16 |
|---|---:|---:|
| Good SEEG contacts | 57 | 53 |
| neural duration (s) | 102.03125 | 158.53125 |
| markers | 63 | 295 |
| max absolute marker/sample time difference (ms) | 0.487125 | 0.485625 |
| effective Hz (release report) | 1023.9881 | 1024.0030 |
| trajectory samples, all finite xyz | 3582 | 11012 |
| median sample spacing (ms) | 15.796 | 13.296 |
| trajectory gap >100 ms | 1 (2.341 s) | 0 |
| outside neural interval | 0 | 0 |
| StartTime vs first sample difference | 0 | 0 |
| file-internal alignment gate | pass | pass |

Task ranges 57.925 s and 146.944 s respectively; remaining recording is not classified. Label coverage before model fitting:

| Subject/phase | Target | Quiet | Active | Unknown | Known coverage |
|---|---:|---:|---:|---:|---:|
| 07 Fit | 0 | 18 | 19 | 75 | 33.04% |
| 07 Select | 0 | 3 | 0 | 37 | 7.50% |
| 07 Tune | 0 | 3 | 0 | 37 | 7.50% |
| 07 Audit | 0 | 3 | 9 | 28 | 30.00% |
| 07 Test | 0 | 7 | 24 | 9 | 77.50% |
| 16 Fit | 12 | 30 | 121 | 128 | 56.01% |
| 16 Select | 5 | 12 | 49 | 41 | 61.68% |
| 16 Tune | 7 | 24 | 50 | 26 | 75.70% |
| 16 Audit | 7 | 12 | 43 | 45 | 57.94% |
| 16 Test | 5 | 21 | 52 | 29 | 72.90% |

sub-07: 1 agreement cluster, 0 covered targets; 86/272 known. sub-16: 39 agreement clusters, 36 covered target slots, median agreement spans 50–100 ms by segment, 450/719 known. Fit and audit known coverage fail 60% criterion for sub-16; zero targets in sub-07. 0/2 pass complete coverage, no trained model, no wrong-command or recall estimate. This is promising movement-associated proxy coverage, not actual exact onset truth, conscious intent, long-term control, or independent risk verification. We did not weaken the quality gate after seeing data.

## 4. Risk and recall
Keep 1% error constraint and 10% useful recall. No fitted/released policies in current datasets; risk and recall undefined, not zero. Predeclared nominal one-sided exact binomial multiplicity alpha=.05/6 for EMG and .05/(2*6) for two sEEG runs, requiring at least 477 and 546 independent zero-error exposures per risk endpoint respectively. EMG audit only 147 slots and no reliable target, sEEG audit 40/107 slots with only 0/7 known targets; insufficient even ignoring temporal correlation and label uncertainty. Unknown slots retained in risk denominator as conservative wrong commands if issued, excluded only from learning. No claim of actual motion risk from these proxy labels. Prior stop task not rerun; v1.9 conclusions unchanged.

## 5. Reproducibility
From project root, verified cached raw (download pinned manifests and exact admitted files, not included here). All source files checked against manifest; label locks and aggregate results replay byte-identical. Initial protocol snapshots and outputs preserved; metadata extension and supplementary stress did not alter primary labels or results.
```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.onset_quality --root data/nm000608-v190 --source-lock benchmarks/emg-v190-final-lock.json --lock benchmarks/emg-v200-lock.json --output results/v200-emg.json
python -m neuroimplant.motion_alignment --ttl-root data/nm000531-v200 --leap-root data/nm000479-v200 --lock benchmarks/motion-v200-lock.json --output results/v200-motion.json
python -m neuroimplant.onset_stress --root data/nm000608-v190 --source-lock benchmarks/emg-v190-final-lock.json --output results/v200-stress.json
python -m unittest discover -s tests -v
```
Nine added unit tests cover causal normalizer, affine invariance, ambiguity, uncertainty, coverage, pessimistic unknown risk, measured intervals/gaps, rearm, and deterministic dataset selection. Existing optional NWB test unavailable. Legacy offline smoke at prefixes 0 and 100. Private archive holds locks, source manifests, results and hash seals; no raw signals, per-event neural predictions, fitted model weights or participant-level identifiable data published.

Next v2.1.0: pre-specified within-recording drift-change detection and onset label recovery with replicated motion sensor evidence, prospective annotation validation, and improved class coverage without relaxing risk/recall gates; extend metadata-selected sEEG runs, compare annotation reliability and advance model fitting only on independently supported labels. Continue research; not a paper summary.
