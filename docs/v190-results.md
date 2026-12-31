# v1.9.0 — same-stimulus evidence and pre-response label reliability

**Research result: neither the risk-constrained improvement nor intent/execution isolation was demonstrated.** Offline retrospective study only. No actuation, clinical safety, causal inference or chronic cross-date claims. The frozen protocol is [v190-protocol.md](v190-protocol.md).

## Stop task: reused independent participant cohorts from v1.8
Reused exactly 1,052 verified trials from six nm000465 v1.0.2 participants, with the original chronological fit, early, tune, audit and test partition. Cohorts denote membership in v1.8, not newly acquired participants in v1.9. Test: 169 events, 101 Go, 43 successful stops, 25 failed stops. Feature inputs are common-Go-relative neural signals; no response time, SSD, direction, eventual outcome or future signal is a model input. Button response is not muscle onset.

| Candidate | Earlier cohort Go recall | Earlier all-event errors | v1.8 new cohort Go recall | v1.8 new all-event errors |
|---|---:|---:|---:|---:|
| Fixed 100 ms | 11/51 | 10/87 | 7/50 | 10/82 |
| Fixed 200 ms (v1.8) | 4/51 | 3/87 | 17/50 | 14/82 |
| Stationary raw 200 ms | 21/51 | 6/87 | 32/50 | 21/82 |
| Adaptive (primary) | 4/51 | 3/87 | 16/50 | 14/82 |

Two participants selected 100 ms, four selected 200 ms using only older blocks. Adaptive pooled recall 20/101 (19.80%), all-event errors 17/169 (10.06%), versus 21/101 (20.79%) and 17/169 (10.06%) fixed 200. This is descriptive pooling, not independent replication. Strict paired empirical improvement over fixed 200: 0/6. Independent gates: 0/6 for every method, gated recall zero. Empirical candidates are not released policies.

## Same-stop and response-related diagnostics
Identical stop cue outcomes, corrected stop-relative 100-ms neural evidence; failed press sufficiently later. Control direction and SSD. Earlier / v1.8 new cohort within common strata macro matched AUC: direction/SSD-only .475/.488, pooled neural .600/.583, overlap-weighted neural .800/.583. Only 20+13 matched pairs; supported training strata yield 6+6 pairs, and only one/two participants respectively have estimable weighted supported macro AUC (1.0/.75). Pair dependence, sparse strata, timing uncertainty, and outcome-based labels prevent strong inference. Strict raw TTL vs corrected anchor agreement (<=50 ms) yields two pairs total, none in v1.8 new cohort. No reliable neural intent specificity improvement.

Separate Go/failed-stop press diagnostics match direction and RT (200-ms strata): 16+34 same-stratum rank pairs; earlier cohort pre/post button AUC .349/.548, v1.8 new .744/.786. Successful-stop has no RT and is not imputed. Go and failed-stop have different cue conditions; retrospective windows use response marker, never operational score inputs. All of these diagnostics may contain stimulus or movement-related effects.

## Independent human ECoG + surface EMG
[Kang et al. nm000608 v1.0.5](https://doi.org/10.82901/nemar.nm000608), CC-BY-4.0; [paper](https://doi.org/10.1371/journal.pone.0191480), [source supplement](https://doi.org/10.1371/journal.pone.0191480.s002). One separate self-paced grasp/release recording, 270.8 s, 19 good ECoG channels, one EMG used only for retrospective labels. Checked source manifest/BrainVision payload hashes and header scaling. No manually annotated muscle onset, clinical command intent, or independent active inhibition labels. Fit EMG thresholds solely on first 90 s. Source centered RMS thresholds low 4.94 and high 7.57 microvolts. Fixed decision grid and 100/200/400-ms trailing neural windows; model and labeling separation. Selection incomplete; default 200 ms used.

| Chronological segment | Onsets detected | Covered target slots | All slots | Median source-centered RMS (uV) |
|---|---:|---:|---:|---:|
| Fit | 10 | 8 | 447 | 2.31 |
| Window selection | 1 | 1 | 222 | 6.79 |
| Tune | 0 | 0 | 147 | 16.59 |
| Audit | 1 | 0 | 147 | 6.18 |
| Test | 1 | 0 | 376 | 7.83 |

Only 9 target slots from 13 detected bursts. No target slots in tune/audit/test, so no recall estimate; no candidate release. Zero errors of an abstaining decoder is not useful control. Supplementary descriptive QC was added after the initial run; source-centered and locally demeaned distributions shift (local median fit 1.69, tune 16.29, test 6.93 uV), not explained solely by DC offset. Detection rule and all decisions/labels unchanged; no threshold retuning on test. The one paired test burst gives pre/post phase AUC 0, not interpretable evidence of separation. This is a failure of reliable label coverage, not proof that actual movement or intent is absent. A fixed threshold detection onset may lag actual muscular activity.

Screened [Merrick et al. nm000412 v1.0.2](https://doi.org/10.82901/nemar.nm000412), six-subject reaching dataset. One kinematics export and metadata verified, not decoded. Kinematics reconstructed from button/touch times, 100 Hz, StartTime=0 is an assumption despite matching lengths, no documented alignment or trial events in BIDS export. Not counted as validation or additional subjects. No movement-onset certainty.

## Rare risk evidence
Retain 1% each error budget and 10% minimum recall. One-sided exact binomial tests, nominal multiplicity allocation .05/(4*6*5) for stop, .05/(4*6) for EMG. Even with zero errors, independent Bernoulli evidence requires at least 775 and 615 observations per risk endpoint, respectively. Actual stop audit only 7–10 events per subject and 0–3 in individual stop outcome classes; EMG audit only 147 temporally dependent slots with zero target. Serial dependence can invalidate nominal coverage. No certified risk, no target recall guarantee and no claim that absent errors establish safety. Neither dataset represents longitudinal everyday intent.

## Reproducibility and interpretation
Run the v1.9 entry point with the v1.8 stop lock/cache, verified pinned nm000608 raw and manifest and write separate lock/cache/JSON destinations:
```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m neuroimplant.emg_evidence \
  --stop-lock benchmarks/diesburg-v180-lock.json --stop-cache data/nm000465-v180/prepared \
  --emg-root data/nm000608-v190 --emg-manifest data/nm000608-v190/manifest-source.json \
  --emg-lock benchmarks/emg-v190-final-lock.json --emg-cache data/nm000608-v190/prepared.npz \
  --output results/v190-final.json
python -m unittest discover -s tests -v
```
Initial and supplementary QC runs had identical model decisions, windows and labels; full EMG re-preparation plus verified previous stop cache replay yielded byte-identical final lock and aggregate JSON. Local tests: 144 discovered, 143 passed, one prior optional NWB test skipped (asset unavailable); eight new tests passed. Legacy synthetic smoke runs at prefix 0 and 100 succeeded. Private archive includes source manifests, locks, code hashes, aggregate JSON, initial QC snapshots and logs; no raw neural/EMG, cache, weights or per-event predictions published.

Next v2.0.0 prioritizes reliable onset labels and cross-source risk evidence: require documented marker/EMG or kinematic alignment and chronological class coverage; compare source-only robust label quality rules and onset sensitivity before decoding; same-stimulus controls and independent chronological audit; retain risk and recall constraints, rather than increase model complexity. No final paper summary.
