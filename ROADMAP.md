# Publication roadmap

This roadmap describes the intended sequence of material in this repository. A planned publication is not evidence that the underlying study has been completed or validated.

| Publication | Proposed subject | Dependency | Publication status |
| --- | --- | --- | --- |
| PUB-001 | Research Foundation | None | Included (documentation) |
| PUB-002 | Financial Time Series Data Quality | PUB-001 | Included (synthetic study) |
| PUB-003 | Temporal Integrity and Look-Ahead Bias Prevention | PUB-002 | Included (synthetic study) |
| PUB-004 | Statistical Validation Under Dependent Observations | PUB-002, PUB-003 | Included (synthetic study) |
| PUB-005 | Statistical Power and Minimum Detectable Effects | PUB-004 | Included (synthetic study) |
| PUB-006 | Empirical Market Pattern Discovery: Methodological Findings | PUB-003 to PUB-005 | Included (retrospective note and synthetic study) |
| PUB-007 | Academic Research and Replication | Relevant data and statistical validation | Planned |
| PUB-008 | Adaptive Volatility and Regime Detection | Relevant data and statistical validation | Planned |
| PUB-009 | External Quantitative Framework Evaluation | Relevant validation standards | Planned |

## Release policy

Each technical publication will be considered for release only after its scope, numerical claims, tests, limitations and redistribution rights have been reviewed.

The first technical study demonstrates data validation on a small reproducible synthetic example. The second technical study reuses the quality-approved synthetic inputs to illustrate temporal integrity. The third technical study introduces a separate Monte Carlo design with known dependence structures to examine null-test calibration. The fourth technical study reuses the known synthetic DGPs, independently calibrates thresholds and investigates power, minimum detectable shifts and exact sample-size planning. The fifth technical study documents selected methodological lessons from internal empirical discovery and demonstrates family-level false rejection, finite p-value resolution and independent confirmation on synthetic scores. Later studies will build on the same research standards and explicitly identify their inputs, methods and limitations.

The roadmap may be revised as research questions develop or external constraints prevent a planned investigation. Revisions should preserve the record of previous publication decisions.
