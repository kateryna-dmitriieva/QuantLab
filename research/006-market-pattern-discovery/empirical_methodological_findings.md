# Retrospective methodological findings

**Evidence type:** Selected internal research and audit records, not an externally reproducible market study.

This note summarises a completed exploratory QuantLab development cycle using historical financial observations, and a subsequent internal coordinator audit. The original implementation reported the market-data computation; the coordinator independently reconciled aggregate tables, reran synthetic checks and reviewed inference. The coordinator did not rerun raw-market computations. For PUB-006 the two archived reports were reviewed, but neither the market inputs nor results were recomputed. The public evidence below is deliberately limited to non-reconstructive process counts, structural arithmetic and methodological conclusions. It is not a market-effect estimate or an independent empirical replication.

## 1. Retain the complete search record

| Process outcome | Count |
| --- | ---: |
| Registered comparisons | 398 |
| Executed in at least one eligible fold | 299 |
| Fully adequate under the prescribed coverage rules | 255 |
| Insufficient (including 99 never executed and 44 partially executed) | 143 |
| Admitted candidates | 0 |

Counts reconcile: 255+143=398. The complete search family, including insufficient comparisons, was retained in the correction. Eligibility does not itself constitute statistical evidence. Chronological development folds are not an untouched independent validation set; later search batches were informed by earlier observations, so the complete exploratory history matters.

## 2. A mathematically unreachable gate

The original exploratory screen used a plus-one Monte Carlo bootstrap p-value, with 4,999 draws and a cumulative Holm family size of 398. Even zero simulated exceedances gives p=1/5,000=0.0002. The smallest possible first-step adjusted p is therefore 398/5,000=0.0796, exceeding alpha=0.05. The first Holm threshold is 0.05/398, approximately 0.00012563. The reported minimum adjusted p equalled the mathematical floor. At least 7,959 draws are required merely to make a first rejection possible with this grid and family size; precision and actual null calibration are separate requirements.

![Finite p-value resolution](figures/pvalue_resolution.png)

This arithmetic is reproducible without market data. It does not legitimise the original p-value estimator, establish a market effect, or imply that more draws would produce a valid discovery. The original cycle remains recorded as no admission. The appropriate response is to specify resolution, precision, family definition and calibration before a new confirmatory design, not to rerun until a desired p-value appears.

## 3. Dependence is a family-level problem

The audit identified reused matched controls and possible dependence across temporal clusters. Nonoverlapping outcome windows within a specification do not ensure independence across specifications or control groups. Even a seemingly sensible resampling unit can misrepresent uncertainty. The earlier synthetic audit identified miscalibration of the single-test procedure; it did not establish control of the full search family. Individual-test calibration is necessary but does not by itself control the probability of at least one false discovery.

## 4. Distinguish development, confirmation and economic feasibility

Repeatedly inspecting a development period, using correlated instruments as a transfer check or comparing subgroup estimates cannot automatically be called independent replication. Sparse or filtered outcomes reduce effective information; a positive exploratory contrast can disappear under reasonable cost assumptions. Conditional cost deductions are not measured execution costs, and gross quote-based changes are not executable returns. Time attribution and data provenance can affect interpretation and must be fixed without choosing the convention on outcome performance.

## 5. Carry forward a stricter decision contract

- Document the comparison universe, including failed eligibility, before confirmatory evaluation.
- Verify temporal availability, outcome boundaries and data coverage (PUB-002 and PUB-003).
- Calibrate the full inference procedure under plausible dependence, including shared controls, and check Monte Carlo resolution and precision (PUB-004 and PUB-005).
- Report false-rejection control and detection capability separately; preserve negative and inconclusive results.
- Isolate confirmation from development, prohibit post-confirmation selection, and require separate evidence of execution feasibility before any economic claim.

The zero-admission outcome is an outcome of the research process, not proof that market patterns are absent. No specific candidate, instrument, price record, execution rule, provider, proprietary effect estimate or trading performance is disclosed. Internal source reports are not included; external readers cannot independently verify the empirical process counts from this publication alone. The independent synthetic experiment in this package illustrates the decision problems but does not replicate the historical investigation.
