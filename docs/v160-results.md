# v1.6.0 — target prototype adaptation and category-conditioned rejection

## Reused longitudinal/ordinal-session benchmark

14 participant/task instances, 30 retained date/session suffixes, 1,200 test events (419 targets), 347 early labels, 479 tune, 367 independent audit. This is repeated development data, not fresh external confirmation. Prior v1.5 dynamic and full-pool candidates reproduce their matched empirical test counts (71 targets, 61 any-error events). The full-pool method uses the same number of labels as the new full-budget ablations.

| Candidate | Target recall | Any-error events | Independent releases |
|---|---:|---:|---:|
| Direct | 80/419 (19.09%) | 71/1200 (5.92%) | 0/30 |
| v1.5 dynamic/full | 71/419 (16.95%) | 61/1200 (5.08%) | 0/30 |
| Fixed split union | 68/419 (16.23%) | 59/1200 (4.92%) | 0/30 |
| Fixed split target | 68/419 (16.23%) | 59/1200 (4.92%) | 0/30 |
| Fixed split margin | 41/419 (9.79%) | 39/1200 (3.25%) | 0/30 |
| Target-shift union | 68/419 (16.23%) | 59/1200 (4.92%) | 0/30 |
| Target-shift margin | 46/419 (10.98%) | 41/1200 (3.42%) | 0/30 |
| All-shift union | 69/419 (16.47%) | 61/1200 (5.08%) | 0/30 |
| All-shift target | 68/419 (16.23%) | 59/1200 (4.92%) | 0/30 |
| All-shift exclusive | 1/419 (0.24%) | 0/1200 (0.00%) | 0/30 |
| All-shift margin (**primary**) | 34/419 (8.11%) | 33/1200 (2.75%) | 0/30 |
| All-shift margin (up to 4 labels) | 35/419 (8.35%) | 35/1200 (2.92%) | 0/30 |
| All-shift margin (up to 8 labels) | 33/419 (7.88%) | 30/1200 (2.50%) | 0/30 |

Candidate counts use thresholds selected on tune, abstaining when tune risk/recall infeasible. They are not risk-certified outputs. Primary 33/781 negative-only errors (4.23%), 12/110 rest errors and 21/661 OTHER errors; 5/30 empirical risk-breach dates, zero joint empirical pass, zero paired strict improvement over either v1.5 comparator, and no independent releases. All-shift margin has no date meeting the new complete evidence requirement; all strict gated recall zero. An exclusive policy with zero empirical errors and only one of 419 targets does not meet useful recall or independent audit requirements.

## Target repair, class-specific drift, overlap

- Target drift nominal permutation test assessable on 14/30 suffixes, flagged 8/14; background class-date tests assessable 43, flagged 36. These descriptive p-values are not adjusted/statistically definitive; missing/low counts prevent comparison and temporal dependence affects exchangeability.
- Full budget 347 labels; first half per date for fit and remaining for verification (not the same events). Source centers fixed in 16/30, shrunken shifts for 14/30, full replacement triggered on **0/30**; full replacement works in synthetic unit test only, unvalidated on real data. Among 21 dates with held-out target verification, all 12 dates with shifted target and verification have decreased mean target residual; source-radius exceedances reduced from 19 to 15 across assessable pairs. Radius available after verification 21/30 vs 19/30 fixed-split. No existing radius enlarged; missing-radius historical cap is descriptive heuristic only.
- On the same all-shift geometry, union mask accepts at least one window in 292/419 target phases and 555/1475 background phases. 236/419 target phases and 241/1475 background phases exhibit simultaneous target/background support. Margin reduces accepted target phases to 45/419 and background to 77/1475; exclusive to 31/419 and 15/1475. The phase denominators include multiple phases from the same event; not independent commands. Classification thresholds further reduce actions.
- Same-budget fixed margin 41 recall /39 errors, target-only adaptation 46/41, all adaptation 34/33. Neither target shift nor additional background shift restores recall under the risk budget. Treat no-radius background as insufficient information, not proof of absence (geometry diagnostics may accept target-only when absent; strict gate rejects).
- 4/8/full budget labels consumed 120/215/347; no clear monotonic recall-risk improvement. No post hoc winner adoption.

## Reused intracortical instructed Go/No-Go condition auxiliary

Two participants, 651 exported epochs, 110 retained test epochs (75 Go and 35 No-Go). Artificial file-order folds, not longitudinal.

| Candidate | Go recall | No-Go wrong events |
|---|---:|---:|
| Direct | 65/75 (86.67%) | 9/35 (25.71%) |
| v1.5 dynamic/full | 75/75 (100%) | 16/35 (45.71%) |
| Fixed split union | 45/75 (60%) | 13/35 (37.14%) |
| All-shift union | 75/75 (100%) | 16/35 (45.71%) |
| All-shift exclusive | 47/75 (62.67%) | 2/35 (5.71%) |
| All-shift margin (primary) | 56/75 (74.67%) | 14/35 (40.00%) |

All-shift union target/background regions overlap for all 75 target and all 35 negative phases on at least one window. Exclusive rejects many errors but loses 28 Go events; errors remain above budget; zero independent audit releases across both folds. No generalization or clinical assertion.

## New independent source: active stop-signal LFP condition auxiliary

NEMAR [nm000424 v1.0.1](https://doi.org/10.82901/nemar.nm000424), CC-BY-4.0; Szabó et al., 2026 [article](https://doi.org/10.1038/s41467-026-71502-z), [upstream](https://doi.org/10.6084/m9.figshare.31359616). Verified public metadata for 24 recordings across 13 participants. Metadata-only eligibility selected six recordings across five participants; choose one per person as declared before signal access. Five whole STN LFP recordings verified by SHA-256, 530 retained annotated trials (430 Go with keypress, 61 stop without keypress, 39 stop with later keypress). Three file-order partitions per recording, no actual dates. 91 test events: 76 Go, 10 stop-without-press, 5 stop-with-press. No invalid raw clips rejected. This is an intraoperative LFP inhibition task, different modality from chronic cortical BCI. Outcome labels derived from stimulus, stop and response annotation order; not official behavioral correctness, subjective intent, or clinical control. Go pseudo-anchor vs real stop anchor may confound timing; windows may contain physical movement/feedback, and supplied signals were filtered offline. Separate report, never pool with longitudinal results.

| Candidate | Go recall | Stop without press errors | Stop with press errors | Any errors |
|---|---:|---:|---:|---:|
| Direct | 47/76 | 4/10 | 5/5 | 9/91 |
| v1.5 dynamic/full | 26/76 | 3/10 | 2/5 | 5/91 |
| All-shift union/exclusive | 26/76 | 3/10 | 2/5 | 5/91 |
| All-shift margin (primary) | 0/76 | 0/10 | 0/5 | 0/91 |

All five target shifts reduce verification residual, but no background support radii are available after verification. No-go and failed stop source reserve counts were 0–1 and 0, respectively, with rare classes reserved for fit. Relative margin refuses to score. No strict audit releases (0/5); zero errors with zero recall is not success. Stop classes have very small test exposure (10 and 5), so do not treat observed rates as precise estimates. A future analysis needs richer labelled suppression examples and a support model that can work from sparse but separately verified class evidence. Another candidate dataset, nm000465 (CC0-1.0), contains intraoperative STN/thalamus stop-signal LFP; metadata discovery only, not used in this version.

## Reproduction and boundaries

Use requirements-research.txt and `python -m unittest discover -s tests`; `python -m neuroimplant.stop_prepare --root DATA_ROOT --lock PRIVATE_LOCK --output PREPARED` for stop data; then `python -m neuroimplant.conditional --input-spec PRIVATE_SPEC --output RESULTS.json` separately for each cohort. Same data lock/spec hashes and all three JSON replays verified byte-for-byte in recorded environment. Tests include source center/class isolation, radius cap and held-out verification, missing class handling, suffix invariance, event annotation parsing. Full private experiment evidence retained; no raw human data/derived features/weights published. All outputs are offline research, not medical or device-control software.
