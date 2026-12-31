# v0.8.0 — nuisance separation and layered event risk
Research-only retrospective labels; no medical device, control output, clinical safety or subjective-intent claim.

## Findings and frozen method
Source-standardized negative class centroids define a nuisance subspace. The residual representation subtracts 0 or 80% of the projection; separate target-vs-specific-negative binary heads and negative-state classification are fused with a target head and conditional direction model. This is a linear, source-supervised separation, not proof of physiological disentanglement. Quality-aware clipping/feature weighting and causal drift score penalization are separate ablations. The risk calibrator uses labelled trial/window counts, per-negative-category error caps, and direction-specific thresholds on a finite calibration-quantile grid. Actual test category is never used in inference. The old comparator uses exactly v0.7 joint thresholds, and is not subject to the additional negative-class constraints. The global new-model ablation uses a single exact v0.7 joint threshold, so comparisons also reflect the different threshold search granularity. Drift is a rolling standardized mean heuristic, not an estimate of probability of error; no drift label or test-date parameter fitting.

See [protocol](v080-protocol.md). 16 candidate configurations, same previously evaluated Mosaic development subjects and earlier-block splits. No candidate passed the strict no-increased-risk/recall gate versus v0.7 fixed3 joint. Six passed absolute development caps. Freeze the best recall among these: residual 0.8, fixed3, quality on, drift off, per-class/direction risk rule. Development event recall/error 25.69%/0.181%, vs v0.7 fixed3 49.31%/3.156%; no observed class-negative errors on development (only 24 labelled rest windows). Selection SHA256:
`b87c3e0440dbe626247996cbdd0a12b94aa8ae9ad4964e4c87843e0f459dc0b4`.

## Reused Mosaic — 1% calibration budget
Three previously evaluated participants, 8,136 scored windows/118 targets and 659 trials/56 targets. Subject macro rates, pooled counts separately. These are not new independent participants.

| Policy | Window recall % | Window error % | Event recall % | Any-error event % |
|---|---:|---:|---:|---:|
| v0.7 hard-negative single | 16.78 | 0.02455 | 27.78 | 0.1745 |
| v0.7 hard-negative fixed3 | 26.43 | 0.0455 | 33.33 | 0.4161 |
| v0.7 quality single | 3.30 | 0.0418 | 6.94 | 0.3623 |
| v0.8 selected | 15.74 | 0.1278 | 19.44 | 0.7651 |
| v0.8 global-threshold ablation | 16.48 | 0.0448 | 18.75 | 0.3472 |
| v0.8 no projection | 22.40 | 0.1287 | 25.69 | 1.1105 |
| v0.8 no quality | 22.86 | 0.0873 | 29.17 | 0.6576 |
| v0.8 drift protection | 10.74 | 0.0314 | 15.28 | 0.2415 |
| v0.8 single window | 10.25 | 0.0700 | 15.97 | 0.6443 |

Selected 10 correct target trials, 5 trials with any error (can overlap); 17 correct / 11 wrong windows. Rest (30 windows / 14 trials) 0 false outputs; delay 6 wrong windows, 3 affected trials; other 2 wrong windows, 1 affected trial. Class-event macro error rest 0%, delay 0.470%, other 0.195%. Zero outputs during rest is not reliable state recognition: true-row/predicted-column state confusion rest/delay/other/target `[[0,28,2,0],[2,6548,204,2],[0,321,911,0],[0,41,62,15]]`. Selected candidate stayed below absolute macro caps but did not beat v0.7 fixed3, and the rare target and rest state separation remains poor.

## Simulated electrode corruption — 81 cases, no retraining
Artificial binned-count feature loss/noise/mixed failure, not physical observed electrode failure.

| Policy | Event recall % | Any-error event % |
|---|---:|---:|
| v0.7 fixed3 | 17.80 | 12.5438 |
| v0.7 quality single | 2.98 | 0.3295 |
| v0.8 selected quality | 4.66 | 1.7008 |
| v0.8 without quality | 20.81 | 16.0748 |
| v0.8 global threshold | 5.32 | 0.6586 |
| v0.8 without projection | 6.38 | 0.5882 |
| v0.8 with drift protection | 1.57 | 0.2048 |

Quality reduces selected-family fault errors (16.07% without to 1.70% with), but lowers recall and still exceeds 1% event cap. With drift penalty the tested ablation reduces errors further at large recall cost. Because thresholds are recalibrated separately, the comparisons are end-to-end operating point results, not causal isolation of individual components. No proof of superior safe decoding.

## Independently added human ECoG auxiliary cohort
[AJILE12 paper](https://doi.org/10.1038/s41597-022-01280-y), [NEMAR nm000358](https://doi.org/10.82901/nemar.nm000358) v1.0.2, [DANDI 000055](https://dandiarchive.org/dandiset/000055), CC BY 4.0. Two previously unused subjects in the same dataset family, six dates: each earlier day source fit, second day disjoint calibration, third withheld test. 330 two-second clips, all finite; 138,096,000 verified signal-range bytes, 80/96 source-day good ECoG channels. Full daily recordings not downloaded or verified. Four visual behavior classes: Sleep/rest, Inactive, ordinary Talk/TV/Computer/phone with no nearby annotated reach, and annotated wrist reach. The first two are distinct coarse labels, not proof of clinical sleep/awake states; ordinary activity is not a cognitive ground truth or proof of motion-free state. No preparation or direction labels; direction stage not available. Positive final windows +0.2–0.8s after reach onset. No continuous operation claims.

111 held-out labelled events, 32 target and 79 negative, 333 scored windows. Equal-person/date macro %, counts pooled separately. Day 2 risk calibration has only 28/27 clips, so one error exceeds 1% overall empirical cap. Results are small-sample and no statistical confirmation or natural prevalence estimate.

| Policy | Window recall % | Window error % | Event recall % | Any-error event % |
|---|---:|---:|---:|---:|
| v0.7 single | 5.21 | 0.303 | 6.25 | 0.909 |
| v0.7 fixed3 | 9.375 | 0 | 9.375 | 0 |
| v0.7 quality single | 3.125 | 0.303 | 6.25 | 0.909 |
| v0.8 selected | 11.458 | 0.298 | 15.625 | 0.893 |
| v0.8 global | 11.458 | 0.298 | 15.625 | 0.893 |
| v0.8 no residual | 10.417 | 0.298 | 12.5 | 0.893 |
| v0.8 no quality | 11.458 | 0.298 | 15.625 | 0.893 |
| v0.8 drift protection | 7.292 | 0 | 9.375 | 0 |
| v0.8 single | 6.25 | 0.303 | 9.375 | 0.909 |

Selected 5/32 target events vs baseline 3/32, 1 erroneous event (Sleep/rest); no observed ordinary/Inactive errors. Sleep/rest class-event error 3.125% macro (one of 32 rest clips pooled), violates 1% class budget. The primary external guard fails despite improvement in recall. The drift protection ablation recognizes 3/32, no observed errors, same event recall as baseline, not superiority. The two held-out days' heuristic drift flags occur on 11.90%/72.73% of scored windows versus probability-calibration 95th percentile. This indicates shifted feature distribution; not proof of drift etiology or calibrated risk prediction. Selected state confusion rows/cols Sleep/rest, ordinary, Inactive, target:
`[[39,7,21,29],[34,4,30,28],[27,1,10,7],[13,1,18,64]]`.
Only 4/96 ordinary windows correctly identify that class; 10/45 Inactive, 39/96 rest, 64/96 target. Rejecting a command is not the same as recognizing background state correctly. Rest class remains weak. No quality benefit on these clean sampled days at this operating point, no electrode fault test on ECoG spectral features.

## Reproduction and scope
Python 3.12 pinned dependencies, one thread as before. Mosaic preparation see v0.5 report; [public external metadata/range lock](../benchmarks/ajile-v080-lock.json).

```bash
python -m pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.ecog_states
python -m neuroimplant.hierarchical develop
sha256sum results/v080-selection.json
python -m neuroimplant.hierarchical final \
  --expected-sha b87c3e0440dbe626247996cbdd0a12b94aa8ae9ad4964e4c87843e0f459dc0b4 \
  --external data/nm000358-v080/prepared/manifest.json
python -m unittest discover -s tests -v
```

Expected final SHA256 `0daeab9cfeeb9e15ea4b3bd034409250df52469f7d117f59adca82311c2414c7`. 57 local tests passed, including class-specific event error caps, direction thresholds and ties, residual projection, causal drift resets, and disjoint auxiliary calibration. Synthetic smoke passed. Individual derived output archives retained privately; no raw signal or trained weights published.
## Next priorities
Improve continuous background-state separation using appropriately annotated awake idle, cognitive tasks and intended versus ordinary movement; calibrate with larger disjoint negative exposure and report uncertainty; study adaptive rejection with recall floors and separate signal-quality and distribution-shift effects. Keep frozen external tests distinct from development. No conclusion of clinical safe control or end of algorithm program.
