# Synthetic pilot (v0.1.0)

**Not real neural data or clinical evidence.** Seed 7, 48 toy channels, 3 training / 2 development / 3 test sessions, 100-bin calibration prefix, 2,400 test bins per outage level. Simulated known persistent outages; one draw per day. Units are arbitrary.

| Loss | Frozen raw R² | Augmented raw R² | Prefix-only R² | Frozen bad/bin | Gated bad/bin | Frozen valid recall | Gated valid recall |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% | 0.918 | 0.866 | 0.918 | 0.355 | 0.359 | 0.937 | 0.590 |
| 10% | 0.900 | 0.894 | 0.910 | 0.387 | 0.367 | 0.888 | 0.794 |
| 20% | 0.861 | 0.883 | 0.905 | 0.438 | 0.411 | 0.808 | 0.853 |
| 40% | 0.759 | 0.808 | 0.880 | 0.569 | 0.505 | 0.599 | 0.706 |
| 60% | 0.592 | 0.658 | 0.845 | 0.705 | 0.664 | 0.375 | 0.438 |

The augmented model loses clean-condition R², but improves it at 20–60% simulated outages on this seed. The gate fails the desired joint criterion at clean and 10% conditions (recall decreases); at clean condition, empirical risk also increases slightly relative to the frozen model. Prefix-only ridge is competitive or better at high outages but uses new-day labels. These are exploratory toy results, not support for the three human-data hypotheses. No confidence intervals or official FALCON scores are claimed.

Reproduction: `python -m neuroimplant.experiment --seed 7 --prefix 100`. Zero-shot run also completes with `--prefix 0`. The real-data adapter remains unverified.
