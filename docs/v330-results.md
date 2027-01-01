# v3.3.0 results — localized alerts improve external activity coverage, not yet intent or risk
Frozen protocol and selection precede acquisition. All 42 WAY-EEG-GAL nm000979 v1.0.9 assets (434,659,855 bytes) verified against source manifest; all 8 BDF files, paired calibration/evaluation per 4 previously unused participants. Source [NEMAR](https://www.nemar.org/dataset/nm000979), [Luciw et al., 2014](https://doi.org/10.1038/sdata.2014.47). Acknowledge the WAY project FP7-ICT-288551. The new dataset is surface EMG/scalp EEG, not invasive. Signal reading initially failed because BDF force unit was blank, corrected using manifest-verified channels.tsv (N); see reader correction and initial retained artifacts. No protocol or threshold changed.
 
## Retrospective HySER
All 22 prior records reused, 3364 v3.2 locked rows and all block audits exactly reproduced. Of 88 record-array prefix statuses, 70 qualified, counting the same random reference used twice for its MVC record; 85 persistent local alerts (85 record-array instances, including those initially unqualified). 796 full blocks, 108 partial; 1035 repeated array-block discrepancy observations, not statistically independent. No baseline updates (lower scale fixed to isolate localization); upper thresholds unchanged. Per-window fixed/global/local ordinary strong 1019/134/208; 790 local provisional-only, 21 fixed but unresolved. 74 ordinary gains against v3.2 (72 prior provisional, two prior nonordinary others), zero losses. Across all tasks, 490 weak +20 stronger = 510 positive-force windows (including 9 random weak). All 501 MVC positive-force windows:
 
| Development subset (cohort named as in v3.2; both reused here) | Force-positive MVC windows | Fixed | v3.2/global ordinary | Local ordinary | Local provisional |
|---|---:|---:|---:|---:|---:|
| Prior 14 | 275 | 272 | 28 | 82 | 190 |
| v3.2's formerly fresh 8 | 226 | 222 | 63 | 63 | 156 |
| Total | 501 | 494 | 91 | 145 | 346 |

All 54 recovered positive-force MVC windows in the older 14 recordings, zero on the formerly prospective 8. On 2753 low-force windows fixed 452; v3.2/global 38; local 51 (+13, 12 formerly provisional), 383 provisional; these are discordant peripheral evidence, not proven errors. Of all windows, 2227 have zero qualified unalerted arrays; persistent alerts broadly destroy eligibility, not just a localized sensor fault. No promotion for real command use. No proof of improved underlying class separation.

## Prospective WAY — run 01 calibration / run 02 held out per subject
8 records 230/254 valid trials: calibration 107/130 (23 overlap/start exclusions), evaluation 123/124 (one phase order failure). Valid event rows checked against cue rising/falling edges to <=1 sample. 1897 evaluation 0.5s windows; 18/20 EMG channel references qualify across calibration halves (joint rest counts ranged 36–39 per subject). Source run numbering not guaranteed chronological; no dates inferred. No raw EEG analyzed. 434 complete blocks and 108 partial; 5 persistent channel alerts across 2 participants, 29 repeated unit-block observations. 1900 of 2170 units of complete block evidence insufficient external support; note same block can affect five channels.

| Independent modality stratum (event-supported) | Windows | Fixed ordinary high | Global ordinary | Local ordinary | Local provisional-only |
|---|---:|---:|---:|---:|---:|
| Force and motion | 303 | 303 | 206 | 303 | 0 |
| Motion-supported movement | 214 | 214 | 158 | 214 | 0 |
| Stationary force hold | 1 | 1 | 1 | 1 | 0 |
| Joint low-force/low-motion rest | 155 | 9 | 6 | 6 | 3 |
| Rest discordant | 91 | 6 | 4 | 4 | 2 |
| Unsupported or transition | 1133 | 981 | 642 | 979 | 2 |
| All | 1897 | 1514 | 1017 | 1507 | 7 |

Activity-supported total 518/518 fixed and local vs 365/518 global (70.46% -> 100%, +153 windows, +29.54 pp); trial-level any supported detection 123/123 local vs 76/123 global, unchanged from fixed. 101 trials contain jointly quiet rest, 5 have ordinary strong under both global/local, 7 under fixed. The strict global comparator requires *all* channels qualified and unalerted, so one unavailable channel can eliminate a whole run. This is a targeted ablation of aggregation, not a comparison with general state-of-the-art or an improvement over fixed on positives. Coverage gains occur in two of four people (sub-01, sub-04); sub-02/03 unchanged. No statistical independence of adjacent windows/trials or population-level inference. Force and positional evidence are separate instruments, but event timings derived from them; not independent ground truth. Comparison does not prove real sensor drift, muscle quiet, or new voluntary control intent. One stationary-hold window means stationary contraction performance is essentially unevaluable; 1133/1897 windows lack the predeclared activity support category. No posthoc thresholds relaxed. Independent 4 persons with 2 runs each, not longitudinal validation. Local alerting is not adaptive reference recovery.
 
## Risk and reproducibility
No neural decoder refit or commands released; prior 0/5 released intended-event recall, 1% wrong-command budget and 10% minimum recall retained, not jointly certified. 55 reserved invasive recordings (22 nm000397, 33 nm000416) unchanged. 100 other multimodal WAY runs remain unopened (108 multimodal in source, 8 used); future cohorts must be separated before any tuning. No new verified invasive neural+EMG+force+kinematics data. 290 tests passed, 1 skipped; 16 new; prefix 0 and 100 smoke runs successful. Final primary result and lock replay byte identical. Commands: `PYTHONPATH=. python examples/v330_fetch.py`; `PYTHONPATH=. python examples/v330_audit.py --output results/v330-audit.json --lock benchmarks/background-v330-lock.json`; `PYTHONPATH=. python examples/v330_summary.py`. Requires verified earlier v3.2 data/lock and pinned WAY manifest. Private results and signal payload not pushed.
