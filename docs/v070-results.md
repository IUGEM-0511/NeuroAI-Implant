# v0.7.0 — difficult non-target examples and event-level risk

## Scope and outcome
Offline cue-labelled and naturalistic neural-signal experiments; no device commands, no inference of subjective intention or clinical safety. The primary frozen candidate did **not** pass the development or reused-Mosaic no-increased-risk guard. Event risk exposes an important gap hidden by window-level averages. A predeclared fixed3 ablation and quality-protection ablation are promising but not the selected candidate. See [protocol](v070-protocol.md).

### Experimental design
Four-class state (REST, instructed delay, non-target early-go, target early-go); separate conditional target direction model; balanced source logistic regression, source-only prototypes and in-source hard-negative upweighting (top quartile of target probability within each negative class). Prototype scores are diagonal-standardized centroid distance contributions, not deep learned embeddings. Causal single, fixed3, and equal fixed/adaptive posterior mixing. Quality branch detects recent signal loss/high outliers, clips and downweights affected dimensions and can abstain. The thresholds maximize correctly recognized target trials, then windows, while respecting both empirical window and trial caps. Mixed trial can count as both a true accept and an erroneous output. No ground-truth trial labels enter inference; trial labels are used for calibration, splitting and evaluation only.

All six Mosaic participants were used before, so T12/T16/T17 are reuse checks, not a new independent cohort. The 24 candidate configurations were scored solely on T5/T11/T15 development. None passed the predeclared joint guard or all absolute caps. Frozen minimum-error fallback hard-negative training enabled, prototype disabled, single window, quality disabled. This is a failed hypothesis, not a tuned win. Development joint-calibrated v060 fixed3 event recall/error 39.58%/2.729%; selected 32.64%/1.751% (still above 1%); selected wrong-side event rate 6.94%. Frozen selection SHA-256:
`cbd6ef6e5214fa808d1fc662bf80accee40f595da246251544d46962180ae7fe`.

A metadata-only implementation correction permitted a single eligible external participant as already specified in the amendment. The first development execution had the old code hash; rerun confirmed all scores and selected configuration identical (only seal changed), before reuse or external model evaluation.

## Reused Mosaic — clean, 1% calibration budget
8,136 scored windows / 118 positive; 659 labelled trials / 56 target trials. Equal-participant macro percentages; counts pooled separately. Actual test error is not guaranteed by the empirical calibration caps.

| Policy | Window recall % | Window error % | Event recall % | Any-error event % |
|---|---:|---:|---:|---:|
| v060 fixed3, window-only | 45.27 | 0.50249 | 50.69 | 4.31163 |
| v060 adaptive, window-only | 20.54 | 0.07199 | 27.78 | 0.86896 |
| v060 fixed3, joint budget | 25.82 | 0.05231 | 29.86 | 0.4831 |
| v060 adaptive, joint budget | 12.92 | 0.01227 | 21.53 | 0.1745 |
| v070 frozen hard-negative, single | 16.78 | 0.02455 | 27.78 | 0.1745 |
| v070 frozen + quality | 3.30 | 0.0418 | 6.94 | 0.3623 |
| v070 hard-negative fixed3 ablation | 26.43 | 0.0455 | 33.33 | 0.4161 |
| v070 hard-negative hybrid ablation | 18.81 | 0.0350 | 29.86 | 0.2953 |
| v070 without hard negatives, single | 15.83 | 0.02455 | 25.69 | 0.1745 |

Window-only fixed3 produced 26 trials with any error; joint fixed3 4; selected new model 1, but event correct count fell from 17 (joint fixed3) to 15. Selected wrong-side event macro 0%, negative-only event error 0%; event recall lower than joint fixed3. Fixed3 ablation: 18 correct trials / 3 erroneous (some target success and error can overlap); macro wrong-side event 2.78%, negative-only error 0%. Its recall and error comparison against joint fixed3 is promising on reused subjects, but post-selection ablation cannot substitute for frozen test result.

State diagnostic aggregated true-row/predicted-column order REST/DELAY/OTHER/TARGET: `[[0,29,1,0],[3,6472,272,9],[0,279,950,3],[0,34,49,35]]`. Zero correctly classified rest among only 30 rest windows; no output during rest does NOT imply correct state identification. Correct target state only 35/118 windows; non-target movement separation remains incomplete.

### Simulated corruption: 81 scenarios
Same earlier binned-count loss/noise/mixed stress (three persons × 27 scenarios). Not physical electrode failures. Equal scenario and person weighting.

| Policy | Window recall % | Window error % | Event recall % | Any-error event % |
|---|---:|---:|---:|---:|
| v060 fixed3 joint | 17.07 | 7.2730 | 19.98 | 13.7613 |
| v070 selected single | 11.35 | 2.3944 | 16.95 | 11.7135 |
| v070 selected + quality | 1.47 | 0.0281 | 2.98 | 0.3295 |
| v070 hard-negative fixed3 | 15.70 | 5.4041 | 17.80 | 12.5438 |
| v070 hard-negative hybrid | 12.62 | 2.8684 | 16.90 | 11.7386 |

Quality branch strongly suppresses errors under synthetic corruption, but clean recall falls to 6.94% event recall (vs 27.78%), stress event recall 2.98%. It can over-reject clean data; it does not establish physical fault robustness or safety. Learned feature dimensions aren't always individual electrodes.

## Independently added participant / dates — AJILE12
[Public AJILE12](https://doi.org/10.1038/s41597-022-01280-y); [NEMAR nm000358 v1.0.2](https://doi.org/10.82901/nemar.nm000358), [DANDI 000055](https://dandiarchive.org/dandiset/000055), CC BY 4.0. Of six metadata-screened participants, only sub-02 satisfied all four day/category criteria; the other candidates lacked enough rest/reach/nonreach clips on at least one day. We retained the minimum 24 each rather than weakening eligibility. New subject and test days 5/6 not used in previous versions; same AJILE dataset family, no generalization across subjects without personalized training. Days 3/4 fit/calibration, 5/6 locked evaluation. 288 clips (72/day), all passed finite checks; 99,072,000 signal bytes from exact range requests, 69 source-day good ECoG channels, 138 beta/high-gamma bandpower features. Checked source metadata and exact range hashes; did not download/check complete daily recordings. Day 4 probability and risk calibration each 36 clips (12/category); zero empirical errors required by 1% trial budget (small denominator). 
Three categories: video Sleep/rest, recorded target wrist movement, coarse Talk/Other activity with no annotated reach nearby. The third category is an operational nonreach negative proxy, not proof of no movement or intent. No instructed delay or bilateral direction; only the state/temporal auxiliary benchmark is possible. Positive scored windows are +0.2–0.8s after annotated onset; other scored windows are selected inside coarse intervals. Not continuous online operation.

2 held-out days, 432 scored windows / 144 target; 144 labelled events / 48 target, 96 negative. Equal-day macro (equal denominators). 

| Policy | Window recall % | Window error % | Event recall % | Any-error event % |
|---|---:|---:|---:|---:|
| v060 fixed3, joint | 0 | 0 | 0 | 0 |
| v060 adaptive, joint | 2.78 | 1.62 | 4.17 | 4.17 |
| v070 frozen hard-negative, single | 3.47 | 3.01 | 6.25 | 7.64 |
| v070 frozen + quality | 3.47 | 3.01 | 6.25 | 7.64 |
| v070 hard-negative fixed3 ablation | 6.94 | 1.62 | 14.58 | 2.78 |
| v070 hybrid ablation | 2.78 | 1.85 | 4.17 | 4.17 |
| v070 without hard negatives, single | 2.78 | 1.85 | 4.17 | 4.17 |

Selected: 3/48 target trials recognized, 11/144 trials with erroneous output; of wrong windows 3 were rest and 10 nonreach. Fixed3 ablation: 7/48 recognized, 4/144 erroneous; 0 rest wrong windows and 7 coarse nonreach wrong windows; exceeds event cap and does not outperform an all-reject baseline at no increased error. Model's selected state diagnostic pooled rows/columns rest/nonreach/reach `[[97,31,16],[61,40,43],[48,46,50]]`, rest true-state recall 67.36% (97/144), nonreach 27.78%, reach 34.72%. This does not imply robust rest recognition on intracortical BrainGate. The hard nonreach proxy is the principal false-output source. The selected operating point fails independent auxiliary guard. Small sample sizes, correlated windows, case mix selection, and different modalities mean no clinical safety, statistical confirmation, or novel intent performance claim.

## Reproduce
Python 3.12 (pinned requirements). Reuse v050 Mosaic prepared data (see [v050-results](v050-results.md)). Use pinned external [metadata / range hash lock](../benchmarks/ajile-v070-lock.json) and run:
```bash
python -m pip install . -r requirements-research.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m neuroimplant.ecog_expand
python -m neuroimplant.event_risk develop
sha256sum results/v070-selection.json
python -m neuroimplant.event_risk final \
  --expected-sha cbd6ef6e5214fa808d1fc662bf80accee40f595da246251544d46962180ae7fe \
  --external data/nm000358-v070/prepared/manifest.json
python -m unittest discover -s tests -v
```
Expected final SHA256 `958b92726edb891ccf74d4c3e56ee72335e2893c4d4ce750ae55ddb5a980967a`. 50 local tests passed, including exact tied-threshold calibration against exhaustive enumeration, mixed trial error counts, quality causality/segment reset, disjoint calibration, and rare prototypes. Both synthetic smoke commands passed. Detailed participant-derived output archives retained privately, not published; no raw recordings or participant-trained models committed. 
## Next
Investigate explicit non-target motor/cognitive confounds, stronger rest/sleep distinction and onset evidence, separate direction-specific reject thresholds, trial-level calibration exposure and uncertainty across days, and quality-aware thresholds that do not collapse recall. New independent human subjects and datasets with precisely annotated awake idle, preparation and intended commands remain necessary. Do not end the algorithm program or claim safe control.
