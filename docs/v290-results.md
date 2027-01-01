# v2.9.0 — weak force can occur during baseline cues; background EMG is heterogeneous
Offline research only. No device control, no claim of subjective intent or clinical safety. Selection and protocol sealed before acquisition; code sealed before first signal analysis. All 40 new records verified with original checksums. 229 selected assets / 1,182,806,265 bytes including shared metadata, not all are new files. No new decoder trained. No restoration of lost clean NM405 samples and no reclassification of the v2.8 neural labels. Two datasets complement evidence but do not establish triple modality.

## 1. New force-cohort audit (nm000397 v1.0.2)
Murphy et al., [NEMAR 10.82901/nemar.nm000397](https://nemar.org/dataset/nm000397?v=v1.0.2), source Dryad 10.5061/dryad.nq4fs, CC0, manuscript 10.1371/journal.pone.0150359. Four individuals, 12 selected blocks, 8 executed and 4 imagined, 87 assets (1,092,745,179 bytes), 2047.1245 s (34.12 minutes). 34 retained unopened. All 12 task-log transition times match BIDS event table within 0.667 microseconds; this checks conversion clock correspondence, not actual physiological onset or independent sensor timing. Source BIDS converter derives its events from the same log. Force analog signal recorded at 2kHz; independently sampled task-system log records SAME dynamometer, not independent biological evidence. Recorded voltage in mV (resolution 0.152593 mV/ADC count); log has game units, not Newtons/MVC. Cue 3660 *inferred* baseline per source README, not independently verified rest. Target levels 20/30/40% MVC per article, but normalized thresholds refer to observed fit response, not physical MVC. No EMG. No brain decoding; neural channel structure verified only.

Each view independently calibrated relative to its fit-only baseline/observed executed response. Six of eight executed and two of four imagined runs passed qualification; remaining four failed closed. Imagined baseline references fitted independently, paired executed scale only. All 1277 eval windows counted, including unknowns from unqualified runs/missing log samples. No interpolation. No historical lock updated.

| Condition/phase | All windows | Raw weak | Log weak | Paired weak | Paired quiet | Paired stronger | Unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Executed, baseline cue | 431 | 49 | 36 | 35 | 104 | 3 | 289 |
| Executed, lowest target | 139 | 1 | 0 | 0 | 0 | 60 | 79 |
| Executed, other targets | 283 | 0 | 3 | 0 | 0 | 133 | 150 |
| Imagined, baseline cue | 216 | 0 | 0 | 0 | 53 | 0 | 163 |
| Imagined, lowest target | 68 | 0 | 0 | 0 | 16 | 0 | 52 |
| Imagined, other targets | 140 | 0 | 0 | 0 | 23 | 0 | 117 |

50 raw weak, only 35 also weak in task log; all paired weak occur in inferred baseline cue. 32/35 are sub-D power-executed, two sub-D pinch, one sub-C pinch. 14 of 49 baseline raw weak disagree or lack log confirmation, and sole lowest-target raw weak unconfirmed. 193 paired stronger target windows vs 3 paired stronger baseline cue windows in executed blocks; imagined target windows no paired stronger or paired weak (two imagined blocks unqualified; not evidence of absent movement). 850/1277 unresolved. The source log sampling is sparse/irregular, many consecutive 100ms bins have fewer than 2 samples; we leave them missing. Task-related high force association is not indication of voluntary low force. No proven weak contraction, no proof whether cleaning removed physiology in nm000405, no causal inference from same-sensor recording paths. 32/35 in 1 block means poor subject coverage. These results support refining background classification, not acceptance or recovery of command labels. No risk/recall scores for this cohort.

## 2. Reused rest and fresh motor EMG (nm000416 v1.0.3)
Litvak et al., [NEMAR 10.82901/nemar.nm000416](https://nemar.org/dataset/nm000416), CC BY 4.0, source 10.6084/m9.figshare.31254136.v1. Preprocessed 300Hz bilateral FDI EMG, event channel, STN LFP and virtual MEG. No force. Prior 42 recordings (14 rest 2698s, 28 motor 5273s), plus 28 prespecified new simple-task recordings 5545s, 90,061,086 bytes selected for fresh records plus shared metadata. All 70 records / 352 unique assets / 220,963,516 bytes / 13,516 s verified. New records are within the same 7 people/14 medication sessions, *not* participant- or different-date-independent. Other 61 records untouched. Use same old rest prefix and suffix; no motor fit. 100ms bin SD, 0.5s windows. New weaker sustained activity defined by q75 not the same label as v2.8 strong active. More conservative quiet (one high transient rejected); waveform suspicion requires signed first differences, same direction per-bin and gain stability, not causal crosstalk proof. No independent muscle activity truth, no device control.

| Paired state in reused task-rest suffix | v2.8 | v2.9 |
|---|---:|---:|
| Both quiet | 2071 | 1078 |
| Unilateral | 575 | 815 |
| Bilateral unresolved | 72 | 215 |
| Common waveform suspicious | 19 | 4 |
| Unknown | 496 | 1121 |
| Total | 3233 | 3233 |

New per-side counts: left quiet 1379, low sustained 500, high sustained 360, burst 112, unknown 882; right 2251, 238, 241, 116, 387 respectively. 702/3233 windows at least one side low sustained (36 both sides), all seven subjects; 323 of formerly quiet windows now contain at least one low-sustained candidate. Relative EMG quiet is not physiological rest. 669/1614 complete nonoverlapping 1s blocks and 195/317 5s blocks have identified unilateral/bilateral activity; only 393 and 28 wholly quiet, 1221 and 289 uncertain-or-active. Do not equate with erroneous commands. Per-run proportions strongly heterogeneous (0.87–79.13% identified activity), cannot pool correlated events into independent evidence. 15 of previous 19 common-mode rest windows shift to bilateral unresolved; 4 retained, *not* proof they were artifacts or the others are genuine.

| Event measure | Reused motor v2.8 | Reused motor v2.9 | Fresh motor v2.8 | Fresh motor v2.9 |
|---|---:|---:|---:|---:|
| Events | 307 | 307 | 287 | 287 |
| Intended-only | 162 | 105 | 141 | 107 |
| Opposite-only | 3 | 1 | 2 | 0 |
| Bilateral unresolved | 88 | 118 | 72 | 103 |
| Common-mode suspicion | 0 | 0 | 3 | 0 |
| Quiet | 15 | 5 | 18 | 7 |
| Unknown | 39 | 78 | 51 | 70 |

Fresh motor 463 raw edges, 287 after 0.5s dedup and boundary guard, zero boundary losses, trigger/reference valid all. Instructed-side any new active 260/287, 107/287 (37.28%) intended-only vs old 141/287 (49.13%). Fresh 46 windows with at least one low-sustained candidate (3 both). Three prior suspicious events became unresolved, not verified physiological coactivation. No direction of correctness can be inferred without independent bilateral sensors/truth. The result is negative for intended-exclusive coverage; improved resolution of uncertainty, not validated better discrimination or risk. No changes to neural decoder.

## 3. Evidence search
Jiang et al. [Power Modulations of ECoG Alpha/Beta and Gamma Bands Correlate With Time-Derivative of Force During Hand Grasp](https://doi.org/10.3389/fnins.2020.00100) (2020), records intracranial ECoG, forearm bipolar EMG and actual dynamometer force. Data availability statement: raw recordings not public for privacy reasons, reasonable request to corresponding author. Candidate for consented research collaboration; no access request sent, no data acquired. HYGRIP 10.3389/fnins.2020.00919 / 10.6084/m9.figshare.12383639.v3, noninvasive EEG/EMG/force, source HDF5, not examined. NEMAR nm000799 derivative omits force; not invasive and not evidence for this project. No verified accessible fresh triple-modality invasive data in this search. Do not claim none exist.

## 4. Risk status, research gates, reproducibility
Prespecified 1% wrong-command risk and minimum 10% recall retained. Prior v2.8 result and lock verified byte hashes; policy frozen (did not retrain or produce a new release). Prior full phase gate 1/73, 0/10 cross groups; audit gate fails both fixed17 and aligned17. Audit recall 0/12, released test 0/5. Prior diagnostic fallback 14/372 wrong slots, 12/75 wrong 1s blocks, recall 1/5; this is not released, not a fresh v2.9 risk evaluation. Zero acceptance cannot establish useful control. No new evidence meeting 1%/10%. The 287 trigger events and 1277 windows are physiological proxies, not valid command risk exposures, and cannot be added to risk denominator. No claimed improvements to control. Uncertainties unresolved, do not conclude research.

Frozen code and protocol replay exactly: result SHA256 234098ee09da3463dacd88f8aa305861a05972ccc7f132b13272e346eff2328c, label audit lock e22d761424de8b414d1b8052f5bf4a78f838e0bc8d61df2e1d464d08ea111990. 237 unit tests, 236 passed, one skipped, 7 new. CPU synthetic smoke prefix 0 and 100 (0–60% channel loss) complete. Prior v2.8 GitHub CI confirmed successful.

Reproduce with pinned requirements, source manifests and prior v2.8 result/lock from private archive:
```bash
python -m pip install . -r requirements-research.txt
python examples/v280_fetch_nm000416.py
python examples/v290_fetch.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.physiology_evidence --force data/nm000397-v250 --emg data/nm000416-v270 --prior-result results/v280-force-view.json --prior-lock benchmarks/force-view-v280-lock.json --output results/new-v290.json --lock benchmarks/new-v290-lock.json
python -m unittest discover -s tests -v
```
The archive contains derived diagnostic summaries and verified metadata/manifests, not source signal files. Future work should require independent sensor support for weak amplitude (without rebuilding cleared samples), validate bilateral signals using independent recordings/known physical controls, investigate background state drift, and acquire a genuinely separate cohort. Decimal carry: next v3.0.0. Keep constraints and report failed hypotheses.
