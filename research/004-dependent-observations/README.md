# PUB-004 - Statistical Validation Under Dependent Observations

**Research type:** Synthetic Monte Carlo null-calibration study  
**Status:** Executed and reproduced locally; not independently replicated

Large samples do not imply independent evidence. Even when data are valid and information is available at the correct time, serial dependence or overlapping calculation windows can cause an independence-based test to reject a true null far too often.

This study builds on the standards in [PUB-002 - Financial Time Series Data Quality](../002-data-quality/README.md) and [PUB-003 - Temporal Integrity & Look-Ahead Bias Prevention](../003-temporal-integrity/README.md). It uses fresh, stationary Gaussian synthetic data with known dependence, rather than historical prices or the small earlier synthetic fixtures.

## Experiment

Four data-generating processes (IID, AR(1) with rho=0.5 and rho=0.8, and overlapping five-point windows) at two sample lengths, 240 and 960. Each cell has 2,500 independent replicates under a true zero-mean null. Six methods are applied to the same observations within each replicate: naive IID normal test, Bartlett HAC with lags 12 and 24, circular block bootstrap (CBB) with lengths 12 and 24, and an oracle using the exact population covariance.

The local protocol and design were fixed before the main run. All scenarios and preselected methods are reported.

![Computed false-rejection rates across eight synthetic scenarios; error bars show pointwise 95% Wilson intervals](figures/dependence_calibration.png)

## Findings

False-rejection rates at nominal 5%:

| Synthetic process | n | Naive IID | HAC 12 | HAC 24 | CBB 12 | CBB 24 | Oracle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| IID | 240 | 5.08% | 7.48% | 9.24% | 7.28% | 9.24% | 4.92% |
| IID | 960 | 4.92% | 5.20% | 5.72% | 5.28% | 5.96% | 4.84% |
| AR(1), rho=0.5 | 240 | 24.76% | 8.20% | 9.08% | 8.40% | 9.08% | 5.04% |
| AR(1), rho=0.5 | 960 | 26.04% | 6.84% | 6.20% | 6.84% | 6.48% | 5.12% |
| AR(1), rho=0.8 | 240 | 51.80% | 14.24% | 12.32% | 14.36% | 12.48% | 5.84% |
| AR(1), rho=0.8 | 960 | 50.56% | 10.80% | 8.08% | 11.08% | 8.08% | 4.72% |
| Overlap-5 | 240 | 39.44% | 9.04% | 9.76% | 9.12% | 9.68% | 5.00% |
| Overlap-5 | 960 | 38.64% | 6.72% | 6.40% | 6.80% | 6.44% | 4.40% |

- In the strongly dependent n=240 experiment, the naive test rejected 1,295 of 2,500 true nulls. The known-DGP oracle rejected 146; the two HAC and two CBB corrections rejected between 308 and 359.
- Increasing the sample length to 960 did not repair the naive dependence assumption in these DGPs.
- At n=240, the theoretical variance of the sample mean under strong AR(1) dependence was 8.83 times the IID benchmark; the variance-equivalent effective sample size was about 27, not 240.
- Fixed dependence corrections reduced excess rejection in every dependent scenario, but none attained exactly 5% and some corrections worsened calibration for independent data. In particular, HAC 24 at n=240 raised the IID false-rejection rate from 5.08% to 9.24%.
- All eight oracle cells passed both predeclared sanity bounds. **50/50 local tests passed; 4/4 core files reproduced byte for byte.**

These figures estimate false-rejection probabilities for the specified synthetic designs, not in real markets. The oracle uses information unavailable to an analyst of unknown real data. No inference method is declared universally superior.

## Reproduce

Reference runtime: Python 3.12.16 and NumPy 2.3.5. From this study directory:

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

This recomputes all four machine-readable core files in a temporary directory, compares bytes to the checked-in outputs and runs the tests. The exact manifest records the Python and NumPy versions; other platforms or versions may differ in floating-point representation or manifest bytes. No results are overwritten by the reproduction check.

For a new local simulation output:

```bash
python dependent_study.py --output-dir demo_results
```

Optional plot, generated using Matplotlib 3.10.8:

```bash
python -m pip install -r requirements-plot.txt
python plot_results.py
```

## Contents

| Path | Description |
| --- | --- |
| [study_protocol.md](study_protocol.md) | Frozen local design, mathematical definitions and validation gates |
| [data/design.json](data/design.json) | DGPs, seeds, sample sizes and preselected settings |
| [data/protocol_before_run.sha256](data/protocol_before_run.sha256) | Local pre-main-run digest record |
| [dependent_study.py](dependent_study.py) | Synthetic generators, tests of the mean and Monte Carlo runner |
| [test_dependent.py](test_dependent.py) | Analytic, deterministic and saved-output integrity tests |
| [reproduce.py](reproduce.py) | Exact-output comparison and test execution |
| [results/analysis_report.md](results/analysis_report.md) | Detailed numerical interpretation and limitations |
| [results/calibration_summary.csv](results/calibration_summary.csv) | All 48 cell/method results with Wilson intervals and standard errors |
| [results/cell_diagnostics.csv](results/cell_diagnostics.csv) | Exact covariance benchmarks and oracle sanity checks |
| [results/paired_rejections.csv](results/paired_rejections.csv) | Paired decisions compared to naive IID |
| [results/run_manifest.json](results/run_manifest.json) | Counts, versions and integrity hashes |
| [results/reproduction_log.txt](results/reproduction_log.txt) | Local reproduction evidence |
| [figures/](figures/) | Figure generated from reported results |

No real market data, trading strategy, order or statistical power claim is included. This is a finite-sample exercise about calibration under deliberately specified dependence, not a general validation of HAC or the bootstrap under arbitrary conditions.
