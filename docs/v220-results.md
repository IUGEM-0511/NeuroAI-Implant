# v2.2.0 — evidence-conditioned baseline recovery remains unverified on invasive labels

## Scope and outcome

Offline retrospective study. No real-time command issuance or clinical safety evaluation. We did not relax v2.1 onset uncertainty, label coverage or risk requirements. Glove stillness is not evidence of muscle relaxation, and behavioral movement is not a validated intentional command. The new method is an experimental conditional baseline update, not a deployable calibration policy.

## Controlled scenarios

All four known simulated bursts are counted (15, 35, 55, 70 s). Central variant. A proposal must uniquely match within 250 ms; unmatched proposals are not decoder command errors.

| Case | Rolling matched/4 | Guarded matched/4 | Conditional matched/4 | Conditional + independent simulated gain matched/4 |
|---|---:|---:|---:|---:|
| Clean | 4 | 4 | 4 | 4 |
| Global gain 4x step | 4 | 1 | 4 | 4 |
| Gradual gain ramp | 4 | 1 | 3 | 3 |
| Focal tonic contraction | 4 | 3 | 3 | 3 |
| Global tonic contraction | 4 | 3 | 4 | 3 |
| Step + focal contraction | 4 | 1 | 3 | 3 |
| Step + missing glove | 4 | 1 | 3 | 3 |

Conditional rebase for the 4x step at +1.85 s (factor 3.983); blocked bins 1254/1600 -> 332/1600. A spurious gain-step onset remains (one unmatched proposal for rolling, guarded, conditional and telemetry); a causal detector cannot know the shift before it has observed evidence. Focal tonic contraction: no rebase. Global tonic: conditional erroneously rebases once during contraction and again on release; simulated independent gain telemetry disallows both. Same amplitudes and stillness do not identify gain vs diffuse tonic contraction. Step plus focal contraction first reacquisition +21.25 s after release of contraction, missing glove +22 s. Ramp recovery is incomplete (3/4). The telemetry is ideal simulated independent gain measurements only, not present in the human datasets. Conditional rebase does not establish physiological rest, nor does the synthetic truth calibrate a clinical detector. The reference error metric is relative to true simulated sensor gain times nominal unit rest, including stationary tonic segments; it deliberately exposes contamination.

## Auxiliary EMG/glove sensitivity study (not invasive)

NEMAR nm001298 v1.0.2 ([source](https://nemar.org/dataset/nm001298)), six DB1 exercise A participants (three reused, three metadata-selected new), 6043 s, 30,120 slots. 10 pre-RMS envelope channels, two disjoint 11-channel groups of the same glove: A constrains recovery, B remains out of the baseline/EMG detector. B has 355 onset proposals, not manual ground truth; temporal agreement is evidence of correspondence, not intended movement or activation truth. Whole BDF files verified. Counts below are descriptive aggregates of distinct subjects, not pooled independent risk evidence. All comparisons share B labels and keep unknowns in the denominator.

| Input | Method | Known EMG slots | Same known B slots | Joint target slots | EMG proposals | Matched within 500ms |
|---|---|---:|---:|---:|---:|---:|
| Unperturbed | Rolling | 21345 | 13134 | 42 | 392 | 179 |
| Unperturbed | Guarded | 738 | 491 | 11 | 45 | 30 |
| Unperturbed | Conditional | 739 | 491 | 11 | 45 | 30 |
| Step | Rolling | 21363 | 13075 | 39 | 383 | 170 |
| Step | Guarded | 602 | 368 | 8 | 46 | 30 |
| Step | Conditional | 765 | 477 | 9 | 55 | 35 |
| Ramp | Rolling | 21266 | 13135 | 41 | 386 | 178 |
| Ramp | Guarded | 531 | 350 | 8 | 43 | 30 |
| Ramp | Conditional | 834 | 553 | 14 | 61 | 42 |

Conditional rebase counts across the three variants: 5/23/35 (unperturbed/step/ramp, not distinct physiological events). Under step relative to each method's clean labels retained target counts guarded 19/35 vs conditional 25/35 (rolling 210/220); under ramp 6/35 vs 21/35 (rolling 205/220). Under ramp new three participants matched onset proposals guarded 10 vs conditional 18, same known slots 136 vs 298; step 10 -> 15 and 169 -> 278. Unperturbed new three unchanged, 13 matches, same known 298. On unmodified human data, conditional known coverage 739/30120 = 2.45%, all six fail full label coverage (rolling 5/6). Do not favor the very high all-slot agreement dominated by unknowns. Artificial gains are imposed on recorded envelopes, are not verified sensor failures. Unmatched proposals remain numerous and matched target count is tiny. No invasive model trained here. No independent hardware gain or force truth, and B glove channels are not a separate measuring device from A. These results do not justify conditional method replacing rolling or guarded.

## Invasive cohort expansion (same optical device)

NEMAR nm000479 v1.0.13 ([source](https://nemar.org/dataset/nm000479)), ten distinct sEEG participants (six reused with byte-identical old label locks, four newly selected; 1752.8125 s full recordings, 850 good channel instances). New cohort 776.125 s, 422 good channel instances. Full signal and trajectory payloads verified. Alignment gate 10/10; max marker/sample grid mismatch 0.489 ms, not physical delay truth. Frozen prior palm-only and redundant joint criteria; same optical instrument (not independent modalities).

| Cohort | Slots | Palm known | Merged known | Palm targets | Merged targets | Palm/merged test targets | Full gate passed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reused 6 | 4090 | 1831 | 1843 | 96 | 97 | 15/15 | 0/6 |
| New 4 | 3413 | 1703 | 1718 | 78 | 79 | 10/10 | 0/4 |
| Total 10 | 7503 | 3534 | 3561 | 174 | 176 | 25/25 | 0/10 |

27 unknown slots recovered, two targets (both fit), no demotions. Held-out total 1119 slots, known 461 -> 462; target 25 -> 25. Both label variants fail the full per-run coverage requirement on every run. Accordingly neural fitting, independent audit and risk/recall validation not performed. With 10 runs x 2 methods x 6 endpoints, alpha=.05/120; even if zero independent errors, 775 independent trials per risk endpoint needed for one-sided binomial upper bound <=1%. Largest individual audit partition has 171 slots, far below 775, even before class stratification or dependence. Actual serial windows are dependent, so cannot treat nominal intervals as proof. No risk-certification or nonzero command recall claim. These are short within-recording task samples, not longitudinal verification.

## No independent sensor fallback

nm000608 existing ECoG/EMG recording has no independent movement/gain measurement. Rerun prior exact guarded procedure; full rolling/guarded label lock identical to v2.1.0. Guarded known 26/1339 and zero targets; do not force rebase and do not fit neural decoder.

## Reproduce

Pinned manifests and checksums, private experiment locks and integrity seals retained separately. Use Python plus requirements-research.txt, verified access to the pinned data; output paths must not exist. No raw data distributed by the repository.

```bash
python -m neuroimplant.baseline_recovery --root data/nm001298-v210 --lock benchmarks/recovery-v220-lock.json --output results/v220-recovery.json
python -m neuroimplant.recovery_cohort --root data/nm000479-v200 --prior-lock benchmarks/motion-v210-lock.json --lock benchmarks/motion-v220-lock.json --output results/v220-motion.json
python -m neuroimplant.drift_labels --root data/nm000608-v190 --source-lock benchmarks/emg-v190-final-lock.json --lock benchmarks/emg-v220-fallback-lock.json --output results/v220-emg-fallback.json
python -m unittest discover -s tests -v
```

Local test suite: 175 tests, 174 passed and one legacy optional external-data test skipped; 10 new recovery tests passed. Both prefix 0 and 100 synthetic smoke tests passed. Baseline-recovery and expanded motion result JSON and full locks reproduce byte-for-byte in an independent rerun; the fallback lock equals v2.1 exactly. The v2.1 redundant-motion function gained an optional family-alpha parameter with its old default preserved; old six label records verified identical.

## Next research decision

Reject broad physiological-state inference from glove quiet + common-scale evidence alone. Prefer verified independent gain reference, controlled force/isometric contractions, channel-specific drift/sensor diagnostics, calibrated change-point/reacquisition latency, and prospective evidence of reliable target/background labels. Search for independent synchronized force/EMG/motion annotations; only test neural decoder after prefit label gate. Continue research rather than paper summary.
