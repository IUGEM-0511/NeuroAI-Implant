# v3.0.0 — physiological background drift and independent multimodal evidence

**Negative primary result:** no demonstrated improvement in robust new-intent evidence; retain the previous frozen abstention policy. This release is an offline physiological audit, not a new neural decoder or clinical validation.

## Frozen design and acquisition

[Protocol](v300-protocol.md), [selection](v300-selection.json), [acquisition amendment](v300-acquisition-addendum.md), and [structural reader correction](v300-reader-correction.md). All 46 prespecified fresh signal runs were fully acquired, verified against source hashes, and analyzed, with no substitution; 8,492.25 s fresh coverage (about 2.36 h), plus 2,698 s of reused rest. No thresholds changed after examining human outcomes. Source transfer difficulties were handled by verified byte ranges. Initial BDF reader halted before HySER outcomes; exact common terminal padding trimmed, independently matched to force length, no reconstructed signal.

| Source | Fresh records | Subjects | Seconds | Modalities | Remaining previously reserved |
|---|---:|---:|---:|---|---:|
| [nm000397 v1.0.2](https://nemar.org/dataexplorer/detail?dataset_id=nm000397) | 12 | 4 previously studied | 1953.54 | SEEG + force, no EMG | 22 |
| [nm000416 v1.0.3](https://nemar.org/dataexplorer/detail?dataset_id=nm000416) | 28 | 7 previously studied, 14 medication cells | 5789 | STN LFP + bilateral EMG, no force | 33 |
| [HySER / nm000108 v1.0.1](https://nemar.org/dataexplorer/detail?dataset_id=nm000108) ([original](https://physionet.org/content/hd-semg/1.0.0/)) | 6 | 3, two sessions each | 749.71 | noninvasive forearm HD-sEMG + independent five-finger force; no neural recording, not bilateral | other HySER signal runs unopened |

The first two are held-out recordings within already studied cohorts, not independent subjects or established chronological new dates. HySER days are not independent subjects; electrodes/placement and day are confounded. No simultaneously recorded intracranial+EMG+force cohort was verified as accessible: Jiang et al.'s published simultaneous ECoG/EMG/force experiment reports reasonable-request data access rather than a verified public download; HYGRIP source metadata request was blocked, and its examined NEMAR derivative does not establish force access. No author request was sent. Not a claim that no qualifying dataset exists.

## Force (12 second runs; 8 executed and 4 imagined)

87 verified unique assets. Paired raw/log are two views of the same dynamometer, not independent sensors. 8/12 complete reference fits; comparison is on all windows including indeterminate records. Dynamic baseline updates only after past baseline-cue periods; 33 updated, 74 insufficient, 1 unchanged.

| Condition / cue | Windows | Fixed quiet | Dynamic quiet | Fixed stronger | Dynamic stronger | Fixed unresolved | Dynamic unresolved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Executed baseline | 432 | 139 | 149 | 0 | 0 | 293 | 283 |
| Executed lowest | 133 | 0 | 0 | 42 | 42 | 91 | 91 |
| Executed other | 289 | 0 | 0 | 101 | 101 | 188 | 188 |
| Imagined baseline | 216 | 85 | 90 | 0 | 0 | 131 | 126 |
| Imagined lowest | 66 | 23 | 28 | 0 | 0 | 43 | 38 |
| Imagined other | 140 | 47 | 52 | 0 | 0 | 93 | 88 |

No paired weak-force proxy in any condition; no promotion to new-intent labels. Imagined movement cue is not proof of experienced intention or muscle rest.

## Bilateral EMG (nm000416)

212 verified assets, including 14 reused rest records and 28 new complex motor runs; references transferred within subject/medication cell from previously used rest data, not assumed temporally before motor runs. Rest evaluation 3233 windows:

| Rest stratum | Fixed | Dynamic |
|---|---:|---:|
| Quiet | 1078 | 1003 |
| Unilateral | 815 | 685 |
| Bilateral unresolved | 215 | 369 |
| Common waveform suspect | 4 | 4 |
| Unknown | 1121 | 1172 |

653 deduplicated, complete event windows on fresh motor runs:

| Event proxy | Fixed | Dynamic |
|---|---:|---:|
| Instructed side only | 225 | 222 |
| Opposite side only | 0 | 4 |
| Bilateral unresolved | 238 | 266 |
| Quiet | 38 | 34 |
| Unknown | 152 | 127 |
| New instructed-side activity transition | 15 | 15 |
| Ongoing activity | 298 | 306 |
| Ceased | 14 | 13 |
| Quiet both | 3 | 5 |
| Uncertain transition | 72 | 63 |
| Transition ineligible | 251 | 251 |

The first five rows partition events; the remaining rows separately partition transitions. 402 eligible transitions. No new-evidence improvement; dynamic calibration increases unresolved bilateral evidence and instructed-side disagreements. Instructed side is not physiological lateralization or subjective intent truth. Shared waveform cannot distinguish electrical crosstalk from actual correlated physiological activity. Synthetic mixing (500 replicates per ratio) detects 0/500 at ratios 0, .25, .5, 1; 480/500 at 2; 500/500 at 4 and 8. Identical waveform under electrical coupling and shared physiological drive yields identical flags. No subtraction; neither cohort supplies independent bilateral force truth.

## HySER (independent force support)

38 verified assets, 6/6 local fixed and dynamic refs; session-1 fixed refs transferred unchanged to 3/3 session-2 recordings. 32 prespecified channels from four forearm arrays. Each recording contains exactly 255900 effective synchronous samples at converted 2048 Hz; physical force source at 100 Hz, upsampling not independent observations. After boundary exclusions and prefix fitting, 852 held-out windows, 835 force-quiet, 6 weak, 11 unknown, no stronger. Force-quiet <=0.5 N diagnostic proxy is not actual muscular silence.

| Force stratum | Windows | Fixed quiet / low / strong / unknown | Dynamic quiet / low / strong / unknown |
|---|---:|---|---|
| Quiet | 835 | 427 / 64 / 39 / 305 | 443 / 49 / 80 / 263 |
| Weak | 6 | 5 / 1 / 0 / 0 | 5 / 1 / 0 / 0 |
| Unknown | 11 | 4 / 1 / 3 / 3 | 5 / 1 / 3 / 2 |

Session-2 force-quiet 413 windows: local fixed 228 quiet / 16 low / 25 strong / 144 unknown; local dynamic 250 / 7 / 38 / 118; session-1 transferred fixed 250 / 19 / 13 / 131. Transfer is descriptive, not proof of stability. Dynamic calibration recovered some quiet evidence but increased strong/burst classifications on force-quiet from 39 to 80 overall and did not improve corroborated weak coverage (1/6 low-only). Low force may coexist with legitimate muscle activity; do not label these false commands. No tuning on this evaluation.

## Frozen risk and reproducibility

No new commands/command-risk exposures were generated. Previous v2.9 result and lock verified by SHA256. Inherited 1/73 coverage gate, 0/10 cross-group gate, 0/12 audit recall (abstention), 0/5 released recall, diagnostic-only 14/372 wrong slots and 12/75 erroneous 1s blocks: no 1% error-risk / 10% recall certificate. Proxy windows are not independent command exposures. Retain 1% risk budget and 10% minimum recall; do not claim the abstaining policy satisfies their joint requirement.

Use data manifests and verified prior package with source-pinned files in data/ (raw values are not distributed); run:
```sh
python examples/v300_fetch.py
# If an official large transfer stalls, use examples/v300_resume_ranges.py DATASET.
python examples/v300_availability.py
python -m neuroimplant.background_drift --force data/nm000397-v250 --emg data/nm000416-v270 --hyser data/nm000108-v300 --prior-result results/v290-physiology.json --prior-lock benchmarks/physiology-v290-lock.json --availability results/v300-availability.json --output results/v300-background.json --lock benchmarks/background-v300-lock.json
python examples/v300_crosstalk_synthetic.py
python -m unittest discover -s tests
```
Use a new output and lock path for replay. Preserve pinned acquisition availability. Result SHA256 a5449bc9191abe9b2df2e2770cbc6685ad8daaebb3d9b194ec9ab3516eac2b7d; lock SHA256 fad5b85aa4ea340edc5121833243a9705b8ed8e385ec19b9100ba673bddca092. Both reproduced byte-for-byte. 246 unit/regression tests executed, 245 passed, one skipped. Private archive retains source metadata, seals, full diagnostic results, and logs, not raw neural or peripheral recordings.

Next: investigate background-state evidence sufficiency under verified independent modalities, session-transfer/reference failure, force-quiet versus EMG-quiet disagreement, and independently verifiable new control intent. Keep 22 + 33 unused invasive runs reserved; no posthoc test-set retuning. Research continues.
