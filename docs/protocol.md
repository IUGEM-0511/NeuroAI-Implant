# Research protocol v0.1 (exploratory; confirm before locking real-data tests)

## Scope and data

Start with FALCON H1, public labeled intracortical open-loop calibration data from a human participant. See the [dataset description](https://snel-repo.github.io/falcon/datasets), [DANDI 000954](https://dandiarchive.org/dandiset/000954), the [benchmark paper](https://proceedings.neurips.cc/paper_files/paper/2024/file/8c2e6bb15be1894b8fb4e0f9bcad1739-Paper-Datasets_and_Benchmarks_Track.pdf), and [official toolkit](https://github.com/snel-repo/falcon-challenge). These sources are research inputs, not evidence for our method. DANDI H1 is currently a draft; record asset versions/IDs, retrieval date, raw SHA-256, toolkit version, channel ordering, target units and bin duration.

The adapter accepts a plan shaped like examples/h1-plan.example.json, with one entry per recording day; all file segments belonging to the same day MUST be grouped in chronological order and kept in one split. Manually verify day IDs, subject identity consistency, electrode channel correspondence, eligible masks, target units, and chronology against dataset metadata. Hashes reject duplicate files, but cannot detect all related recordings or mistaken day labels. Only use labeled development data with legitimate access; never infer or reconstruct hidden leaderboard labels. Record the finalized protocol/splits before looking at held-out outcomes.

The prepared manifest includes the dataset source, snapshot, toolkit version, three disjoint lists and processed file hashes. Each NPZ contains x[T,C] (binned neural features), y[T,D] (continuous target in native units), valid[T] (eligible Boolean mask). No global normalization from future days. Verify label semantics: FALCON's valid mask is evaluation eligibility, not a binary intention label. Do not treat zero target speed as proof of no intent. The optional NWB adapter has only been coded against the published toolkit interface, not run against the remote data.

## Questions, comparisons, and planned criteria

| Question | Proposed comparisons | Primary outcomes |
| --- | --- | --- |
| Q1 Longitudinal stability | frozen ridge, official baseline, prefix-only supervised ridge, session alignment/adapters | held-out day R², RMSE and calibration budget (seconds and valid labels) |
| Q2 Electrode failure | same fixed model vs dropout augmentation, masked inference, quality-based weighting | R² loss vs no failure, RMSE, robustness across independent masks |
| Q3 Risk-constrained decoding | no gate, simple amplitude/uncertainty gate, proposed calibrated gate | valid active recall at fixed erroneous-output budget; risk per command, per eligible bin, idle and event-level outcomes |

v0.1 uses a single-bin linear baseline, not the official filtered/lagged baseline, and compares whole-session held-out sets. Supervised prefix-only ridge fits only the first N bins on the new day (not an adaptation of the full frozen weights). All compared models score identical suffix bins. Prefix zero is genuinely label-free. Future protocol must use independent day/block-aware test sets, official filtered ridge, Kalman/temporal baselines, matching calibration resource budgets, and report calibration effort in time (not just samples). Independent human participants and devices are needed before making cross-person claims.

## Stress design

Known simulated failure removes a persistent random set of channels at 0/10/20/40/60% (rounded to channel count). Missing channels are imputed with training means in standardized feature space. The mask is provided as an oracle to all methods: this is not actual fault detection. v0.1 uses one mask per seed/day and nested loss levels; dev/test use different seed offsets. Next evaluate multiple prespecified seeds, spatially correlated outages, gain/offset shifts, silent and noisy channels, and unknown/intermittent failures. Report stress performance alongside clean performance, not just the best outage levels.

## Risk proxy and interpretation

Set per-output scale from eligible training targets (standard deviation; floor 0.01).
For illustrative v0.1, active means scaled target L2 norm >0.1. A predicted command is above the same magnitude threshold; an emitted command is erroneous if the target is cue-idle or scaled Euclidean error >1.0. These dimensionless thresholds are arbitrary pilot definitions, not clinical tolerances; H1's mixed degrees of freedom require target-specific meaningful thresholds before claims.

Report coverage (gate accepts / eligible bins), valid-active recall (accepted useful outputs / active bins), bad per eligible bin, bad per accepted emitted command, cue-idle command rate, raw continuous prediction R², and gated RMSE. Undefined denominators are null. Zero coverage cannot constitute success. R² is pooled across dimensions in native units in this runner; it is not official FALCON R². Clearly distinguish rejected commands from low-amplitude output and include effective latency and event-level false activation when extending to sequential inference.

Development-only selection matches the frozen baseline's empirical bad-per-bin rate on validation data, separately for each stress level. The score is ensemble prediction disagreement, **not calibrated probability**. The held-out rate can exceed that budget, and a low disagreement score can be confidently wrong. No threshold may be tuned on test data. We must also compare to the strongest fair baseline (not just frozen ridge), include simple risk gates, and quantify risk and recall jointly rather than cherry-picking.

## Confirmatory analysis plan (to finalize before real tests)

- Define practical effect sizes, target-specific tolerances, calibration budgets, and comparison baseline before evaluating final test.
- For Q1 estimate paired per-day performance and calibration efficiency; require an effect over a prespecified baseline, including zero-shot and few-shot.
- For Q2 require better robustness across multiple masks and days without unacceptable loss on clean data. Include failure detection reliability when masks are unknown.
- For Q3 require higher useful recall with no increase in prespecified error risk relative to a matched comparator. Report paired session/block bootstrap intervals; use an explicitly chosen noninferiority margin (zero if literal no increase) and simultaneous comparison control. Require evidence rather than merely a nonsignificant risk difference. If uncertainty is too wide, label the result inconclusive.
- Keep metrics at session/event level as well as pooled; time bins are correlated and cannot be treated as independent observations. Use day/participant as the outer unit when available. Report actual independent sample counts.
- Repeat on independent data when possible. Do not claim population-level generalizability from single-participant repeated days.
- Publish negative results, configuration, software versions, manifests and scripts. Do not redistribute restricted data.

## Evidence tiers

Synthetic = software checks only. Retrospective human open-loop data = predictive decoding evidence only. Causal replay = computational feasibility, not human-in-loop control. Clinical or closed-loop safety and efficacy require appropriately supervised, approved real-device research. No physical control, medical decisions, stimulation, implantation or self-experimentation is in scope.
