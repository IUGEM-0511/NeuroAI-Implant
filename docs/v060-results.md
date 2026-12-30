# v0.6.0 — two-stage motor decoding and adaptive temporal evidence

## Outcome
The primary no-increased-risk hypothesis **did not pass**. The frozen adaptive model improved recall on the previously evaluated Mosaic cohort, but made more erroneous commands. In the new AJILE12 ECoG longitudinal binary movement/rest benchmark, the frozen adaptive policy abstained on every scored window. A predeclared fixed-three-window ablation was promising on that external binary task, not the selected model and not a confirmation of direction or intent decoding.

### Design and provenance
See [frozen protocol](v060-protocol.md). Stage 1 learns rest, instructed delay and early-go execution labels. Stage 2 separately learns other/left/right among execution labels. Their joint target probabilities use P(execution) × P(direction|execution). Training uses sqrt-inverse or inverse-frequency class weighting, source normalization, prior correction, separate temperature calibration, and held-apart trial risk calibration. The adaptive evidence resets at segment boundaries, change of candidate direction, low execution probability, or a rise in execution evidence; otherwise blends current 75% and last 1–2 windows 25%. It is not cued by evaluation labels. 200 ms windows. No hardware connectivity. A scored command is a retrospective classification, not an actual issued device instruction.

Mosaic uses the v0.5 data and splits: T5/T11/T15 development, T12/T16/T17 reuse check (these were already scored in v0.5, not an untouched independent cohort). At development, v050 recall/error 14.94118%/0.16135%, direct comparator 32.70588%/0.88380%, selected adaptive 42.62745%/0.84004%, wrong-direction/target 5.60784%. None of eight adaptive candidates passed all caps or the superiority guard; deterministic minimum-error fallback selected sqrt weights, execution gate 0.5, onset rise 0.1. Frozen selection SHA256:
`014351333deef66c3358b3864613a6154f7fa3170d38b6b29deb5aafad52e754`.

### Mosaic reuse check — 1% calibration budget
Equal-participant macro %, not pooled percentages. 8,136 scored windows, 118 targets (1.45%), 8,018 negatives. Empirical risk calibration uses 1% wrong/all and 1% false/negative plus 5% wrong-side/target and rest false caps. Actual held-out risk may exceed caps.

| Model | Recall % | Wrong/all % | False/negative % | Wrong-side/target % | Correct / wrong count |
|---|---:|---:|---:|---:|---:|
| v0.5 hard-argmax baseline | 11.67965 | 0.02455 | 0.02486 | 0 | 14 / 2 |
| direct threshold baseline | 38.25397 | 0.57254 | 0.52845 | 3.33333 | 44 / 45 |
| two-stage single window | 22.21356 | 0.07199 | 0.07309 | 0 | 25 / 5 |
| two-stage fixed three windows | 45.26696 | 0.50249 | 0.46548 | 3.01010 | 51 / 38 |
| frozen two-stage adaptive | 20.53680 | 0.07199 | 0.07309 | 0 | 23 / 5 |

Adaptive recall +8.86 percentage points vs v050, but error +0.04744 pp (2->5 errors). Neither comparison passes no-increased-risk/recall superiority. Adaptive also has lower recall than two-stage single, and fixed3 yields higher recall but higher risk. Event recall 18.75% v050 vs 27.78% adaptive; any-error trial rate 0.1745% vs 0.8690%. At this operating point, state confusion (rows true, columns predicted, rest/delay/execution) pooled:
`[[0,25,5],[5,6410,341],[0,267,1083]]`.
No correctly detected rest by state argmax: only 30 rest windows. No-command output can still be forced by risk threshold, which is not the same as reliable rest identification. Direction confusion on labelled execution only (other/left/right): `[[1231,1,0],[38,18,3],[32,4,23]]`. Other movement rejection is easier than rare specific directions; this is a diagnostic with true execution mask, not end-to-end accuracy or an oracle used in inference.

27 injected loss/noise/mixed scenarios per participant (81 total; historical v0.5 perturbations on binned counts). Macro recall/error: v050 14.16%/6.84%, direct 22.62%/10.93%, two-single 15.72%/6.17%, fixed3 24.49%/11.72%, adaptive 16.02%/6.42%. Adaptive is not a substitute for v0.5 quality rejection; all exceed 1% risk cap in aggregate. No observed physical hardware failures.

### Independent multi-day human ECoG auxiliary test
[AJILE12](https://doi.org/10.1038/s41597-022-01280-y); [NEMAR nm000358 v1.0.2](https://nemar.org/dataexplorer/detail?dataset_id=nm000358); [DANDI 000055](https://dandiarchive.org/dandiset/000055). Naturalistic human intracranial ECoG, behavior-confirmed left wrist movement onset and coarse video Sleep/rest annotation. Distinct participants/recordings/task from Mosaic; one participant (sub-07), sessions 3–7 across five recording days. 63 of 64 source-day good ECoG channels; beta and high-gamma log powers. All 320 prespecified clips passed finite checks (32 reach + 32 rest/day, 2 s each, 81,920,000 signal bytes). The 30 metadata files are checksum verified. Each signal clip is fetched through exact byte ranges of the pinned public asset and SHA-256 locked; **full recordings were not downloaded or checked against their full-file checksums**. Raw signal/participant-trained models are not published here. Data license CC BY 4.0 per source.

Day 3 fit, day 4 disjoint probability/risk calibration (96 scored windows each, 48 each class in risk calibration), days 5–7 held out; no date refitting. Score final 3 windows (0.2–0.8 s after movement onset for positive clips); prior seven windows provide unlabeled history. Evaluation is sampled event clips, not online onset detection; no test label fed into predictor. Two-stage direction unavailable because only one wrist is observed; binary state/temporal auxiliary benchmark uses selected weight, gate and rise unchanged. No preparation labels; Sleep/rest combines rest and sleep, not necessarily awake inactivity. No natural base-rate, direction, intent, closed-loop safety or independent full two-stage validation claim.

| Policy | Recall % | Wrong/all % | Correct / wrong | 
|---|---:|---:|---:|
| v050 | 0 | 0 | 0 / 0 |
| direct | 0 | 0 | 0 / 0 |
| single | 0 | 0 | 0 / 0 |
| fixed3 ablation | 18.05556 | 0 | 52 / 0 |
| frozen adaptive | 0 | 0 | 0 / 0 |

576 scored windows, 288 movement and 288 rest windows; 96 movement trials and 96 rest trials, correlated within trials. Fixed3 per day correct 15/96, 14/96, 23/96, zero observed errors; trial recall 33.33%. The adaptive, single and direct thresholds are 2 (reject all) at primary budget. Fixed3 threshold 0.853876. This is a predeclared comparator, not a test-selected winner; fixed-window superiority on this small single-person task is exploratory. At 5% calibration budget fixed3 recall/error 50.69%/0.868%, adaptive 28.47%/0.694%; the replay commands reproduce all budget results. Zero observed errors cannot establish zero risk, especially with only 48 negative calibration windows and sampled behavior; correlated windows are not independent trials.

## Reproduce
Python 3.12, pinned requirements. Prepare Mosaic as in [v050-results](v050-results.md). External clip lock contains metadata and exact clip offsets, lengths, hashes. Run:

```bash
python -m pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.ecog_prepare
python -m neuroimplant.two_stage develop
sha256sum results/v060-selection.json
python -m neuroimplant.two_stage final \
  --expected-sha 014351333deef66c3358b3864613a6154f7fa3170d38b6b29deb5aafad52e754 \
  --external data/nm000358-v060/prepared/manifest.json
python -m unittest discover -s tests -v
```

Expected final SHA256 `4dcced849b44c1c2810b982172c4f074214ea8262e40fe6a25833a844c17c510`. See [AJILE lock](../benchmarks/ajile-v060-lock.json). Detailed derived experiment archives are retained outside the public repository pending explicit authorization; the commands above reproduce them locally. The frozen selection and final output were each reproduced byte-for-byte in a second independent execution. 43 local tests cover all prior versions plus causal reset, no cross-block evidence, posterior factorization, disjoint calibration trials, spectral features and deterministic sampling. 
## Next scientific tests
Prioritize state-specific rarity and hard negatives: rest/delay confusion and rare directional targets, more awake rest and non-target active movement; event-level risk with adequate negative exposure, block/date uncertainty and separate direction error constraints. Study onset accumulation against fixed3 and quality-aware single before choosing a new candidate; do not recycle the AJILE holdout as a confirmatory cohort. Seek more genuinely independent longitudinal intracortical data with explicit idle, preparation and bilateral commands. Do not finish algorithm research or claim clinical safety on these results.
