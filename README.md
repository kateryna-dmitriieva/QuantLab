# QuantLab

**Independent Quantitative Research & Development**

QuantLab is an independent, AI-assisted research initiative exploring financial time series, empirical market behaviour and the reliability of quantitative methods. It emphasises reproducible analysis, statistical discipline and transparent reporting of uncertainty, rather than the pursuit of isolated backtest results.

## Research objectives

- Establish reliable data preparation and validation procedures for financial time series.
- Investigate empirical market hypotheses using information available at the time of each observation or decision.
- Evaluate statistical evidence under dependence, multiple testing and limited sample sizes.
- Examine volatility, changing market regimes and model stability.
- Assess whether observed effects remain meaningful after reasonable assumptions about transaction costs and implementation constraints.

## Research workflow

Data validation → hypothesis definition → implementation and testing → statistical evaluation → independent review where feasible → documented conclusions.

Each published study will distinguish assumptions, executed computations, validated findings and unresolved limitations. Negative and inconclusive results are part of the research record.

## Repository guide

| Document | Purpose |
| --- | --- |
| [Research framework](docs/research-framework.md) | Research questions, scope and workflow |
| [Research principles](docs/research-principles.md) | Standards for data, inference and reproducibility |
| [Publication roadmap](ROADMAP.md) | Planned sequence of selected research releases |
| [Changelog](CHANGELOG.md) | Changes to this repository |

## Current status

The repository contains foundational research documentation and reproducible synthetic studies on data quality, temporal integrity, statistical calibration under dependent observations, and statistical power and minimum detectable effects. It also contains a retrospective methodological note from internal empirical research and a reproducible synthetic study of multiple testing and candidate confirmation. Private market inputs and effect estimates are not included. No validated empirical market effect, executable trading strategy or validated market model is claimed. Further technical studies will be added after review.

## Selected research studies

| Study | Scope | Evidence |
| --- | --- | --- |
| [PUB-002 - Financial Time Series Data Quality & Validation](research/002-data-quality/README.md) | Designed synthetic OHLC validation | 50 local tests passed; 11 fixture/core files reproduced byte for byte |
| [PUB-003 - Temporal Integrity & Look-Ahead Bias Prevention](research/003-temporal-integrity/README.md) | Synthetic source availability, revision joins and label boundary | 35 local tests passed; 4 core files reproduced byte for byte |
| [PUB-004 - Statistical Validation Under Dependent Observations](research/004-dependent-observations/README.md) | Synthetic null calibration for serial dependence and overlapping windows | 20,000 simulated series; 50 local tests passed; 4 core files reproduced byte for byte |
| [PUB-005 - Statistical Power and Minimum Detectable Effects](research/005-statistical-power/README.md) | Synthetic power, independent null calibration and exact Gaussian sample-size benchmarks | 79,992 base series; 44 local tests passed; 6 core files reproduced byte for byte |
| [PUB-006 - Empirical Market Pattern Discovery: Methodological Findings](research/006-market-pattern-discovery/README.md) | Retrospective methodological note and synthetic family-level discovery experiment | 119,992 synthetic score vectors; 30 local tests passed; 6 core files reproduced byte for byte |

## Project Founder

[Kateryna Dmitriieva](https://github.com/kateryna-dmitriieva) - Founder & Research Coordinator.

QuantLab is an independent, AI-assisted quantitative research initiative focused on reproducible research, empirical analysis, and statistical validation.

## Research Disclaimer

QuantLab is intended for research and educational purposes only. It is not a trading service or an investment recommendation. No live trading is conducted as part of this project.
