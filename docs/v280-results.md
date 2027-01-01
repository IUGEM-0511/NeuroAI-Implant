# v2.8.0 results — cross-view gain did not recover low-force labels; fresh bilateral EMG validation

Offline research only. Candidate, external selection and all thresholds frozen before processing; 42 newly acquired runs selected solely from metadata. Replayed complete analysis byte-for-byte. Historical nm000405/nm001093 are development, not fresh biological confirmation. No new command, no release or clinical safety claim.

## 1. Cross-view scale qualification and evidence loss

nm000405 v1.0.3: 367 verified assets, 73 runs, 16 people, 20504.031 s, 101401 slots. Verify v2.4 labels, v2.6 and v2.7 fixed17 locks. Primary aligned17 changes only zero-anchored gain and corresponding noise scale; retains v2.6 thresholds and original opposite-side quiet guard. v2.7 adaptive17 remains a negative comparator (388 holds, zero low holds).

Across 146 within-run hand pairs: 98 lacked enough matched fit/qualification observations; 43 rejected on agreement qualification; 3 identity; 2 qualified nonidentity gains (1.025005 and 1.025254). Their qualified median absolute differences 0.06266→0.04745 and 0.06224→0.03515, q90 0.11871→0.10751 and 0.08810→0.08541, respectively. Only 10 and 6 paired low qualification bins (below 20); no reliable low-subset qualification separately. Fallback identity for 144/146, never inflate exact zero or invert missing evidence. Raw/clean are processed views of the same force sensor, not independent physiological ground truth.

| Per-hand 50ms sampling bins (normalized raw .20 to <.50) | Fit prefix | Suffix |
|---|---:|---:|
| Joint finite observations | 255016 | 382524 |
| Raw low | 8048 | 10323 |
| Clean low (all finite) | 1966 | 2694 |
| Raw low and clean low | 1275 | 2011 |
| Raw low and clean below .12 | 5571 | 6848 |
| Raw low and clean exactly zero after normalizing | 5571 | 6848 |
| Raw low and stored clean 50ms median exactly zero | 5571 | 6848 |
| Raw low and nonzero stored clean median clipped to zero | 0 | 0 |

Suffix 6848/10323 = 66.34%. Posthoc diagnostic (examples/v280_cleaning_floor_audit.py): all normalized zero disagreements already had exact zero 50ms median in the stored cleaned signal before project normalization, not clipped nonzero medians. **A zero median is not evidence that every source sample is zero.** Cannot determine whether authors' cleaning removed true contraction or correctly removed noise, nor whether scale normalization affected low-category membership. No low-force ground truth. Gains did not recover the zeros; aligned clean low counts 1963 fit, 2689 suffix, matched low 1272/2006. No re-tuning.

| Phase / diagnostic | v2.6 fixed17 | v2.8 aligned17 |
|---|---:|---:|
| Rest | 54765 | 54765 |
| Target onset | 1581 | 1581 |
| Hold | 467 | 467 |
| Low hold | 0 | 0 |
| Release | 1622 | 1622 |
| Unknown | 42966 | 42966 |
| Force adjustment slots / episodes (unknown intent) | 476 / 293 | 476 / 293 |
| Gained / lost holds | 0 / 0 | 0 / 0 |
| Full coverage gate | 1/73 | 1/73 |

Entire invasive revised label lock equals v2.6 byte-equivalent JSON objects, including deadlines, labels and adjustment episodes. 21 hold-bearing runs. The candidate provides no demonstrated label or neural decoder performance improvement over v2.6, and the difference from v2.7 is the return to fixed thresholds, not a gain effect.

## 2. Bilateral force proxy diagnostics on reused invasive cohort

19280 original-category/event-eligible slots; 1122 single paired ongoing active with other side quiet, 27 with other side not confirmed quiet, 11 both hands paired ongoing. Of the 11, 3 high *absolute* first-difference correlations (both raw and clean >=.90 in magnitude, SD >=.005) trigger common-mode suspicion, 8 bilateral unresolved; counts identical before/after. Neither bilateral class becomes a hold/command. No independent bilateral muscle/force truth to prove crosstalk, simultaneous contraction, or causal cleaning error; no signal subtraction.

## 3. Marker-conditioned independent EMG support (reused nm001093)

3 subjects, 3 forcecontrol runs, 17 verified assets, 583 common historical evaluation decisions. Previous force-only static reference required all-axis quiet and was unavailable in all three (v2.7). Fit-only fixation phase provides 273/489/132 bins across 10/9/10 distinct complete-trial IDs respectively, all three now meet reference sufficiency. Marker-defined fixation is **not physiological rest**. Independent EMG threshold from fixation envelopes, same 0.25s centered support wholly within phase; no threshold fitted on suffix. 448/583 decisions lack this complete phase support (not treated as negative).

| Phase-restricted measure | Fixation | Target plateau |
|---|---:|---:|
| Eligible time windows | 110 | 25 |
| Independent EMG support | 5 | 13 |
| v2.6 fixed17 low force axis-slots | 39 | 5 |
| Fixed low axis-slots corroborated | 0 | 1 |
| v2.7 adaptive17 low force axis-slots | 36 | 2 |
| Adaptive low axis-slots corroborated | 0 | 0 |

The remaining 66 fixed / 48 adaptive low slots are in uncertain phase, not validated. This is a more discriminative task-conditioned physiological check than the previous abundant background EMG support, not comparable as same threshold/window. Only one fixed low force axis-slot corroborated within target plateau; not proof of true voluntary intent, independent subject validation, or clinically reliable low-force labeling. Normalized axes are not calibrated Newtons/MVC; participants with stroke, noninvasive physiology only. No neuronal model trained.

## 4. First independent human signal analysis: nm000416 v1.0.3

Litvak et al., [NEMAR DOI 10.82901/nemar.nm000416](https://nemar.org/dataset/nm000416), CC-BY-4.0, source DOI 10.6084/m9.figshare.31254136.v1. Pinned manifest 725 entries; prespecified 7 people x 2 medication states x {rest,simpleleft,simpleright}, lowest run index; 42 recordings/212 verified assets/130912850 bytes, 7971 s (2.214 h). 14 rest, 28 motor runs; all 14 rest prefixes yield bilateral EMG reference. Release contains preprocessed 300Hz STN LFP, bilateral FDI surface EMG, analog trigger and MEG virtual channels. In this experiment only bilateral EMG and trigger were processed; neural channels verified structurally, no neural decoder applied. No force channel or stated physical unit; task labels/trigger not subjective intention or verified bilateral muscle truth.

452 nonzero rising edges across 28 motor runs; 307 retained after 0.5s dedup, none boundary dropped, all trigger encodings valid. 0.5s event support, rest prefix reference, no training on motor. Counts not independent across time/person/session.

| Task | Events | Intended-only | Opposite-only | Bilateral candidate | Common-mode suspicion | Quiet | Unknown | Naive intended active |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Simple left | 164 | 77 | 2 | 60 | 0 | 6 | 19 | 151 |
| Simple right | 143 | 85 | 1 | 28 | 0 | 9 | 20 | 121 |
| Total | 307 | 162 | 3 | 88 | 0 | 15 | 39 | 272 |

Naive intended-side activity 272/307=88.60%, conservative intended-only 162/307=52.77%. Not an intent recall gain/loss under 1% risk; evidence definitions differ. 88 both-active candidates (28.66%) without high signed trace correlation; no proof actual bilateral motion rather than contamination. Three opposite-only; not proof wrong command. Medication ON: 68/150 intended-only, OFF: 94/157; descriptive, not causal medicine effect, no proof different calendar days.

Held-out rest: 3233 nonoverlapping 0.5s windows from 14 runs; 2071 quiet, 496 unknown, 347 left-only, 228 right-only, 72 bilateral unresolved, 19 common-mode; 738 any active including uncertain windows. 575/3233 (17.79%) unilateral evidence despite instructed rest. No confirmed physical false movement; Parkinsonian activity/spontaneous EMG, signal contamination and reference nonstationarity not separated. Common-mode 19/3233 in rest versus zero event windows, not crosstalk ground truth. This finding prevents treating 52.77% task concordance as safe control. Independent evidence supports the need for background-state calibration, not more permissive thresholds.

Only selected runs retrieved; 89 other nm000416 recordings remain unopened but share the 7 subject cohort (NOT participant-independent); all 46 nm000397 force+sEEG records remain unopened, no EMG. No verified new triple-modality cohort. Do not stitch recordings or reuse this exposed subset as confirmatory truth. Future protocols should reserve further data or participants.

## 5. Risk / recall

Unchanged 1% risk / 10% minimum recall. Fixed and aligned each pass 1/73 full phase gate, same 1/16 anchor; both tune infeasible and audit gate fails. Released offline strategy rejects all, recall 0/5 (audit 0/12); diagnostic fallback not released: 14/372 wrong slots, 12/75 wrong 1s blocks, 11/38 wrong 2s, 7/15 wrong 5s, recall 1/5. Nominal zero-error audit upper 2.81%,13.20%,24.38%,50.74% respectively, 1057 independent exposures per endpoint at family alpha .05/2048. Diagnostic ESS 52.75 of 75 blocks; dependence not proven absent, no fractional binomial denominator. No credible 1% risk or useful recall certificate. No independent control evaluation on nm000416.

Cross groups 0/10 qualify, no additional neural models/audits. Candidate audit 9037 slots/1828 1s/924 2s/388 5s blocks, 9 hold/9 1s blocks, 61 adjustment/34 1s blocks, 158 target events; test 10989 slots/2228 1s/1128 2s/472 5s, 16 hold/13 1s, 65 adjustment/35 1s, 184 targets. Descriptive not actual exposure/certificate.

## 6. Reproducibility

Install pinned requirements; private archive contains exact input manifests and selection, prior locks, derived labels (not raw human signals); original data licenses remain in force.
```bash
python -m pip install -r requirements-research.txt
python reproduction/v260_fetch_prior.py
python reproduction/v260_fetch.py
python examples/v280_fetch_nm000416.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.force_view_alignment --root data/nm000405-v230 --prior240 benchmarks/force-phases-v240-lock.json --prior260 benchmarks/force-fluctuation-v260-lock.json --prior270 benchmarks/local-force-v270-lock.json --force-emg data/nm001093-v260 --external data/nm000416-v270 --lock benchmarks/new-v280-lock.json --output results/new-v280.json
PYTHONPATH=. python examples/v280_cleaning_floor_audit.py
python -m unittest discover -s tests -v
```
230 unit tests (229 passed, 1 skip), including 8 new tests; synthetic smoke prefixes 0/100 complete (0–60% loss), not real device. Full replay byte-identical: result SHA256 a0e0c84634f436bdc483e9d35929cb846c8b22d40b5476301cb6a6fd78d3f3d4, lock SHA256 65fa8af0b2f93e4838c244a5eec6c978f92a4cc78a4e81272e3f92c6fea1e72c. Preserve failed primary hypothesis. Continue research, do not summarize as completed scientific goal: investigate source cleaning and raw evidence with independent physical references, distinguish task rest from EMG quiet and unintended coactivation from contamination, build prespecified task-based test on remaining force data without treating force as subjective intent. Preserve 1%/10% constraints.
