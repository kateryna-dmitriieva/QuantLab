# PUB-005 - Analysis report

## 1. Research design and interpretation

The preceding PUB-004 experiment showed false-rejection inflation when serial dependence was ignored. This follow-up explicitly separates Type I error (false rejection at zero mean) from power (rejection under a specified nonzero mean). Neither significance nor power establishes the existence of a market effect.

For each of four Gaussian DGPs at n=240 and n=960, use 4,999 null calibration base series and 5,000 independently generated evaluation base series. Each series has a unit marginal variance. Two empirical critical values (IID and HAC scores) are fixed using only the calibration set; the evaluation set is not used to fit thresholds. Apply the same evaluation base noise at all 27 constant mean shifts (0 to 0.650 SD in steps of 0.025). Compare the known-covariance Gaussian oracle, nominal IID and HAC tests and DGP-matched calibrated IID and HAC tests. The rank rule uses order statistic 4,750 of 4,999 calibration scores and strict exceedance. For a new continuous, exchangeable null score, the unconditional rank exceedance rate is 5%; conditional holdout rates may differ. Thresholds rely on the same known DGP and are not a practical universal correction for real data.

The locally fixed [protocol](../study_protocol.md) states the formula, diagnostics and limitations; [design.json](../data/design.json) lists settings.

## 2. Holdout calibration

Empirical null rejection rates from 5,000 evaluation series per cell:

| Process | n | Oracle | Naive IID (nominal) | HAC 24 (nominal) | IID calibrated | HAC 24 calibrated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IID | 240 | 5.34% | 5.36% | 8.50% | 5.44% | 5.42% |
| IID | 960 | 5.20% | 5.12% | 5.80% | 4.80% | 4.68% |
| AR(1), rho=0.5 | 240 | 5.42% | 27.04% | 9.84% | 4.88% | 4.38% |
| AR(1), rho=0.5 | 960 | 4.84% | 25.50% | 6.58% | 5.22% | 5.24% |
| AR(1), rho=0.8 | 240 | 5.48% | 51.00% | 13.28% | 5.62% | 5.66% |
| AR(1), rho=0.8 | 960 | 4.58% | 50.96% | 9.00% | 4.50% | 4.56% |
| Overlap-5 | 240 | 5.30% | 38.46% | 9.66% | 5.64% | 4.98% |
| Overlap-5 | 960 | 4.92% | 38.58% | 7.16% | 5.16% | 5.48% |

All 24 oracle and calibrated holdout null checks pass their predefined broad 2.5%-7.5% sanity bounds. Calibrated rates range from 4.38% to 5.66%, versus 4.58%-5.48% for the oracle. The nominal IID test rejects 51.00% and 50.96% of nulls under strong AR(1), consistent with the direction of PUB-004's result in a new simulation. The nominal HAC test also remains mis-sized in several cells; a robust label does not guarantee control of false rejections.

For exact counts, critical values and pointwise Wilson intervals see [calibration_summary.csv](calibration_summary.csv). The intervals reflect only evaluation Monte Carlo variability conditional on frozen calibration thresholds, not variability from repeating the calibration exercise. Pointwise intervals are not simultaneous comparisons.

## 3. Rejection under a specified nonzero effect

For delta=0.2 SD, the measured evaluation rejection rates are:

| Process | n | Oracle | Naive IID (nominal) | HAC 24 (nominal) | IID calibrated | HAC 24 calibrated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IID | 240 | 87.74% | 87.68% | 89.32% | 87.84% | 84.24% |
| IID | 960 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| AR(1), rho=0.5 | 240 | 42.52% | 74.46% | 50.42% | 41.02% | 34.88% |
| AR(1), rho=0.5 | 960 | 95.10% | 99.34% | 95.76% | 95.38% | 94.88% |
| AR(1), rho=0.8 | 240 | 17.90% | 71.24% | 29.88% | 18.36% | 16.64% |
| AR(1), rho=0.8 | 960 | 55.74% | 92.46% | 64.40% | 54.54% | 53.34% |
| Overlap-5 | 240 | 28.62% | 72.20% | 37.16% | 29.32% | 25.48% |
| Overlap-5 | 960 | 78.74% | 96.88% | 81.48% | 78.86% | 77.92% |

For strong AR(1) at n=240, 71.24% rejection by naive IID under the specified alternative superficially appears more powerful than the oracle's 17.90%. But its null rejection is 51.00%, far above 5%. DGP-matched independent null calibration reduces the IID-score holdout null rate to 5.62% and alternative rejection to 18.36%. HAC calibrated rejection is 16.64% at this alternative with 5.66% null rejection. At n=960, the oracle's 0.2 SD rejection rate increases to 55.74% and calibrated IID to 54.54%, still short of 80% in that strong-dependence scenario. This comparison is descriptive and paired; no estimator is declared globally superior.

![Strong-dependence rejection curves](../figures/power_curves.png)

The complete [power curves](power_curves.csv) contain all 1,080 designed rows (5 methods x 8 cells x 27 shifts), counts, pointwise 95% Wilson intervals and exact oracle power. Shared evaluation base noise improves comparability; 5.4 million method decisions do not constitute independent replications.

## 4. Minimum detectable effect

The exact Gaussian mean-test power is the sum of both normal tails, using the known finite-sample mean variance. Invert it numerically by bracketed bisection at 80% target power. This produces a model-conditional effect threshold; it is not an estimated effect in market data. The analytical and sample-size planning results are:

| Synthetic process | Exact MDE n=240 | Exact MDE n=960 | Minimum n, effect 0.1 | Minimum n, effect 0.2 |
| --- | ---: | ---: | ---: | ---: |
| IID | 0.181 | 0.090 | 785 | 197 |
| AR(1), rho=0.5 | 0.312 | 0.157 | 2,354 | 588 |
| AR(1), rho=0.8 | 0.537 | 0.271 | 7,060 | 1,762 |
| Overlap-5 | 0.403 | 0.202 | 3,923 | 980 |

The strong-dependence n=240 cell has exact effective sample size about 27.17 for the mean, compared with 240 IID observations. The oracle MDE is about 2.97 times as large under strong dependence. For the 0.1 SD planning alternative, the exact minimum n rises from 785 to 7,060 (about nine times). At the lower effect, large nominal samples can still be low-power when dependence is strong. The formula applies only to the stated mean and covariance model.

![Exact benchmark MDEs and sample sizes](../figures/mde_and_sample_size.png)

The file [oracle_planning.csv](oracle_planning.csv) reports exact power at minimum n and n-1 (where defined), verifying both sides of each 80% threshold. For example, at the 0.1 SD shift in the IID DGP, n=785 produces power 0.80005693 while n=784 produces 0.79955687.

### Empirical first-grid crossings

The first grid shift where empirical rejection reaches 80% is a resolution-limited crossing, not an exact root or confidence interval. Uncalibrated nominal crossings (marked *) are **not valid size-controlled MDEs**.

| Process | n | Oracle grid | IID nominal* | HAC nominal* | IID calibrated | HAC calibrated |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| IID | 240 | 0.200 | 0.200 | 0.200 | 0.200 | 0.200 |
| IID | 960 | 0.100 | 0.100 | 0.100 | 0.100 | 0.100 |
| AR(1), rho=0.5 | 240 | 0.325 | 0.225 | 0.300 | 0.325 | 0.350 |
| AR(1), rho=0.5 | 960 | 0.175 | 0.125 | 0.175 | 0.175 | 0.175 |
| AR(1), rho=0.8 | 240 | 0.550 | 0.275 | 0.500 | 0.550 | 0.600 |
| AR(1), rho=0.8 | 960 | 0.275 | 0.150 | 0.275 | 0.275 | 0.300 |
| Overlap-5 | 240 | 0.425 | 0.250 | 0.400 | 0.400 | 0.450 |
| Overlap-5 | 960 | 0.225 | 0.125 | 0.200 | 0.225 | 0.225 |

The strong AR(1), n=240 naive nominal crossing is 0.275 SD despite a null rejection rate of 51%; the independent null-calibrated IID crossing is 0.550 SD and calibrated HAC crossing is 0.600 SD. The corresponding exact oracle MDE is 0.53747714 SD. A larger nominal rejection rate therefore cannot be interpreted as improved detection while ignoring Type I error. Differences between calibrated methods can reflect finite-sample variability and the chosen score, and the result is conditional on the fitted thresholds from one calibration set.

[mde_summary.csv](mde_summary.csv) retains the previous grid point, rejection rate at crossing and first grid shift whose *pointwise* Wilson lower bound reaches 80%; it does not claim simultaneous lower confidence guarantees, exact interpolation, or monotonic realised curves. All grid crossings were reached within 0.650 SD in this run.

## 5. Execution and validation

- 39,992 calibration base series, 40,000 evaluation base series and 79,992 in total; 79,984 calibration scores, 5,400,000 paired evaluation decisions.
- The eight exact mean-variance diagnostics passed their predeclared interval [0.85,1.15]; the realised/theoretical variance ratios ranged from 0.9812 to 1.0330.
- The maximum absolute empirical-vs-exact oracle curve error across 216 oracle grid rows was 0.01510 (1.51 percentage points), below the fixed 0.03 sanity bound in every cell.
- All 24 oracle/calibrated holdout null, eight oracle variance and eight oracle curve gates passed (40/40). These are broad implementation checks, not a proof of exact calibration.
- 37 preflight tests passed before the main run. Seven additional saved-output integrity checks were added after the run. A separate copied study directory in a new venv with system site-packages, Python 3.12.16 and NumPy 2.3.5, reran the computation and all 44 tests. Six core files matched byte for byte; the two figures are derived outputs and excluded from the byte-comparison count.

See [run_manifest.json](run_manifest.json) and [reproduction_log.txt](reproduction_log.txt). Only the exact published PUB-004 source and design were imported after digest verification. No source or earlier publication was altered. This is local reproducibility, not independent external replication.

## 6. Implications and limitations

PUB-002 established data integrity; PUB-003 established temporal integrity; PUB-004 demonstrated dependent-data size distortion. PUB-005 adds a power and sample-size planning step before empirical pattern discovery. A study should specify a practically meaningful alternative, ensure the test is reasonably calibrated and check whether sufficient evidence is available. If power at that alternative is poor, non-rejection is not proof of no effect. If a method is mis-sized, a high rejection rate is not proof of sensitivity.

The simulation uses stationary Gaussian positive-dependence models, unit variance and a constant mean shift. The oracle knows the covariance and the calibrated comparators use model-matched simulations. These assumptions are not guaranteed in real research; actual alternatives, autocorrelation structure and uncertainty need justification. HAC lag 24 is a fixed comparator, not an optimised choice. No CBB power evaluation, rare-event study, multiple-testing correction, regime shifts, market data, costs, economic benefit or trading signal is assessed. No real data or private QuantLab methods are supplied. Subsequent PUB-006 requires separately reviewed empirical methodology, data rights, temporal boundaries, multiple-testing and out-of-sample safeguards.

The methods are grounded in the mean-test planning and HAC concepts cited in the protocol, but the code and illustrative design are original AI-assisted work, not a reproduction of those publications.
