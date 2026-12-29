# PUB-003 - Temporal Integrity & Look-Ahead Bias Prevention

**Research type:** Designed synthetic validation study  
**Status:** Executed and reproduced locally; not independently replicated

A time-series observation may be timestamped before its value becomes available. Treating the label as the availability time can leak future information into features, revisions and training targets.

This study directly extends [PUB-002 - Financial Time Series Data Quality](../002-data-quality/README.md). It verifies five previously published synthetic-data and validator dependencies, then audits feature lineage and timing, point-in-time revision selection, and a chronological label boundary.

## Findings

| Fixture / feature | Naive present / future violations | Causal present / future violations |
| --- | ---: | ---: |
| Clean, latest close | 240 / 240 | 232 / 0 |
| Clean, 3-bar mean | 232 / 232 | 224 / 0 |
| Challenge, latest close | 224 / 224 | 216 / 0 |
| Challenge, 3-bar mean | 188 / 188 | 180 / 0 |

Each row has 240 decision keys. Absent features are not interpreted as successful predictions; rejected inputs and insufficient history are retained as explicit statuses.

![Illustrative bar availability timeline and computed future-information violations](figures/temporal_integrity.png)

- **960/960** causal bar prefix comparisons matched. Across the four designs, 852 causal feature evaluations were present and none selected a source value available after its decision.
- In the synthetic revision join, the naive method had 8 future-publication violations in 11 decisions. The causal method had 10 available values in 11 decisions with zero violations and 11/11 matching prefix comparisons.
- At the miniature chronological split, five of eight proposed training-label timestamps were admissible and three were purged.
- **35/35 local tests passed; 4/4 core result files reproduced byte for byte.**

These counts are from deliberately constructed scenarios. They are not estimated frequencies of leakage in real markets and do not establish model profitability.

## Reproduce

From this directory in a clone of the QuantLab repository, with the original adjacent PUB-002 directory present:

```bash
python reproduce.py
```

This verifies the exact PUB-002 source and four input files, recomputes four core outputs in a fresh directory, compares their bytes with the checked-in results, and runs the tests.

You can also run the analysis separately:

```bash
python temporal_study.py --output-dir demo_results
```

If reviewing a draft outside the full repository, provide the path to the exact previously approved PUB-002 study:

```bash
python reproduce.py --pub002-dir /path/to/002-data-quality
```

The core requires only Python's standard library. The optional figure uses Matplotlib; the reported run used Python 3.12.16 and Matplotlib 3.10.8.

```bash
python -m pip install -r requirements-plot.txt
python plot_results.py
```

## Contents

| Path | Description |
| --- | --- |
| [study_protocol.md](study_protocol.md) | Predefined conditions, oracles and acceptance criteria |
| [temporal_study.py](temporal_study.py) | Causal and deliberately faulty comparison implementations |
| [test_temporal.py](test_temporal.py) | Assertions on counts, lineage, prefixes and edge cases |
| [reproduce.py](reproduce.py) | Exact-output comparison and test rerun |
| [data/dependency_manifest.json](data/dependency_manifest.json) | Pinned PUB-002 dependency checks |
| [data/](data/) | Synthetic revision fixture and decision timestamps |
| [results/analysis_report.md](results/analysis_report.md) | Measured results, interpretation and limitations |
| [results/](results/) | Decision-level outputs and real execution logs |
| [figures/](figures/) | Generated visualization |

No historical market prices, real trading, trained model or performance estimate were used. Availability timing and latency are explicit synthetic assumptions. See the analysis report for the limitations of these local checks.
