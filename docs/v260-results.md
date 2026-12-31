# v2.6.0 results — fluctuation-tolerant coverage recovery and fresh noninvasive physiology test

Offline research only, no device control or subjective intent ground truth. Freeze candidate and all thresholds before signal analysis; metadata and BDF-parser-only amendments logged. Old invasive recordings are repeatedly used **development/retrospective** data, not held-out biological confirmation. No new target created. Keep 1% risk and 10% recall.

## Invasive retrospective comparison

All 367 assets of nm000405 v1.0.3 verified, 73 runs, 16 participants, 20,504.031 s, 101,401 slots. Recompute v2.4 lock exactly and verify v2.5 lock hash and immutable original states. Per-view fit noise from first 40% only; 236/292 view references valid, 56 unavailable and none exceeded threshold; missing reference cannot recover a hold. Raw/clean reflect the same force sensor, no independent EMG/trajectory or subjective intent. Normalized force is not MVC or Newtons.

| State | v2.4 | v2.5 | v2.6 |
|---|---:|---:|---:|
| Rest | 54765 | 54765 | 54765 |
| Pre-force-onset target | 1581 | 1581 | 1581 |
| Hold | 2292 | 3 | 467 |
| Pre-force-release | 1622 | 1622 | 1622 |
| Unknown | 41141 | 43430 | 42966 |
| Known | 60260 (59.43%) | 57971 (57.17%) | 58435 (57.63%) |
| Full within-run gate | 2/73 | 0/73 | 1/73 |
| Anchor gate | 1/16 | 0/16 | 1/16 |
| Compatible run-disjoint groups passing | 0/10 | 0/10 | 0/10 |

All three v2.5 holds retained; +464 holds total vs v2.5. Relative to v2.4, 460 retained holds, seven recovered from unknown, 1832 previous holds withheld. No recovered low hold (all 467 high/mixed), 383 labeled fluctuating (at least one view peak-to-peak >.08), 476 uncertain force-adjustment slots in 293 contiguous same-direction/pair episodes, no target. 177/82/90/68/50 holds across chronological five splits. Most of recovery relative to v2.5 is from v2.4 known hold, not newly verified muscle activity. Partial improvement vs overly rigid v2.5, not a replacement validated over v2.4. Thresholds are deliberately conservative, adaptive variance tolerance is capped, no missing-view recovery. Synthetic scenarios accept two stable ripple proxies (low/high); ramp flagged unknown adjustment; abrupt step, quiet without old label, missing, artifact burst, discordant views, both hands active all unknown. Synthetic success is not clinical validation.

## Fresh independent physiological validation (noninvasive)

[NM001093 v1.0.1](https://doi.org/10.82901/nemar.nm001093), Nocilli, d'Avella, Berger ([source dataset](https://doi.org/10.5281/zenodo.23733907), CC-BY-4.0). Three participants' forcecontrol runs selected by manifest before signal access, 17 assets / 17,603,971 bytes verified, 305.001s documented. First 40% per record for scaling/noise and EMG reference alone; test last 60% once with frozen criteria. 13 surface EMG channels, Fx/Fy/Fz separately (no physical units in metadata/headers), exclude torque. No invasive neural channel. BDF+ annotations skipped after header-only initial failure; event boundaries verified (71 complete trials, one unmatched start), discard boundary-crossing windows. Metadata records discontinuity, so valid common support grid 583 of 897 prospective deadlines. BDF header reports uV for EMG vs sidecar V; only within-channel ratio used. Force and EMG shared sample grid, physical latency not independently calibrated.

| Candidate | v2.5 fixed | v2.6 adaptive |
|---|---:|---:|
| Per-axis hold slots | 7 | 314 |
| Per-axis EMG-supported holds | 7 | 309 |
| Per-axis low holds | 7 | 110 |
| Per-axis EMG-supported low holds | 7 | 106 |
| Unique hold decisions (any axis) | 7 | 268 |
| Unique EMG-supported hold decisions | 7 | 263 |
| Fluctuating hold axis-slots | n/a | 241 |

All seven old holds shared; 307 additional axis-slot holds. 424 axis-slot adjustment candidates, 258 meet directional EMG corroboration. Not 424 independent events; axes and time windows can correlate. Unique candidate coverage 7/583 -> 268/583; unique EMG-supported 7 -> 263. However, EMG support was already high on the common grid (563/583, 96.57%); 263/268 (98.13%) is not evidence of specificity or new command intent. No control protocol or onset truth established. No further adjustment after held-out data; repeat only for deterministic verification. Note comparison changes both duration and robust variability/engagement: no causal attribution to any single design change. Per participant unique holds old/new: 0/127, 7/114, 0/27; support 124,114,25. No extrapolation to invasive low holds.

## Risk / dependence accounting

One previously qualified anchor (same record for both binary fits) now passes the complete adaptive label gate. No model fitted for other anchors or cross-run groups. Same 200ms neural-only spectral classifier and same candidate labels for testing; tune-only joint slot/1s threshold search. Both infeasible, actual candidate all reject. Both fail nominal risk bounds and recall (0/12 audit and 0/5 test). Diagnostic threshold comparison, NOT released or safe controller:

| Test diagnostic | v2.4-label binary | v2.6-label binary |
|---|---:|---:|
| Wrong slots | 14/372 (3.76%) | 14/372 (3.76%) |
| Wrong 1s blocks | 13/75 (17.33%) | 12/75 (16.00%) |
| Wrong 2s blocks | 11/38 (28.95%) | 11/38 (28.95%) |
| Wrong 5s blocks | 7/15 (46.67%) | 7/15 (46.67%) |
| Target-event recall | 1/5 | 1/5 |

The one fewer erroneous 1s block does not establish improved risk at fixed 1%; tiny target count, prior exposed test. Blocks retain any erroneous accepted slot even if also contain valid command; risk rates differ by unit. Both actual reject-all audit 0/372 slots, 0/75 1s, 0/38 2s, 0/15 5s; nominal one-sided upper bounds (family alpha .05/2048) 2.81%, 13.20%, 24.38%, 50.74%. Nominal independent zero-error requirement 1057 exposures per endpoint. 25 hold and three adjustment audit slots (12 and two 1s blocks), insufficient. No actual independent risk certificate. Actual reject-all is constant, autocorrelation ESS undefined; diagnostic test old/new 1s 75 raw blocks -> 51.54/52.75 rough ESS values over one partition using positive first two lag autocorrelations, not valid independent binomial exposures. Additional scales are dependence sensitivity, not equivalent budgets.

Run-disjoint candidate only: 10 compatible groups, same 12 audit runs and 16 test runs. Audit 9037 slots -> 1828 1s, 924 2s, 388 5s blocks; test 10989 -> 2228,1128,472. Audit hold nine slots from two runs, adjustment 61 slots from three runs (34 1s blocks), target 158 events from 11 runs. Test hold 16 from four, adjustment 65 from four, target 184 from 14. **0/10 gate passes; actual added audited models/exposures zero.** Distinct runs not guaranteed independent, descriptive counts across participants not pooled certification.

## Data acquisition and untouched validation

nm000397 v1.0.2: previously verified metadata for four participants and 46 sEEG+dynamometer runs; no EMG identified. All signal payloads remain unopened/unfetched for later independent invasive force/cue evaluation; no model tuning on this cohort. New nm001093 is noninvasive only, no claim of triple-modality success.

Additional sources for synchronized invasive physiology: [Tan et al., Decoding gripping force based on local field potentials recorded from subthalamic nucleus in humans](https://doi.org/10.7554/eLife.19089) documents LFP/EMG/force in 11 PD participants; no verifiable downloadable synchronized raw payload identified. [Electrophysiological Correlates of Dentate Nucleus Deep Brain Stimulation for Poststroke Motor Recovery](https://pmc.ncbi.nlm.nih.gov/articles/PMC11223455/) describes dentate LFP/EMG/grip dynamometer; deidentified data available upon review and request, no request submitted. Earlier [imagined grip force](https://pmc.ncbi.nlm.nih.gov/articles/PMC5429975/) also available on request. No independently verified open invasive+EMG+force cohort admitted. No synthetic multimodal stitching.

## Reproduction

Run on prior verified manifests and the new private manifest/payload download:
```bash
python reproduction/v260_fetch.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.force_fluctuation --root data/nm000405-v230 --prior240 benchmarks/force-phases-v240-lock.json --prior250 benchmarks/force-reengagement-v250-lock.json --external data/nm001093-v260 --lock benchmarks/force-fluctuation-v260-lock.json --output results/v260-fluctuation.json
python -m unittest discover -s tests -v
```
The private archive retains prior locks, frozen protocol seals, failed parser log, full result and label lock, external verified manifest, new metadata, and replay. No raw human signal payloads in public repository or archive. Public aggregates/code only. Continue research: v2.7.0 should study fit-only local baseline uncertainty and low-force evidence with independent task-defined validation, explicitly pre-register a final experimental plan before opening nm000397 signals; maintain risk/recall, avoid tuning on test records.

## Reproduction checks

Local suite: 214 tests, 213 passed and one skipped; synthetic 0% and 100% channel-loss smoke tests passed. Full replay on the same verified inputs reproduced both the JSON results and 28.3 MiB label lock byte-for-byte. This is computational reproducibility, not independent physiological replication.
