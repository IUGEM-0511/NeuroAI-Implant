# v2.5.0 results — stronger plateau assumptions fail coverage; event risk exposes evidence insufficiency

Research-only retrospective behavioral proxies. The 73 recordings were already inspected in v2.4; no fresh independent neural test cohort. No clinical, real command, chronic stability, or subjective new-intent claims. No reduction in 1% error risk or 10% recall requirements.

## Full invasive cohort and fixed labels

nm000405 v1.0.3, 16 participants, 73 runs, 20,504.031 seconds, 101,401 slots. All 367 source assets verified, every full v2.4 partition regenerated and compared exactly to its lock. Raw/clean same-sensor force; no EMG, no independently established delays. 54 runs had two valid raw/clean hand pairs under fit normalization, 10 had one, 9 had none; missing/invalid pairs cannot supply quiet evidence. All partitions and source/audit/test run assignments unchanged.

| State | v2.4 | v2.5 stable-evidence candidate |
|---|---:|---:|
| Rest | 54765 | 54765 |
| Locked pre-force-onset target | 1581 | 1581 |
| Hold | 2292 | 3 |
| Pre-force-release | 1622 | 1622 |
| Unknown (including any possible force change) | 41141 | 43430 |
| Known | 60260 (59.43%) | 57971 (57.17%) |

All three confirmed plateaus are high/mixed levels, no low holds recovered, 2289 old hold labels moved to unknown. Zero force-change candidates meet all rules; this is **not evidence that no force changes occurred**. The method fails recovery (0 added known; no new targets by design). v2.4 2/73 vs v2.5 0/73 complete five-partition coverage gates, 1/16 vs 0/16 anchors, 0/10 vs 0/10 run-disjoint groups. No revised neural model fit. Reject candidate, retain prior locked labels for comparison, don't diminish evidence thresholds post hoc.

## Post-result diagnostic audit (not a revised candidate)

Ordered predicate attrition on just the 2292 previous hold slots, using unchanged definitions; intersection counts, not unique causal effects or an optimized threshold.

| Cumulative check | Surviving old hold slots |
|---|---:|
| Raw/clean compatible, support inside split, finite paired views | 2292 |
| Other hand quiet | 2143 |
| Matched continuous engagement | 677 |
| No consensus onset/release in support | 461 |
| Both force traces satisfy 1.35s stability/range requirements | 3 |
| Paired median agreement, no change overlap | 3 |

Stable plateau support is particularly restrictive, and many slots lack a witnessed shared low-force engagement. Normalization from q20–q95 is not physical MVC/force; differences in preprocessing and short natural force profiles can impede the predicates. Rejecting ambiguous behavior is appropriate, but such coverage collapse is not an improvement. Develop local fluctuation-aware evidence with calibrated sensors; do not use these repeatedly used test records to optimize or claim independent verification.

## Noninvasive independent EMG/force evidence, not neural validation

The same three NinaPro DB2 exercise D recordings from nm001298 v1.0.2 previously screened in v2.3, 1308s, 12 surface EMG + 6 force sensors per record. Verify pinned payloads/metadata again. Separate sensor EMG envelope support on a single measured force channel candidate. No EMG as neural features; no independent timing calibration; per-channel observations can be correlated and may duplicate physiological episodes. These are descriptive channel-events, not independent subjects or actual control intentions.

| Force candidate | All partitions EMG supported / candidates | Last partition EMG supported / candidates |
|---|---:|---:|
| Single channel stable hold | 50/73 | 4/4 |
| Single channel low hold | 44/67 | 4/4 |
| Single channel change | 6/14 | 1/1 |
| Max-over-channel aggregate hold | 7/7 | 0/0 |
| Max-over-channel aggregate change | 0/4 | 0/0 |

Single-channel changes 12 rising, 2 falling (14 channel-events); 6 jointly active and directional EMG concordances, 8 lacking such support. Max aggregation is a different stream, not independent validation; all 4 aggregate change candidates lacking directional activity conjunction. All 7 aggregate hold candidates lie in fit/selection. Last partition sample size tiny and reused, no independent inference or risk claim. Force+EMG corroborates activity, not subjective new command. No cross-cohort sensor stitching.

## Slot versus event/block risk

Use one qualifying v2.4 anchor binary baseline (old-label fit, new evaluation labels), with same neural features. v2.5 no eligible new model, so this is not a paired comparison of model performance. Tune threshold infeasible; actual tested policy reject-all. Report non-deployable diagnostic threshold separately.

| Evaluation | Wrong slots / slots | Wrong 1s blocks / blocks | Target-event recall |
|---|---:|---:|---:|
| Diagnostic tune | 16/372 (4.30%) | 14/75 (18.67%) | 2/12 |
| Diagnostic test | 14/372 (3.76%) | 13/75 (17.33%) | 1/5 |
| Actual audit candidate | 0/372 | 0/75 | 0/12 |
| Actual test candidate | 0/372 | 0/75 | 0/5 |

75 blocks include one shorter final block. A block containing valid target and wrong background acceptance is still erroneous. Recall counts each original unique forecast onset event once; slot and target-event recalls coincide for these original labels. Different denominators mean 1% block risk is not interchangeable with 1% slot risk; no independence of blocks or clinical rate. Under nominal one-sided binomial alpha .05/1536 and zero errors, 1029 independent exposures per risk endpoint needed. Audit all-slot upper bound 2.739%, all-block 12.870%, recall lower bound zero; zero hold/change observations give upper bound 100%. Actual gate 0/1. Unknown and change accepts counted pessimistically as wrong. No threshold selected on audit or test.

Run-disjoint candidate audit: 12 distinct recordings from 10 compatible groups, 9037 slots, 1828 decision blocks incl 40 shorter; 158 target events, 177 release slots, 0 hold and 0 change slots. Separate test: 16 records, 10989 slots, 2228 blocks incl 55 shorter; 184 target events, 171 release slots, zero hold/change. All ten groups fail required coverage; zero fitted models, zero actual additional audited exposures. Counts across individuals are descriptive only, no statistical pooling.

## Data acquisition review and follow-up

Screened a new independent invasive candidate [nm000397 v1.0.2 (Murphy et al.)](https://www.nemar.org/dataset/nm000397?v=v1.0.2), [Dryad source](https://doi.org/10.5061/dryad.nq4fs). Downloaded and checksum-verified 140 metadata assets (46 channel tables, 46 JSON descriptions, 46 events tables, README and dataset description), four participants, 32 executed and 14 imagined task blocks, 1426 event rows (not necessarily 1426 movement trials). All 46 list SEEG plus a dynamometer channel; none declare EMG. No neural/force payload was downloaded or analyzed for this cohort; not admitted as invasive EMG+force validation. The task annotations and distinct executed/imagined blocks make it a valuable future force and cue proxy cohort, with unknown connected SEEG channels and no EMG-based confirmation of muscular inactivity.

Two direct triple-modality literature leads: [Flint et al., Extracting kinetic information from human motor cortical signals](https://www.sciencedirect.com/science/article/pii/S1053811914006326) (ECoG + grip force, EMG for seven subjects, acquisition described in article; no verified open payload obtained) and [Subthalamic nucleus beta and gamma activity is modulated depending on the level of imagined grip force](https://pmc.ncbi.nlm.nih.gov/articles/PMC5429975/) (LFP, dynamometers, EMG; data upon request per paper, no request sent). The latter explicitly reports data access on request, not a verified download. [NM000445](https://www.nemar.org/dataset/nm000445) has thalamic LFP/EMG/hand acceleration but no measured force identified; [HYGRIP nm000799](https://nemar.org/dataset/nm000799) measures EEG/EMG/force, not invasive. No qualifying synchronized triple-modality open invasive dataset admitted, no data synthesized from different individuals or separate recordings. Metadata-only screening is not independent human neural validation. 

## Reproduction and decision

Reproduce from existing verified manifests and v2.4 lock (private archive):
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.force_reengagement --root data/nm000405-v230 --prior benchmarks/force-phases-v240-lock.json --aux data/nm001298-v210 --lock benchmarks/force-reengagement-v250-lock.json --output results/v250-reengagement.json
python -m unittest discover -s tests -v
```
Use new output paths for replay. Private archive contains full lock, result/replay, original v2.4 lock, pinned manifests, posthoc diagnosis and metadata screening scripts. No raw human signals published. Local test suite 206 tests (205 passed, 1 skipped); zero- and few-shot smoke commands passed; second full replay byte-identical to first lock and result. Software repeatability is not independent biological replication.

Next v2.6.0: prioritize robust local force-variation modeling with measured noise/scale, independent EMG corroboration and task-defined movement initiation after ongoing force, plus adequate event-level effective sample sizes. Prespecify on fit/selection only, reserve new data for independent confirmation; avoid increasing model complexity or tuning on these reused tests. Do not conclude the research or claim a safe controller.
