# v0.10.0 — sequential risk evidence, longitudinal transfer and utility constraints
Completed frozen offline experiments, **not** a demonstration of clinically safe or successful long-term decoding. No new deployment or stimulation hardware. All recorded outputs are counterfactual software decisions on public de-identified recordings. Raw signals and detailed participant-level outcomes remain local/private. No threshold optimization on test dates.
## Primary results at 1% per-event risk, absolute 10% target-event recall floor
Equal-date macro rates are shown next to explicitly pooled counts. Main diagnostic policy includes a prespecified fallback when no feasible threshold satisfies both constraints in tuning; fallback is never certified. Comparator is the matched source decoder with risk-only threshold tuning and no absolute recall floor.

| Cohort | Test recording dates | Correct targets / targets | Any error / events | Date-macro recall / error | Risk-only comparator recall / error (pooled) |
|--|--:|--:|--:|--:|--:|
| AJILE12 four reused people | 7 | 36/153 | 1/336 | 20.65% / 0.265% | 30/153 = 19.61% / 0% |
| AJILE12 one new person | 2 | 0/31 | 0/72 | 0% / 0% | 0% / 0% |
| Willett new single-letter task, existing person | 8 | 0/155 | 0/934 | 0% / 0% | 0% / 0% |
| All (heterogeneous tasks, descriptive only) | 17 | 36/339 | 1/1342 | 8.50% / 0.109% | 30/339 = 8.85% / 0% |

On reused AJILE, pooled recall 23.53% vs 19.61%, one additional error (ordinary activity; 1/68 pooled class-event rate=1.47%, above 1% cap). Two of four reused people had infeasible tune and used diagnostic fallback; the pooled gain is not no-increased-risk superiority. Six of seven reused test dates satisfy empirical test constraints alone, but not a prospective risk certification. Across all six participant/task instances, 3 tune policies met observed empirical caps and >=10% recall; 2 required noncertifying relaxed diagnostic fallback, and one (handwriting) could not reach 10% recall at any candidate threshold and froze reject-all. On new sub08 empirical tune threshold was feasible but lost all held-out recall. All four evidence gates passed **0/17** dates. Neither historical fusion nor risk reset recovered useful intent on new data; reject-all never meets the primary research goal.
## What historical pooling actually changes
| Cohort | Current-only CP UCB (mean across dates) | Pooled CP UCB | Pooled anytime CS UCB | Drift-reset CS UCB |
|--|--:|--:|--:|--:|
| AJILE reuse | 25.26% | 8.59% | 12.92% | 36.04% |
| AJILE new | 31.87% | 8.67% | 13.02% | 53.42% |
| New singleletters | 11.84% | 1.22% | 2.07% | 25.02% |

All-event endpoint only; individually family-adjusted bounds and descriptive means. CP is fixed-look nominal; repeated CP does not provide anytime validity. Pooled beta-mixture CS is time-uniform only under a constant conditional Bernoulli mean. Reset CS uses date-start alpha allocation and excludes stale evidence, but neither method proves risk transfer under actual changing distributions. At the final handwriting recording, 0/1199 pooled errors yields 0.398% CP or 0.740% pooled CS all-event risk bound, vs 11.84% current-date CP (0/38) and 26.85% reset CS. **This is an all-reject policy with zero recall**, not a risk-controlled useful decoder. It also has zero subsequent doNothing/rest audit events.
### Background-specific effective sample sensitivity at final handwriting date
| Endpoint | Current prefix count | Pooled count | Discounted Kish effective n | Discount + assumed intraday rho=.05 effective n |
|--|--:|--:|--:|--:|
| All-event risk | 38 | 1199 | 766.1 | 101.8 |
| Negative-only | 32 | 1007 | 642.6 | 99.5 |
| Preparation | 38 | 1199 | 766.1 | 101.8 |
| Other attempted letters | 32 | 1007 | 642.6 | 99.5 |
| doNothing/rest | 0 | 0 | 0 | 0 |
| Target recall | 6 | 192 | 123.4 | 61.3 |

All dates available to prefix, no future suffix. Missing rest risk bound=1, target recall LCB=0. Intraday rho=.05 and .10 are assumed sensitivity analyses, **not fitted correlations**. At rho=.10 all-event n_eff=54.5. Fractional beta posterior is a heuristic (not a frequentist bound), no pooling across people. Weighted history can reduce nominal uncertainty without fixing bias or label scarcity.
## Drift and sequential monitoring
Feature-mean permutation detector flagged 15/17 new-date prefixes, including 8/8 handwriting dates. Label-based risk e-process raised 0/17 alarms. The one date with an observed risk-budget breach was missed by both alarms. Conversely 15 flags occurred on dates without observed breach (many were reject-all or low-count): these are not confirmed false positives, since true risk shift is unknown. The detector is not yet a reliable risk-specific alarm. The stationary pooling gate and reset gate both failed 17/17. A feature shift can reflect different behavior distributions rather than changing conditional error probabilities; short prefixes have little statistical power.
Synthetic diagnostics with 1,000 IID Bernoulli streams each, 300 observations, looks every five: true rate ever excluded by the nominal 95% mixture CS in 5/1000 streams at p=.01 and 9/1000 at p=.05. This checks implementation under simulation, not clinical reliability. A prespecified step-change scenario 1%->10% produced 4/200 pre-step and 6/100 post-step errors; first prefix risk alarm after 70 post-change events; this single illustrative trial is not a calibrated detection-delay estimate.
## New actual human datasets
- AJILE12 NEMAR nm000358 v1.0.2 (CC BY 4.0; DANDI 000055): one previously unused person, four true recording dates, 16 clips per class per date, 192/192 finite confirmed clips (83 source-day good ECoG channels, 166 spectral features); Sleep/rest, coarse ordinary activities, isolated wrist reach. Byte-range hashes and metadata pinned, not full-file signal checksums. Annotated reaches are execution proxies and not verified intentional BCI commands.
- Willett et al., Nature (2021), doi:10.1038/s41586-021-03506-2; Dryad doi:10.5061/dryad.wh70rxwmv; NEMAR nm001426 v1.0.1, CC0, doi:10.82901/nemar.nm001426. Participant T5 already appeared in Mosaic development (not independent participant), new task/recordings. Original dataset 11 session dates; ten contain single-letter tasks, spanning 2019-05 to 2020-01. Earliest indexed run each date, ten full EEG binaries (375 MB, SHA-256 checked), stable 192 channel identifiers, upstream binned threshold crossing features, not raw voltages. 1,489 eligible complete trials, 8,934 feature windows; two short trials excluded under predeclared timing rule. Source/tune dates separated by months; training, probability, tuning, audit and later prefixes/held-out suffixes are chronological and disjoint. Cue vowels defined as target task, remaining letters and punctuation non-target, pre-go preparation, doNothing only in earliest run. No spontaneous intent, movement absence, long-rest or cognition verified. Channel labels consistent; source model used all released count features, not verified individual electrode health. New dates are tasks with novel data, but not a multi-person directional-command validation. 
- Metadata-only candidates: nm001446 BrainGate array longitudinal data (729 cursor-control sessions, 14 participants; need trial/idle label and access audit; full manifest request returned HTTP 413); nm001417 gestures (8 sessions but task-modulated features vary by date and upstream Gaussian smoothing can leak future information across time; not used). Do not substitute non-invasive EEG for invasive evidence.
## Replay and artifacts
```sh
pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest discover -s tests -v
python -m neuroimplant.longitudinal_prepare ajile --download --root data/nm000358-v0100 --output data/nm000358-v0100/prepared
python -m neuroimplant.longitudinal_prepare hand --download --root data/nm001426-v0100 --output data/nm001426-v0100/prepared
python -m neuroimplant.sequential --new-ajile data/nm000358-v0100/prepared/manifest.json --hand data/nm001426-v0100/prepared/manifest.json --output results/v0100-final.json
```
Previous AJILE v060/v070/v080 preparations described in their corresponding documents; prior manifests verified. Both new prepared manifests and complete final output reproduced byte-for-byte. 75 local tests and 2 synthetic smoke runs passed. Final SHA256 `715612c60397d04c1048cf63d40b307d013586258676cefd607f8eec8cc6f83e`. Full per-date, per-look per-class counts, bounds, thresholds and audit logs in private results archive. Published documentation, code and public data asset/clip provenance locks only; no raw data, trained models, or detailed participant-level outcomes.
## Unresolved research
Do not conclude algorithm development. Source single-letter decoder cannot attain the 10% target-event recall floor at any threshold under the prespecified argmax rule on new tune, and later drift reset removes history. Next evaluate direct target-evidence scoring without argmax (not threshold lowering after test), constrained few-shot new-date adaptation with distinct tuning/audit samples, and risk-specific drift prediction instead of mean-feature change alone. Require a meaningful recall lower bound and disjoint prospective risk auditing; avoid baselines using reject-all, and avoid retroactively calling earlier exposure independent.
