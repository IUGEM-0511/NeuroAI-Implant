# v2.3.0 results — force evidence helps simulated recovery; real validation remains limited

Research-only, retrospective data. Movement/force onset labels are behavioral proxies, not validated voluntary command intent. No medical or device-control claims. Keep original prefit gate (>=60% known, target 5/2/2/2/2, quiet and active >=5 each per split) and 1% risk / >=10% recall.

## Controlled EMG-envelope experiment

Four synthetic movement bursts per scenario, same deterministic 12-channel waveform for all methods. Central detector; matches uniquely within 250ms. Unmatched proposals relative to intended synthetic bursts include real simulated tonic activity, not just artifact.

| Scenario | Rolling matched/4 | Guarded matched/4 | v2.2 conditional matched/4 | v2.3 channel/force/hold matched/4 | v2.2 / v2.3 unmatched |
|---|---:|---:|---:|---:|---:|
| Clean | 4 | 4 | 4 | 4 | 0/0 |
| Global 4x step | 4 | 1 | 4 | 4 | 1/0 |
| Focal 4x step (3/12) | 4 | 1 | 1 | 4 | 1/0 |
| Ramp | 4 | 1 | 3 | 3 | 0/0 |
| Global tonic | 4 | 3 | 4 | 3 | 1/1 |
| Focal tonic | 4 | 3 | 3 | 3 | 1/2 |
| Step + focal tonic | 4 | 1 | 3 | 3 | 1/1 |
| Step, force missing | 4 | 1 | 4 | 3 | 1/0 |
| Step, both sensors missing | 4 | 1 | 3 | 3 | 1/0 |

One unsupported step proposal rejected in each pure gain-step case; no lost true bursts there. Global step blocks 333/1600 bins, focal step 170/1600 (warmup only at scalar output); three affected channel references repaired in focal case. No rebase in tonic span for any genuine simulated tonic case; first-bin ordinary updates may use preceding quiet only, never the high-force current bin. No rebase using previous 2s of high/missing force. Need measured evidence for 300ms hold, not causal instant label; backdated onset offline. Force-only confirmations can be unrelated to target movement (e.g. ongoing contraction), so focal tonic gives two unmatched proposals, and one real burst during tonic is missed. Synthetic force and gain truth are idealized and not a measured human sensor error. Do not claim physiological classification or safe control.

## New auxiliary human data: force + EMG + accelerometry, not trajectory or invasive

NinaPro DB2 nm001298 v1.0.2 ([source](https://nemar.org/dataset/nm001298)); three preselected exercise D recordings, all full assets verified, 436s each (1308s total), 12 EMG and 6 force channels per person, 36 ACC channels. Channel metadata unexpectedly lacks glove; first program stopped BEFORE reading signals, then pre-signal amendment frozen for disjoint ACC groups A01–18 / B19–36. This measures acceleration variation, not position, velocity or verified stillness; shared EMG/ACC acquisition and undocumented axes. No calibrated force units. No cue/ACTIVATION labels used.

All 26,160 bins fail the pre-specified low-ACC variation criterion (A minimum 0.726, B minimum 1.657 vs threshold 0.10; normalized variation/s). Held-out B yields zero consensus onsets and zero known slots, so ACC comparison is **unassessable** (no ground-truth recall denominator), not a true zero sensitivity estimate. No evidence of still/high-force co-occurrence using this failed proxy. All labels and unknown denominators retained.

| Signal | Method | Known / 6495 | Targets | Consensus EMG proposals | Full prefit gate |
|---|---|---:|---:|---:|---:|
| Clean | Rolling | 3473 | 37 | 65 | 0/3 |
| Clean | Guarded | 412 | 10 | 17 | 0/3 |
| Clean | v2.2 conditional (ACC instead of glove) | 412 | 10 | 17 | 0/3 |
| Clean | v2.3 channel/force/hold | 74 | 0 | 21 | 0/3 |
| Global step | Rolling/guarded/conditional/channel-force | 3672/164/164/32 | 34/4/4/0 | 63/5/5/9 | 0/3 each |
| Focal step | Rolling/guarded/conditional/channel-force | 3673/199/199/39 | 30/6/6/0 | 60/7/7/10 | 0/3 each |
| Ramp | Rolling/guarded/conditional/channel-force | 3331/78/78/0 | 38/3/3/0 | 66/6/6/0 | 0/3 each |

Normal-condition evidence coverage degrades to 74/6495 (1.14%), with no target slot. Reject as candidate for replacement. No all-unknown success. ACC A conditioning and B validation channels share equipment; no kinematic endpoint. Gain interventions artificial. The exact original v2.2 glove method has not been evaluated with actual gloves in this new cohort; this is a matched sensor-substitution comparison. Prior DB1 results remain separate.

Exploratory force-only diagnostic after primary failure (not a revised or tuned candidate): same threshold variants as invasive force labels; force high >=.30 in 13215/26160 bins and 187 continuous high-force episodes >=0.5s; force low in 5819 bins. Force alone yields 3599/6495 known slots, 28 targets, 55 consensus onsets; 23/55 force onsets mutually matched unconditioned rolling EMG (65 proposals) within 500ms. 1/3 meets full label gate for force proxies. This supports recorded force activity but not immobility, isometric status or independent subjective intent. No invasive data here. No re-tuning ACC cutoff, no substitution of favorable subjects.

## New invasive force cohort: nm000405 v1.0.3

Six distinct participants selected by maximum signal file size (descending, tie path); 2868 s (47.8 min), 111 good neural channel instances (96 ECoG, 15 STN), 14,249 fixed-grid windows. All full signal/metadata assets checksum verified, common 1kHz sample grid; physical delays not independently calibrated. Source: [NEMAR](https://nemar.org/dataset/nm000405?v=v1.0.3), [Merk et al. eLife 2022](https://doi.org/10.7554/eLife.75126), [Dataverse CC0](https://doi.org/10.7910/DVN/IO2FLM). Same-record raw and author-cleaned grip force, NOT independent instruments; cleaned trace may use non-causal preprocessing, used only for retrospective labels. No EMG or actual trajectory. Stored neural voltage units uncertain; relative stored values for fixed spectral features, no physical voltage claim.

| Label stream | Known/14249 | Target slots | Test target slots |
|---|---:|---:|---:|
| Raw force | 10899 | 297 | 31 |
| Author-cleaned force | 13022 | 368 | 47 |
| Conservative joint agreement | 10744 | 253 | 27 |

Raw 390 vs clean 430 consensus proposals, 384 mutual unique matches within 250ms across splits. Joint known coverage 75.40%, but only 2/6 meet **all** per-partition quality/coverage requirements. No neural fit for other four; no pooled risk certification. For two qualified records, fit+selection only, 200ms neural-only causal features, separate tune, audit, test. ALPHA=.05/36, 655 independent zero-error exposures per risk endpoint needed (nominal binomial) and much smaller actual background-specific counts with serial dependence.

| Qualified run | Audit windows | Test windows | Audit wrong / total | Audit target recall | Audited test wrong / total | Audited test target recall | Diagnostic test wrong / total | Diagnostic test target recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 372 | 372 | 0/372 | 0/12 | 0/372 | 0/5 | 10/372 | 1/5 |
| B | 340 | 340 | 0/340 | 0/2 | 0/340 | 0/2 | 57/340 | 1/2 |

Neither tune policy is feasible; evaluated audit/test policy is reject-all, so zero observed errors are not evidence of effective control. Nominal one-sided all-slot risk upper bounds 1.753% and 1.916%, both >1%, class-specific bounds higher. Diagnostic unevaluated-for-release threshold has 67/712 errors (9.41%) and 2/7 target recall (28.57%) descriptively across two, not pooled inference. Independent audit gate 0/2; no release. AUCs on the two suffixes 0.680 and 0.570 (proxy vs backgrounds); no claim of superiority over existing methods or intent isolation. This expands dataset evidence from prior v2.2 but cannot compare across different datasets as an algorithm improvement. Short intraoperative recordings, not long-term implants or chronic multi-day validation.

## Full-modality dataset search

No verified open same-record human invasive neural+EMG+force+actual trajectory cohort obtained. nm000405 lacks EMG and trajectory; nm000479 tracks movement but lacks force/EMG; nm000608 ECoG/EMG lacks independent force/trajectory; nm000531 ECoG+TTL/glove/force lacks documented full correspondence and EMG. Related *Extracting kinetic information from human motor cortical signals* (2014, [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC12967291/)) describes isometric force and EMG with ECoG, but no verified open four-modality payload; *Mapping ECoG channel contributions to trajectory and muscle activity prediction* (2017, [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC5374467/)) describes ECoG/EMG/Kinect, not established force stream. Noninvasive alternatives include [HYGRIP](https://nemar.org/dataset/nm000799) and [WAY-EEG-GAL](https://nemar.org/dataset/nm000979), not admissible as invasive validation. No cross-record modality stitching.

## Reproduce and release decision

Use pinned verified manifests, no overwrite; private event arrays/results and checksums retained separately, no raw data released. Reproduce with Python 3.12, requirements-research.txt:
```bash
python -m neuroimplant.force_drift --root data/nm001298-v210 --lock benchmarks/force-v230-lock.json --output results/v230-force.json
python -m neuroimplant.invasive_force --root data/nm000405-v230 --lock benchmarks/invasive-force-v230-lock.json --output results/v230-invasive.json
python -m neuroimplant.force_diagnostic --root data/nm001298-v210 --output results/v230-diagnostic.json
python -m unittest discover -s tests -v
```
Both primary experiments and full label locks reproduce byte-for-byte; 190 local tests, 189 passed and one legacy optional external-data test skipped; 15 new tests passed, both smoke modes passed. Preserve thresholds, no clinical use. Next: separate force-maintenance from grip onset and intentional command, evaluate directly measured force/kinematic reference, more independent/background-specific audit exposure, improve normal-condition evidence coverage. Continue research rather than paper summary.
