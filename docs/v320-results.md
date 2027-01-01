# v3.2.0 — segmented physiological evidence accumulation and activity coverage

**Negative recovery result.** 2-second disjoint windows solved the mechanical absence of full MVC blocks, but no accepted reference recovery or threshold update occurred in real human data. Repeated-background-discrepancy flags suspended previously qualified references. Provisional concordant strong evidence recovered some information from both previously unqualified and downgraded windows, but ordinary strong coverage decreased; do not promote this as a better activity classifier or a command policy.

## Source, frozen selection, reproducibility

[Protocol](v320-protocol.md) / [selection](v320-selection.json) / [source screening](v320-data-screening.md) / [output-only correction](v320-serialization-correction.md). All 22 chosen HySER records analyzed: 14 reused, 8 prospective (two previously untouched subjects 06,07, both sessions, random and MVC, same apparatus). 134 unique source assets fully verified; 48 new assets downloaded, 2 shared metadata assets. 16 initial range timeouts recovered via smaller exact-range requests and full-file hash; no substitution, missing or structural-failure run. New recording duration 899.414 s (14.99 min); 1256 prospective, 2108 reused diagnostic windows. All 55 reserved invasive runs remain unopened (22 nm000397, 33 nm000416). Source data are noninvasive surface EMG and independent five-finger force, not intracranial, not bilateral and not true control intent. No accessible verified invasive three-modality raw data found.

WAY-EEG-GAL cross-apparatus candidate nm000979 v1.0.9 was independently screened at metadata level only: pinned 602-asset manifest, verified five metadata files, sample channel table 32 scalp EEG + 5 EMG + 44 MISC including six N force channels. EMG units unspecified, converted to 500 Hz; no signal opened, no result. See source screening for evidence and limits.

| Cohort | Records / subjects | Seconds | Windows | Initially qualified refs | Complete 2s blocks / partial |
|---|---:|---:|---:|---:|---:|
| Reused random | 10 / 5 | 1249.512 | 1420 | 5 | 340 / 20 |
| Reused MVC | 4 / 2 | 399.609 | 688 | 2 | 160 / 40 |
| New random | 4 / 2 | 499.805 | 568 | 3 | 136 / 8 |
| New MVC | 4 / same 2 | 399.609 | 688 | 3 | 160 / 40 |
| All | 22 / 7 | 2548.535 | 3364 | 13 | 796 / 108 |

MVC reference is from paired same-session random prefix, offline cross-task not assumed chronological. Source segment gaps excluded as v3.1. New half-window data never used in algorithm design. New session transfer status under unchanged v3.1 criterion was one compatible source (subject 07), one local fallback source unqualified (subject 06); not a v3.2 improvement.

## Segmented accumulation results

| Complete block outcome | Reused (500) | Prospective (296) |
|---|---:|---:|
| Insufficient force-stable evidence | 111 | 82 |
| Insufficient paired-view concordance | 13 | 28 |
| Ambiguous view conflict | 25 | 16 |
| Isolated corroborated excursion | 109 | 38 |
| Repeated cross-segment discrepancy | 227 | 120 |
| Buffered support without acceptance | 13 | 12 |
| Conflicting buffered blocks | 2 | 0 |
| Accepted changed / unchanged | 0 / 0 | 0 / 0 |

No actual recovered lower-reference state; no updates (0/22 records). Repeated discrepancy is a block-level correlated event, not independent evidence or proof of physiological drift: quiet forces and actual low-load muscle activation may coexist. Even though 320 complete MVC blocks are now available (previous 10s protocol: zero on these 8 MVC records), none qualifies for support accumulation. The external stable-force amplitudes frequently disagree with the anchor. The whole-reference suspension rule is too conservative on these data, and the anchor-quiet support criteria did not support recovery. No posthoc changes to the gates. On prospective 1256 windows, reference states initially unqualified 314, remained qualified 265, suspended 677: 6/8 initial references qualified but activity-phase or sensor-related differences cannot be distinguished. No qualified lower threshold increased, nor high threshold altered; every ordinary/provisional strong remains a subset of fixed high-threshold calls. On qualified reference windows ordinary strong exactly equals fixed by construction.

Prospective 995 low-force windows: conditional anchor-supported quiet 332, sustained discordance 314, ambiguous 349 (sum 995). Unlike v3.1 this support is measured even on unqualified references when valid anchor exists; not proof of true quiet. Same-sensor dual views do not provide independent physiological truth.

## Coverage protection: positive force windows

Positive-force = measured weak or stronger force category from the frozen v3.1 rule, not subjective control intent. Reused MVC 275; new MVC 226 (all weak stratum, no stronger under absolute threshold; new random zero positive-force windows so not a recall denominator). Do not combine cohort subjects as independent samples. All denominators include unknown/unqualified.

| MVC cohort | Force-positive windows | Fixed ordinary strong | v3.1 ordinary strong | v3.2 ordinary strong | v3.2 provisional strong | v3.2 unqualified / unknown |
|---|---:|---:|---:|---:|---:|---:|
| Reused | 275 | 272 | 128 | 28 | 244 | 3 / 0 |
| New | 226 | 222 | 184 | 63 | 156 | 6 / 1 |

Reused 144 of 244 provisional came from v3.1 unqualified, 100 from its ordinary strong. New 38 of 156 provisional came from v3.1 unqualified and 118 from ordinary strong; 3 additional previously ordinary strong become unqualified (no same-array consensus). New ordinary strong coverage 184/226 = 81.4% -> 63/226 = 27.9%; 63 ordinary + 156 provisional = 219/226 (96.9%) **diagnostic evidence**, NOT accepted coverage, command recall, or safety. False claims from adding provisional to ordinary avoided. Fixed reference is an informative baseline, not physiological truth. Need decouple drift alerts from accepted activity evidence, independently validate active physiology and restore lower reference without global demotion rather than simply make threshold more permissive. Retain negative result.

## Synthetic stress test, source checks, risk

Constructed 24-window examples with 3 disjoint source segments: coherent quiet support recovers lower ref once and updates scale twice; missing force yields 6 insufficient-external blocks; multiplicative shift and identical observed actual activity give same repeated-discrepancy/suspension results (non-identifiability); positive force active with unqualified ref gives 24 provisional-only, no recovery. These are deterministic falsification tests, not human evidence. 16 new tests incl. exact causal update/no future or instantaneous force leakage, boundary, unique consumption, missing reference, expiry, conflict, invariant high and same-array concordance.

Frozen v3.1 prior result/lock hashes verified, exact comparator rows reproduced on all 14 reused recordings (2108 rows); no new command-risk exposures. Preserve 1% risk and 10% minimum recall, still jointly uncertified, prior released test recall 0/5. Do not interpret any peripheral strata as control intent or real-world safety. The first human analysis calculated all 22 runs but failed JSON serialization; only partial block length conversion to Python int corrected. First and corrected 22 per-run log lines are identical, no scientific change. Final 275 tests, 274 passed, one skipped; CPU prefix 0/100 synthetic smokes successful. Result and lock replay exact:
- result SHA256 `8967ea491edaf5924669bbae6446ede7dc6f7290733c2bbfadfbee33ffdc4b26`
- lock SHA256 `7c3ac18ef1a4c1ac6eb49cbb65aeb865af76b317df195db5026a8ea30bedf71a`

## Reproduce (with separately acquired verified prior raw files)
```sh
python examples/v320_fetch.py
python -m neuroimplant.segmented_evidence --data data/nm000108-v300 --availability results/v320-availability.json --prior-result results/v310-sufficiency.json --prior-lock benchmarks/background-v310-lock.json --output results/v320-segmented.json --lock benchmarks/background-v320-lock.json
python examples/v320_summary.py --result results/v320-segmented.json --lock benchmarks/background-v320-lock.json --prior-lock benchmarks/background-v310-lock.json --output results/v320-summary.json
python -m examples.v320_synthetic --output results/v320-synthetic.json
python examples/v320_screen_metadata.py
python -m unittest discover -s tests -v
```
Preserve the frozen availability manifest and use new replay output paths (no overwrite). No raw signal payloads distributed or committed. Next: separately frozen cross-apparatus validation with verified EMG/force/kinematics, array-specific reference validity and disambiguation of background conflict from activity, independent control labels and risk assessment; no posthoc tuning of current prospective set. Keep 55 invasive runs reserved.
