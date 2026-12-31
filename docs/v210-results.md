# v2.1.0 — guarded sensor drift and multimodal label evidence

**Core result: guarded normalization is rejected for severe coverage collapse.** Redundant tracking restores a small number of labels but fails the existing prefitting gate on every invasive run. No decoder is fitted or released, no risk or recall improvement is claimed. Offline research only, no physical or clinical interface. [Frozen protocol](v210-protocol.md).

## Reused invasive ECoG/EMG: drift detection and baseline protection
Verified Kang et al. [nm000608 v1.0.5](https://doi.org/10.82901/nemar.nm000608), CC-BY-4.0, same 270.8 s record and locked v2.0 chronological splits. Prior results known: exploratory repeat, not new independent patient. Protected baseline initialized from warmup and updated only after ten successive quiet candidate bins, no updates during suspected warnings or elevated ratios (enforced by tests). Abrupt/gradual/sustained mismatch flags are amplitude evidence, not actual gain truth. No reset across suspected contractions or persistent shifts, warnings and cooldown unknown.

| Partition | Rolling targets | Rolling known / slots | Guarded targets | Guarded known / slots |
|---|---:|---:|---:|---:|
| Fit | 1 | 229/447 | 0 | 21/447 |
| Selection | 0 | 80/222 | 0 | 0/222 |
| Tune | 0 | 13/147 | 0 | 5/147 |
| Audit | 0 | 28/147 | 0 | 0/147 |
| Test | 1 | 145/376 | 0 | 0/376 |
| Total | 2 | 495/1339 (36.97%) | 0 | 26/1339 (1.94%) |

Exact rolling v2.0 labels/onset intervals/features-of-labels unchanged. Guarded central detector has 21 baseline updates total and zero updates above low ratio or with warnings; protection is real but overly strict. Three-way agreement clusters 6 -> 1, covered target slots 2 -> 0. Both fail complete coverage gate; no ECoG training performed.

| Synthetic perturbation of measured signal | Rolling total agreement | Guarded total agreement | Rolling identical known labels | Guarded identical known labels |
|---|---:|---:|---:|---:|
| Constant split gain and offset | 1339/1339 | 1339/1339 | 495 | 26 |
| Linear gain ramp | 1182/1339 (88.27%) | 1313/1339 (98.06%) | 472 | 0 |
| 4x gain step | 1242/1339 (92.76%) | 1327/1339 (99.10%) | 455 | 17 |

Both methods maintain affine invariance. Guarded ramp returns zero common known slots; high overall agreement is dominated by abstention, not quality. Step produces one new target where baseline had none, so apparent preservation is also not onset truth. Rolling loses its sole test target under both dynamic stress cases; guarded has no clean target in any partition. No improvement.

Known synthetic envelope: three 750ms fivefold bursts at 15/30/45s on smooth rest, with separately specified gain trajectories. Unperturbed and ramp cases match 3/3 true simulated bursts at 250ms tolerance (no warnings near true bursts); step case at 25s gives two proposals, only 1/3 true burst matches, first abrupt warning 0.8s after step, 60% abrupt-warning fraction within next 3s, 73.33% any-warning fraction. 66.67% of true-burst neighborhoods subsequently flagged in step case; prolonged baseline mismatch suppresses valid evidence. Slow ramp is accommodated without explicit abrupt/gradual flags in this simple envelope, not proof of real physiological identification. Single-channel amplitude changes cannot identify gain vs real tonic activity.

## Same-record EMG and measured glove movement, auxiliary non-invasive cross-validation
Atzori et al. [nm001298 v1.0.2](https://doi.org/10.82901/nemar.nm001298), CC0-1.0, [Dryad](https://doi.org/10.5061/dryad.1k84r), [paper](https://doi.org/10.1038/sdata.2014.53). NinaPro DB1 exercise A, three smallest distinct BDFs by metadata (s02, s03, s10); 302,000 samples at 100Hz, 3,020 s (50 min 20 s), 10 already RMS-rectified EMG channels and 22 glove sensor channels per subject. Full BDF asset hashes, strict 24-bit record parsing, source physical quantization, 720 events, sample-grid checks (<1e-6 ms rounding discrepancy). Internal shared sample axis is not independent hardware latency ground truth; source envelope processing's RMS window not published. Fit-only robust scaling, independently derived EMG and glove onset proxies without cue labels or cross-sensor adaptation. Glove-derived speed may miss isometric contraction; EMG can lead or lag observed motion. Compare unique mutual nearest matches at three tolerances, not ground-truth accuracy or subjective intent.

| Method | EMG candidates | Glove candidates | Matches <=100 ms | <=250 ms | <=500 ms | EMG unmatched at 500 ms | Glove unmatched at 500 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rolling | 197 | 200 | 75 | 96 | 110 | 87 | 90 |
| Guarded | 18 | 200 | 15 | 16 | 16 | 2 | 184 |

| Subject | Rolling matches / EMG / glove at 500ms | Rolling median EMG minus glove (ms) | Guarded matches / EMG / glove | Guarded median signed (ms) |
|---|---:|---:|---:|---:|
| s02 | 37/67/63 | -50 | 5/6/63 | -50 |
| s03 | 37/63/66 | -50 | 10/11/66 | -50 |
| s10 | 36/67/71 | +75 | 1/1/71 | -50 |

Fixed grid 15,051 slots: rolling 8,689 both-known and 7,171 same-known (28 same target); guarded 180 both-known and 174 same-known (8 same target). Conditional same-known agreement increases 82.53% -> 96.67% at cost of overwhelming missing coverage; not an increase in reliable event detection. Glove gates pass 3/3, rolling envelope gates 2/3, guarded 0/3. No neural model in non-invasive data; these subjects are not invasive validation. Do not pool per-subject physiology or interpret matches as true precision/recall. Refined cue labels not used.

## Expanded independent sEEG + Leap Motion: conservative redundant joint evidence
Ottenhoff et al. [nm000479 v1.0.13](https://doi.org/10.82901/nemar.nm000479), CC-BY-4.0, [paper](https://doi.org/10.1016/j.celrep.2025.116328). Same prior 2 and four distinct new participants selected as next smallest full files, not using output labels. Four new recordings total 227,285,760 bytes, 716.125s, 318 good SEEG channels (not pooled); six total 976.6875 s. All verified full payloads and hand trajectories, all six file-internal timing gates pass (max marker/sample discrepancy 0.48844ms). Source-synchronized LSL time axis not exact hardware delay. Gaps >100ms excluded; no interpolation. Redundant joint groups share a single optical instrument; cannot claim independent sensor modalities. Three-detector agreement and same per-partition target/quiet/active criteria retained.

| Subject | Cohort | Good contacts | Slots | Palm known | Merged known | Palm target | Merged target | Merged test target | Complete coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 07 | reused | 57 | 272 | 86 | 88 | 0 | 0 | 0 | fail |
| 16 | reused | 53 | 719 | 450 | 450 | 36 | 36 | 5 | fail |
| 01 | new | 111 | 232 | 108 | 110 | 6 | 6 | 1 | fail |
| 13 | new | 63 | 924 | 488 | 491 | 24 | 25 | 4 | fail |
| 05 | new | 57 | 1145 | 627 | 628 | 30 | 30 | 5 | fail |
| 06 | new | 87 | 798 | 72 | 76 | 0 | 0 | 0 | fail |
| Total | separate descriptive slots | — | 4090 | 1831 | 1843 | 96 | 97 | 15 | 0/6 |

Reused two palm locks reproduce v2.0 exactly. New-only coverage 1,295/3,099 -> 1,305/3,099, 60 -> 61 target slots. All six: 12 unknown slots recovered (6 quiet, 5 active, 1 target in sub-13 fit), zero previously known slots demoted, 75 baseline target intervals jointly supported by both redundant groups (29+5+19+22=75). Test targets remain 15 (10 new, 5 reused); no evidence of test target restoration. Best minimum per-partition coverage 56.01% (reused sub-16); new participant 05 minimum 44.44%, 13 minimum 41.40%; no full gate. Hand movement labels have no manual truth, no simultaneously measured EMG in this dataset. Same task/participants are not independent days. Metadata size selection may favor shorter data; outcomes cannot be generalized to all 18 participants.

## Risk and useful recall
Prespecified 1% erroneous-command budget and >=10% target recall retained, same 60% per-partition known coverage and class counts. No invasive model fits, no candidate actually evaluated on audit or test; error and recall unavailable, not zero. Even if no errors had been observed, .05/(6 runs * 2 methods * 6 endpoints) needs at least 724 independent zero-error observations per risk endpoint. Actual audit 34–171 slots/run (including unknown), known target counts 0–8. Serial dependence can invalidate nominal binomial coverage; labels themselves are uncertain. No safety, intent specificity, cross-date or longitudinal improvement established. No prior longitudinal datasets rerun.

## Reproduce
Run against pinned cached payloads (separate private archive lists assets/manifest hashes). From repo root:
```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.drift_labels --root data/nm000608-v190 --source-lock benchmarks/emg-v190-final-lock.json --lock benchmarks/emg-v210-lock.json --output results/v210-emg.json
python -m neuroimplant.multimodal_labels --root data/nm001298-v210 --lock benchmarks/multimodal-v210-lock.json --output results/v210-multimodal.json
python -m neuroimplant.redundant_motion --root data/nm000479-v200 --prior-lock benchmarks/motion-v200-lock.json --lock benchmarks/motion-v210-lock.json --output results/v210-motion.json
python -m unittest discover -s tests -v
```
12 new unit tests cover causal reference, holdoff, synthetic alarms, affine invariance, pessimistic unknowns, BDF reading, separate sensors, mutual onset matching, gap/outlier handling, label merge and uncertainty. Aggregate results and locks byte-identical on repeat. Private archive contains results, source manifests, locks and code seals; no raw human signals or recorded neural predictions/model weights published.

Next v2.2.0: recover useful labels without amplitude-only lockout; validate candidate baselines against independently measured sensor correspondence, distinguish slow gain vs physical prolonged activity using controlled synthetic and external reference evidence, improve verified onset label coverage without weakening gate, continue independently selected invasive records. Do not summarize research as a finished paper.
