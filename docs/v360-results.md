# v3.6.0 — faster local fault protection, normal coverage and release guards fail
## Cohort and integrity
Eight previously unopened WAY-EEG-GAL run04s (05–12; existing participants, separate recordings, not independent people or established dates). 42/42 source assets SHA verified. Separate prior run01 calibration only; 38/40 qualified anchors. 212/260 valid trials (48 overlapping/invalid starts excluded by unchanged QC), 3284 windows. Development: 8 previous run02/03 records, 3754 exact prior per-window baseline/hold fields and 1018 exact paired block entries, no test tuning. Raw per-window features exactly reproduce original SD. 72 WAY records and 55 invasive reserves retained. No new invasive neural decoder fit. Offline, no devices or actual commands.
 
## Natural behavior, no injected faults
All counts are descriptive windows, not independent opportunities. Ordinary is an OR across locally eligible channels, not a control decision.

| Subset | n | v3.4 slow | hard only | soft only | combined |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 3284 | 2676 | 2637 | 2644 | 2612 |
| Joint quiet | 219 | 17 | 15 | 13 | 11 |
| Independent physical activity (motion/force or loaded hold) | 1160 | 1160 | 1147 | 1157 | 1146 |
| Loaded hold | 205 | 205 | 205 | 205 | 205 |
| Activity channel-windows (sum ordinary units) | — | 3825 | 3370 | 3372 | 3020 |

Combined masks 64 aggregate ordinary windows, loses at least one ordinary unit in 1591 windows, including 703 physical-activity windows; physical activity coverage 98.79% vs 100%, ordinary unit evidence down 21.05% (805/3825). Rest discordance drops 17/219 to 11/219, by subset gating, not an improved classifier or false-command risk proof. Natural slow 9 alerts, 2 releases. Fast quarantine: hard-only 10 isolates/4 releases; soft-only 17/9; combined 24 (8 hard, 16 soft)/13. Eleven net unresolved fast isolates at run end. No biological fault gold labels; real activation spectral structure and quiet physiological variability can cause ordinary evidence loss. Dev: combined 1362/1362 supported windows, but 998/5292 activity unit-windows lost; one ordinary aggregate lost overall, joint-rest 4/195 unchanged. No promotion.

## Prespecified waveform stress
16 target-run instances, 144 matched scenarios (32 sham and 112 injected); same external/physiological labels, 38 qualified anchors but fixed first two selected per run. Combined already isolated 5/16 at exposure onset, baseline 0/16. For incident detection exclude already isolated for that method; medians conditional on detections, not performance across all cases. First affected complete window is the origin, timestamps include its 0.5s duration and real intervening unobserved gaps; not live sensor-to-device latency.

| Injected case | v3.4 incidents / 16 | combined incidents / 11 eligible | slow median s | combined median s | hard only incidents/16 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2x transient | 8 | 11 | 25.276 | 0.5 | 9 |
| 2x persistent | 10 | 11 | 31.340 | 0.5 | 13 |
| .5x persistent | 12 | 11 | 19.212 | 0.5 | 14 |
| gradual persistent | 11 | 11 | 107.118 | 75.314 | 13 |
| 50 Hz transient | 10 | 11 | 31.340 | 0.5 | 16 |
| broadband transient | 10 | 11 | 31.340 | 0.5 | 11 |
| flat transient | 11 | 11 | 19.212 | 0.5 | 16 |

The post-hoc matched subset detecting in BOTH methods: up transient 7 pairs, slow/combined medians 31.340/.5s; persistent 2x 8 pairs, 31.340/.5s; down 8 pairs, 25.276/.5s; gradual 8 pairs 112.186/71.803s (median paired reduction only 5.818s); line and broadband each 7 pairs, 31.340/.5s; flat 7 pairs 19.212/.5s. Selection limits all comparisons. Hard-only line and flat: all 16 detected in median .5s; line protection 1880/1884 windows, flat 1884/1884. Hard-only gain observations are not specific to gain (spectral ratio scale-invariant; amplitude gate/natural changes). Never conflate pre-alert with demonstrated detection. Sham slow/hard/soft/combined transient incidents 4/5/1/2, persistent 5/8/3/4; no injected faults in sham, not proven false alarms.
 
2x transient joint-rest aggregate strong 66/144 slow -> 19/144 combined (matched sham 14/144 -> 12/144). 2x persistent 93/352 -> 27/352 (sham 34 -> 22); line 86/144 -> 11/144; broadband 85 -> 20. Improvements do not establish command risk. Combined detected 11 transient cases per scenario but only 3 recovered after offset in each; delay median 114.652s. Slow up-transient 3/8, median 91.184s. Combined released 1 time while 2x transient corruption applied, 3 while 2x persistent and 1 gradual persistent; slow none in injected scenarios. Thus fails no-premature-release and normal-coverage guard. Hard-only also 2 premature releases during 2x persistent. These are controlled waveform corruptions, not real sensor failures; no inference of independent or clinical safety from repeated windows/scenarios. All four modes retained for analysis, v3.4 remains comparator, no recommendation to deploy any mode.

## Risk and further development
Unchanged 1% wrong-command budget and 10% minimum recall; no new intent-labeled data, no new command acceptance, not certified. Prior released intent 0/5. 72 WAY and 55 invasive runs remain reserved. New metadata screening identifies public HYGRIP with instructed continuous targets, real force, EMG and scalp EEG; verify original release actual force/target sync before new experiment. See data-screening. No verified triple-modality invasive dataset with explicit intent label discovered. Next: current-window hard waveform protection separate from persistent quarantine and soft evidence, event-level evidence sufficiency, recovery revalidation during persistent drift, preserve task activity. Do not tune to run04 results.
 
## Reproduce
Required previous verified source roots and private v3.5 audit/lock. From repo root `PYTHONPATH=. python examples/v360_fetch.py` (new 42 files; no overwrite of prior availability), then `PYTHONPATH=. python examples/v360_audit.py --output results/v360-audit.json --lock benchmarks/background-v360-lock.json`, `PYTHONPATH=. python examples/v360_summary.py`. Output-only variable-shadow correction logged; no change to selection or decisions. Full current experiment artifacts retained privately, not raw human signals in GitHub. 340 tests passed, one skipped, plus both synthetic smoke runs; independent replay is byte-identical for the audit and decision lock.
