# PUB-006 - Synthetic experiment results

## Evidence and design

The actual computation uses generated Gaussian sample-mean score vectors, not historical prices or simulated order execution. All five procedures receive the correct known-DGP standardization. The fixed eight-cell design crosses two sample sizes, two serial correlations and two cross-candidate correlations. With 64 candidates, three shifts (zero, 0.2 and 0.4 marginal SD), 4,999 independent null calibration vectors per cell and 5,000 independent development and confirmation vectors per cell, the run generated 119,992 base score vectors and 600,000 paired method decisions (120 rows). The latter are not independent replications. The 5,000 replications within a cell are independent conditional on the fixed calibration when applicable.

## Complete null

Ranges across the eight cells:

| Method | Minimum false-family rejection | Maximum false-family rejection |
| --- | ---: | ---: |
| Unadjusted | 55.78% | 96.54% |
| Bonferroni | 2.16% | 5.00% |
| Holm | 2.16% | 5.00% |
| Calibrated maxT | 4.06% | 5.24% |
| Selected holdout | 1.16% | 3.16% |

For independent candidates the exact unadjusted family probability is 1-0.95^64 (96.25%). Correlated candidates reduce the number of effectively distinct opportunities but do not make a nominal single-test threshold a family-level test. Holm and Bonferroni agree on whether any rejection occurs because the first Holm threshold is the Bonferroni threshold. Holm can reject additional hypotheses if it proceeds beyond that first step.

maxT uses the 4,750th ordered value among 4,999 independent null maxima. The continuous exchangeable null calculation gives unconditional expected rejection probability (5,000-4,750)/5,000=0.05. The reported evaluation is conditional on the realised calibration sample; the Wilson intervals do not include calibration variability. Bonferroni and Holm rely on valid marginal p-values, supplied here by the known Gaussian model. There is no claim of general calibration under model misspecification.

The selected-holdout procedure has a theoretical complete-null acceptance probability at most 2.5% because only the development-selected candidate and direction are tested on an independent sample. One of the eight observed cells (n=960, rho=0, c=0) yielded 158/5,000=3.16%, pointwise Wilson interval 2.71%-3.68%; this is above the theoretical bound as a finite-sample observed frequency. It passed the broader 4.5% predeclared diagnostic gate, but is explicitly flagged. No seed, threshold or sample size was changed after observing it. This is a local Monte Carlo deviation, not a demonstrated change to the analytical bound. All cells and intervals are retained for review.

## Sparse positive control

At n=240, serial rho=0.8 and candidate correlation c=0.6, the following results show the distinction between true detection (the planted candidate is rejected) and false-family rejection (at least one of the other 63 candidates is rejected).

| Method | True detection, shift 0.2 SD | False family, shift 0.2 SD | True detection, shift 0.4 SD | False family, shift 0.4 SD |
| --- | ---: | ---: | ---: | ---: |
| Unadjusted | 17.96% | 55.74% | 54.96% | 55.74% |
| Bonferroni | 1.24% | 2.56% | 10.10% | 2.56% |
| Holm | 1.24% | 2.56% | 10.12% | 2.58% |
| Calibrated maxT | 2.00% | 5.06% | 15.06% | 5.06% |
| Selected holdout | 1.64% | 1.04% | 27.10% | 0.62% |

At the same correlation and shift 0.2 SD, increasing the per-stage sample size to 960 raised detection to 9.54% (Holm), 14.72% (maxT) and 25.26% (selected holdout). The holdout method consumes a second full independent sample and can accept only one candidate; this is not an equal-data or equal-objective power comparison. The exact known covariance is deliberately favourable relative to real inference. The calibration result cannot be transferred directly to market data.

![Family-level false-rejection and detection comparison](../figures/discovery_error_and_detection.png)

## p-value resolution

The exact arithmetic table in resolution.csv includes both a hypothetical family of 64 and the documented 398-comparison process example. With 64 comparisons and 999 draws, the minimum adjusted p is 0.064, so no Holm rejection can start at alpha=0.05. With 1,279 draws the floor is exactly 0.05. With 398 comparisons and 4,999 draws the floor is 0.0796; 7,959 draws make the threshold just reachable. None of these minima establish adequate precision, valid p-values or adequate power.

## Limitations and reproducibility

The experiment assumes Gaussian scores, a known separable covariance, nonnegative equicorrelation, a constant shift in just one coordinate and independent development and confirmation samples. Direct score-vector simulation cannot test heavy tails, regime shifts, reused empirical controls, price gaps, actual timestamp handling, uncertain covariance, adaptive research protocols, transaction costs or execution. maxT is a known-design calibration, not White's Reality Check or a validated market resampling estimator. Reported rates and intervals are conditional on this simulation, not market estimates; the intervals are pointwise, not simultaneous.

116/116 predeclared diagnostic gates passed. 30/30 local implementation and artifact tests passed. All six machine-readable core outputs were reproduced byte for byte in the reference runtime. Figures are generated separately from the CSVs. See study_protocol.md and the run manifest for details. The retrospective note is not independently reproducible from the public package; no new empirical data was inspected or computed for this study.
