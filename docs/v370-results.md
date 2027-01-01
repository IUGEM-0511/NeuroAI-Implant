# v3.7.0 — graded protection preserves activity, fault coverage/recovery tradeoff remains
## Cohort
8 new WAY run05s (same previously used subjects 05–12; run independence not new people or verified dates). 42/42 source files verified; 224/254 valid trials (30 excluded by unchanged QC); 3458 windows; 38/40 qualified anchors. Separate prior run01 calibration. Prior run04 exact replay: 3284 prior baseline rows, 902 paired block entries, both slow and combined state/decision fields and events checked exactly (JSON array normalization only). 64 unused WAY and 55 reserved invasive runs; no new invasive model.

## Natural behavior
Ordinary activity OR across locally eligible EMG channels, not true intent or commands.
| Stratum | n | slow v3.4 | combined v3.6 | instant | graded legacy | graded strict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All windows | 3458 | 2786 | 2691 | 2785 | 2760 | 2758 |
| Joint quiet | 172 | 11 | 4 | 10 | 6 | 6 |
| Physical activity | 1187 | 1169 | 1154 | 1169 | 1169 | 1169 |
| Loaded hold | 205 | 204 | 202 | 204 | 204 | 204 |
| Physical activity ordinary unit-windows | — | 4150 | 2810 | 4146 | 3494 | 3482 |
Strict recovers 672 activity unit-windows over combined (+23.91%), retains 83.90% of slow evidence vs 67.71% combined, restores aggregate activity to slow 1169/1187 (98.48%), but still loses 668 slow activity unit-windows and has greater quiet discordance than combined (6 vs 4). Instant masks only 29 natural unit-windows all strata (7 on physical activity), 4 accepted activity unit-windows lost. Combined 24 local isolates/9 releases; graded legacy 11/1, strict 11/0; slow 6 alerts/0 releases. Strict may retain actual or spurious persistent isolation indefinitely. Development run04 (descriptive): combined 1146/1160 physical activity, strict 1160/1160; unit-windows 3020 to 3599 vs slow 3825, joint quiet 11 to 15 vs slow 17. No inference of real biological false positive absent ground truth.

## Controlled waveform stress
144 matched scenarios on first two qualified channels each new run; 112 injected and 32 sham; unchanged injection family, horizon and labels. Incident denominators exclude pre-existing persistent isolation: slow 0/16 pre, combined 6/16 pre, strict 2/16 pre. Effective event includes instantaneous masks or new union persistence at window completion; persistent-only events reported separately. Nominal window 0.5s; not real device latency.
| Case | slow incidence/16 | combined incidence/10 | strict incidence/14 | slow / combined / strict median s | combined / strict protected windows |
| --- | ---: | ---: | ---: | ---: | ---: |
| up transient | 4 | 10 | 12 | 34.236 / 14.205 / 23.391 | 1871/2004 vs 1509/2004 |
| up persistent | 8 | 10 | 13 | 121.272 / 14.205 / 29.388 | 5331/5464 vs 4817/5464 |
| down persistent | 8 | 10 | 12 | 121.272 / 14.205 / 23.391 | 5316/5464 vs 4615/5464 |
| gradual persistent | 8 | 10 | 13 | 283.228 / 101.355 / 105.064 | 4449/5464 vs 3799/5464 |
| line transient | 4 | 10 | 14 | 34.236 / .5 / .5 | 1998/2004 vs 1747/2004 |
| broadband transient | 4 | 10 | 12 | 34.236 / 14.205 / 17.394 | 1871/2004 vs 1527/2004 |
| flat transient | 4 | 10 | 14 | 34.236 / .5 / .5 | 2004/2004 vs 2004/2004 |
Instant-only line & flat detected 16/16 median .5s; line exposure protection 1074/2004 (amplitude condition sometimes not met), flat 2004/2004. Strict 0 premature persistent union releases in injected scenarios vs combined 1 in gradual, legacy 1 in gradual; slow also 0, separate one-window masks ending are not persistent releases. v3.6 had 3 early releases under persistent up gain in prior run04, not replicated on new run05; cannot claim eliminated on prior data. Transient detected recovered after offset strict vs legacy: up 2/12 vs 6/12; line 1/14 vs 5/14; broadband 2/12 vs 6/12; flat 2/14 vs 6/14. Detected transient subjects not independent; some never established persistent state. Strict trades restoration for more conservative evidence; fails preservation of full anomaly protection. Up transient quiet aggregate ordinary 53/98 slow, 6/98 combined, 24/98 strict; up persistent 124/256, 8/256, 29/256. Sham transient 4/98, 0/98, 0/98, respectively. No deployment promotion; v3.4 remains comparator.
 
## Verification and risk
Prior 1% wrong-command budget and 10% true-intent minimum recall unchanged, no new command or independent risk certificate (historical released 0/5). 357 tests pass, one skipped, both CPU synthetic smoke checks, byte-identical audit and decision-lock replay. New code and data selection sealed before analysis. Prior event serialization type normalization logged. Retain current experiment, no tuning on run05. Next: decouple protection confidence from the persistence counter, track lower-confidence input as provisional evidence with explicit no-command status, recover quality without premature release; use instructed target and independently measured force from HYGRIP when source access verified.
 
Post-hoc paired latency among jointly detected, incident-eligible cases: strict minus combined median paired delay +16.666s (8 pairs, up transient), +16.894s (9, up persistent), +16.894s (9, down), +15.820s (9, gradual), +16.666s (8, broadband), 0s (10 each, line/flat). This avoids comparing only different successful subsets, but remains conditional and descriptive.

HYGRIP original metadata available, source file acquired in ranges to 99.638% but 16MiB missing after bounded retries; full MD5 unverified, no signals opened and no 3-way synchronization evidence. NEMAR conversion explicitly lacks actual/target force signals (7/8 metadata verified); no substitution. Clock helper synthetic test only. See separate screening and prospective protocol. All 14 HYGRIP people remain unopened for raw analysis.
