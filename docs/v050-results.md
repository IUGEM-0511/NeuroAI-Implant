# v0.5.0 — confidence calibration, risk budgets and command rejection

**Engineering milestone completed; scientific recall-improvement hypothesis not supported.**
This version evaluates cue-based offline command candidates, not an actual control device. It is not a clinical safety guarantee.

## Evidence and provenance

- New data: NEMAR [nm001425 v1.0.0](https://doi.org/10.82901/nemar.nm001425), CC0, derived from [Deo et al. (2026) Dryad dataset](https://doi.org/10.5061/dryad.mpg4f4rg5) and [Nature paper](https://doi.org/10.1038/s41586-026-10653-x). Six main-session recordings (six BrainGate2 participants, binned threshold crossings and sorted-unit features), 39 files, total 1,506,119,340 bytes. EEG files and annexed metadata verified against published SHA-256; git-tracked metadata verified against manifest git blob SHA-1. No raw neural data or weights redistributed. Derivative generic feature IDs do not establish physical electrode identity.
- Explicit Do Nothing movement cue, non-target movement cues, and instructed preparation/Go timing. Only early-go segments are scored as commanded movement or Do Nothing; preparation is withhold, not true rest. Left-hand open/close = left, right-hand open/close = right; no open/close discrimination. Fixed 200 ms windows (causal, nonoverlapping, block-reset), with unlabeled/transition/return segments excluded from scoring. Cue timing is annotation only, not a decoder feature, but the evaluated opportunities are predefined; this is not continuous free-use risk.
- Main mosaic sessions one day per subject. T12 control session excluded because task/feature layout differs and exact day/electrode IDs cannot be verified in derivative; no claim of new cross-date human dataset. T5/T11/T15 development, T12/T16/T17 independent method-selection cohort (each subject fitted and calibrated on own earlier blocks). Held-out test: 8,136 eligible decisions, 118 target windows, 30 explicitly Do Nothing windows, 6,756 preparation windows, 1,232 off-target movement windows. Only 56 target trials and a small rest denominator.
- Secondary H1 real cross-date phase proxy: original NWB epoch tags (movement vs presentation), not thresholding kinematic velocity. S0–S3 fit, S4 probability calibration, S5 risk calibration, S6–S12 locked zero-target-calibration evaluation (2,314 windows; 988 active, 1,326 presentation). Days shared with earlier regression research; no independent cohort, no true rest label for H1, and no direction-specific error in its binary task. Fractional NWB epoch boundaries are conservatively rounded inward before a 100 ms trim; automatic checks reject misaligned/overlapping annotations, preserve official mask.
- [Protocol](v050-protocol.md) established before scoring; [asset lock](../benchmarks/mosaic-v050-lock.json).
- [Full selection artifact](../benchmarks/v050-selection.json.gz), decompressed SHA-256 `ef2e47161a72911d98ec93fabd8885c292732ab0a7ad7ad0bb206c2bb7cc6f60`.
- [Aggregate results](../benchmarks/v050-summary.json), [complete per-case and per-seed results (gzip)](../benchmarks/v050-final.json.gz). Decompressed final SHA-256 `58e394a6a8a5a221235cb65b35578e3955ba440fb9b60600ff8aa3667a16384b`.

## Method

Multiclass balanced logistic regression with source prior adjustment and temperature scaling fitted on probability-calibration trials. Dynamic rejection uses historical 2 s feature quality, mean replacement/downweight 0.15 and standardized clipping; quality flag fraction above 35% forces rejection. Fixed candidate grid compares causal averaging of 2, 3, 5 consecutive 200 ms posterior windows and penalties 0 or 0.5. Compare calibrated single-window baseline and single-window quality ablation. Thresholds selected on separate risk-calibration trials using the common 1% error budget, 1% non-command false output ceiling, 5% wrong-side ceiling, 5% explicit no-action ceiling. Other budgets 0.5%, 2%, 5% retained. Rejection allowed if no correct output meets risk constraints. Thresholds learned only from earlier blocks/dates, not test labels.

Selection: baseline development target recall 14.94%, error 0.1614%; no multi-window candidate simultaneously improved recall and preserved error. Prespecified conservative fallback selected 3 windows (0.6 s), penalty 0, development recall 2.67%, error 0%. Do not reinterpret fallback as a successful algorithm. All independent outcomes retained without test retuning. The mean over windows includes previous preparation when scoring early-go opportunities, plausibly suppressing short movement evidence; this mechanism is a hypothesis, not proven by the current experiment.

## 1. Confidence probability calibration

Independent human, equal-subject macro metrics (lower is better). Before = prior-adjusted unscaled scores; after = fitted temperature. These are pre-rejection probabilities, not calibrated safety probabilities of the temporal policy.

| Metric | Baseline before | Baseline after | Quality before | Quality after |
|---|---:|---:|---:|---:|
| NLL | 0.084883 | 0.047527 | 0.090518 | 0.048969 |
| Multiclass Brier | 0.023951 | 0.021159 | 0.024295 | 0.021598 |
| Top-label ECE | 0.011898 | 0.003865 | 0.012236 | 0.004015 |
| Active-command ECE | 0.009436 | 0.004081 | 0.009801 | 0.004486 |

H1 cross-date baseline NLL 0.65743 -> 0.60798, top ECE 0.10551 -> 0.06220, active ECE 0.12806 -> 0.10103. Macro probability metrics dominated by abundant no-command windows in mosaic; no claim of high decision confidence on rare targets or under contamination. 

## 2. Independent human clean signal results

1% **calibration** budget, actual macro across three subjects (rates are not exactly matched across methods). The risk is wrong outputs / scored decision windows, and recall correctly accepted target windows / target windows. Reject-all is not successful recall improvement.

| Policy | Correct target recall | Error rate | False rate on no-command | Wrong-side / target | Accepted precision* |
|---|---:|---:|---:|---:|---:|
| Calibrated baseline | 11.68% | 0.02455% | 0.02486% | 0.00% | 91.67% |
| Single-window quality protection | 10.99% | 0.06456% | 0.04430% | 1.33% | 81.43% |
| Locked 3-window quality + evidence | 0.00% | 0.00% | 0.00% | 0.00% | undefined |

*Macro conditional precision over subjects with at least one accepted prediction; undefined if none. Pooled counts baseline 14 correct / 118 target windows, 2 errors / 8,136 scored; single quality 14 correct, 6 errors (4 false, 2 wrong-side); selected evidence 0 correct, 0 output. All three participants had reject-all threshold (2.0) for selected method on calibration, also for alternate budgets 0.5%, 2%, 5%; must not claim 100% precision or 0% future risk. Baseline trial recall 18.75%, selected 0%. No explicit Do Nothing errors on the clean 30 scored rest windows, but too few to conclude rest safety; unstaged everyday rest not measured.

| Subject | Baseline recall | Baseline error | Quality single recall | Quality single error | Selected recall/error |
|---|---:|---:|---:|---:|---:|
| T12 | 14.00% | 0.0000% | 18.00% | 0.15684% | 0 / 0 |
| T16 | 2.86% | 0.0000% | 2.86% | 0.0000% | 0 / 0 |
| T17 | 18.18% | 0.07366% | 12.12% | 0.03683% | 0 / 0 |

Primary guard failed (improved recall at no greater risk). The absolute baseline recall is low. A model that refuses everything is not useful.

## 3. Fault stress and real cross-date shift

27 deterministic scenarios per held-out case: 3 fault types × 3 severities × 3 seeds. 81 scenarios on independent human recordings and 189 on H1 dates; repeated perturbations are not independent human recordings. Injected features are synthetic counts lost or strong positive Poisson noise; sorted units and multiunit dimensions may be related, so not literal hardware electrode failure. Risk threshold and temperature frozen.

| Cohort/condition | Baseline error | Baseline recall | Single quality error | Single quality recall | Selected error | Selected recall |
|---|---:|---:|---:|---:|---:|---:|
| Independent mosaic, fault macro | 6.8374% | 14.1625% | 0.00731% | 2.1546% | 0% | 0% |
| H1 real date shift, clean | 0.5046% | 2.9930% | 0.0822% | 1.5284% | 0.2533% | 2.3573% |
| H1 date shift + fault macro | 12.2786% | 27.0796% | 0.4302% | 1.1179% | 0.7462% | 3.3726% |

Protection strongly reduced error under simulated corruption at the expense of recall. Baseline apparent recall increases under corruption at vastly higher error; not a benefit. H1 selected evidence under joint stress exceeds the 1% negative-window false-output ceiling (1.3020%, despite aggregate all-window error 0.7462%); pure noise error 1.620%, negative false rate 2.824%. No guarantee under shift. H1 selected clean recall also decreases relative to baseline, so cross-date guard failed. H1 binary phase proxy cannot detect wrong-direction commands or verify free rest.

| H1 fault type | Baseline error | Selected 3-window error | Selected recall |
|---|---:|---:|---:|
| Loss | 0.131% | 0.097% | 1.016% |
| Noise | 23.250% | 1.620% | 6.550% |
| Mixed | 13.455% | 0.522% | 2.552% |

Important failure: macro averages can hide individual/session violations. The results include individual dates, risk denominators, trial/epoch outcomes, each seed, and all calibration budgets. No p-values or confidence guarantees relying on independent bins; only 3 independent method-test participants and 7 reused H1 dates from one participant. No clinical claims or online actuation.

## Reproduce

Python 3.12 / exact research requirements. Raw mosaic ~1.51 GB; H1 v0.2 data required. All data downloaded from public locked assets and verified; local prepared NPZs not distributed.

```bash
python -m pip install . -r requirements-research.txt
python -m neuroimplant.falcon_reference
python -m neuroimplant.h1_prepare
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.risk_prepare
mkdir -p results
gzip -dc benchmarks/v050-selection.json.gz > results/v050-selection.json
python -m neuroimplant.risk develop --selection results/v050-selection-replay.json
cmp results/v050-selection.json results/v050-selection-replay.json
python -m neuroimplant.risk final --expected-sha ef2e47161a72911d98ec93fabd8885c292732ab0a7ad7ad0bb206c2bb7cc6f60 --output results/v050-final-replay.json
gzip -dc benchmarks/v050-final.json.gz | cmp - results/v050-final-replay.json
python -m unittest discover -s tests -v
```

36 local tests (8 added) cover exact window containment, trial separation, causal accumulation/reset, historical quality detection, threshold ties and error counts, temperature scaling, deterministic perturbation and label isolation. Full locked replay and manifest rebuild checks performed locally; byte-identical replays across different operating systems or BLAS implementations are not assumed.

## Next research priority

The third scientific question remains unsolved. Focus on movement onset-timing-aware evidence, rare-event positive class discrimination, two-stage execution-vs-withhold and direction models, robust calibration under distribution shift, and explicit risk-vs-recall trade-offs. Need longer no-action recordings and independent longitudinal human labels. Do not reselect on the three now-examined mosaic subjects; reserve new data or genuinely predeclared new external recordings. A future benchmark should include continuous unlabeled time only when there is reliable ground truth; no fabrication of rest labels.
