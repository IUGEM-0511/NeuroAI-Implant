# v1.7.0 — sparse inhibition evidence and discriminant feature space

**Completed retrospective benchmark; primary no-increased-risk hypothesis failed. Continue algorithm development.** Fixed 1% event-level budget per endpoint, 10% minimum recall, independently held-out, multiplicity-adjusted audit. No clinical use. The primary was fixed as the regularized multiclass pairwise Fisher projection plus a bounded signed-distance soft score (`multi_soft`). See [protocol](v170-protocol.md). Comparators include no geometry correction, raw feature space, same-rank PCA, binary Fisher, unshrunk centroids, fixed centers, full/4/8-label personalization and v1.5/v1.6. The primary does **not** add a stricter hard rejection mask.

## Reused longitudinal benchmark (development evidence)

Matched 30 date/session suffixes, 14 participant/task instances, 1,200 test events (419 targets); early/tune/audit events 347/479/367. These same historical suffixes have been repeatedly used across versions; do not call them new independent confirmation.

| Candidate | Target recall | All-event erroneous events | Independent releases | Prototype target/background AUC (date macro) |
|---|---:|---:|---:|---:|
| v1.5 full | 71/419 | 61/1200 | 0/30 | — |
| v1.6 margin | 34/419 | 33/1200 | 0/30 | — |
| Frozen source score only | 85/419 | 83/1200 | 0/30 | — |
| Raw + soft correction | 88/419 | 97/1200 | 0/30 | 0.572 |
| Same-rank PCA | 93/419 | 92/1200 | 0/30 | 0.664 |
| Binary Fisher | 97/419 | 87/1200 | 0/30 | 0.678 |
| Multiclass, no centroid shrinkage | 94/419 | 86/1200 | 0/30 | 0.684 |
| Multiclass, fixed centers | 93/419 | 79/1200 | 0/30 | 0.668 |
| Multiclass regularized + adaptation (**primary**) | 94/419 (22.43%) | 85/1200 (7.08%) | 0/30 | 0.660 |
| Primary + hard margin | 56/419 | 66/1200 | 0/30 | 0.660 |
| Primary + target region | 86/419 | 81/1200 | 0/30 | 0.660 |
| Primary, up to 4 labels | 93/419 | 81/1200 | 0/30 | 0.653 |
| Primary, up to 8 labels | 96/419 | 85/1200 | 0/30 | 0.643 |

Candidate outputs use tune-selected thresholds, including abstention when tune risk/recall infeasible; not audited outputs. All-event errors include wrong commands on non-target phases of target events; negative-event-only primary 63/781 (8.07%). 13/30 tune-feasible, but independent risk and complete evidence gates each 0/30. Strict paired risk-constrained improvement over raw, frozen score, v1.5 and v1.6: 0/30 in each. Audited/gated recall zero. No retrospective selection of best ablation.

- Pairwise phase distance AUC (not the final decision score AUC) improves from raw 0.572 to 0.660 overall, gains on 17/30 suffixes; however same-rank PCA (0.664), binary Fisher (0.678), unshrunk multiclass (0.684) do not support superiority of shrinkage or supervised multiclass projection. Actual command-score date-macro AUC 0.694 primary versus 0.704 raw and 0.700 frozen score. Two AUC definitions intentionally distinguished.
- Among eight folds where raw and primary both have all radii, target phases with overlap fall from 145/147 to 135/147, background overlap rises 117/133 to 126/133. Thus no general reduction of region overlap; missing radius is not proof of separability. Phase counts depend within events.
- Shrinkage n/(n+4) and joint covariance are descriptive regularization; four pseudo-observations is a fixed research choice, not a measured prior or statistical guarantee. Primary uses all 347 early labels, separated fit and verifier; small-budget ablations use up to 4/8 labels, neither dominates. Fixed centers have fewer empirical errors than primary.

## Reused cued Go/No-Go auxiliary

Two participant/file-order suffixes, 110 test epochs (75 Go, 35 No-Go). Raw prototype AUC 0.872, same-rank PCA 0.854, multiclass 0.946. Primary Go recall 75/75, No-Go errors 18/35, vs v1.6 56/75 and 14/35. All target and background phases overlap in both raw and primary common-complete subset. 0/2 independent releases; these are not longitudinal dates.

## Reused STN stop task (nm000424)

Five participant/file-order suffixes, 91 test events (76 Go, 10 stop-without-press and 5 stop-with-subsequent-press condition proxies). Primary 30/76 Go recall, 3/10 and 2/5 errors, 5/91 all-event errors (v1.6 rejected all). Prototype AUC raw 0.549, PCA 0.643, primary 0.548. Success-vs-failed proxy pair AUC 0.250 in only 2 assessable folds. No common-complete support, 0/5 releases. No true trial correctness claim for this dataset.

## New independent auxiliary: explicit successful/failed inhibition outcomes

[NEMAR nm000465 v1.0.2](https://doi.org/10.82901/nemar.nm000465), CC0-1.0; Diesburg et al. [paper](https://doi.org/10.7554/eLife.70270), [behavioural source](https://doi.org/10.5061/dryad.gf1vhhmq0). Three distinct ordinary 2 kHz invasive STN/thalamic recordings selected by metadata (not decoder performance). Whole file SHA-256 verified (~367 MB). Only good intracranial DBS channels; no trigger or subgaleal channels used for features. 576 behavioral trials, 256 TTL pulses per recording; 530 valid aligned trials (340 correct Go, 120 successful stop, 70 failed stop) after explicit response and boundary rules. Relative Go alignment median absolute difference <0.25 ms, maximum <14 ms. Raw stop TTL versus authors' behavioral SSD-corrected anchor differed by as much as 0.959 s; correction follows author methods, **not independent verification of acoustic cue timing**. Go matched to fixed first-third pseudo-delay (250, 0, and 425 ms; zero delay in one participant is an additional cue-alignment limitation). 4 post-anchor 200 ms windows, may contain response or feedback. The three trials-order thirds are artificial partitions within recordings, **not independent dates**. These distinct task outcomes are not subjective control intent; generalization to chronic intracortical BCI unproven.

Held-out 87 events: 51 Go, 23 successful stop, 13 failed stop; 34 early, 25 tune, 27 audit.

| Candidate | Go recall | Successful-stop errors | Failed-stop errors | All errors |
|---|---:|---:|---:|---:|
| Direct | 26/51 | 13/23 | 7/13 | 20/87 |
| v1.5 full | 1/51 | 1/23 | 0/13 | 1/87 |
| v1.6 margin | 21/51 | 9/23 | 7/13 | 16/87 |
| Raw soft | 3/51 | 2/23 | 1/13 | 3/87 |
| Same-rank PCA | 2/51 | 1/23 | 1/13 | 2/87 |
| Binary Fisher | 4/51 | 3/23 | 0/13 | 3/87 |
| Multiclass unshrunk | 6/51 | 4/23 | 2/13 | 6/87 |
| Multiclass regularized (**primary**) | 5/51 (9.80%) | 5/23 (21.74%) | 2/13 (15.38%) | 7/87 (8.05%) |

Primary vs raw prototype AUC target/all background 0.505 vs 0.509; target vs success 0.426 vs 0.370; target vs failed 0.720 vs 0.701; success vs failed direction 0.308 vs 0.155. All three participant folds assessable; oriented AUC below 0.5 indicates poor/reversed ordering, not robust discrimination. Even improved individual contrasts did not produce stable overall separation. No common-complete support and 0/3 independent audit releases. No paired improvement in any cohort for any stated primary comparator. Do not pool denominators across tasks or claim population safety.

## Conclusion and next experiment

The evidence points to task/timing-dependent representation drift, inconsistent rare-class evidence, and background/target overlap rather than merely weak rejection. v1.8 should prioritize prespecified **cue/response-confound controls and time-resolved inhibition feature learning**: pre-response-only analyses with matched windows and explicit censoring, early vs late physiological feature controls, cross-block contrastive separation, shrinkage calibrated only on training/early data, and fresh labeled human recordings. Compare simple baselines first; retain a nonzero recall constraint, independent risk audit and explicitly test the sample size needed for risk claims. Do not strengthen rejection simply to pass empirical risk; no paper-summary stage yet.

## Reproduction

Install requirements-research.txt; run `python -m unittest discover -s tests`. New dataset processor: `python -m neuroimplant.diesburg_prepare --root DATA_ROOT --manifest SOURCE_MANIFEST --lock NEW_PRIVATE_LOCK --output PREPARED` (rebuild with existing lock by omitting --manifest). Benchmark: `python -m neuroimplant.discriminant --input-spec PRIVATE_SPEC --output RESULTS.json`; one run per cohort. Source locks, manifests and complete candidate reports remain in private evidence archive, no raw signals, derived feature matrices or model weights published. All four complete result JSON replays, the regenerated source alignment lock and prepared-feature manifest match byte-for-byte in the recorded environment. 130 local unit tests and both synthetic smoke runs passed. All evaluations are offline only; no device control.
