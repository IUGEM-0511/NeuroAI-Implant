# v1.5.0 — experiment results

## Longitudinal / ordinal-session benchmark (do not mix with go/no-go file-order auxiliary)

14 participant/task instances, 30 date/session suffixes, 1,200 test events (419 labelled target proxies), 347 early-pool, 479 threshold-tuning and 367 independent-audit events. Of these suffixes 29 are reused and one is from a newly included AJILE participant (3 dates, 108 SHA-256-verified 2-second neural ranges, zero rejected; 18 suffix events, 11 targets). This lower-coverage auxiliary uses 12 rather than 24 clips/class/day by metadata-only selection; participant-level independence within AJILE does not imply independent dataset or clinical generalization. All methods on new suffix recorded zero target detections and zero errors.

| Method | Target recall | Any-error rate | Dates with target radius | Independent audit releases |
|---|---:|---:|---:|---:|
| Legacy direct | 80/419 (19.09%) | 71/1200 (5.92%) | N/A | 0/30 |
| Legacy prototype | 75/419 (17.90%) | 65/1200 (5.42%) | N/A | 0/30 |
| Legacy novelty | 19/419 (4.53%) | 12/1200 (1.00%) | 6/30 | 0/30 |
| Balanced 25% source | 0/419 (0%) | 0/1200 (0%) | 8/30 | 0/30 |
| Balanced 50% source | 68/419 (16.23%) | 59/1200 (4.92%) | 25/30 | 0/30 |
| Balanced 50% + middle pool | 68/419 (16.23%) | 59/1200 (4.92%) | 18/30 | 0/30 |
| Balanced 50% + full pool | 71/419 (16.95%) | 61/1200 (5.08%) | 12/30 | 0/30 |
| Balanced 50% + dynamic (primary) | 71/419 (16.95%) | 61/1200 (5.08%) | 12/30 | 0/30 |

These are **empirical candidate counts**, not risk-compliant actions. Independent audit releases no policy. Primary strict gated recall 0/419, errors 0/1200; zero actions is not safe useful control. Primary 9/30 observed risk-breach dates, zero empirical combined pass dates, zero paired improvement over legacy novelty at non-increased endpoint risks. On the matched prior 29 suffixes, legacy novelty replicates 19/408 and 12/1182; primary 71/408 and 61/1182. Source target radii restored at expense of risk, not evidence of superiority.

## Evidence sufficiency and failure

| Source reservation | Fit / reserve events | Target ≥9 (instance) | All required classes ≥9 |
|---|---:|---:|---:|
| Chronological 25% | 624 / 209 | 3/14 | 0/14 |
| Balanced 25% | 624 / 209 | 1/14 | 0/14 |
| Balanced 50% | 417 / 416 | 10/14 | 7/14 |

At the same source budget, balancing alone failed; the larger reservation loses fit samples and does not isolate model-quality effects. The balanced50 source-only support gate has all required radii on 11/30 test suffixes. Dynamic early-pool acquisition used 340/347 possible labels vs 171 midpoint, 347 full; only 1/30 meets all current coverage and radius requirements. Source target radius was retained on 11/30, mixed-day heuristic recovered 1/30, current-only recovered 0/30, failed source support on 14/30, missing 4/30. Target phases fully rejected: legacy 306/419; balanced50 163/419; dynamic 256/419. Dynamic detects that many apparent source radii are not transferable; it is not a statistically sufficient recovery mechanism.

Descriptive global feature-drift flag 30/30; among these, support failure flagged 18, no observed support failure 7, support failure unassessable 5. Absence of failure flag is not support validity. Nominal CP exceedance estimates and permutation test are exploratory under temporal dependence/repeated looks. No claim of independent drift/causality.

Pseudo-unknown omitted-class stress tests: dynamic 17 informative class-date comparisons, 11/181 omitted class phases fully rejected vs 4/181 before omission, target collateral 0/230 vs 0/230. Repeated phase denominators across comparisons, not independent events. This is not true out-of-distribution detection or daily-life safety; target preservation is only conditional on the informative subset. Baseline novelty has no informative omitted-class trials.

## Dataset discovery

- AJILE12, NEMAR nm000358 v1.0.2, CC-BY-4.0. Movement and rest/sleep proxies, not subjective control intent.
- Inner speech nm001428 (https://doi.org/10.82901/nemar.nm001428; upstream https://doi.org/10.5061/dryad.gf1vhhn1j): 17 keyword-task event tables verified, 680 events all with the same trial_type; no explicit keyword-in-condition field found in checked event tables. No condition inferred from spoken/cued sentence text. Requires upstream labels to validate a keyword gate.
- Motor preparation nm001433 (https://doi.org/10.82901/nemar.nm001433; upstream https://doi.org/10.5061/dryad.brv15dvr9): 22 event tables, 5,539 go and 2,332 nogo rows across figure exports, possible repeated trials; figures are not dates.

## Go/no-go condition auxiliary — separate file-order test
Two eligible participants of three (third fails minimum no-go exposure); two full SHA-256-verified SBP recordings, 651 distinct exported epochs (266 + 385). Figure-1 movement export only; 110 held-out file-order test epochs, 75 instructed go and 35 instructed no-go. These are instructed trial conditions and not observed timing/subjective control intent, not real independent calendar dates, and not verified independent participants relative to other BrainGate datasets.

| Method | Go recall | No-go false event | Any-error rate | Releases |
|---|---:|---:|---:|---:|
| Direct | 65/75 (86.67%) | 9/35 (25.71%) | 9/110 (8.18%) | 0/2 |
| Prototype | 75/75 (100%) | 14/35 (40.00%) | 14/110 (12.73%) | 0/2 |
| Legacy novelty | 75/75 (100%) | 14/35 (40.00%) | 14/110 (12.73%) | 0/2 |
| Balanced 50% + dynamic | 75/75 (100%) | 16/35 (45.71%) | 16/110 (14.55%) | 0/2 |

Dynamic acquired 24/32 available early events; one of two folds met complete evidence. No risk-constrained superiority; strict gated recall 0/75. On one informative omitted-class comparison, no-go rejection remained 0/15, target rejection 0/30; source union gate did not isolate no-go. Whole-epoch cue/condition discrimination is not an actual asynchronous command validation. These 110 epochs are **not** pooled into the 1,200 longitudinal/ordinal-session test events.

## Reproduction

Install requirements-research.txt; run `python -m unittest discover -s tests`. Private manifests, lockfiles, source-selection metadata, input spec, per-fold JSON and exact replay retained privately. With authorized local data, `python -m neuroimplant.support_prepare --root DATA_ROOT --lock PRIVATE_LOCK --output PREPARED`, then `python -m neuroimplant.support --input-spec PRIVATE_SPEC --output RESULTS.json`. Mathematical/source choices in [v150-protocol](v150-protocol.md). For the separate auxiliary, use `python -m neuroimplant.gono_prepare --root DATA_ROOT --lock PRIVATE_GONO_LOCK --output PREPARED` then the same support CLI with the separate go/no-go spec. Feature preparation and full result replay are byte-identical in the recorded environment. No raw neural data or fitted weights are uploaded to GitHub or the report archive.
