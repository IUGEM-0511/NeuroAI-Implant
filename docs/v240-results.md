# v2.4.0 results — four force phases expose the persistent evidence bottleneck

Retrospective research only. Preserve 1% error and 10% minimum recall. Force onset is not a validated new voluntary control command; force release is not a validated release intention. No device, chronic implantation, or clinical claim. No change to model complexity except comparing binary and four-class models on identical inputs.

## Full invasive cohort

All 73 recordings in the pinned nm000405 v1.0.3 manifest, 16 participants, 20,504.031 seconds (5.70h), 931 good neural channel instances (not distinct electrodes), 101,401 nonoverlapping 200ms decision feature slots within partitions. 367 payload/metadata assets (1,444,309,012 bytes) verified against source manifest; none omitted or failed. Source: [NEMAR](https://nemar.org/dataset/nm000405?v=v1.0.3), [Merk et al.](https://doi.org/10.7554/eLife.75126), [Dataverse CC0](https://doi.org/10.7910/DVN/IO2FLM). Same force sensor raw and author-cleaned versions; not independent physiological measurements. No EMG or movement trajectory, no independently calibrated physical delays. Recordings are not independently verified dates. Original six legacy label locks match exactly; ten new size-ranked subject anchors and 57 extra runs are explicitly identified and not mistaken for independent subjects.

| Cohort | Runs | Slots | Legacy known | Known strict | Known recovered | Target (unchanged) | Legacy / strict / recovered gate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reused anchors | 6 | 14249 | 10744 | 9804 | 9810 | 253 | 2/1/1 |
| New anchors | 10 | 16525 | 8395 | 7687 | 7690 | 212 | 4/0/0 |
| All anchors | 16 | 30774 | 19139 | 17491 | 17500 | 465 | 6/1/1 |
| Additional runs | 57 | 70627 | 46371 | 42738 | 42760 | 1116 | 18/1/1 |
| All | 73 | 101401 | 65510 | 60229 | 60260 | 1581 | 24/2/2 |

Additional run gate is descriptive (only anchors eligible for within-run modeling). Four-phase label requirements shrink candidate coverage: recovered known 59.43%, vs legacy 64.60%. Strict 59.40%. Conservative recovery adds 31 hold labels only (9 anchors, 22 additional runs); no rest or target recovered, no extra record passes gate. This is background recovery, not proof of corrected labels from independent sensors.

| State | Strict | Recovered |
|---|---:|---:|
| Quiet low force | 54765 | 54765 |
| Pre-force-onset target | 1581 | 1581 |
| Stable high force / hold | 2261 | 2292 |
| Pre-force-release | 1622 | 1622 |
| Unknown | 41172 | 41141 |

Among 73 records, at least one of five chronological partitions lacks the requisite hold in 61, targets in 39, release in 36, known coverage in 34, quiet in 14, active in 46 (overlap). Hold scarcity is the largest identified barrier. The strict high/settled hold requirement is not a physiological gold standard: it intentionally excludes many previously generic active slots. Unknown is counted as risk if accepted. No labels inferred by a model, no target recovered from a single force view.

## Paired neural-only comparison on one qualified anchor

Only 1/16 anchors meets the complete four-state gate, and it is one of the original six. No newly validated anchor model; no fit on other anchors. Same fit/selection, tune, audit and test slots for both models; identical past 200ms neural spectral inputs. Neither policy satisfies tuning constraints. Actual audit/test candidate is reject-all, and both fail audit. Report non-deployable diagnostic threshold separately.

| Model | Tune diagnostic wrong / slots | Tune target recall | Audit wrong / slots | Audit recall | Test wrong / slots | Test recall | Diagnostic test wrong / slots | Diagnostic test recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Binary | 16/372 | 2/12 | 0/372 | 0/12 | 0/372 | 0/5 | 14/372 | 1/5 |
| Four-phase | 36/372 | 2/12 | 0/372 | 0/12 | 0/372 | 0/5 | 24/372 | 1/5 |

Diagnostic four-phase model increases all-slot errors 3.76% -> 6.45% at unchanged 20% target recall. Both have zero diagnostic hold/release false commands on test, but denominators are only 13 hold and 5 release (respectively), inadequate to establish suppression. Neural-only target vs hold AUC = 0.7692 for both; vs release AUC = 0.8000 for both; vs rest AUC 0.6941 binary, 0.6570 four-phase. Only five test targets. No superiority or real-intent claim. Four-phase known-test confusion (rows true, columns rest / hold / target / release): rest 282/17/11/13, hold 5/6/0/2, target 3/1/1/0, release 3/1/0/1 (argmax classifier, not risk-gated commands).

Independent temporal audit has 372 total, 360 non-target, 236 rest, 43 hold, 10 release, 71 unknown, 12 targets. Both fail the 10% recall lower bound; nominal Bonferroni alpha .05/448 requires at least 906 independent zero-error examples per risk endpoint, and there are only 74 complete 1s nonoverlapping blocks in audit. Exact binomial bounds are nominal because adjacent slots are dependent. No certified risk, no all-reject success. Neither model preferred by the fixed risk/recall criteria.

## Additional run-disjoint attempted audits

10/16 participants have at least three strictly compatible ordered good-neural-channel runs in one hemisphere. Metadata-only grouping and splitting selected 12 audit runs and 16 distinct test runs (different files than source fit/tune). 9,037 **candidate** audit slots and 10,989 test slots after excluding each run's first 40% for its behavior-label scale. Candidate audit states: quiet 6601, hold 162, target 158, release 177, unknown 1939. Test: quiet 5877, hold 215, target 184, release 171, unknown 4542. These are not actual audited model exposures: **0/10 pass the full prefit gate, 0 models fitted**, so actual added audit sample size is zero. Of 10 such groups 9 lack hold, 7 target and 7 release coverage in at least one fold; 6 lack known coverage. None selected on outcomes. No comparisons after gate failure, no pooling across subjects, no date inference. Even the sum of candidate hold slots across the audit recordings is far below the per-endpoint nominal independent exposure requirement.

## Reproducibility and next direction

Pinned dataset manifest and sources, previous lock and private slot locks, per-record counts and audit denominators preserved in private archive (no neural or force signal payloads). Full replay uses the identical frozen protocol:
```bash
python reproduction/fetch_v240.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.force_phases --root data/nm000405-v230 --prior-lock benchmarks/invasive-force-v230-lock.json --lock benchmarks/force-phases-v240-lock.json --output results/v240-phases.json
python -m unittest discover -s tests -v
```
Do not overwrite existing outputs; replay uses new names. This is a negative result for the candidate four-state classifier and label coverage, not a solved problem. Continue research: v2.5.0 should target physiologically verified hold/re-engagement labels, weak sustained-force evidence without relabeling new targets, and prespecified event/block-level evidence adequacy before decoding. Seek genuinely independent synchronized force/EMG/kinematics and task-defined new-command labels; maintain risk and recall constraints. Do not tune on the preserved test slots.

Local regression: 198 tests (197 passed, 1 skipped); both zero/few-shot smoke commands passed. Full fresh replay produces byte-identical result JSON and private label lock. This checks deterministic software reproduction, not independent scientific replication.
