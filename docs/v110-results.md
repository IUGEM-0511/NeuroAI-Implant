# v1.1.0 — few-shot individualized target evidence and independent audit
Offline retrospective software study on existing human recordings. No clinical safety or prospective control claim. **The primary risk-constrained recall-improvement hypothesis failed.**
## Matched operating policies (before gate)

The same 20 chronological suffixes and 1,002 complete events (288 targets) were scored by each method. All methods use the 1% per-event, negative-only and expected background-specific caps and absolute 10% recall floor on tuning. Infeasible tuning means structural reject-all; relaxed diagnostic fallback is kept separately and never certified. Audit is independent of model adaptation and threshold tuning. These are pooled descriptive counts across heterogeneous tasks, not a pooled risk certificate.

| Method | Target recall | Any-error event rate | Tune feasible dates | Empirical pass dates | Audit gate passes |
|---|---:|---:|---:|---:|---:|
| Frozen legacy | 44/288 (15.28%) | 10/1002 (1.00%) | 9/20 | 3/20 | 0/20 |
| Current-date hard argmax | 24/288 (8.33%) | 13/1002 (1.30%) | 6/20 | 0/20 | 0/20 |
| Current-date direct target evidence | 56/288 (19.44%) | 50/1002 (4.99%) | 8/20 | 0/20 | 0/20 |
| Proximal 4 trials | 45/288 (15.62%) | 42/1002 (4.19%) | 7/20 | 0/20 | 0/20 |
| Proximal 8 trials | 25/288 (8.68%) | 34/1002 (3.39%) | 8/20 | 0/20 | 0/20 |
| Proximal 16 trials (primary) | 30/288 (10.42%) | 42/1002 (4.19%) | 8/20 | 0/20 | 0/20 |

The legacy pooled any-error rate rounds to 1.00% but exceeds class-specific budgets on some dates; 3/20 suffixes met all empirical requirements. Prox16 failed the primary paired no-increased-risk comparison against both direct and hard-current on all 20 dates. Its negative-only error was 42/714 (5.88%). All six strict gates withheld all counterfactual commands; 0/288 recall after gate. Do not interpret abstention as a useful decoder.

### Cohort-specific results (before gate)

| Cohort | Held date suffixes | Frozen legacy recall / any error | Direct recall / any error | Primary prox16 recall / any error |
|---|---:|---|---|---|
| Reused AJILE | 9 | 26/137 (18.98%) / 0/272 (0.00%) | 28/137 (20.44%) / 30/272 (11.03%) | 15/137 (10.95%) / 25/272 (9.19%) |
| Reused single-letter task | 8 | 0/103 (0.00%) / 0/622 (0.00%) | 2/103 (1.94%) / 7/622 (1.13%) | 6/103 (5.83%) / 12/622 (1.93%) |
| New AJILE participants | 3 | 18/48 (37.50%) / 10/108 (9.26%) | 26/48 (54.17%) / 13/108 (12.04%) | 9/48 (18.75%) / 5/108 (4.63%) |

Removing argmax restores a positive target-evidence score on 288/288 target events versus 114/288 before removal; a positive score alone is not recognition, correctness or calibration. In new participants direct target recall 26/48, but 13/108 errors (12.04%). Primary prox16 reduced these to 9/48 and 5/108 (4.63%); it traded away useful target evidence, failed the 1% cap and was not superior to the legacy policy. Reused handwriting gains (6/103 vs 0/103) cost 12/622 errors and missing longitudinal rest exposure remains unresolved. In the primary diagnostic-only fallback recall 83/288 (28.82%) and error 97/1002 (9.68%); this is not a valid operating point.

## Frozen method overview

Source-day logistic decoder fits the first 75% of whole trials; remaining 25% for temperature. Legacy threshold tuned on first half of second recording, second half initial audit. On each later date partition in chronological order: adaptation first min(16, floor(.20*n)) full trials, tuning through floor(.35*n), independent audit through floor(.50*n), remaining half test. Nested budgets first 4/8/up to 16 labels; never supplement missing classes with later trials. Direct target score removes the hard argmax constraint. Proximal correction uses source standardized/clipped features, trial-weighted, class-balanced logistic loss anchored to source log odds, L2 .25 for coefficients and .05 for intercept, then causal three-window evidence mean within trial; this is not calibrated posterior after update. Full adaptation and threshold policies are independent of audit/test. Per-person single-look CP bounds use .05 divided by number of methods, test dates and endpoints; no current-date release unless all risks have upper bounds <=1% and recall lower bound >=10%. One-sided Fisher diagnostic and e-process risk alarm differ from feature-mean permutation diagnostic. Historical compatible counts are only advisory; never substitute for independent current-date audit. Assumptions are conditional independence and stable event distributions, not established in these naturalistic recordings.

## Sample efficiency and risk drift

The nested first 4/8/up to 16 labeled adaptation trial budgets successfully updated on 8/16/17 of 20 dates respectively; the others lacked both binary classes. Prox16 used 274 available prefix trials, only 48 target events. Actual available adaptation lengths were 9–16, not always 16. Same-date tune 417 events and independent audit 304 events across 20 dates (8–24 audit events per date); no test labels for fitting. Chronological splitting can leave expected background labels absent. Ten dates lacked at least one required audit endpoint.

Neural drift flagged 16/20 dates. Primary observed risk-budget breach 8/20; label risk alarm flagged 2/20 and detected two of these breaches; neural alarm coincided with five. No compatible prior labeled counts for Fisher comparison in individualized methods, so the risk monitor was not reliable and absent comparisons do not prove stability. Exact fingerprint retained history only for frozen legacy on 2/20 dates (78 previously labeled events); zero inherited dates for any current-date policy. Changing threshold or model invalidates old evidence. This is conservative, but means adaptation and historical statistical assurance currently conflict.

Smallest primary all-event current-audit upper bound was 30.29%, far from 1%; maximum recall lower bound 11.64%. Per-participant family alpha ranged 0.0001736–0.001667. Even at zero errors independently sampled Bernoulli events would require 637–862 per endpoint for these nominal risk bounds. Temporal dependence, shift and small samples are additional constraints. No pooling across participants as certification.

## New human data

AJILE12 NEMAR nm000358 v1.0.2, CC BY 4.0, https://doi.org/10.82901/nemar.nm000358 and https://dandiarchive.org/dandiset/000055. Two previously unused participants selected by annotation coverage and compatible channel layout without neural outcome scoring; seven actual recording dates, 504/504 selected 2-second ECoG clips finite and byte-range checksummed. Three later dates contributed 108 held-out test events in this version. Sleep/rest, ordinary activity and observed wrist reach are coarse behavior labels; not verified subjective intention, controlled direction or prospective safety. Older AJILE and handwriting exposures are reused, not new independent participants. No new independent data with explicit long-term true control-intent, spontaneous background and rest labels was established.

## Next experiment: v1.2.0

Keep algorithm development active. Investigate why direct evidence ranks non-target behavior highly: use source-anchored target/non-target contrastive evidence, hard negative restrictions, and class-specific shrinkage or abstain on uncertain updates, predeclared before scoring. Evaluate on new dates/participants with independent risk data and enough labeled negatives; risk audit alone cannot repair poor discrimination. Predeclare calibration sample size by endpoint and report evidence availability, no post hoc threshold rescue. Seek independent longitudinal invasive data with explicit cue, intent and inactivity labels. Do not add unnecessary model complexity or start a paper-summary phase.

## Reproduction and provenance

Install pinned dependencies and reuse the v060/v070/v080/v0100 preparations. The exact frozen protocol and new source metadata/range lock must be obtained from the private experiment archive (restore docs/v110-protocol.md and benchmarks/ajile-v110-lock.json to the project root). This release does not publish the detailed provenance lock or individual outcomes. Public code and aggregate results remain available. The full replay, with rebuilt new features, matched byte for byte in local experiments. Final SHA-256 `3178198bef72089aff6362f307c60334f596992d1e494baacbd70eaf3c86442b`. 85 tests and two synthetic smoke runs passed.

```sh
pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest discover -s tests -v
python -m neuroimplant.fewshot_prepare --download --root data/nm000358-v110 --output data/nm000358-v110/prepared
python -m neuroimplant.fewshot --new-ajile data/nm000358-v110/prepared/manifest.json --output results/v110-final.json
python -m neuroimplant.fewshot_prepare --root data/nm000358-v110 --output data/nm000358-v110/rebuilt
python -m neuroimplant.fewshot --new-ajile data/nm000358-v110/rebuilt/manifest.json --output results/v110-final-replay.json
cmp data/nm000358-v110/{prepared,rebuilt}/manifest.json
cmp results/v110-final{,-replay}.json
```

No raw recordings, prepared feature files, model weights, or detailed participant-level outcomes newly uploaded.
