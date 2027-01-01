# v2.7.0 results — low-force baseline uncertainty, negative primary result

Research-only, retrospective behavioral proxies. All algorithm/analysis thresholds and the adaptive-17 primary condition were frozen before signal processing; no posthoc parameter adaptation or selection. The first launch stopped at a missing dependency before data access; pinned dependencies installed unchanged. Full replay reproduced results and the label lock byte-for-byte. Neither reused sample is an independent new biological test set.

## Invasive four-cell ablation

nm000405 v1.0.3: 367 verified assets, 73 runs, 16 subjects, 20504.031 s (5.70 h), 101401 locked 200 ms decisions, 100306 common geometric-support decisions. Fixed-17 reproduces every v2.6 row and adjustment episode exactly; v2.4 lock recomputed and v2.5 immutable categories checked. Fit references exist for 113/146 paired hands; 33 lack three qualified quiet blocks. Raw/clean are same-sensor processing views, not independent physiological evidence. Normalized levels are not %MVC or calibrated Newtons.

| Measurement | Fixed 0.85s (v2.6) | Fixed 1.35s | Adaptive 0.85s (primary) | Adaptive 1.35s |
|---|---:|---:|---:|---:|
| Hold total | 467 | 75 | 388 | 65 |
| Hold on common grid | 465 | 75 | 386 | 65 |
| Low hold | 0 | 0 | 0 | 0 |
| Rest, invariant | 54765 | 54765 | 54765 | 54765 |
| Target, invariant | 1581 | 1581 | 1581 | 1581 |
| Release, invariant | 1622 | 1622 | 1622 | 1622 |
| Unknown (includes flagged force change) | 42966 | 43358 | 43045 | 43368 |
| Force adjustment slots (unknown intent) | 476 | 138 | 378 | 103 |
| Adjustment episodes | 293 | 88 | 234 | 69 |
| Holds gained/lost vs fixed17 | 0/0 | 4/396 | 0/79 | 4/406 |

Adaptive17 reduces total hold support by 79 (16.9%); zero novel holds, zero low holds. 388 retained, 364 recent baseline and 24 fit fallback. Fixed17 holds occur in 21 runs/7 subjects; adaptive17 in 20 runs/7 subjects. Known labels 58356/101401 (57.55%) vs 58435/101401 (57.63%). Geometric common 100306 slots supports same direction of findings. Longer window alone decreases common holds 465→75 (-390), adaptive alone 465→386 (-79), combined 65 (interaction +69 on counts; not causal physiological effect or statistical inference). Longer support changes quality/event exclusion as well as span. The adaptive treatment bundles quiet-reference sufficiency, stale/shift checks and threshold rule; it is independent of length in the factorial, not an isolation of every individual adaptive safeguard. No evidence of improvement in actual control.

Adaptive17 opportunities (per eligible decision × hand, not independent or unique time windows): 31690 no fit reference, 1052 fallback, 4903 recent, 915 incompatible. Adaptive-27: 31256,353,1941,424. Reference counts can include otherwise ineligible sensor/other-hand constraints. No retrospectively modified settings. Keep v2.6 as reference rather than replacing it with this inferior candidate.

### Posthoc low-force attrition (diagnostic, no optimization)
All 73 reused records; per hand-slot counts, not event counts. See examples/v270_low_attrition.py and private result. Both views are same force sensor.
| Diagnostic filter | Fixed17 | Adaptive17 |
|---|---:|---:|
| Low candidate in raw view before original label/event guard | 2321 | 4610 |
| Low candidate in clean view before guard | 5 | 4 |
| At least one low view after original label/event guard | 22 | 66 |
| Raw-only after guard | 17 | 62 |
| Clean-only after guard | 2 | 1 |
| Both low after guard | 3 | 3 |
| Both low and paired agreement | 3 | 3 |
| Plus other hand quiet | 0 | 0 |

The largest loss is corroboration/label compatibility, then the other-hand quiet constraint. This does not prove actual contralateral movement: sensor scaling, processing, and activity may be confounded. No one-view promotion, no relaxation of bilateral protections. The extra 44 eligible one-or-more-view opportunities cannot be claimed to be true low-force holds, and none generates new intent.

## Previously evaluated noninvasive physiology
nm001093 v1.0.1, 17 verified assets, 3 subjects, 3 forcecontrol runs, same 583 held-out grid slots (common 27-bin support) used in v2.6; historically exposed, not fresh. No invasive signals. Separate normalized linear axes with unknown physical units, no resultant physical force. Fixed17 exact previous labels. Same independent EMG envelope support for all conditions, no decoder fit.
| Axis-slot measure | Fixed17 | Fixed27 | Adaptive17 | Adaptive27 |
|---|---:|---:|---:|---:|
| Hold | 314 | 132 | 104 | 49 |
| Hold supported by EMG | 309 | 130 | 104 | 49 |
| Low hold | 110 | 62 | 86 | 47 |
| Low hold supported by EMG | 106 | 60 | 86 | 47 |
| Force adjustments | 424 | 421 | 61 | 83 |
| Directionally supported adjustments | 258 | 228 | 45 | 58 |
| Unique decision holds (any axis) | 268 | 126 | 104 | 49 |
| Unique decision holds with EMG | 263 | 124 | 104 | 49 |

All-grid v2.6 EMG support 563/583 (96.57%), not specific to holds. More conservative EMG reference (fit all-axis quiet >=40 independent-of-evaluation 50ms bins): only 32,38,2 bins respectively; **unavailable in all 3 recordings**, not a count of zero corroborated holds. Fit quiet reference adequate in only 1/9 single-axis combinations (one subject's axis); adaptive results concentrated accordingly. Axis-level observations correlated; no confidence claim or subjective intent validation. Higher support proportion can follow selection and does not overcome substantial coverage loss.

## Risk / recall
1% wrong-command risk and 10% minimum recall retained, only fixed17 and a priori adaptive17 model. 1/73 full phase gate for each; same 1/16 anchor and same training labels/model scores in qualifying anchor. Cross-run candidate 0/10 phase gate for both, zero additional fitted or audited models. Both tune policies infeasible and independent-of-training audit fails, official offline released test rejects all: 0/5 valid target events, audit 0/12 recalled. Diagnostic fallback (not released): 14/372 wrong slots (3.76%), 12/75 wrong 1s blocks (16%), 11/38 wrong 2s blocks (28.95%), 7/15 wrong 5s blocks (46.67%); recall 1/5. Both same. Nominal audit bounds from zero errors: all slots 2.81%, 1s 13.20%, 2s 24.38%, 5s 50.74%. At alpha .05/2048 the independent zero-error requirement is 1057 exposures per endpoint. Diagnostic ESS 52.75 of 75 nominal 1s blocks; all-reject error sequence ESS unavailable. No use of fractional ESS for binomial bounds, no independence assumption.

Cross-run candidate exposure (not actual audit): 9037 slots/1828 one-second/924 two-second/388 five-second blocks, 12 audit runs; 6 hold slots/6 one-second blocks, 40 adjustment slots/24 one-second blocks, 158 target events. Test 10989 slots/2228 one-second/1128 two-second/472 five-second blocks, 16 runs; 12 hold slots/9 blocks, 53 adjustment slots/28 blocks, 184 targets. No pooled certification, no demonstrated fixed-risk recall improvement. Retain reject-all when audit fails; this is failure to meet research target, not safe operational control.

## New metadata-only data discovery / reserved cohorts

- [nm000397 v1.0.2](https://nemar.org/dataset/nm000397): all 46 invasive signal runs remain unopened/unfetched; sEEG + force, no identified EMG; future preregistered task analysis only.
- NEW [nm000416 v1.0.3](https://nemar.org/dataset/nm000416), Litvak et al., DOI 10.82901/nemar.nm000416, CC-BY-4.0. Metadata-only: pinned 725-entry manifest, 131 channel table entries/131 signal entries in 7 subjects, 2 unique verified channel table contents + README and dataset description verified by checksums. All 131 list bilateral EMG and six STN DBS channels; no force/dynamometer channel named in either complete channel schema. 14 rest and 117 button-press runs, medication on/off sessions; not evidence of longitudinal days. No signal payloads acquired. Preserve as an open independent candidate for future background-state/EMG analysis, not a force benchmark.
- [DANDI 000252](https://dandiarchive.org/dandiset/000252) v0.230408.2207: 2 tetraplegic people, attempted finger tasks, open access (CC-BY-4.0); synchronized actual force + EMG not established by metadata. Do not admit to force benchmark.
- [Tan et al., eLife 19089](https://elifesciences.org/articles/19089/figures): available figure source data describe derived power and force plots/results, not verified full trial-level synchronized LFP/EMG/force raw payload. [HYGRIP NEMAR derivative](https://nemar.org/dataset/nm000799) says displayed task/force signals not converted; original [Figshare](https://doi.org/10.6084/m9.figshare.12383639.v3) is noninvasive, direct metadata request blocked this run. No independent open invasive + EMG + force set admitted, no author access request sent, no stitching.

## Reproduction / implementation verification

From private archive; use previously verified input manifests and signal retrieval according to original data terms:
```bash
python -m pip install -r requirements-research.txt
python reproduction/v260_fetch_prior.py
python reproduction/v260_fetch.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.local_force_baseline --root data/nm000405-v230 --prior240 benchmarks/force-phases-v240-lock.json --prior250 benchmarks/force-reengagement-v250-lock.json --prior260 benchmarks/force-fluctuation-v260-lock.json --external data/nm001093-v260 --lock benchmarks/new-v270-lock.json --output results/new-v270.json
PYTHONPATH=. python examples/v270_low_attrition.py
# Metadata only, do not fetch .eeg:
python examples/v270_screen_nm000416.py
python -m unittest discover -s tests -v
```
222 unit tests: 221 passed, 1 skipped; 8 new synthetic tests. Zero/few-shot synthetic smoke checks (prefix 0/100; 0–60% simulated loss) completed. Full replay of locked outputs exact SHA256 41699752cee9819f6b3169bf3d6d606836d448244e59e7a18943576a45fe6bc7 (result) and 4342b1b98564ab7c0e2cb498f54850651975f44a4fe5819dfd7bbf9e5330387c (label lock). Full regressions are software checks, not validation of a device. Private archive contains derived locks and verified metadata, no raw human signals. Next research: diagnose raw/clean calibration mismatch without assuming low force from a single sensor view; differentiate bilateral activity from right/left sensor/crosstalk noise; design preregistered test with task-defined conditions and independent EMG, require usable background reference; maintain frozen audit/recall constraints. Keep the two reserved cohorts untouched until protocols fixed; continue algorithm research, no paper conclusion.
