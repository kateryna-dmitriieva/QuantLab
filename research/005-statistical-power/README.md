# PUB-005 - Statistical Power and Minimum Detectable Effects

**Research type:** Synthetic Monte Carlo study with exact Gaussian benchmarks  
**Status:** Executed and reproduced locally; not independently replicated

How small an effect can a statistical test detect, given its false-positive rate and the dependence among observations? This study extends [PUB-004 - Statistical Validation Under Dependent Observations](../004-dependent-observations/README.md). It distinguishes genuine detection capability from inflated rejection caused by ignoring dependence.

## Experiment

Reuse the four pinned PUB-004 synthetic DGPs and two sample lengths. Introduce a nonzero constant mean shift across a fixed grid of 27 effects. Generate 4,999 null calibration series and separately 5,000 evaluation base series in each of eight cells. Compare five methods: exact known-DGP oracle, nominal IID and HAC normal tests, and separately calibrated IID and HAC score tests.

- 79,992 generated base series (39,992 calibration; 40,000 evaluation).
- 1,080 method/cell/effect rows; 5,400,000 evaluation decisions, **not independent experiments**. Methods and shifts share evaluation noise within a cell.
- Two-sided nominal alpha=5%; target power=80%. Design and protocol fixed locally before the main run.

## Analytical MDE and sample-size findings

Mean shifts are expressed in marginal standard deviation (SD) units. The exact benchmark assumes the Gaussian DGP covariance is known.

| Synthetic process | Exact MDE n=240 | Exact MDE n=960 | Minimum n, effect 0.1 | Minimum n, effect 0.2 |
| --- | ---: | ---: | ---: | ---: |
| IID | 0.181 | 0.090 | 785 | 197 |
| AR(1), rho=0.5 | 0.312 | 0.157 | 2,354 | 588 |
| AR(1), rho=0.8 | 0.537 | 0.271 | 7,060 | 1,762 |
| Overlap-5 | 0.403 | 0.202 | 3,923 | 980 |

![Exact mean-shift detection and sample-size requirements](figures/mde_and_sample_size.png)

At n=240, the exact 80% MDE increases from 0.181 SD in the IID cell to 0.537 SD under strong dependence. At an effect of 0.1 SD, the exact required sample sizes are 785 and 7,060 respectively. These are mathematical planning benchmarks for the specified models only.

## Why size calibration matters

For strong AR(1) dependence at n=240, the nominal IID test rejected 51.00% of true nulls and 71.24% of series with a 0.2 SD shift. The oracle rejected 5.48% under the null and detected the specified shift in 17.90% of evaluation series. Independent null calibration brought the IID score rates to 5.62% and 18.36%, respectively. Its apparent sensitivity before calibration was largely a false-positive problem.

![Rejection curves for two sample sizes under strong dependence](figures/power_curves.png)

Across all cells, calibrated holdout null rejection ranged from 4.38% to 5.66%. This conditional Monte Carlo result does not guarantee calibration under different DGPs. The exact oracle is a benchmark, not an available market estimator. All 40 predeclared diagnostic gates passed. **44/44 local tests and 6/6 reproduced core files.**

## Reproduce

From this directory in a clone of the QuantLab repository (with the original adjacent PUB-004 directory present), in the reference runtime Python 3.12.16 and NumPy 2.3.5:

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The reproduction script verifies two exact PUB-004 dependencies, recomputes all six machine-readable core files in a temporary directory, compares bytes and reruns the tests. Exact manifest reproduction includes runtime versions; different versions or platforms may yield different bytes. No result file is overwritten by the reproduction check.

For a new output directory:

```bash
python power_study.py --output-dir demo_results
```

When examining the draft outside a complete clone, point to the exact published PUB-004 study:

```bash
python reproduce.py --pub004-dir /path/to/004-dependent-observations
```

Optional figures use Matplotlib 3.10.8:

```bash
python -m pip install -r requirements-plot.txt
python plot_results.py
```

## Contents

| Path | Description |
| --- | --- |
| [study_protocol.md](study_protocol.md) | Fixed local design, formulas, calibration and scope |
| [data/design.json](data/design.json) | Simulation settings and effect grid |
| [data/dependency_manifest.json](data/dependency_manifest.json) | PUB-004 exact dependency hashes |
| [data/protocol_before_run.sha256](data/protocol_before_run.sha256) | Local pre-main-run digest record |
| [power_study.py](power_study.py) | Independent calibration, evaluation, analytical benchmarks and planning |
| [test_power.py](test_power.py) | Analytic, deterministic and saved-output integrity tests |
| [reproduce.py](reproduce.py) | Exact-output comparison and local tests |
| [results/analysis_report.md](results/analysis_report.md) | Detailed measured findings and limits |
| [results/power_curves.csv](results/power_curves.csv) | Complete 1,080 grid rows with counts and pointwise Wilson intervals |
| [results/calibration_summary.csv](results/calibration_summary.csv) | Thresholds and separate holdout null diagnostics |
| [results/mde_summary.csv](results/mde_summary.csv) | Grid crossings, preceding points and exact oracle MDEs |
| [results/oracle_planning.csv](results/oracle_planning.csv) | Exact minimum sample size and boundary power |
| [results/cell_diagnostics.csv](results/cell_diagnostics.csv) | Mean variance benchmarks and validation gates |
| [results/run_manifest.json](results/run_manifest.json) | Hashes, runtime and execution counts |
| [results/reproduction_log.txt](results/reproduction_log.txt) | Local reproduction evidence |
| [figures/](figures/) | Two derived visualisations |

No market data, trading strategy, economic performance or evidence of any market effect is included. This is a size and power study under deliberately limited synthetic assumptions.
