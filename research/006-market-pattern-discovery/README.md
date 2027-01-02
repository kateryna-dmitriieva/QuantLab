# PUB-006 - Empirical Market Pattern Discovery: Methodological Findings

**Research type:** Retrospective methodological note and reproducible synthetic Monte Carlo study  
**Status:** Executed and reproduced locally; not independently replicated

How can a quantitative research process distinguish a genuine candidate from a result of repeated search, inadequate statistical resolution or weak confirmation? This study builds on [PUB-003](../003-temporal-integrity/README.md), [PUB-004](../004-dependent-observations/README.md) and [PUB-005](../005-statistical-power/README.md).

## Evidence boundary

This package has two distinct layers:

- [Retrospective methodological findings](empirical_methodological_findings.md): selected process-level facts and lessons from internal historical development and its coordinator audit. The original cycle registered 398 comparisons, with 255 fully adequate and no admitted candidates. The original empirical calculations were not rerun for this publication, and the private inputs and candidate results are not released.
- [Synthetic experiment](results/analysis_report.md): new, fully reproducible computations using known Gaussian sample-mean scores. The simulation demonstrates search and confirmation problems, not the returns of any market pattern.

## Findings

A documented finite-resolution problem made the original first Holm rejection mathematically impossible: with 398 comparisons and 4,999 Monte Carlo draws, the smallest adjusted p-value was 0.0796, above the 0.05 gate. More draws alone would not resolve validity or power. Zero admissions is not evidence that no market effect exists.

![Minimum p-value resolution](figures/pvalue_resolution.png)

In the new synthetic exercise, a search over 64 candidates under the complete null produced at least one false rejection in 55.78%-96.54% of unadjusted searches. The corresponding ranges were 2.16%-5.00% for Bonferroni/Holm, 4.06%-5.24% for known-design maxT and 1.16%-3.16% for a single independently confirmed winner. The latter uses an additional full sample; one observed cell exceeded its theoretical 2.5% acceptance bound, as detailed in the report. These are Monte Carlo frequencies, not market error estimates.

![Synthetic false-rejection and detection results](figures/discovery_error_and_detection.png)

The experiment generated 119,992 synthetic score vectors across eight cells, 120 method/cell/effect rows and 600,000 paired evaluation decisions. All 116 diagnostic gates passed; 30 local tests passed; all six machine-readable core files reproduced byte for byte.

## Reproduce

From this directory, reference runtime Python 3.12.16 and NumPy 2.3.5:

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The reproduction script verifies the local protocol and design hashes, reruns the experiment in a temporary directory, compares six core outputs and reruns the tests. Runtime and platform differences may affect byte equality. No previous results are overwritten. To compute new outputs:

```bash
python discovery_study.py --output-dir demo_results
```

Optional figures (Matplotlib 3.10.8):

```bash
python -m pip install -r requirements-plot.txt
python plot_results.py
```

## Study materials

| Material | Purpose |
| --- | --- |
| [Study protocol](study_protocol.md) | Design and decision rules fixed locally before the main run |
| [Design](data/design.json) and [hash record](data/protocol_before_run.sha256) | Reproduction inputs and pre-run integrity |
| [Analysis report](results/analysis_report.md) | Complete interpretation, uncertainty and limitations |
| [Family results](results/family_results.csv) | Rejection and detection counts, rates and Wilson intervals |
| [Calibration](results/calibration.csv), [selection](results/selection.csv) | Known-DGP calibration and candidate selection diagnostics |
| [Resolution](results/resolution.csv), [diagnostics](results/diagnostics.csv) | Exact p-grid arithmetic and predeclared checks |
| [Run manifest](results/run_manifest.json), [reproduction log](results/reproduction_log.txt) | Runtime, output integrity and local verification |

## Methodological references

- Holm, S. (1979). A Simple Sequentially Rejective Multiple Test Procedure. Scandinavian Journal of Statistics, 6(2), 65-70. [Article](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf).
- Phipson, B., & Smyth, G. K. (2010). Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn. Statistical Applications in Genetics and Molecular Biology, 9(1), Article 39. [DOI](https://doi.org/10.2202/1544-6115.1585). Background for discrete Monte Carlo p-values, not validation of the original bootstrap estimator.
- White, H. (2000). A Reality Check for Data Snooping. Econometrica, 68(5), 1097-1126. [DOI](https://doi.org/10.1111/1468-0262.00152). Background on repeated specification search; this study does not implement White's test.

No raw market data, candidate logic, executable strategy, market-effect estimate or trading performance is included. This is research and educational material, not investment advice.
