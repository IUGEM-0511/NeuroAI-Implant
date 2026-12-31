# v0.9.0: risk uncertainty and adaptive calibration — empirical failure, statistical finding
Research-only retrospective offline outputs. This version completed the frozen benchmark, **not** the primary recall-without-increased-risk hypothesis or a safety validation. The objective was to study calibration, not increase model capacity. Code MIT; external data separately licensed. All raw inputs and detailed per-participant archives remain private.
## Frozen result (primary 1% empirical budget)
Macro rates weight people equally, or corruption exposures equally. Counts are pooled; the repeat exposures are not independent trials.

| Exposure | Correct targets / targets | Error events / events | Macro event recall | Macro error |
|--|--:|--:|--:|--:|
| Mosaic development, selected | — | — | 5.56% | 0.121% |
| Mosaic previously scored test blocks | 3 / 56 | 1 / 659 | 6.25% | 0.175% |
| AJILE12 repeat two held-out dates | 4 / 32 | 0 / 111 | 12.50% | 0% observed |
| Miller new imagery-task test | 0 / 22 | 0 / 93 | 0% | 0% observed |
| Miller separate actual-movement run (all defined non-command) | n/a | 0 / 363 | n/a | 0% observed |
| Mosaic 81 synthetic failure exposures | 101 / 1512 | 1015 / 17793 | 7.79% | 6.56% |

Selected plain class-risk logistic fixed3, **alignment=0, quality=false, dynamic=false**. Matched global threshold comparator identical on development/test at 1%. No candidate improved the development recall with no additional error under the frozen guard. The previously reported v0.8 Mosaic 19.44% / 0.765% and AJILE 15.625% / 0.893% used a different model and larger threshold tuning fold; comparison is contextual only, not matched causal attribution. The three Mosaic test people were used in prior versions; blocks are not validated across dates. AJILE's already evaluated dates are a repeat longitudinal validation, not independent confirmation.
## Ablations (macro recall / any-error event rate)
| Policy | Mosaic clean | AJILE date shift | Mosaic synthetic faults |
|--|--:|--:|--:|
| Selected class risk | 6.25% / 0.175% | 12.50% / 0% | 7.79% / 6.56% |
| Unsupervised EMA alignment .5 | 0% / 0% | 12.50% / 0.893% | 0% / 0% |
| Quality weighting | 0% / 0% | 12.50% / 0% | 0% / 0% |
| Dynamic stricter degraded budget | 0% / 0% | 0% / 0% | 0% / 0% |

Ablation zeros are not robustness improvements: target recall collapsed. On AJILE, alignment reduced active ECE from 10.01% to 8.97%, yet introduced one erroneous rest event; lower probabilistic calibration error does not imply lower command risk. Quality weighting tracks feature quality, not confirmed electrode health. Faulted inputs are simulated binned-count corruption, not actual implant failure. Primary policy exceeded 1% in fault conditions; quality-free main policy was frozen on clean development. The four risk budgets .5/1/2/5% produced the same selected empirical test results on all three datasets, reflecting small disjoint threshold-tuning samples and coarse score grid. The relative 80% recall floor was met by the selected policy in all eight test participants on tune, but vacuous in five whose reference tune recall was zero; audit/target recall is not guaranteed.
## Audit, uncertainty and impossible certification
Probability fit, threshold tune, and audit contain disjoint complete trials. One-sided exact binomial upper bound with Bonferroni correction over overlapping risk endpoints. All eight test-person audit gates failed at all four budgets, even though the selected policy observed zero erroneous events on every audit. Strict gate therefore rejects everything: no recall, no observed errors, NOT evidence of usable safe control.

| Test cohort | Per-person audit events | All-event 95% family UCB (range) | Background audit limitation |
|--|--:|--:|--|
| Mosaic | 46–48 | 9.49–9.88% | Rest 1 event/person; family UCB 99.17% |
| AJILE repeat dates | 14 | 28.96% | Inactive 2 events/person; UCB 90.87% |
| Miller imagery | 8–9 | 40.05–43.77% | Tongue imagery 2–3 events/person; UCB 78.46–90% |

For 0 errors in n independent Bernoulli events, one-sided 95% upper bound is 1 - .05^(1/n). At 1% target require 299 events for a single endpoint, or 477 for each 1% endpoint in a six-endpoint family (including direction); at 0.5% with eight endpoints, require 1013. These are planning lower bounds, not acquisition recommendations or clinical limits. Repeated mixed, correlated behavior and distribution shift can break IID/exchangeability; no statistical transfer guarantee to an unverified new date. Direction endpoint in binary ECoG tasks is structurally uninformative (no second direction); retained as conservative common protocol, not evidence of direction decoding. Missing endpoints yield UCB=1. The audit is a gate only and did not pick the model.
## New independent source: clearly cued imagery and executed movements
Kai J. Miller, *A library of human electrocorticographic data and analyses*, Nature Human Behaviour 3, 1225–1235 (2019), doi:10.1038/s41562-019-0678-3. NEMAR nm000352 v1.0.2, doi:10.82901/nemar.nm000352, CC BY-SA 4.0. Original SDR https://purl.stanford.edu/zk881ps0522. Original study participants consented under University of Washington IRB #12193; data were de-identified. For publication consult source acknowledgement/ethics instructions. 38 pinned public asset checksums, including 6 complete BrainVision EEG binaries verified by SHA256. Three new subjects, 6 task recordings, 726 labelled segments and 7,260 disjoint 200ms feature windows. Hand imagery is the *defined* experimental command, not observed volitional consent; tongue imagery and blank screen rest are distinct negatives. 180 imagery source events, 90 calibration, 93 held-out imagery events; 363 other-task events. The frozen threshold was reject-all on all three: no useful recognition including 22 target events. Actual movement holdout is thus a trivial zero-error result. The metadata does not establish dates, spontaneous intent, cognitive/sleep stages or actual movement absence during imagery. Non-target actual movement classes had no calibration support and are not certified. This is an external cue-task study, not longitudinal confirmation.
Other candidates investigated: BRAVO nm001003 v1.1.8 public multimodal attempted speech data but no verified session/date partition for our target question; Stolk nm000369 v1.0.2 has motor imagery but we did not establish the trialinfo coding and dates. Neither was used for numbers. More precisely labelled longitudinal intentional BCI recordings are still needed.
## Reproduction
Install pinned requirements. Existing Mosaic and AJILE preparations are described in v050/v080 documents. Download/verify only published Miller pinned assets with the preparer (about 492 MB of signals).
```sh
pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest discover -s tests -v
python -m neuroimplant.miller_prepare --download --raw data/nm000352-v090/raw --output data/nm000352-v090/prepared
python -m neuroimplant.calibration develop --mosaic data/mosaic-v050/prepared/manifest.json --output results/v090-selection.json
python -m neuroimplant.calibration final --mosaic data/mosaic-v050/prepared/manifest.json --aux data/nm000358-v080/prepared/manifest.json --miller data/nm000352-v090/prepared/manifest.json --selection results/v090-selection.json --selection-sha "$(sha256sum results/v090-selection.json | cut -d' ' -f1)" --output results/v090-final.json
```
65 local tests passed; both synthetic smoke experiments completed. Miller rebuild manifest, development selection and full final replay were byte-identical. First selection SHA256 `632813bc9d8d9398700c0aa8358504db551e374b3d501c748c1ec781fdfc7895`, first final SHA256 `37df12c5a2c99d57df66dd6b72d0e71fdee52e2ee17ca70ecf66805b8aea8f33`. Detailed derived outcomes/participant audits and logs retained in the private archive. No raw data or trained weights in GitHub.
## Next
Move from ad hoc tuning to exact sample-size/power planning and predeclared large calibration cohorts; evaluate a reduced endpoint family with an explicit hierarchical risk objective, retain full background diagnostics, explore sequential confidence-aware adaptation only under verified assumptions, and use new longitudinal subjects/dates. Compare calibrated thresholds to frozen matched source decoder, with nontrivial positive-recall and burden constraints; reject-all must never satisfy the primary research goal. No clinical deployment.
