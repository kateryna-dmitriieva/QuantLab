# PUB-004 - Analysis report

## Research question and executed design

A valid statistical test should control the probability of rejecting a true null at its specified nominal level under the assumptions used for the test. This synthetic experiment asks what happens when an analyst applies a normal-approximation mean test that assumes independence to stationary serially dependent data, and whether two preselected dependence-aware methods improve calibration.

The null mean is exactly zero in all eight simulation cells. Four DGPs are each tested at n=240 and n=960: IID Gaussian, stationary Gaussian AR(1) with rho=0.5 or 0.8, and standardised overlapping five-innovation sums. The last process mimics overlap in trailing-window calculations without future-information leakage. The local protocol was fixed before executing the main simulation, not externally preregistered. Every specified cell and method is retained.

- 2,500 independent replications per cell; 20,000 simulated series.
- Six inference methods per series; 120,000 method decisions, **not** 120,000 independent experiments.
- 399 resamples per series per circular block length; 15,960,000 bootstrap means, **not** independent outer replications.
- Two-sided nominal significance level 5%. Two HAC lags (12,24), two CBB block lengths (12,24). No selection of lags, blocks or cells based on outcomes.

Definitions and references are in [the study protocol](../study_protocol.md); the machine-readable design is in [design.json](../data/design.json).

## 1. Empirical size under the true null

All false-rejection rates below are measured from the recorded synthetic run. Each number is the percentage of 2,500 outer replications with a rejection. Nominal size is 5%.

| Process | n | Naive IID | HAC (12) | HAC (24) | CBB (12) | CBB (24) | Known-DGP oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| IID | 240 | 5.08 | 7.48 | 9.24 | 7.28 | 9.24 | 4.92 |
| IID | 960 | 4.92 | 5.20 | 5.72 | 5.28 | 5.96 | 4.84 |
| AR(1), rho=0.5 | 240 | 24.76 | 8.20 | 9.08 | 8.40 | 9.08 | 5.04 |
| AR(1), rho=0.5 | 960 | 26.04 | 6.84 | 6.20 | 6.84 | 6.48 | 5.12 |
| AR(1), rho=0.8 | 240 | 51.80 | 14.24 | 12.32 | 14.36 | 12.48 | 5.84 |
| AR(1), rho=0.8 | 960 | 50.56 | 10.80 | 8.08 | 11.08 | 8.08 | 4.72 |
| Overlap-5 | 240 | 39.44 | 9.04 | 9.76 | 9.12 | 9.68 | 5.00 |
| Overlap-5 | 960 | 38.64 | 6.72 | 6.40 | 6.80 | 6.44 | 4.40 |

![Measured false-rejection rates with pointwise Wilson intervals](../figures/dependence_calibration.png)

The complete [calibration table](calibration_summary.csv) includes rejection counts, fraction, nominal rate, pointwise 95% Wilson Monte Carlo intervals and estimated and theoretical standard errors. As methods share a simulated series, these estimates are paired within a cell. Pointwise intervals are not confidence intervals for differences or simultaneous confidence bands.

## 2. Why more observations did not fix the naive test

For unit marginal variance, the independent-observations benchmark for the variance of the mean is 1/n. With the known DGP, the exact finite-sample variance includes all pairwise covariances. Define the variance inflation factor as n times the true mean variance, and the variance-equivalent effective sample size as the reciprocal of the true variance of the mean (unit marginal variance).

| Process | n | Exact variance inflation | Variance-equivalent effective n | Mean estimated IID SE / true SE |
| --- | ---: | ---: | ---: | ---: |
| IID | 240 | 1.00 | 240.0 | 1.000 |
| IID | 960 | 1.00 | 960.0 | 1.000 |
| AR(1), rho=0.5 | 240 | 2.98 | 80.4 | 0.575 |
| AR(1), rho=0.5 | 960 | 3.00 | 320.4 | 0.577 |
| AR(1), rho=0.8 | 240 | 8.83 | 27.2 | 0.330 |
| AR(1), rho=0.8 | 960 | 8.96 | 107.2 | 0.333 |
| Overlap-5 | 240 | 4.97 | 48.3 | 0.444 |
| Overlap-5 | 960 | 4.99 | 192.3 | 0.447 |

The variance-equivalent sample size is an interpretation specific to the mean and these known covariance structures, not an estimate of actual degrees of freedom or an independent-count rule for arbitrary statistics.

In the most persistent n=240 case, the naive estimated SE averaged 0.330 of the theoretical SE. The false-rejection rate was 51.80% (pointwise Wilson 95% interval 49.84%-53.75%). At n=960 the analogous rate was 50.56% (48.60%-52.52%). More observations reduce the true uncertainty of the mean but do not by themselves remove the ratio error induced by treating positively correlated data as independent. Overlapping windows similarly reuse innovations: naive rejection was 39.44% and 38.64% at the two sample sizes.

## 3. Dependence-aware corrections and residual miscalibration

HAC and circular block resampling reduced rejection rates relative to naive IID in all six dependent cells. They did not produce uniformly well-calibrated tests at these fixed lag and block choices.

For strong AR(1), n=240:

- Naive IID: 1,295/2,500 rejections (51.80%).
- HAC(24): 308/2,500 (12.32%; Wilson 95% 11.09%-13.67%).
- CBB(24): 312/2,500 (12.48%; Wilson 95% 11.24%-13.83%).
- Known-DGP oracle: 146/2,500 (5.84%; Wilson 95% 4.99%-6.83%).

On the same 2,500 series, HAC(24) rejected 987 fewer true nulls than naive IID (987 naive-only, zero HAC-only, 308 both, 1,205 neither). This is a descriptive paired comparison, not a hypothesis test for relative method performance. The other paired tables are in [paired_rejections.csv](paired_rejections.csv).

At n=960 for strong AR(1), HAC(24) and CBB(24) both had 8.08% empirical size, still above 5%. They need not make identical per-series decisions. Longer bandwidth or blocks did not uniformly improve calibration: for IID at n=240, HAC(12) was 7.48%, but HAC(24) was 9.24%; for moderate AR(1) at n=240, HAC(12) also had a lower rejection rate than HAC(24). With IID data at n=240, the estimated SE ratios fell below one and the variability of estimated standard errors can affect rejection rates.

The result is a warning against assuming that a lag-robust or bootstrap label guarantees correct inference. Fixed finite-sample estimates, centering, truncation/weighting of dependence, limited effective independent blocks and non-studentised bootstrap calibration may affect these results. The experiment is not designed to attribute the discrepancy to individual mechanisms or select a best estimator.

## 4. Verification

The oracle uses the exact finite-sample covariance of each Gaussian DGP. Its eight measured rejection fractions range from 4.40% to 5.84%; all fall within the predeclared sanity interval [2%,8%]. Across cells, realised sample-mean variance relative to theoretical variance ranges from 0.9603 to 1.0507, within the predeclared interval [0.85,1.15]. These checks are broad implementation diagnostics and not formal goodness-of-fit tests.

The preflight suite had 45 passing tests before the main run. Five output-integrity tests were added afterward, checking the completeness and arithmetic of the saved results. A fresh copied study directory and new virtual environment using the installed reference versions (Python 3.12.16, NumPy 2.3.5, with system site-packages) reran the simulation and all 50 tests. Four core files matched byte for byte. Exact run output is available in [reproduction_log.txt](reproduction_log.txt); hashes and counts are in [run_manifest.json](run_manifest.json). The figure is generated from the numerical table; it is not included in the four byte-reproduction comparisons. Local reproduction is not independent external replication.

## 5. Implications and scope limits

PUB-002 and PUB-003 address input validity and information availability. PUB-004 adds a distinct gate: the inference method must be compatible with the dependence structure. In a subsequent empirical study, identifying overlap, serial dependence and repeated controls is necessary before interpreting significance. A validated data pipeline or causal timestamp handling does not establish independent observations. Resampling and uncertainty estimation must be evaluated for the chosen statistic and research design, not applied as a universal correction.

This design deliberately isolates stationary, short-memory Gaussian processes with unit marginal variance. It does not evaluate structural breaks, heavy tails, volatility clustering, irregular gaps, repeated-control designs, selection across multiple hypotheses, power against nonzero means, transaction costs or profitability. The chosen n values, lag lengths and block lengths are synthetic research settings, not recommended market parameters. No real market prices, empirical trading evidence, private QuantLab data or real orders appear in this study.

PUB-005 is reserved for statistical power and minimum detectable effects. Building on the current calibration analysis will require a separately defined alternative model, decision rule and uncertainty assessment; this study reports no power or effect-detection threshold.
