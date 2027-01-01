# NeuroAI-Implant

**v3.7.0 — graded waveform protection and physiological evidence preservation**

Independent open-source software research for intracortical brain-computer interfaces (iBCI), separate from [NeuroAI EEG](https://github.com/IUGEM-0511/NeuroAI). We study retrospective neural decoding using public recordings; no implantation, stimulation or physical device control.

## Research questions

1. Can decoding retain performance on new days with little or no repeated calibration?
2. Can the decoder tolerate unavailable and degraded electrode channels?
3. Can valid intent recall improve without increasing erroneous-command risk at a prespecified operating point?

v3.7.0 separates instantaneous waveform masks from corroborated persistent isolation and compares legacy and strict recovery on held-out human EMG, with unchanged offline controlled corruption. Research-only; no device/clinical claims. Historical v0.10.0 remains unchanged; subsequent numbering uses decimal carry.

## v3.7.0 evidence — activity restored, protection/recovery tradeoff remains

8 new WAY run05s, previously enrolled subjects (not new people/dates), 42 verified files, 224/254 valid trials, 3458 windows, 38/40 qualified anchors; exact prior replay 3284 rows/902 blocks and slow/combined events. Held-out physical activity slow/combined/strict 1169/1154/1169 of 1187; ordinary evidence 4150/2810/3482; joint quiet strong 11/4/6 of 172. 144 matched scenarios, 112 injected, 32 sham; 6/16 pre-isolated combined vs 2/16 strict; line and flat median .5s, gain and broadband slower than combined; strict 0 persistent premature releases vs combined 1 (gradual), but lower effective fault-window coverage and sparse recovery (up transient 2/12 vs legacy 6/12). No promotion. 64 unopened WAY runs and 55 invasive reserves; no new commands; 1% risk / 10% recall requirements not certified. 357 tests passed, one skipped, two synthetic smokes, byte-identical replay. HYGRIP original source metadata verified but 16MiB of 4.64GB missing after bounded retries; no full checksum, no signal analysis or three-way sync result. NEMAR derivative lacks both force trajectories; immutable source selection and clock helper retained.

- [Locked protocol](docs/v370-protocol.md)
- [Selection](docs/v370-selection.json)
- [Results](docs/v370-results.md)
- [HYGRIP source and metadata](docs/v370-hygrip-screening.md)
- [HYGRIP analysis gate](docs/v370-hygrip-audit-protocol.md)
- [Replay type correction](docs/v370-replay-correction.md)

## v3.6.0 evidence — fast protection works for some injected corruption, coverage and recovery guards fail

8 new WAY run04 recordings (8 previously enrolled people, not new subjects/dates), 42 verified files, 212/260 valid trials, 3284 windows, 38/40 qualified anchors. Prior baseline replay: 3754 rows / 1018 blocks. 144 scenarios (112 injected, 32 sham), first two qualified channels each run. Hard-only detects 16/16 line and flatline cases at median 0.5s; combined already isolated 5/16 before injection, 11/11 eligible incidents detected at median 0.5s for abrupt gain/line/broadband/flat, gradual 75.314s. Natural joint-quiet ordinary 17/219 -> 11/219; supported activity 1160/1160 -> 1146/1160, ordinary units 3825 -> 3020, hold coverage 205/205 unchanged. 24 fast isolates, 13 releases; 3 combined releases under persistent 2x corruption, slow zero. Fail normal-coverage and premature-release guards; retain v3.4 comparator, candidate diagnostic only. 72 WAY and 55 invasive records reserved. No new intent decoder or command; 1%/10% requirements not certified. 340 tests passed, one skipped; both synthetic smokes; byte-identical audit and lock replay.

- [Locked protocol](docs/v360-protocol.md)
- [Selection](docs/v360-selection.json)
- [Results](docs/v360-results.md)
- [Data screening](docs/v360-data-screening.md)
- [Output-only correction](docs/v360-serialization-correction.md)

## v3.5.0 evidence — recovery candidate fails efficiency; gain drift exposes delay
 
12 new WAY recordings / 4 fresh people 09–12; 62 verified assets; 8 held-out runs, 231/254 valid trials, 3754 windows; all 20 participant-channel anchors qualified. 8 reused WAY pairs: 3602 exact prior rows/1003 blocks, 3364 HySER rows locked. New natural 4 qualified alerts, 1 release both v3.4/v3.5, no new aggregate coverage; reused releases 3 -> 1 and 55 windows lose additional ordinary channel. Offline gain stress on 16 target-run instances, 96 scenarios incl 32 sham horizons: 8/16 each direction transient detected, 10/16 persistent detected; median 68/115s. Both reversible methods recover 6/16 detected transient, median delay 127.6 -> 174.5s, no releases while injected (not a certificate); sham rest ordinary 2/118 -> 62/118 2x transient, 6/300 -> 97/300 2x persistent. Negative efficiency result, retain v3.4. New 645 guarded hold windows: 23 within envelope, 1 transient return, 1 sustained stable-posture grip change, 9 unresolved, 611 insufficient/unsupported; no true intent labels. 80 unused WAY multimodal recordings and 55 invasive reserves untouched. No new commands; 1% risk / 10% recall not certified. 326 tests pass, one skipped, byte-identical replay.
 
- [v3.5.0 locked protocol](docs/v350-protocol.md)
- [v3.5.0 selection](docs/v350-selection.json)
- [v3.5.0 results](docs/v350-results.md)
- [Preanalysis stress implementation](docs/v350-stress-implementation.md)
 
## v3.4.0 evidence — sustained loaded-hold evidence recovered, alert recovery not independently confirmed

Reused 22 HySER and 4 WAY pairs, exact 5261 v3.3 rows/1446 blocks. New WAY 8 runs/4 new people (05–08), 42 verified assets; 105/136 valid evaluation trials, 1705 windows; 18/20 qualified EMG channels. HySER 0 releases of 85 local alerts (67 initially qualified); historical WAY 3 releases in 2 channels, 1 re-alert, 128 windows gain an ordinary channel but no new aggregate ordinary window. New WAY one initially unqualified alert, zero eligible recovery opportunities, zero releases. Fixed/permanent/dynamic all-window ordinary 1433/1416/1416, supported movement 465/465/465, joint rest 9/4/4. No overall coverage gain from release. New hold proxy calibrates task-specific position spans on stable forces, cap from actual movement, requires consecutive 0.5s windows; same sustained criteria with rest-motion thresholds 0/0 reused/new, calibrated hold 124/94 windows (106/81 trials), stricter force stable across 10 bins 103/76. Original stationary-force label 1/0, differing definitions, no actual intent or immobility truth. All loaded windows strong under all comparators. 92 unused WAY multimodal runs and 55 invasive reserves unopened. No new commands; 1% risk/10% recall not certified. 308 tests pass, one skipped; byte-identical replay.

- [v3.4.0 frozen protocol](docs/v340-protocol.md)
- [v3.4.0 selection](docs/v340-selection.json)
- [v3.4.0 results](docs/v340-results.md)
- [Preanalysis secondary pair check](docs/v340-secondary-hold.md)

## v3.3.0 evidence — local alerts preserve cross-apparatus activity but not intent
 
22 reused HySER records, all 3364 v3.2 rows and block audits exact. Positive-force MVC ordinary strong 91/501 -> 145/501, gains all in older 14 records (28 -> 82); v3.2 formerly prospective 8 unchanged 63/226. Low-force ordinary 38 -> 51/2753; not false commands. 85 local record-array alerts, 2227 windows no qualified unalerted unit; fixed thresholds, no baseline recovery. New WAY-EEG-GAL: all 42 source assets verified, 8 recordings / 4 people, run 01 calibration and run 02 evaluation, 123/124 valid evaluation trials, 1897 windows. 18/20 qualified EMG references; 5 persistent local alerts. Independently force/motion-supported activity: fixed/global/local ordinary 518/365/518 of 518; supported trials 123/76/123 of 123. Jointly quiet rest 9/6/6 of 155, provisional 3; stationary force only 1 window, 1133 unsupported/transition. Gains in two participants; global all-or-none gating ablation, not improved fixed or actual intent. 55 reserved invasive recordings untouched; new WAY is noninvasive, no new commands, risk policy 1%/10% still uncertified. 290 tests pass, one skipped; byte-identical replay. Source-format-only reader correction retained.

- [v3.3.0 frozen protocol](docs/v330-protocol.md)
- [v3.3.0 selection](docs/v330-selection.json)
- [v3.3.0 results](docs/v330-results.md)
- [BDF structural correction](docs/v330-reader-correction.md)

## v3.2.0 evidence — complete 2s blocks, no recovery, ordinary activity coverage declines

22 verified HySER records (14 reused, 8 new, 2 new subjects, 899.41s / 1256 new eval windows); prior 2108 comparator rows exactly reproduced. 796 complete blocks, 108 partial; 320 complete MVC blocks that v3.1 10s rule could not obtain. 347 repeated cross-segment discrepancy flags; zero accepted updates/recoveries. New ref states 265 qualified, 677 suspended, 314 unqualified. Prospective positive-force MVC 226 windows: fixed strong 222, v3.1 ordinary strong 184, v3.2 ordinary strong 63, provisional strong 156, 6 unqualified / 1 unknown. Provisional 38 from formerly unqualified, 118 downgraded from ordinary; diagnostic only, not intent, coverage or command acceptance. Negative result: do not promote. Synthetic identical activity/gain observations cannot distinguish physical cause. WAY-EEG-GAL separate 602-asset manifest and five metadata verified, no signal acquisition; no invasive triple modality identified. All 55 reserved invasive runs untouched. 1% risk and 10% recall unchanged, not jointly certified. 274 tests pass, one skipped, 16 new; byte-identical replay. Output-only serialization correction retained.

- [v3.2.0 frozen protocol](docs/v320-protocol.md)
- [v3.2.0 results](docs/v320-results.md)
- [v3.2.0 selection](docs/v320-selection.json)
- [cross-apparatus source screening](docs/v320-data-screening.md)
- [output-only correction](docs/v320-serialization-correction.md)

## v3.1.0 evidence — guarded reference transfer fails; zero successful updates

All 14 HySER recordings verified, including 8 new (two new people, two dates, random and MVC, 899.41 s), 1256 new evaluation windows. No independent invasive+EMG+force access established; 55 reserved invasive runs remain untouched. Five of ten random refs fail prefix stability; 0/5 direct date transfers, 2/5 local fallback, 3/5 unqualified. New 923 low-force windows: 164 supported quiet, 171 sustained discordance, 588 ambiguous. On common qualified low-force windows, fixed/v3.0 dynamic/v3.1 strong-burst 28/68/28 reused, 49/70/49 new random, 57/59/57 new MVC; by design frozen high threshold, not better biological discrimination. Zero successful updates; all 40 MVC blocks partial due to source boundaries. Candidate equals fixed locally when qualified; rejects 628/1256 new windows. New MVC positive force strong-burst 128/129 qualified but only 128/275 total; 146 unqualified. Peripheral proxies not control intent. Preserved 1% risk and 10% recall, not certified, 0/5 prior release recall. Prior exact 852 comparator rows; byte-identical replay; 258 tests pass, one skipped. Negative result: do not promote candidate.

- [v3.1.0 frozen protocol](docs/v310-protocol.md)
- [v3.1.0 results](docs/v310-results.md)
- [v3.1.0 selection](docs/v310-selection.json)
- [Acquisition-only recovery](docs/v310-acquisition-addendum.md) and [source screening](docs/v310-data-search.md)

## v3.0.0 evidence — dynamic reference fails to improve new evidence

Frozen selection fully acquired and verified, 46 new runs (12 nm000397 SEEG+force, 28 nm000416 STN LFP+bilateral EMG, 6 noninvasive HySER EMG+force); 3 new peripheral subjects, invasive cohorts reused subjects; no accessible verified intracranial+EMG+force dataset. Force paired quiet baseline gains 139→149 executed / 85→90 imagined; no weak force recovered. 653 new complex motor events: instructed-only 225→222, opposite-only 0→4, bilateral unresolved 238→266, new transition 15→15; reused 3233 rest windows quiet 1078→1003. Independent HySER low-force 835 windows: EMG quiet 427→443, strong/burst 39→80, low-only 64→49, unknown 305→263; only six weak-force windows, one low-only under both. Guarded dynamic reference not demonstrably superior. No actual crosstalk truth; no new command output. 22 nm000397 and 33 nm000416 runs unopened. Preserved prior 1/73 coverage gate, 0/10 cross-group gate, 0/5 released recall; fixed 1% risk / 10% recall not certified. Both result and lock replay byte-identical, 245 tests pass, one skipped.

- [v3.0.0 frozen protocol](docs/v300-protocol.md)
- [v3.0.0 results](docs/v300-results.md)
- [v3.0.0 preselected recordings](docs/v300-selection.json)
- [Acquisition-only amendment](docs/v300-acquisition-addendum.md) and [BDF structural QC](docs/v300-reader-correction.md)

## v2.9.0 evidence — weak force is not a new intent; task rest is heterogeneous

Prespecified 12 fresh nm000397 records (4 individuals, 87 assets, 2047 s) and 28 fresh nm000416 motor recordings (same 7 individuals/14 medication sessions, 5545 s). Force analog and task log are two paths of the same sensor, not independent physiological measurements. 8/12 qualified; 1277 evaluation windows, 50 raw weak, 35 paired weak all in inferred baseline cues (32 from one block), no paired weak in actual or imagined target phases, 850 unresolved. No missing evidence filled. Reused task-rest 3233 EMG windows: 1078 both relatively quiet, 815 unilateral, 215 bilateral unresolved, 4 common waveform suspects, 1121 unknown; 702 at least one side low sustained. Fresh 287 button events: 107 instructed-only vs 141 with old method, zero opposite-only, 103 bilateral unresolved, seven quiet, 70 unknown; prior three common-mode suspects now unresolved, not proven coactivation. No neural decoder trained; 1% risk and 10% recall unchanged, prior release 0/5 and no certificate. Reserve 34 nm000397 and 61 nm000416 runs; latter share subjects. Triple invasive+EMG+force paper identified but data request required, not accessed. Exact replay, 236 tests passed, one skipped. Negative result for useful intent labels; continue research.

- [v2.9.0 protocol](docs/v290-protocol.md)
- [v2.9.0 results](docs/v290-results.md)
- [v2.9.0 pinned selection](docs/v290-selection.json)

## v2.8.0 evidence — scale-only negative result and new independent bilateral EMG analysis

Reused nm000405, 73 runs/16 people/101401 slots, all 367 assets verified. Only 2/146 paired gains qualify (98 insufficient, 43 fail, 3 identity). Raw low suffix 10323 hand-bins, 6848 stored clean medians exactly zero before normalization; cannot prove true physiology lost. Aligned label lock identical to fixed17 v2.6: 467 holds, zero low holds, 1581 onset targets; 11 paired bilateral ongoing slots (3 common-mode suspect, 8 unresolved). Reused nm001093 fixation-based fit EMG refs 3/3, 110 fixation/25 plateau windows with 5/13 EMG support; only 1/5 fixed low axis-slots corroborated within target plateau, no adaptive corroboration. Fresh nm000416 7 people/14 medication sessions/42 preselected runs, 212 verified assets/7971 s; bilateral EMG+trigger only, no force. 307 button events: 162 instructed-only, 3 opposite-only, 88 bilateral, 15 quiet, 39 unknown; naive 272 intended active. Held-out rest 3233 windows, 575 unilateral, 91 bilateral (19 high correlation), 738 any active. No crosstalk or intent truth, no control decoder on new cohort. 89 unused runs in same cohort and all 46 nm000397 reserved; no triple-modality cohort. Neural same 1/73 gate, 0/10 cross groups, released recall 0/5, no 1% risk / 10% recall certificate. Frozen experiment replay identical.

- [v2.8.0 protocol](docs/v280-protocol.md)
- [v2.8.0 results](docs/v280-results.md)
- [v2.8.0 independent selection](docs/v280-selected-runs.json)

## v2.7.0 evidence — negative primary result; paired-view bottleneck identified

All reused nm000405 73 runs/16 people/101401 slots, 367 verified assets. Fixed-17 reproduces v2.6 exactly; 2×2 fixed17/fixed27/adaptive17/adaptive27 hold 467/75/388/65, low hold 0/0/0/0; common grid 100306. Preserve 1581 target, 54765 rest, 1622 release. No new command proxy. Adaptive17 loses 79 old holds and gains none; 113/146 paired fit quiet refs valid. Posthoc hand-slot attrition: one-or-more low views after eligibility 22→66, both views 3→3, none after other-hand quiet. Same reused nm001093 per-axis hold 314/132/104/49, low 110/62/86/47; stricter EMG reference unavailable all 3, high background support 563/583. 1/73 same phase gate; both neural policies infeasible, released recall 0/5, diagnostic 14/372 wrong slots, 12/75 1s blocks, 1/5 recall; 0/10 cross-run gate, no added audit. Fixed 1% risk/10% recall unmet. New nm000416 metadata only (7 people, 131 runs, bilateral EMG + STN LFP, no identified force); all signal payloads untouched, as are all 46 nm000397 invasive recordings. No new independent triple-modality dataset acquired. Candidate not superior to v2.6; preserve as negative result, no test-set retuning.

- [v2.7.0 protocol](docs/v270-protocol.md)
- [v2.7.0 results](docs/v270-results.md)

## v2.6.0 evidence — partial hold coverage recovery and independent noninvasive physiology

Reused nm000405 73 runs/16 people, 101401 slots, v2.5 hold 3 -> 467 (383 fluctuating); v2.4 2292, no low holds recovered. Preserve 1581 onset targets, 476 uncertain force-adjustment slots/293 episodes, no new targets. 1/73 complete gate (one anchor); two binary policies fail joint tune/audit. Diagnostic 14/372 errors for both; 1s wrong blocks 13/75 -> 12/75, recall 1/5; actual reject-all recall 0. Nominal 1057 independent zero-error exposures needed per endpoint; 1828 candidate run-disjoint 1s blocks -> 924 2s/388 5s, 0/10 gate, no actual new audits. Fresh external noninvasive nm001093 (3 participants, 17 verified assets) fixed vs adaptive held-out 7 -> 314 axis-hold slots, 7 -> 309 EMG-supported, unique decisions 7 -> 268 with 263 EMG-supported; EMG background support 563/583, no specificity/intent proof. All 46 nm000397 invasive signal runs remain unopened; no new invasive + EMG + force dataset qualified. 1% risk / 10% recall unmet.

- [v2.6.0 protocol](docs/v260-protocol.md)
- [v2.6.0 results](docs/v260-results.md)

## v2.5.0 evidence — stable force label collapse; event risk exposes audit shortfall

Reused all 73 nm000405 runs, 16 subjects, 101401 slots. Preserve all 1581 onset and 1622 release proxy labels. Candidate sustained-hold count 2292 -> 3, zero recovered low holds or force changes, 0/73 pass new coverage gate (2/73 v2.4); reject candidate. Ordered posthoc audit: 677 old holds have matched engagement after other-hand quiet check, 461 no nearby old event, 3 both traces stable. Noninvasive NinaPro three reused subjects: individual force channels EMG supports 50/73 holds (44/67 low holds) and 6/14 change candidates; no subjective new intent. Reused old-qualified neural binary baseline diagnostic test 14/372 wrong slots vs 13/75 erroneous blocks with 1/5 recall; actual reject-all audit fails; nominal 1029 independent exposures needed per endpoint. 10 run-disjoint groups with 9037 candidate audit slots/1828 blocks, zero fit and actual added audits. New independent nm000397 metadata: 140 verified assets, 46 SEEG+dynamometer runs, no EMG; screened only (no signal analysis). No new independent invasive triple-modality data validated. Fixed 1% risk / 10% minimum recall remains unmet.

- [v2.5.0 protocol](docs/v250-protocol.md)
- [v2.5.0 results](docs/v250-results.md)

## v2.4.0 evidence — four phases, enlarged human cohort, insufficient audit support

Full verified nm000405 v1.0.3: 73 runs / 16 participants, 5.70h, 101401 slots. Preserve all 1581 original joint pre-force-onset target slots. Four-phase strict known 60229 -> background recovery 60260 (+31 hold, no targets); only 1/16 anchors passes complete phase gate (reused anchor), vs 6/16 legacy coverage gates. Paired binary and four-phase models both fail tune and audit, reject all: 0/5 test recall. Non-deployable diagnostic four-phase vs binary has 24 vs 14 errors / 372, same 1/5 recall. 10 compatible participant groups, 9037 candidate run-disjoint audit slots and 10989 candidate test slots across distinct recordings, but 0/10 pass full prefit gate; no additional actual audit exposures. Hold evidence is particularly scarce. Raw/clean are same-sensor views, no independent EMG or trajectory, no verified dates or subjective control intent. Negative result; retain 1% risk / 10% minimum recall; no clinical claims.

- [v2.4.0 frozen protocol](docs/v240-protocol.md)
- [v2.4.0 results](docs/v240-results.md)

## v2.3.0 evidence — synthetic recovery, human proxy failure, two invasive audits

Controlled 4x focal gain step: v2.2-style conditional 1/4 -> channel/force/300ms hold 4/4 matched bursts and unmatched 1 -> 0; pure global gain step unmatched 1 -> 0. No rebase during simulated tonic contraction, but unmatched force-only onset proposals remain and evidence delay matters. New non-invasive NinaPro DB2 exercise D, three subjects: verified force+EMG+ACC, no glove. ACC proxy never meets quiet cutoff; normal candidate known 74/6495, zero targets, 0/3 gate. Exploratory force-only 187 high-force episodes >=0.5s; no verified stationary contraction. New invasive nm000405 six subjects: 14249 slots, joint raw/clean same-sensor force known 10744, targets 253; 2/6 pass label gate and fit neural-only causal model. 0/2 audit pass, both reject all (0/7 test recall); diagnostic thresholds 67/712 errors, 2/7 recall. No clinical or subjective intent claim, no verified four-modality invasive cohort.

- [v2.3.0 protocol](docs/v230-protocol.md)
- [v2.3.0 results](docs/v230-results.md)

## v2.2.0 evidence — conditional recovery helps artificial drift but cannot identify tonic contraction

In controlled 4x gain step, guarded 1/4 -> conditional 4/4 true burst matches, blocked bins 1254/1600 -> 332/1600; one spurious step onset remains. Global tonic contraction can induce invalid rebase; ideal independent simulated gain telemetry prevents it, but no real gain reference is available. Six non-invasive NinaPro DB1 subjects, 30,120 slots: conditional vs guarded held-out glove onset matches ramp 42 vs 30, step 35 vs 30; unperturbed known 739 vs 738, coverage only 2.45%, 0/6 pass. Ten sEEG subjects nm000479 (four new): 7503 slots, redundant same-optical-stream merge recovers 27 including two fit targets; test targets 25 unchanged. 0/10 full coverage gate, no neural fit or audit, 1% risk/10% recall unverified. No real control/clinical/subjective-intent claims.

- [v2.2.0 protocol](docs/v220-protocol.md)
- [v2.2.0 results](docs/v220-results.md)

## v2.1.0 evidence — protected baseline collapses useful coverage

Reused nm000608: guarded reference makes gain-ramp/step label agreement 98.06%/99.10% vs rolling 88.27%/92.76%, but known coverage collapses 495/1339 -> 26/1339, targets 2 -> 0. Guarded ramp has zero common known slots. Reject as over-abstention. New non-invasive NinaPro DB1 EMG+glove, three subjects (not neural validation): independent 500ms onset matches 110/197 EMG proposals vs guarded 16/18, with 200 glove proposals; unknown coverage makes conditional match rate misleading. nm000479 six verified sEEG participants (four new): conservative same-optical-stream redundant joints recover 12/4090 unknown slots, one fit target, no test target; known 1831 -> 1843, target 96 -> 97. 0/6 meet full label gate; no invasive fit/audit; 1% risk/10% recall unverified. No clinical or subjective intent claims.

- [v2.1.0 protocol](docs/v210-protocol.md)
- [v2.1.0 results](docs/v210-results.md)

## v2.0.0 evidence — affine invariance does not imply reliable dynamic onset labels

Reused one nm000608 ECoG/EMG recording. Three causal-local normalizers with consensus agree at six candidate onset clusters, yield two target slots across 1,339 fixed-grid slots, and remain identical under idealized split-constant gain/DC. Within-partition gain ramp/step reduce exact label agreement to 88.27%/92.76% and lose the sole test target. Every partition fails the prefitting coverage gate. New independent nm000531 ECoG+TTL record: all 36 TTL windows internally verified at 0.4/0.5 V, but glove-to-TTL mapping unavailable; no decoder. New nm000479 sEEG/Leap Motion: two distinct participants, full signal/trajectory hashes, marker/sample internal error <=0.5ms; no physical delay ground truth. 0/2 pass coverage, though sub-16 yields 36 covered target slots. No model fit, independent risk audit impossible. Keep 1% risk / 10% recall; neither established; no clinical claims.

- [v2.0.0 protocol](docs/v200-protocol.md)
- [v2.0.0 results](docs/v200-results.md)

## v1.9.0 evidence — reliable onset labels are the bottleneck

Six reused stop-task participants; 169 identical test events, 101 Go. Adaptive 100/200 ms window selection using older blocks: 20/101 Go recall, 17/169 all-event errors vs fixed 200 ms 21/101 and 17/169; independent gate 0/6. Same-stop matched comparisons sparse and inconsistent; strict timing-match sensitivity only two pairs. EMG/kinematic onset not established from button RT. New independent nm000608 human ECoG/EMG record: 270.8 s, 19 neural channels, one label-only EMG channel. Training-only onset detection finds 13 bursts, nine covered target slots, zero targets in 376 test slots, so recall undefined. Source EMG shifts markedly across chronological splits; zero issued commands is not a successful decoder. nm000412 metadata screened but timing alignment unverified; no decoding. No risk-constrained improvement, clinical safety, long-term stability or subjective-intent isolation claims.

- [v1.9.0 protocol](docs/v190-protocol.md)
- [v1.9.0 results](docs/v190-results.md)

## v1.8.0 evidence — early neural signals do not establish intent isolation

Expanded nm000465 v1.0.2 to six metadata-selected participants: 1,052 verified explicit behavioral trials, including 522 from three new participants. Only good DBS channels. Fixed Go cue +200 ms primary, no response or outcome features; same 1% risk budget and >=10% recall. Reused suffix 4/51 Go recall and 3/87 errors, new distinct-participant suffix 17/50 and 14/82. Independent audit 0/6. No superiority over stationary raw under risk constraints. Equal-duration windows and stop outcome strata reveal inconsistent separation; only two strictly timing-agreement matched pairs across six participants. Button-associated phases are not actual muscle movement onset; cues and motor feedback confounds not eliminated. This is a within-recording retrospective study, not chronic or asynchronous BCI control.

- [v1.8.0 protocol](docs/v180-protocol.md)
- [v1.8.0 results](docs/v180-results.md)

## v1.7.0 evidence — separation gains do not establish risk-constrained decoding

Matched 30 date/session suffixes, 1,200 test events (419 targets). Primary regularized multiclass soft score recovers 94/419 targets (22.43%) with 85/1200 errors (7.08%) vs v1.6 34/419 and 33/1200. Raw-space soft score 88/419 and 97/1200; prototype phase-distance macro AUC 0.572 raw vs 0.660 primary, but same-rank PCA 0.664 and unshrunk projection 0.684. Target overlap drops yet background overlap increases on the common complete-support subset. No paired strict risk improvement or independent audit release; gated recall zero.

Reused Go/No-Go and STN stop-task auxiliaries fail independent audit. New independent nm000465 v1.0.2 intracranial LFP auxiliary: three participants, 530 explicit aligned behavioral trials (340 correct Go, 120 successful stop, 70 failed stop); 87 held-out file-order events. Primary 5/51 Go recall, 5/23 successful-stop errors, 2/13 failed-stop errors, 0/3 independent releases. Stop outcomes are task labels; not chronic dates or clinical control. Timing correction and post-cue confounds limit interpretation. Do not pool auxiliary and longitudinal outcomes.

- [Aggregate results and reproducibility](docs/v170-results.md)
- [Frozen protocol](docs/v170-protocol.md)

## v1.6.0 evidence — less overlap is not useful risk-constrained recall

Matched 30 date/session suffixes, 1,200 events (419 targets), 14 participant/task instances. v1.5 dynamic/full reproduces 71/419 target recall and 61/1200 errors. Full-budget target/background shift + normalized-margin candidate 34/419 (8.11%) and 33/1200 (2.75%); exclusive 1/419 and 0/1200. No paired risk-constrained improvement or audit release. Target center shifted on 14/30; 12 with held-out verification show lower residual; full replacement triggered zero times in real data. Target radius available after verification 21/30 vs 19/30 fixed, yet 236 target phases overlap background support. Better geometry alone is not safe decoding.

Reused Go/No-Go auxiliary: 110 file-order test epochs, primary 56/75 Go recall and 14/35 No-Go errors vs v1.5 75/75 and 16/35. New separate STN-LFP stop-signal auxiliary (nm000424 v1.0.1): five metadata-selected participants, 530 verified trial-condition events; 91 held-out events (76 Go, 10 stop with no press, 5 stop with subsequent press). Primary rejects all; background evidence insufficient. These are retrospective condition proxies in intraoperative data, not chronic cortical dates or clinical intent.

- [Aggregate results and reproducibility](docs/v160-results.md)
- [Frozen protocol](docs/v160-protocol.md)
- Private detailed experiments and hashes retained; no raw human data or weights published.

## v1.5.0 evidence — support recovery is not risk-constrained improvement

30 validation suffixes, 14 participant/task instances, 1,200 test events (419 targets); one new metadata-selected, lower-coverage AJILE participant with 108 verified clips across three dates. Balanced source reservation of 50% restores target-radius availability to 25/30 vs 6/30 legacy but raises empirical errors. Dynamic supplemented candidate 71/419 target recall (16.95%) and 61/1200 errors (5.08%) vs legacy novelty 19/419 (4.53%) and 12/1200 (1.00%). Dynamic 340/347 early labels, sufficient full class evidence 1/30; target source support failure on 14/30. No paired strictly improved policy or independent risk audit release; gated recall 0/419. Mixed-day radii exploratory, not valid conformal risk guarantees. Natural movement is not subjective control intent.

Separate instructed Go/No-Go condition auxiliary: 651 complete exported epochs from two eligible participants, 110 held-out file-order test epochs. Dynamic candidate 75/75 Go recall, 16/35 No-Go erroneous events; independent audit 0/2. Figure exports are not dates; this is trial-condition discrimination, not asynchronous command control.

- [Aggregate evidence and reproduction](docs/v150-results.md)
- [Frozen protocol](docs/v150-protocol.md)
- Private detailed results, locks and hashes retained; no raw human data or weights published.

## v1.4.0 evidence — calibration sufficiency limits active acquisition and novelty rejection

29 date/session suffixes (28 reused, one new), 1,182 test events, 408 targets. Equal low/mid/full budgets 79/168/340 whole events per selector, plus 474 tuning and 361 independent audit events. Mid-budget minimum coverage + estimable variation passed 8/29 fixed, 8/29 random, 5/29 predicted-stratified, 9/29 v1.3 soft active, 6/29 constrained active. Full pool only 12/29 (17 lack required background exposures). No trusted candidate adopted. New independent AJILE participant: 3 dates, 216 verified clips, 36 test events; 0/16 recall and 0/36 errors even direct; no safe-control inference.

Prototype without novelty 75/408 recall (18.38%) and 65/1182 errors (5.50%); source-calibrated novelty and all 15 acquisition/size candidates 19/408 (4.66%) and 12/1182 (1.02%). Target radius missing for 10/13 participant/task instances, 23/29 suffixes; all omitted-class challenges degenerate (target support absent). No audit release (0/29), no paired strict improvement. Heterogeneous retrospective behavior proxies, not subjective control intent or clinical safety. New dataset discovery nm001428 inner/attempted speech and cognitive tasks, not verified for longitudinal deliberate motor-command labels.

- [Aggregate results, limitations and replay](docs/v140-results.md)
- [Frozen protocol](docs/v140-protocol.md)
- Private detailed experiments and data hashes retained; no raw human signals or weights published.

## v1.3.0 evidence — acquisition efficiency is not calibrated decoding

Matched prior-version 26 date/session suffixes (1,074 events): active queried 147 whole events, the same as fixed; obtained 61 vs 47 high-score difficult background phases and 37 vs 36 background class-date combinations with >=2 labels. Five target-absent dates permit background-only candidate updates; no trusted updates accepted. Active candidate 63/360 targets and 62/1074 errors vs fixed candidate 64/360 and 62/1074; trusted methods fell back to source prototype (60/360 and 59/1074). Same additional tuning and audit annotation costs.

Independent-participant auxiliary AJILE12 expansion: two previously unused participants, six actual dates, 432 verified clips, two held-out suffixes (72 events, 32 targets). Source direct 18/32 targets and 15/72 errors; trusted active/fixed 15/32 and 6/72; active candidate 15/32 and 5/72 (diagnostic only). Across **28 suffixes and 1,146 test events**, active vs fixed found 67 vs 50 difficult background phases at 161 labels each, identical >=2-event coverage (40 class-dates). Trusted recall 75/392 (19.13%) and errors 65/1146 (5.67%), both selectors identical; no strict paired gain or audit release on any date. Strict gated recall 0/392. Not a clinical safety claim: natural wrist behavior is not control intent, long-rest/ordinary-activity intent labels remain incomplete.

- [Results, data discovery and replay](docs/v130-results.md)
- [Frozen protocol](docs/v130-protocol.md)
- Detailed per-date outcomes and range locks in private archive; no raw human recordings or trained weights uploaded.

## v1.2.0 evidence — coverage and risk, not just separability

Matched reused dates: 20 suffixes, 1,002 events. Direct baseline 56/288 targets (19.44%) and 50/1002 any-error events (4.99%); contrastive source 54/288 (18.75%), 47/1002 (4.69%); hard-negative/trusted fallback 54/288, 48/1002 (4.79%). Date-macro phase AUC improved from .761 to .789 for contrastive; hard-negative .780. Only 1/20 met class-coverage floor and no updates accepted. New independent instructed typing auxiliary: two new people, ten ordinal sessions, 240 trial cue windows, six test sessions and 72 test events (mixed preparation and attempted typing; no longitudinal explicit rest or negative-only exposure). Across all 26 suffixes, trusted updates 0, strict audit releases 0, no paired primary superiority. No clinical safety or prospective control claim.

- [Aggregate results and replay](docs/v120-results.md)
- [Frozen protocol](docs/v120-protocol.md)
- Detailed provenance and per-session outcomes only in private archive.

## v1.1.0 evidence — target evidence recovery is not risk control

20 held-out date suffixes from eight participant/task instances, 1,002 test events. Matched frozen legacy: 44/288 targets (15.28%), 10/1002 errors (1.00% rounded; class caps failed). Current-date direct evidence: 56/288 (19.44%), 50/1002 (4.99%); primary up-to-16-trial update: 30/288 (10.42%), 42/1002 (4.19%). On two new AJILE participants (seven recording dates, 504 verified ECoG clips), direct target evidence reached 26/48 targets (54.17%) but 13/108 errors (12.04%); primary 9/48 and 5/108. Neither paired no-increased-risk superiority nor strict audit passed any test date. Gates reject all (zero recall), not safe useful control. Neural drift 16/20, primary label risk alarms 2/20 with eight observed breach dates; history retained only for frozen legacy on two dates.

- [Aggregate methods, results and replay instructions](docs/v110-results.md)
- Detailed frozen protocol, new data provenance lock and outcomes in private experiment archive; no new raw data, weights or detailed participant/clip metadata publicly uploaded.

## v0.10.0 evidence — historical evidence is not necessarily transferable

17 held-out date suffixes over six participant/task instances. Reused AJILE (seven dates): 36/153 correct target events (23.53% pooled recall) and 1/336 error events (0.298%), vs 30/153 and 0 errors for matched risk-only comparator; ordinary activity exceeded 1% class cap. New AJILE participant (four dates, 192 clips; two test dates): 0/31 targets, 0/72 errors. New Willett attempted single-letter task (existing BrainGate participant, 10 actual dates, 1,489 events; eight test dates): 0/155 targets, 0/934 errors. No gate releases (0/17 dates) and no no-increased-risk superiority. New task explicitly cued vowels, other letters and preparation, without longitudinal doNothing/rest coverage.

On the last single-letter date, pooling 1,199 historical/prefix events with zero errors gives 0.74% all-event anytime UCB under stationarity vs 26.85% drift-reset CS. But the policy rejected all and rest lacked audit exposure; 10% recall floor failed. Discounted effective n = 766.1, or 101.8 under assumed intraday correlation .05. Feature drift flagged 15/17 dates, missing the one observed risk breach; no reliable risk-specific alarm. History fusion alone cannot solve source decoder failure or establish a new-day guarantee.

- [Methods, results and replay](docs/v0100-results.md)
- [Frozen protocol](docs/v0100-protocol.md)
- [New AJILE public clip provenance](benchmarks/ajile-v0100-lock.json)
- [Willett source asset lock](benchmarks/handwriting-v0100-lock.json)
- Private detailed outcome archive; no raw recordings/models uploaded.

## v0.9.0 evidence — uncertainty and calibration limits

At the frozen 1% event risk operating point, selected class-calibrated policy on 659 previously scored Mosaic trials: 6.25% macro recall / 0.175% error (3/56 targets, 1/659 events). On 111 reused held-out AJILE date events: 12.50% recall / 0 observed error (4/32 targets). In 81 simulated loss/noise exposures: 7.79% / 6.56%; alignment and quality/dynamic ablations suppressed recall. Matched empirical global baseline identical to selected policy. On new Miller ECoG, three people with 726 explicitly cued segments (rest, hand/tongue imagery and actual movement), 93 held-out imagery events (22 targets) and 363 non-command task-shift events: all rejected. No verified cross-date split in Miller.

All eight subject audit gates failed despite zero audit errors: simultaneous 95% all-event risk upper limits 9.49–43.77%, above 1%. Single endpoint at zero observed errors requires 299 independent events to bound 1%; six-endpoint family requires 477 per 1% endpoint. Correlation and shift invalidate naive transfer. Strict gate rejects all; no safety or recall improvement. Data sufficiency and useful recall under risk constraints remain the core open problem.

- [Methods, results and replay](docs/v090-results.md)
- [Frozen protocol](docs/v090-protocol.md)
- [Miller source asset checksum lock](benchmarks/miller-v090-lock.json)
- Detailed experiment reports retained privately; no raw signals/models published.

## v0.8.0 evidence — distinct background states and layered risk

On 659 previously evaluated Mosaic trials, v0.7 fixed3 event recall/error was 33.33%/0.416%; frozen v0.8 19.44%/0.765%. Selected class-event error: rest 0%, delay 0.470%, other 0.195%; state identification remains poor (0/30 labelled rest windows correct). Across 81 simulated channel-failure conditions, selected quality branch 4.66% event recall/1.70% error; without quality 20.81%/16.07%. Drift ablation 1.57%/0.205%. Recall suppression still severe.

**New AJILE12 cohort:** two previously unused participants, six dates, 330 verified clips and 111 held-out events, four coarse categories (Sleep/rest, Inactive, ordinary activity, annotated wrist reach). v0.7 fixed3 9.375% event recall/0 observed errors; frozen v0.8 15.625%/0.893%, one rest error, class-event error 3.125% exceeds 1% class cap. Drift ablation 9.375%/0 observed errors. No independent superiority; no medically verified sleep/wake or cognitive intent labels, no continuous-control claims. This is a naturalistic movement/rest auxiliary validation, not independent directional intent.

- [Methods, results and replay](docs/v080-results.md)
- [Frozen protocol](docs/v080-protocol.md)
- [External metadata/range hash lock](benchmarks/ajile-v080-lock.json)
- Detailed derived experiment archives retained privately; no raw signals/models published.

## v0.7.0 evidence — event-level risks and difficult negatives

On 659 previously evaluated Mosaic trials (three subjects), v060 fixed3 at 1% window calibration risk had 50.69% event recall / 4.31% any-error event rate. Joint calibration reduced this to 29.86% / 0.483%. The frozen new hard-negative single-window model achieved 27.78% / 0.175% (no recall advantage over joint fixed3). Fixed3 ablation 33.33% / 0.416% is exploratory. Quality ablation reduced simulated corruption event errors 11.71% to 0.330% but recall 16.95% to 2.98%; clean recall also fell. Rest identification remained poor (0/30 correct state labels).

**New AJILE12 participant:** four dates fit/calibration/two test, 288 verified clips, 144 held-out events including rest, annotated wrist motion and coarse nonreach activity. Frozen candidate event recall/error 6.25%/7.64%, fixed3 ablation 14.58%/2.78%; neither met primary guard. One additional participant qualified under metadata-only eligibility, not a new full directional-intent cohort. Do not infer clinical safety or natural base rate from sampled events.

- [Methods, results and replay](docs/v070-results.md)
- [Frozen protocol and metadata-only amendment](docs/v070-protocol.md)
- [AJILE12 metadata/range hash lock](benchmarks/ajile-v070-lock.json)
- Detailed derived experimental archives retained privately, no raw signal or trained models published.

## v0.6.0 evidence — negative primary finding, informative external ablation

At 1% calibration risk budget on previously evaluated Mosaic participants T12/T16/T17, hard-argmax baseline recall/error 11.68%/0.02455%; frozen adaptive 20.54%/0.07199%, so no-increased-error superiority failed. Direct threshold comparison 38.25%/0.57254%; two-stage fixed3 45.27%/0.50249%. Only 30 labelled rest windows, none identified by state argmax; rare direction errors remain. 81 simulated channel-corruption conditions: adaptive 16.02% recall/6.42% error, above risk cap.

**New data:** AJILE12 NEMAR nm000358 v1.0.2, one human ECoG participant, five days (3 fit, 4 calibration, 5–7 holdout), explicit video Sleep/rest and left wrist movement. 320 locked selected clips, 576 scored test windows. At 1%, frozen adaptive rejects all, while predeclared fixed3 ablation recalls 18.06% (52 correct, no observed errors). This is binary movement/rest, not independent validation of two-stage directional intent or clinical safety; sleep/rest is coarse and the event sample is not continuous operation. No claim of superiority for adaptive. 

- [Methods, results and replay](docs/v060-results.md)
- [Frozen protocol](docs/v060-protocol.md)
- [AJILE12 clip/metadata lock](benchmarks/ajile-v060-lock.json)
- The protocol and replay commands reproduce the full results locally. Detailed derived experimental archives are retained outside the public repository pending explicit authorization.

## v0.5.0 evidence — negative primary finding

New NEMAR nm001425 v1.0.0 real human neural dataset, 6 BrainGate2 participants, explicit Do Nothing and instructed movement labels. Development on T5/T11/T15; independent method validation on T12/T16/T17 with person-specific earlier-block calibration. At the locked 1% calibration risk budget, baseline clean recall 11.68%, error 0.02455%; the selected 3-window evidence policy rejected all commands (0% recall, not success). Baseline temperature-scaled NLL improved 0.08488 → 0.04753. Under simulated channel corruption, single-window quality protection reduced macro error 6.8374% → 0.00731% while recall dropped 14.16% → 2.15%. H1 real cross-date phase proxy likewise did not improve clean recall at no higher error; some fault conditions exceeded risk caps. No evidence of clinical safety or solved recall-risk tradeoff.

- [v0.5.0 methods, results and replay](docs/v050-results.md)
- [Prospective protocol](docs/v050-protocol.md)
- [NEMAR data lock](benchmarks/mosaic-v050-lock.json)
- [Full frozen development selection (gzip)](benchmarks/v050-selection.json.gz)
- [Aggregate results](benchmarks/v050-summary.json) and [full final results (gzip)](benchmarks/v050-final.json.gz)

## v0.4.0 evidence

Using the H1-selected dynamic channel quality weighting plus clipping, across 36 simulated loss/noise/mixed/intermittent scenarios per date, independent M2 mean corrupted R² improved from -3.01767 (matched adapted ridge) to 0.10047 (static clip alone -0.16256), while clean R² went from 0.17802 to 0.18189 and passed the prespecified clean guard. H1 reused days also improved (-0.87685 to 0.07016, clean 0.11398 to 0.11519). The M2 dataset is real macaque intracortical activity, not an independent human dataset. The failures are injected into binned counts, not observed physical failures. Large R² improvements are mainly driven by strong synthetic noise; pure loss detection recall was only 42.14% in M2, and at 50% pure loss only one of three dates improved. No official leaderboard or clinical safety claim.

- [v0.4.0 results and reproduction](docs/v040-results.md)
- [Frozen protocol and duration amendment](docs/v040-protocol.md)
- [Full development selection (gzip)](benchmarks/v040-selection.json.gz)
- [Aggregate results](benchmarks/v040-summary.json) and [full results (gzip)](benchmarks/v040-final.json.gz)
- [M2 checksum lock](benchmarks/m2-v040-lock.json) and [amendment audit](benchmarks/v040-amendment.json)

## v0.3.0 evidence

Source S0–S5, development S6–S9, final held-out S10–S12. At the prespecified 30 s calibration budget the selected source-prior transfer ridge improved mean day R² from 0.08650 to 0.10178 (+0.01528; 3/3 days). Unsupervised alignment improved mean to 0.09098 (2/3 days); 2 s transfer worsened all three, an important negative result. A descriptive source-window drift score flagged all target days. This is a local one-participant holdout, not an official leaderboard result or a clinical safety finding.

- [v0.3.0 results](docs/h1-v030-results.md)
- [Prospective v0.3.0 protocol](docs/h1-v030-protocol.md)
- [Full frozen development selection (gzip)](benchmarks/h1-v030-selection.json.gz)
- [Final aggregate results](benchmarks/h1-v030-final.json)

The reserved days have now been evaluated; future independent confirmation requires new held-out data.

## v0.2.0 evidence

Downloaded and verified all 40 public H1 NWB files (102.26 MB) from DANDI 000954 draft. Official pinned loader read 176 channels, seven outputs, 20 ms bins. The official reference ridge demo public held-in minival local replay achieved variance-weighted day-mean R² **0.193678**, near the upstream README's 0.195. Its internal split score was 0.191391 rather than the example 0.26; discrepancy unresolved. A frozen, training-normalization-only model on four new public calibration days achieved -0.104606 mean R². These are different evaluation tracks, not a paired or leaderboard comparison. Three later days are reserved and were not scored. No claim of clinical control safety or novel superiority.

- [Real-data results and limitations](docs/h1-v020-results.md)
- [Locked experiment protocol](docs/h1-v020-protocol.md)
- [Machine-readable aggregate results](benchmarks/h1-v020-baseline.json)
- [Source/data checksum lock](benchmarks/h1-v020-lock.json)

## Reproduce (CPU, Python 3.12)

```bash
python -m pip install -r requirements-research.txt
python -m pip install .
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_baseline
python -m neuroimplant.h1_prepare
python -m unittest discover -s tests -v
```

The commands above retrieve only public labeled H1 files and the exact official reference commit. For v0.4 M2, see the v0.4 reproduction instructions. SHA-256 hashes are checked before running; no raw recordings or human-trained models are committed. Public minival uses calibration normalization from the same day, so this is not zero-shot or a remote EvalAI test. The importer builds a day-separated manifest with train S0–S5, development S6–S9, reserved test S10–S12 and segment boundaries. For reproducing v0.3.0 use the frozen selection according to the results document; S10–S12 are now evaluated, not untouched. FALCON H1 is one-participant open-loop data, not evidence of generalization across people or safe closed-loop operation.

The earlier v0.1 synthetic pilot remains runnable for software checks:

```bash
python -m neuroimplant.experiment --prefix 0
python -m neuroimplant.experiment --prefix 100
```

See [v0.1 synthetic report](docs/synthetic-pilot.md) and [exploratory research principles](docs/protocol.md). The generic v0.1 runner is for pilot experiments, not the official evaluation or locked held-out test.

## Roadmap

- v0.1.0: reproducible scaffold, synthetic tests.
- v0.2.0: real H1 reference loader, pinned provenance, official public minival baseline, chronological split. **Completed locally** (official internal score mismatch documented).
- v0.3.0: zero-/few-shot cross-day adaptation with controlled calibration budgets. **Completed locally** (preliminary one-participant results, no clinical claims).
- v0.4.0: channel failure detection, simulated corruption, cross-day robustness, external macaque dataset. **Completed locally; preliminary external replication passed, important limitations documented.**
- v0.5.0: cue-based risk/coverage, calibration, error/recall, cross-date phase proxy and stress tests. **Completed benchmark; primary recall-improvement hypothesis failed.**
- v0.6.0: two-stage decoding, adaptive evidence, rare targets, new independent longitudinal ECoG movement/rest task. **Completed experiment; no-increased-risk hypothesis failed.**
- v0.7.0: four-state separation, hard negatives and prototypes, joint event risk, quality rejection and new longitudinal ECoG participant. **Completed benchmark; primary guard failed.**
- v0.8.0: layered nuisance separation, class-event and direction risk, quality and drift ablations; two independent new ECoG participants. **Completed experiment; primary guard failed.**
- v0.9.0: uncertainty-aware risk calibration, causal alignment, quality budget and new cued imagery data. **Completed experiment; primary guard and statistical gate failed.**
- v0.10.0: multi-date sequential risk evidence and nonzero recall floor, two new longitudinal datasets (one new participant, one existing person/new task). **Completed; main hypothesis and strict gates failed.**
- v1.1.0: direct target evidence, 4/8/16-trial constrained personalization, independent risk audit, selective historical evidence, two new longitudinal ECoG participants.
- v1.2.0: contrastive target/background learning, class-specific hard negatives, restricted update, new instructed typing auxiliary data.
- v1.3.0: coverage-aware active calibration, difficult negative acquisition, frozen-target background prototypes, two new longitudinal AJILE participants. **Primary superiority and strict audit failed.**
- v1.4.0: minimum coverage, five acquisition strategies at three budgets, prototype uncertainty, source novelty, one new AJILE participant. **Strict guard and audit failed.**
- v1.5.0: evidence-sufficiency triage, source reservation ablation, early-pool supplemental calibration, support failure and drift separated; new labelled go/no-go file-order task. **Strict independent audit failed.**
- v1.6.0: class-specific shifts, disjoint verification, non-expanding support, target/exclusive/relative-margin ablation, new STN active-inhibition auxiliary. **Primary superiority and strict audit failed.**
- v1.7.0: rare inhibition evidence, pairwise Fisher features, same-rank PCA and shrinkage controls, new explicitly labelled stop-task records. **Primary superiority and strict audit failed.**
- v1.8.0: fixed cue-time evidence, matched pre-/post-button and same-stop diagnostic controls, expanded explicit Stop task from three to six participants. **Primary risk-constrained and intent-isolation objectives not demonstrated.**
- v1.9.0: same-stimulus diagnostics, adaptive pre-response windows, independent ECoG/EMG onset-label validation. **Risk-constrained superiority and independent onset-label coverage not demonstrated.**
- v2.0.0: drift-sensitive onset-label consensus, prefit coverage, new ECoG/TTL and sEEG/kinematic timing data. **Dynamic-drift reliability, full coverage and risk-constrained decoding not demonstrated.**
- v2.1.0: guarded sensor drift, same-record auxiliary EMG/glove agreement, four new sEEG participants and redundant joint recovery. **Guarded coverage collapse; full label gate failed.**
- v2.2.0: conditional recovery plus independent simulated gain telemetry, six auxiliary EMG/glove subjects, ten invasive sEEG subjects. **Global tonic ambiguity, insufficient known coverage; no independent risk validation.**
- v2.3.0: force-conditioned channel drift, pre-warning onset hold, six new invasive grip-force runs and three auxiliary EMG/force/ACC records. **Sensor proxy fails; 2/6 pass labels, 0/2 risk audit.**
- Next: v2.4.0; distinguish force maintenance from onset and explicit target intention, validate reliable motion/force evidence and expand audit exposure.

Research success is falsifiable evidence, not version count or a promise to beat existing methods.

## Attribution and license

[Data: FALCON H1](https://dandiarchive.org/dandiset/000954) and [FALCON M2](https://dandiarchive.org/dandiset/000953), CC BY 4.0; [NEMAR nm001425](https://doi.org/10.82901/nemar.nm001425) / [Deo et al.](https://doi.org/10.5061/dryad.mpg4f4rg5), CC0; [benchmark](https://snel-repo.github.io/falcon/); [upstream code](https://github.com/snel-repo/falcon-challenge) MIT. [AJILE12](https://dandiarchive.org/dandiset/000055) / [NEMAR nm000358](https://nemar.org/dataexplorer/detail?dataset_id=nm000358), CC BY 4.0. [Miller ECoG](https://doi.org/10.82901/nemar.nm000352), CC BY-SA 4.0; original publication doi:10.1038/s41562-019-0678-3. [Willett attempted handwriting](https://doi.org/10.82901/nemar.nm001426), CC0-1.0; original publication doi:10.1038/s41586-021-03506-2. [Jude et al. instructed typing](https://doi.org/10.82901/nemar.nm001436), CC0-1.0; original publication doi:10.1038/s41593-026-02218-y. [Rigotti-Thompson et al. motor preparation](https://doi.org/10.82901/nemar.nm001433), CC0-1.0, [upstream](https://doi.org/10.5061/dryad.brv15dvr9). [Szabó et al. stop-signal STN-LFP](https://doi.org/10.82901/nemar.nm000424), CC-BY-4.0, [upstream](https://doi.org/10.6084/m9.figshare.31359616). [Diesburg et al. STN/thalamus stop-signal LFP](https://doi.org/10.82901/nemar.nm000465), CC0-1.0, [paper](https://doi.org/10.7554/eLife.70270), [behavior](https://doi.org/10.5061/dryad.gf1vhhmq0). [Kang et al. ECoG/EMG](https://doi.org/10.82901/nemar.nm000608), CC-BY-4.0, [paper](https://doi.org/10.1371/journal.pone.0191480). [Taquet et al. ECoG+TTL](https://doi.org/10.82901/nemar.nm000531), CC-BY-4.0; [Ottenhoff et al. sEEG kinematics](https://doi.org/10.82901/nemar.nm000479), CC-BY-4.0. [Atzori et al. NinaPro DB1–3](https://doi.org/10.82901/nemar.nm001298), CC0-1.0, label-only auxiliary. [Merk et al. ECoG/STN grip force](https://doi.org/10.82901/nemar.nm000405), CC0-1.0, [paper](https://doi.org/10.7554/eLife.75126). Project code MIT. Third-party datasets and code retain their separate licenses. Respect participant privacy and research ethics; do not attempt re-identification.

