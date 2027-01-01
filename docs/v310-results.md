# v3.1.0 — background evidence sufficiency and cross-session reference failure

**Negative adaptation result.** The frozen-high guard prevents extra strong/burst calls caused by changing that boundary. Neither the local nor transferred candidate demonstrates actual baseline recovery: there were zero successful lower-threshold updates on all human data. Candidate equals fixed on every qualified local reference, and loses half of the new evaluation coverage because the remaining references are unqualified. No release of labels, no new neural decoder, no device output, no clinical claims.

## Acquisition, frozen design, and reproducibility

[Protocol](v310-protocol.md), [selection](v310-selection.json), [acquisition-only recovery](v310-acquisition-addendum.md), [source search](v310-data-search.md). All 14 selected records acquired and complete source assets hash verified (86 unique, 38 reused / 50 prospective including two shared metadata files). No unavailable or structural-failure records, no replacements. Official byte-range stalls handled by exact source hashes; final and initial acquisition snapshots agree. HySER source: [PhysioNet](https://physionet.org/content/hd-semg/1.0.0/), [NEMAR nm000108 v1.0.1](https://doi.org/10.82901/nemar.nm000108); ODC-By-1.0. Noninvasive surface EMG and independent finger force, no invasive neural data. Two sessions per participant separated by 3–25 days in source; exact time and electrode-placement effects not distinguished. Source force 100 Hz, converted 2048 Hz; windows not independent exposures.

| Cohort | Records | People | Recorded seconds | Evaluation windows |
|---|---:|---:|---:|---:|
| Reused 01–03 random | 6 | 3 | 749.707 | 852 |
| Prospective 04–05 random | 4 | 2 | 499.805 | 568 |
| Prospective 04–05 MVC | 4 | same 2 | 399.609 | 688 |

899.414 s new data (14.99 min), 1256 prospective diagnostic windows. Reused records are labeled retrospective. Same-session random-prefix references transferred to MVC as **offline cross-task** comparison; no assumption of chronology between tasks. Only two new subjects, not adequate for population inference. All 22 nm000397 + 33 nm000416 previously reserved invasive recordings remain untouched. No verified accessible invasive + EMG + force triple acquired. Jiang et al. (2020) synchronous data on reasonable request; Flint et al. (2014) seven of ten patients also have EMG, public raw access not verified. No outreach sent.

## Coverage and cross-session findings

All ten random prefixes had finite force-quiet counts >=10 per half, and valid refs; nevertheless five failed the prefix median stability condition. Report each:
| Subject | Session 1 prefix | Session 2 prefix | Session 2 cross-session policy |
|---|---|---|---|
| 01 (reused) | qualified | shift | abstain |
| 02 (reused) | qualified | shift | abstain |
| 03 (reused) | shift | qualified | local, source unqualified |
| 04 (prospective) | shift | shift | abstain |
| 05 (prospective) | qualified | qualified | local, source incompatible |

0/5 unchanged historical transfers, 2/5 local fallback, 3/5 target unqualified. This is a detected reference incompatibility under the prespecified gate, not demonstrated causal day drift or biological ground truth. In particular, >=41 common low-force windows in each of all prefix halves did not ensure compatibility. Local gate qualifies 3/6 reused random, 2/4 prospective random, 2/4 prospective MVC (reference from paired random). Prospective candidate has 628/1256 qualified evaluation windows and 628 unqualified. No test-set retuning.

## Low force and independent corroboration

Force threshold definitions identical to v3.0; force-stability plus two disjoint four-channel views per array required for supported quiet. Both views are from same physical EMG sensor system; not independent physiological modalities. Activity concordance on a particular array under low force is a diagnostic conflict, not true muscle contraction or sensor-artifact ground truth.

| Cohort | Low-force windows | Supported quiet | Sustained discordance | Ambiguous (incl. unqualified) |
|---|---:|---:|---:|---:|
| Reused random | 835 | 132 | 138 | 565 |
| Prospective random | 555 | 53 | 117 | 385 |
| Prospective MVC | 368 | 111 | 54 | 203 |
| New total | 923 | 164 | 171 | 588 |

164/923 supported quiet (17.8%), 171/923 sustained discordance (18.5%), 588/923 ambiguous (63.7%). Of ambiguous, 463 force-quiet windows occur in unqualified prospective references. Do not treat ambiguous as rest or claim the discordance is all signal drift.

### Equal coverage: qualified local references only
| Low-force stratum | Windows | Fixed quiet / low / strong / unknown | v3.0 dynamic quiet / low / strong / unknown | v3.1 candidate quiet / low / strong / unknown |
|---|---:|---|---|---|
| Reused random | 420 | 186 / 42 / 28 / 164 | 168 / 36 / 68 / 148 | 186 / 42 / 28 / 164 |
| Prospective random | 271 | 96 / 28 / 49 / 98 | 91 / 25 / 70 / 85 | 96 / 28 / 49 / 98 |
| Prospective MVC | 189 | 121 / 0 / 57 / 11 | 114 / 2 / 59 / 14 | 121 / 0 / 57 / 11 |

Strong/burst preservation is algebraic (same high threshold, not performance against physiological truth). No lower-threshold updates passed: reused random 17 insufficient-support complete blocks, 1 anchor excursion, 18 unqualified complete blocks, 18 partial; prospective random 12 insufficient, 12 unqualified, 12 partial; prospective MVC 40 partial blocks, no complete 10s block. MVC source consists of 10s segments with boundary exclusions, so this protocol cannot test dynamic updates in MVC at all. This design limitation is retained rather than changing window length after observing outcomes. Candidate exactly equals fixed on qualified local references, including all force strata. Comparison over all windows must include unqualified; fewer emitted strong calls do not prove fewer false positives.

### Positive-force challenge (prospective MVC)
| Force stratum | Windows | Fixed strong/burst total | Old dynamic strong/burst total | Candidate strong/burst | Candidate unqualified | Candidate unknown |
|---|---:|---:|---:|---:|---:|---:|
| Weak (.5–2 N rule) | 255 | 252 | 253 | 112 | 142 | 1 |
| Stronger (>2 N rule) | 20 | 20 | 20 | 16 | 4 | 0 |
| Combined | 275 | 272 | 273 | 128 | 146 | 1 |

On identical qualified subset 128/129 strong/burst, equal to fixed; over all positive-force windows 128/275 (46.5%). This is **peripheral proxy coverage**, not control-intent recall. It exposes the cost of rejecting insufficient references. Real force and EMG may differ due to mechanics, co-contraction, sensor scaling, posture, and task. Even a strong EMG classification during weak force may represent real activity. Neither force category establishes subjective intent or error commands.

## Risk and test result

Prior v3.0 result and label audit lock verified by SHA256; no fresh command-risk exposure added. Inherited 1/73 coverage gate, 0/10 cross-group gate, 0/12 audit recall and 0/5 released test recall; diagnostic-only 14/372 wrong slots and 12/75 wrong 1s blocks. 1% risk budget / 10% minimum recall remain fixed and **uncertified**. All rejected does not satisfy the joint constraint.

13 new tests, 259 total (258 passed, one skipped), CPU synthetic smoke prefix 0 and 100, all successful. All 852 reused random comparator rows exactly reproduce v3.0 fixed/dynamic outcomes and sample indices. Both result and lock reproduce byte-identically:
- result SHA256 `c71c93791b48eff829ac2108ec130b74d35861f27bcbf99bf5d2ed821848b2c8`
- lock SHA256 `4fbce3fa775d59972413854f7d1772191354c2d6f0ba51bf35e23db2e39a1874`

Reproduce using verified prior private data metadata and frozen availability; raw payloads independently obtain from the original source.
```sh
python examples/v310_fetch.py
# If transfers fail, recover only pinned assets; see acquisition addendum.
python examples/v310_final_snapshot.py --output results/v310-final-availability.json
python -m neuroimplant.background_sufficiency --data data/nm000108-v300 --availability results/v310-final-availability.json --prior-result results/v300-background.json --prior-lock benchmarks/background-v300-lock.json --output results/v310-sufficiency.json --lock benchmarks/background-v310-lock.json
python examples/v310_summary.py --result results/v310-sufficiency.json --lock benchmarks/background-v310-lock.json --prior-lock benchmarks/background-v300-lock.json --output results/v310-summary.json
python -m unittest discover -s tests -v
```
For exact replay, preserve the frozen final availability file; use new result/lock output paths. Never distribute raw neural or peripheral files in the private result package or upload them to GitHub.

Next: research multi-segment evidence accumulation using independently timestamped disjoint valid blocks without bridging boundaries or assuming quiet; distinguish reference evidence deficiency from nonstationary baseline and preserve positive-force coverage. Do not tune v3.1 cutoff on new results. Preserve remaining independent records and 1%/10% operational constraints.
