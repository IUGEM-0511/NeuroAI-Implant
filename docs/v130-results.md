# v1.3.0 — coverage-aware active calibration and non-target prototypes

Research-only offline development, not autonomous control. **Primary hypothesis not supported; 0/28 strict audits passed.** A complete rejection cannot be interpreted as safe useful control.

## Matched prior-version cohort

26 date/session suffixes from 10 participant-task instances: 12 AJILE days, eight handwriting days, six ordinal typing sessions. 1,074 test events, 360 labeled target events. These suffixes are reused development evidence, not untouched holdouts across versions. Model and thresholds use only source, selected early events and subsequent tuning; independent audit and test suffix stay untouched by fitting.

| Method | Target recall | Any-error events | Macro AUC | Tune feasible | Empirical pass | Independent audit pass |
|---|---:|---:|---:|---:|---:|---:|
| direct | 62/360 (17.22%) | 56/1074 (5.21%) | 0.705 | 9/26 | 0/26 | 0/26 |
| hardneg | 60/360 (16.67%) | 63/1074 (5.87%) | 0.724 | 9/26 | 0/26 | 0/26 |
| proto | 60/360 (16.67%) | 59/1074 (5.49%) | 0.728 | 9/26 | 0/26 | 0/26 |
| fixed_candidate | 64/360 (17.78%) | 62/1074 (5.77%) | 0.729 | 10/26 | 0/26 | 0/26 |
| active_candidate | 63/360 (17.50%) | 62/1074 (5.77%) | 0.730 | 10/26 | 0/26 | 0/26 |
| fixed_trusted | 60/360 (16.67%) | 59/1074 (5.49%) | 0.728 | 9/26 | 0/26 | 0/26 |
| active_trusted | 60/360 (16.67%) | 59/1074 (5.49%) | 0.728 | 9/26 | 0/26 | 0/26 |

Equal annotation budget: 147 queried whole events each, from 298 early-pool events. Both also use the same 441 tuning events and 328 risk audit events; this is a reduced adaptation label budget, not an end-to-end few-shot certification.

| Acquisition | Queried events | Background class-dates ≥2 | Hard background phases | Target phases | Dates with no target | Updates on no-target dates | Candidate formed | Trusted adoption |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| active | 147 | 37 | 61 | 49 | 5 | 5 | 25 | 0 |
| fixed | 147 | 36 | 47 | 38 | 5 | 5 | 26 | 0 |

Active acquisition improved hard-background phase yield (61 vs 47) and target phases (49 vs 38), but the gain in >=2-event background coverage was small (37 vs 36 class-dates). Both selectors can update backgrounds without target-phase labels. No trusted candidate was accepted. Ungated candidate diagnostics: active 63/360 vs fixed 64/360 target events; both 62/1074 errors; neither demonstrated strict superiority. Source prototypes reduced aggregate errors from 63 to 59 at unchanged recall relative to hardneg but remain above the 1% cap; compared with direct, recall declined and errors increased.

## Previously unused AJILE12 participants

NEMAR nm000358 v1.0.2, CC BY 4.0; DANDI 000055. Two previously unused participants from the same dataset, six dates, 432 valid two-second ECoG clips (0 nonfinite rejected). Source metadata checksums and selected byte range SHA256 verified; not whole recordings. Metadata-only inclusion; first two stages train/history, last date per participant held-out suffix: 2 genuinely new dates. This is an external-participant auxiliary evaluation within AJILE, not a new dataset or subjective control-intent ground truth. Sleep/rest and ordinary activity are coarse video labels, not independently verified cognitive states. Wrist reach is a movement proxy. Selection uses pre-sampled class-balanced events, so neither this study nor combined aggregates estimate continuous real-world false commands per hour.

| Method | Target recall | Any-error events | Macro AUC | Tune feasible | Empirical pass | Independent audit pass |
|---|---:|---:|---:|---:|---:|---:|
| direct | 18/32 (56.25%) | 15/72 (20.83%) | 0.743 | 2/2 | 0/2 | 0/2 |
| hardneg | 15/32 (46.88%) | 6/72 (8.33%) | 0.738 | 2/2 | 0/2 | 0/2 |
| proto | 15/32 (46.88%) | 6/72 (8.33%) | 0.738 | 2/2 | 0/2 | 0/2 |
| fixed_candidate | 15/32 (46.88%) | 6/72 (8.33%) | 0.747 | 2/2 | 0/2 | 0/2 |
| active_candidate | 15/32 (46.88%) | 5/72 (6.94%) | 0.744 | 2/2 | 0/2 | 0/2 |
| fixed_trusted | 15/32 (46.88%) | 6/72 (8.33%) | 0.738 | 2/2 | 0/2 | 0/2 |
| active_trusted | 15/32 (46.88%) | 6/72 (8.33%) | 0.738 | 2/2 | 0/2 | 0/2 |

| Acquisition | Queried events | Background class-dates ≥2 | Hard background phases | Target phases | Dates with no target | Updates on no-target dates | Candidate formed | Trusted adoption |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| active | 14 | 3 | 6 | 2 | 0 | 0 | 2 | 0 |
| fixed | 14 | 4 | 3 | 2 | 0 | 0 | 2 | 0 |

Strict paired active-vs-fixed trusted superiority: 0/2; candidate diagnostic superiority: 0/2.

## Combined descriptive outcomes

12 participant/task instances, 28 suffixes; 161 whole-event labels per acquisition method from 326 pool events. Also 463 tuning and 350 audit events, held equal. Mixed tasks have different label meanings; pooled counts are descriptive only.

| Method | Target recall | Any-error events | Macro AUC | Tune feasible | Empirical pass | Independent audit pass |
|---|---:|---:|---:|---:|---:|---:|
| direct | 80/392 (20.41%) | 71/1146 (6.20%) | 0.708 | 11/28 | 0/28 | 0/28 |
| hardneg | 75/392 (19.13%) | 69/1146 (6.02%) | 0.725 | 11/28 | 0/28 | 0/28 |
| proto | 75/392 (19.13%) | 65/1146 (5.67%) | 0.729 | 11/28 | 0/28 | 0/28 |
| fixed_candidate | 79/392 (20.15%) | 68/1146 (5.93%) | 0.731 | 12/28 | 0/28 | 0/28 |
| active_candidate | 78/392 (19.90%) | 67/1146 (5.85%) | 0.731 | 12/28 | 0/28 | 0/28 |
| fixed_trusted | 75/392 (19.13%) | 65/1146 (5.67%) | 0.729 | 11/28 | 0/28 | 0/28 |
| active_trusted | 75/392 (19.13%) | 65/1146 (5.67%) | 0.729 | 11/28 | 0/28 | 0/28 |

| Acquisition | Queried events | Background class-dates ≥2 | Hard background phases | Target phases | Dates with no target | Updates on no-target dates | Candidate formed | Trusted adoption |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| active | 161 | 40 | 67 | 51 | 5 | 5 | 27 | 0 |
| fixed | 161 | 40 | 50 | 40 | 5 | 5 | 28 | 0 |

Primary paired strict superiority 0/28; ungated candidate diagnostic paired superiority 0/28. Independent audit passes 0/28; primary all-event audit upper bounds range 30.73%–95.32%. Even with zero errors, 652–877 independent events per risk endpoint are required at the preassigned alpha. This is not a guarantee with correlated clips or drift. Source prototypes cannot represent absent classes; any required missing audit endpoint prevents release. Gated recall 0/392 (0.00%).

## Additional data discovery

- [NEMAR nm001016 v1.0.2](https://nemar.org/dataset/nm001016), [Pun et al.](https://doi.org/10.1038/s42003-024-06784-4), [Dryad](https://doi.org/10.5061/dryad.n2z34tn5s), CC0: two BrainGate2 participants, 21 post-implant-day sessions, 54 runs, 192 channels, spike-band power in 20 ms bins. Retrieved and verified source README, participants, dataset description and the two personal-use event TSVs from manifest (374 assets). Both free-use runs belong to the same date; all 80 rows have only onset, duration and personaluse label. No explicit control/non-control/idle separation; not valid for longitudinal risk endpoints. Suitable for a future drift benchmark, not scored here.
- Correction to v0.9.0 data-discovery description: [BRAVO nm001003](https://nemar.org/dataset/nm001003) is an imagined-movement neuroprosthetic derivative, not a speech dataset. Verified curation README reports 9,737 trials in one NWB with dates replaced by 1900 and dummy start/stop times. No recoverable date partition verified; not used for performance. [DANDI 001535](https://dandiarchive.org/dandiset/001535) may be worth further metadata investigation.
- Prior typing and cursor datasets still lack sufficient verified long-rest and non-target intent labels; never infer intent from gaps, task category, or decoder predictions. No fully qualifying independent corpus identified this version.

## Reproduction and limitations

See [frozen protocol](v130-protocol.md). Private archive contains per-date metrics, checksummed input spec, provenance lock, manifest(s), source metadata audit, and deterministic replay report; excludes raw human recordings and trained models. The public repository contains code and aggregate results only. With authorized recordings and prior encoded manifests in the data folder, run:

```sh
python -m pip install . -r requirements-research.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest discover -s tests -v
# Restore private v1.3 lock and input spec, plus earlier prepared inputs/locks.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.active_prepare --root data/nm000358-v130 --lock benchmarks/ajile-v130-lock.json --output data/nm000358-v130/prepared --download
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.active --input-spec data/v130-input-spec.json --output results/v130-final.json
```

104 tests passed locally (8 new tests incl. oracle isolation, equal budgets, target freeze, no-target update, correction limit, tuning isolation, fail-closed audit). Synthetic smoke tests are software-only checks. This retrospective acquisition sees all features in the small early pool, unlike online annotation; fixed comparator is chronological, not randomly sampled. Prospective comparison, event dependence, broader natural-life labels and large independent audit exposures remain unresolved. No paper conclusion, clinical, or real-world control claim.

Next v1.4.0: improve coverage-constrained event acquisition under fixed annotation cost; characterize background prototype reliability and abstain under unseen classes; require adequate per-class risk evidence and independent validation before any adoption. Include a random/stratified fixed budget benchmark and prospective chronological acquisition; no complexity escalation solely to improve a proxy.
