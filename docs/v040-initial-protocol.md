# v0.4.0 prospective channel-robustness protocol

Offline research, not device-control software. Channel manipulations are synthetic perturbations of real binned neural recordings, not observed electrode failures or diagnoses.

## Cohorts and chronology

- Development: FALCON H1 (one human; 176 spike-count channels, 7 kinematic outputs); use original source days S0–S5 and development S6–S9. S10–S12 were scored in v0.3 and are a reused human check, **not independent**.
- External validation: DANDI 000953, published 0.261228.1506, FALCON M2 (one rhesus macaque, 96 channels, two finger-velocity outputs), all seven publicly labeled held-in minival files. Source: 2020-10-19 (both runs); independent later dates 2020-10-20, 2020-10-27, 2020-10-28 (all available runs). This is a new dataset, task and individual, not new human validation or official challenge evaluation. Select these small files to keep CPU and download requirements practical; no selection based on decoding scores. Data checksum lock records exact files. Within each day concatenate runs in filename order, reset filter and detector on each original run. Fit M2 source weights on its source day only; transfer procedure and quality hyperparameters from H1 remain unchanged.
- Freeze configuration, code, both source locks, prepared H1 manifest and protocol hashes after H1 development and before loading any M2 recording into a model or scoring S10–S12. Report all external outcomes; do not retune. No raw recordings or learned parameters in GitHub.

## Matched baseline and corruption

All compared methods receive the same first 1,000 consecutive bins (nominal 20 s) of each target day, assumed free of *injected* corruption, using only its eligible labels for transfer. Prefix quality is not known clinically. Evaluate the exact remaining suffix, using the original valid mask. If prefix has zero eligible labels fail explicitly, rather than switch estimand. Source standardization, 12-bin causal exponential filtering (tau 240 ms), alpha 1.0 source ridge, half-strength diagonal alignment and prior-centered ridge lambda 10.0 reproduce v0.3's selected 20 s supervised-transfer recipe; this is the matched baseline, not official leaderboard. Unadapted source ridge is an additional comparator for clean drift. Target reference channel means and variances from raw prefix; no suffix stats or labels to calibrate. True new-day distribution differences are not artificially added.

Fixed random scenarios per target day: 10%, 25%, 50% of channels (nearest integer), seeds 41/42/43. Channel set randomly sampled without replacement, including naturally silent channels. Inject starting immediately after prefix:
- loss: zero count;
- noise: independent additive Poisson counts with rate max(1, 3 × prefix mean) per bin;
- mixed: split selected channel IDs as evenly as possible between loss and noise;
- intermittent mixed: same faults active alternating 250-bin (5 s nominal) blocks starting on; intact signal in off blocks.
Use the same sample-level corruption and fault mask across methods. No oracle mask in deployed algorithm. Synthetic abrupt loss/high-count noise do not exhaust hardware faults or detect subthreshold/poor waveform sorting. No manipulations of calibration prefix; pre-existing faults are out of scope. All suffix bins including onset/recovery delays scored.

## Methods and selection

- Matched adapted ridge (plain); static clipping of aligned features to prefix mean ± 5 prefix standard deviations (floor 0.1); oracle known-fault mask mean substitution as diagnostic, not an attainable method or mathematical upper bound.
- Dynamic quality gating on raw binned counts, updating every 25 bins (0.5 s nominal), from past complete trailing windows (50/100 bins). No lookahead; without sufficient history within run use all-healthy until enough past bins exist. Loss: mean at most 10% of prefix mean and expected spikes >= min_count. Noise: mean exceeds ratio × prefix mean + 0.15 and standardized count discrepancy > 4, or variance exceeds ratio × (prefix variance+0.05) with mean > prefix mean + 0.1. Tune min_count/ratio pairs (4,3), (8,4); hard weights 0 or soft 0.15 on flagged channels (1 otherwise). Dynamic prediction shrinks aligned channel feature toward its mapped prefix mean. Candidate types: dynamic alone or dynamic with static clipping: 16 fixed candidate combinations. Explicit nonfinite input rejected; zero counts are the simulated missing-data representation. Detector not given corruption types/seeds/mask.
- Select on H1 S6–S9: rank by macro mean R² over all 36 corruption scenarios (equal type/severity/seed/day). Constraint mean clean delta >= -0.005 R² and worst day delta >= -0.02 vs plain. If no dynamic candidate qualifies, choose plain (failed dynamic validation); retain all candidate scores. Deterministic tie-break by sorted configuration JSON. No optimization on M2 or reused H1 dates.

## Endpoints

Main: macro mean corrupted R² and paired delta vs plain, by fault type/severity/day, all clean day scores, and number of days improved. Clean guard on independent M2: mean delta >= -0.005 and worst day >= -0.02; positive macro improvement required for preliminary replication. No post-hoc rescue if it fails. Secondary: per-bin channel detection precision/recall/F1 against synthetic fault labels, operational flag rate on original clean suffix (not known true-negative rate for hardware), detection delay/directly all-bin scoring, static clipping and oracle reference, clean source-only R² and observed prefix drift index. R² is variance weighted within day, then equal-day macro aggregation; no averaging bins across participants, no bin-independent confidence or clinical interpretation. Report all per-seed results; one macaque and one human are not population evidence. Negative R² is valid. All findings are open-loop retrospective; no actual electrode failure or closed-loop clinical benefit established.
