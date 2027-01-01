# v3.5.0 — controlled drift exposes detection delay; efficient recovery candidate not superior
Protocol, sample selection and stress implementation locked before signal-level analysis. WAY-EEG-GAL nm000979 v1.0.9: all 62 selected assets verified (612,905,647 bytes), 12 new BDF recordings, first use of people 09–12; run01 calibration, run02 and 03 held out separately, reset state at each record. Source [NEMAR](https://www.nemar.org/dataset/nm000979), [Luciw et al. 2014](https://doi.org/10.1038/sdata.2014.47); acknowledge WAY FP7-ICT-288551. All 12 source people now used at least once; 80 remaining multimodal recordings unopened, not all subject-independent. Dates/order not inferred. Calibration 106/130 valid trials, evaluation 231/254 valid trials (23 overlap/start exclusions), 3754 evaluation windows, all 20 participant-channel references qualified (40 record-channel instances). Prior 8 WAY pairs exactly reproduced, 3602 rows/1003 blocks both comparator streams; 3364 locked HySER rows unchanged, not freshly read. Source is noninvasive and not intent-ground-truth; no scalp or invasive neural decoding here.

## Natural alert and local recovery
All-window strong fixed/permanent/v3.4 block/v3.5 window: reused 2947/2923/2923/2923 of 3602; fresh 3037/3036/3036/3036 of 3754. New force/motion support 1156/1156 all comparators including 3 old stationary labels; joint quiet rest 4/195 each. Provisional only 1 new /24 reused each. New 4 local alerts on initially qualified channels, one release by each reversible model, same channel, same recorded sample (sub-12 run03, EMG_CED), no re-alert. Unlike prior v3.4 prospective cohort, actual eligible alert exposures present, but sparse. Reused v3.4 three releases, one re-alert; candidate one release (of three qualified alerts), no re-alert; 55 windows lost an additional ordinary channel vs v3.4, none gained at channel level, no aggregate windows gained/lost. Fresh no channel/window improvement. Candidate does not relax total six windows / three segments, high/q75 frozen; window-specific contradiction resets prevent some pooled-block releases. This is a negative result for efficiency; do not replace v3.4. Synthetic sparse eligible-window case can release when old 2s block pooling cannot, but that benefit does not generalize to these natural trials. No causal identification of actual sensor drift.

## Controlled feature-level gain perturbations on held-out human data
16 target-record exposures (first 2 initially qualified channels per each of 8 runs), 6 scenarios each; 96 total: 64 injected gain scenarios, 32 sham horizons. Same real measured SD bins multiplied by 2 or .5, mathematically equivalent to constant gain within each complete window, not physical experimental sensor faults. Target-only local replay exact by separability/sham checks; other channels and force/position unchanged. All denominators repeated within four subjects, not independent exposure samples. No prealert in any target scenario. Event timings at completed block end. All 3 comparators use same alert trigger.

| Scenario | Alerts /16 | Cases with >=2 eligible full blocks /16 | v3.4 recovered after offset | v3.5 recovered after offset | v3.4/v3.5 release while injected fault |
|---|---:|---:|---:|---:|---:|
| Sham transient horizon | 1 | 8 | 0 | 0 | n/a |
| Sham persistent horizon | 3 | 12 | n/a | n/a | n/a |
| 2x transient | 8 | 8 | 3/8 | 3/8 | 0/0 |
| 0.5x transient | 8 | 8 | 3/8 | 3/8 | 0/0 |
| 2x persistent | 10 | 12 | n/a | n/a | 0/0 |
| 0.5x persistent | 10 | 12 | n/a | n/a | 0/0 |

Median detected latency 67.976s transient, 115.456s persistent (each direction) from first affected grid window to completed alert; whole-block exposure opportunities limited, distinct segments also needed. Permanent releases zero by construction. Transient 16 detected episodes still alerted at offset, 6/16 recovered with each reversible method (duplicated directions); median 127.644s block vs 174.536s window. Not the same recovered recordings: in each direction one window-only recovered case, one block-only, two shared. Shared recoveries slower by 46.892s and 32.382s with window. No recovery while corrupted across 32 persistent or 32 transient scenarios, not a guarantee or formal upper bound. No positive efficiency claim. 
Important adverse proxy evidence: in matched joint-rest windows, sham transient 2/118 aggregate ordinary strong vs 2x transient 62/118 (61 target), down 1/118; sham persistent 6/300 vs 2x persistent 97/300 (95 target), down 4/300. Same for all alert mechanisms. Not commands, proof of muscle quiet, or independent samples. Delay and false-looking evidence before sufficient alert are major limitations; do not assert safer system. Actual gain amplification creates high-activity threshold crossings, so matching fixed high is not fault robustness. 
 
## Force-change evidence
All 12 people's calibration variability gate qualified (new 12/39/19/14 calibration-only stable pairs for four people; repeated trials not independent). Reused 626 guarded hold windows: 456 insufficient contiguous,139 force/anchor unsupported,10 unresolved,20 within envelope,1 transient return,0 sustained adjustment. Fresh 645 hold windows:
 
| Change proxy | Windows | Distinct trial occurrences within category |
|---|---:|---:|
| Insufficient contiguous hold | 462 | 231 |
| Unsupported force or anchor | 149 | 149 |
| Unresolved | 9 | 9 |
| Within calibrated envelope | 23 | 22 |
| Transient return | 1 | 1 |
| Sustained change, stable posture | 1 | 1 |
| Sustained change, motion-associated | 0 | 0 |

Only 25 labeled mechanically interpretable windows of 645 (3.88%). All 25 ordinary under all comparators, including the one sustained grip adjustment candidate (same source event also v3.4 loaded hold, not stricter ten-bin force stable). New v3.4 labels intact 209 sustained loaded/165 strict; no new control-intent class. Across both cohorts 43 within envelopes, 2 transient returns, 1 sustained candidate; sparse/same trial conditions and proxy labels cannot demonstrate voluntary adjustment or intention. Force and position evidence are separate instruments, but source timings derived from them. The duration requirement and stable anchor, force and trajectory gates cause severe attrition; don't lower the thresholds after inspecting these held-out cases. 
   
## Reproducibility and risk
Preserve 1% wrong-command budget, 10% min intent recall, prior 0/5 released recall, no fresh command or certificate. 55 reserve invasive records untouched. 326 tests pass /1 skip (18 new), CPU prefix 0/100 smoke pass, byte-identical final primary results and lock. No raw signal payload in Git or private ZIP. Commands: `PYTHONPATH=. python examples/v350_fetch.py`; `PYTHONPATH=. python examples/v350_audit.py --output results/v350-audit.json --lock benchmarks/background-v350-lock.json`; `PYTHONPATH=. python examples/v350_summary.py`. Requires prior verified WAY recordings, v3.4 result and lock, pinned source manifest. Further development: preserve v3.4, detect gain/quality anomaly earlier with independent monitoring, calibrate evidence availability, seek longer explicit hold-adjustment trials with actual intention labels, no posthoc adaptation to held-out tests.
