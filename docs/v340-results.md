# v3.4.0 — sustained loaded-hold proxy recovered; dynamic alert release not yet independently validated
Protocol, cohort and secondary pair check sealed before analysis. New WAY-EEG-GAL nm000979 v1.0.9 42/42 assets verified (424,934,206 bytes), eight BDF recordings from four previously unused people (05–08), paired run01 calibration/run02 evaluation. Source series numbers not proof of dates or chronological precedence. Source [NEMAR](https://www.nemar.org/dataset/nm000979), [Luciw et al. 2014](https://doi.org/10.1038/sdata.2014.47); acknowledge WAY FP7-ICT-288551. This dataset is noninvasive, no scalp EEG model trained. No raw human signal in Git. Historical 22 HySER and 4 WAY pairs used for retrospective development; v3.3 row/blocks reproduced exactly (5261 rows, 1446 blocks including partials).
 
## Dynamic alerts: fixed thresholds, no window-level coverage improvement
Tested three matched comparators: fixed anchor high activity, permanent local alert (v3.3), reversible local alert. Candidate never promotes initially unqualified reference and never changes high/q75 boundaries. In HySER 85 record-array alerts (67 initially qualified), 0 releases; 290 buffered support instances, 954 contradictions, 18 inconsistent block buffers and 411 insufficient external counts among relevant units, not independent. 2227/3364 windows still had no qualified unalerted reference. Historical WAY had 5 initial permanent alerts, dynamic six alert events (one re-alert), 3 releases in two distinct channel references across sub-01 and sub-04; 3 blocks each over 49.880, 36.334, 93.582 s measured from first recovery block start to last block's final window start, not time from alert onset. 128 windows gained at least one additional ordinary strong channel (37 original movement-supported, eight new loaded-hold, zero joint-rest); all were already covered by other channels. No aggregate activity gains/losses. New WAY 18/20 initially qualified; only one alert, on initially unqualified reference, hence zero eligible recovery opportunities, zero releases. No independent evidence of stable reversible-reference recovery; need new records with actual qualified alert opportunities. Synthetic step/return releases with 3 blocks; persistent excursion does not; indistinguishable observed activation/gain histories cannot identify cause.
 
| Cohort/stratum | Windows | Fixed strong | Permanent local ordinary | Reversible local ordinary |
|---|---:|---:|---:|---:|
| HySER all | 3364 | 1019 | 208 | 208 |
| HySER positive-force MVC | 501 | 494 | 145 | 145 |
| HySER low force | 2753 | 452 | 51 | 51 |
| WAY development all | 1897 | 1514 | 1507 | 1507 |
| WAY development force/motion support | 518 | 518 | 518 | 518 |
| WAY development joint rest | 155 | 9 | 6 | 6 |
| WAY prospective all | 1705 | 1433 | 1416 | 1416 |
| WAY prospective force/motion support | 465 | 465 | 465 | 465 |
| WAY prospective joint rest | 73 | 9 | 4 | 4 |
 
Historical WAY all provisional-only 7 for both; new WAY 17 for both (5 joint rest, 5 rest discordance, 7 transition/unsupported). None treated as accepted. Joint-rest discordance not false-command risk. New calibration 109/124 valid trials (15 start/overlap excluded); eval 105/136 (31 start/overlap excluded); structural exclusion rules unchanged, no substitutions. Evaluation windows 1705; 105/105 trials have original supported movement detection. New devices vs HySER, same WAY apparatus across 8 people; no causal proof of drift. 
 
## Loaded hold — changed proxy label, improved evidence coverage independently
Fit motion tolerance solely on stable force, event-defined guarded hold in calibration recording. All 8 participants qualify; per-sensor movement contrast cap protects against calling arbitrary movement stable. Original strict event/force/rest-motion label unchanged; compare matched sustained force+adjacency criteria with rest threshold vs hold reference. Original label does not require two consecutive windows. No using the test force/position/hold label in the instantaneous EMG decision. 
 
| Attrition | Historical WAY (4 reused people) | Prospective WAY (4 new people) |
|---|---:|---:|
| Guarded hold phase windows | 329 | 297 |
| Stable grip+load all 5 bins | 309 | 270 |
| Meets old rest motion limit | 1 | 0 |
| Meets calibrated hold motion limit | 246 | 197 |
| Sustained pair, old rest motion limit | 0 | 0 |
| Sustained pair, calibrated hold motion limit | 124 | 94 |
| Stricter pair: force stable across all 10 bins as well | 103 | 76 |
| Trials with new sustained pair | 106 | 81 |
| Trials with stricter pair | 91 | 65 |
 
1 old stationary-force window also meets new criteria, 123 new-only in reused; fresh 0 old vs 94 new-only. All 218 proposed sustained loaded-hold windows strong under *all three* peripheral comparators; no decoding improvement attributable to release. All 179 stricter pair windows strong as well. The old vs new counts are different definitions, not ground truth recall or specificity. New held-out by subject 28/23/8/35 windows (strict 27/16/5/28), not independent trials. Position span is not a physiological immobility criterion and units unspecified; allow task-specific small position variation, not proof of static contraction. Force, position and source event times related; no subjective intent ground truth or guarantee of zero errors. Task cue/hand movement overlap and source event alignment reuse reader; trial exclusions matter.
 
## Risk/validation
1% wrong-command risk, 10% minimum true recall unchanged, no new commands, no certificate, prior release 0/5 retained. All 55 reserve invasive runs unchanged, no fresh independent invasive triple modality. 92 other WAY multimodal recordings unopened (108 total, 16 used). 308 tests passed, one skipped, 18 new; zero-/few-shot smoke prefix 0/100 successful. Byte-identical replay of result and lock. Scripts: `PYTHONPATH=. python examples/v340_fetch.py`; `PYTHONPATH=. python examples/v340_audit.py --output results/v340-audit.json --lock benchmarks/background-v340-lock.json`; `PYTHONPATH=. python examples/v340_summary.py`. Prior verified datasets/locks required. No threshold changes after outcome inspection. Keep prototype as offline candidate, continue research.
