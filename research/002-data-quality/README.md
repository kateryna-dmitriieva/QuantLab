# PUB-002 - Financial Time Series Data Quality & Validation

**Research type:** Synthetic, designed validation study  
**Status:** Executed and reproduced locally; not independently replicated  
**Scope:** Two fictional instruments, explicitly scheduled one-minute OHLC observations

Quality checks are a prerequisite for credible financial time-series research. This study demonstrates how missing observations, duplicates, malformed prices, clock-label errors and out-of-session records alter the number of usable observation keys. It extends [PUB-001's research principles](../../docs/research-principles.md) with runnable code and predefined acceptance criteria.

## Key findings

| Measure | Clean control | Challenge fixture |
| --- | ---: | ---: |
| Input records | 240 | 241 |
| Expected minute keys | 240 | 240 |
| Expected keys observed | 240 | 233 |
| Usable keys | 240 (100.00%) | 224 (93.33%) |
| Missing keys | 0 | 7 |
| Duplicate keys | 0 | 2 |
| Invalid singleton price payloads | 0 | 7 |
| Rejected source records | 0 | 17 |

![Usable observation keys and the non-usable challenge key breakdown](figures/data_quality.png)

The **16 non-usable expected keys** and **17 rejected source records** have different denominators. A missing key has no admissible timestamped record; duplicate keys can generate multiple rejected records. The algorithm therefore reports both key-level and row-level accounting.

The SHA-256 manifest matched all three input files, including the deliberately corrupted fixture. Matching file bytes is evidence of integrity relative to that manifest, not proof of data correctness or provenance.

## Reproduce the study

Python 3.12.16 was used for the reported run. The data generator, validation code, numerical results and tests require only the Python standard library. The optional plot requires Matplotlib 3.10.8.

From this directory:

```bash
python reproduce.py
```

This regenerates the data and core results into a temporary directory, compares 11 files byte for byte with the supplied artifacts, and runs the 50 tests. It does not modify the packaged fixture or core outputs.

To perform each step separately in a new output directory:

```bash
python generate_sample.py --output-dir demo_data
python data_validator.py --data-dir demo_data --output-dir demo_results
python -m unittest -v test_validator.py
```

Optional figure regeneration, in an environment where Matplotlib is available:

```bash
python -m pip install -r requirements-plot.txt
python plot_results.py --results-dir demo_results --output demo_figures/data_quality.png
```

The optional install may require package-index access. No research or market-data service is accessed by the code. A plot's binary output may vary with environment and fonts.

## Repository contents

| Path | Purpose |
| --- | --- |
| [study_protocol.md](study_protocol.md) | Predefined fault plan and acceptance oracle |
| [generate_sample.py](generate_sample.py) | Deterministic fictional fixture generator |
| [data_validator.py](data_validator.py) | Integrity, key and record audit |
| [test_validator.py](test_validator.py) | Synthetic unit and accounting tests |
| [reproduce.py](reproduce.py) | Byte comparison and test runner |
| [plot_results.py](plot_results.py) | Recreate the evidence figure |
| [data/](data/) | Synthetic CSVs, explicit calendar and SHA-256 manifest |
| [results/analysis_report.md](results/analysis_report.md) | Findings, interpretation and limitations |
| [results/](results/) | Computed JSON/CSV outputs, execution logs and environment |
| [figures/](figures/) | Generated visualization |

## Validation and release boundary

All 50 local tests passed, including every affected key against the predefined fixture design. All 11 fixture/core result files reproduced byte for byte in a separate directory. These are controlled synthetic checks within the project, not independent blinded evidence or a production certification.

No market data, trading strategy, model performance estimate or external-provider credentials are included. The next study, PUB-003, will address more advanced temporal integrity and look-ahead bias prevention.
