# PUB-005 - Statistical Power and Minimum Detectable Effects

## Research question and design

How much mean shift can a test detect at 80% power, with a two-sided nominal 5% false-rejection probability, when observations are dependent? PUB-004 showed that an independence-based test can reject a true null far too frequently. PUB-005 distinguishes rejection probability from meaningful, size-controlled power. The protocol, design and dependency manifest are fixed locally before the main calculation; this is not an externally timestamped preregistration.

Use the same four stationary Gaussian models as PUB-004 (IID, AR(1) rho=0.5, AR(1) rho=0.8, and standardised overlapping five-innovation sums), with unit marginal variance. Two lengths, n=240 and n=960, yield eight cells. Generate zero-mean base series and add a constant positive mean shift delta. The null is delta=0. The grid is 0, 0.025, ..., 0.650, in units of the underlying marginal standard deviation (one). No marketing or financial return units are implied. No empirical series, prior market results or protected data are used.

Reuse and verify the exact published PUB-004 generator, covariance formula, IID and Bartlett HAC standard error implementations, Wilson intervals and random-stream constructor. The dependency manifest pins SHA-256 digests of the source and design. The two sample sizes and four DGP definitions must match the pinned design. HAC lag 24 is a fixed comparator already included in PUB-004; it is not selected by the present results or assumed optimal. CBB is not evaluated here; PUB-004 retains its bootstrap comparison.

## Independent calibration and evaluation

For each cell:
- Generate 4,999 independent null series for calibration, using PCG64/SeedSequence with the PUB-005 master seed, DGP index, sample length and stream 400. Obtain absolute IID and HAC t-like scores |mean|/estimated SE.
- For each score, choose the order statistic k = ceil((m+1)*(1-alpha)) (one-based, m=4,999, k=4,750). Reject if score strictly exceeds this threshold. For exchangeable continuous scores from this *same* known DGP, the unconditional probability that a new null score exceeds the order statistic is (m+1-k)/(m+1)=0.05, averaging across calibration samples. This is not a guarantee of conditional calibration, nor a portable correction for unknown real DGPs.
- Freeze those thresholds. Generate 5,000 new independent zero-mean base series using stream 500, independent of calibration. Evaluate delta=0 and all 26 positive shifts using the same evaluation base series within the cell. No calibration information is fitted on evaluation rows. This shared-noise construction provides paired comparisons across methods and effects; it does not create independent replications at each shift. For constant shifts, both estimated SEs are translation invariant; compute them once and use shifted means.
- Evaluate five methods: oracle z test using known covariance; naive IID normal threshold and HAC normal threshold (both nominal and potentially mis-sized); empirical null-calibrated IID score and null-calibrated HAC score. Non-calibrated thresholds use Phi^-1(0.975). Use strict > for all thresholds.

The study generates 79,992 base series (39,992 calibration and 40,000 evaluation). There are 5,400,000 method decisions across the evaluation grid, not that many independent experiments. All cells, grid points and methods are reported.

## Analytical benchmarks

For unit marginal variance and lag correlation gamma(k), the exact Gaussian mean variance is

V(n) = [n + 2 sum from k=1 to n-1 of (n-k) gamma(k)] / n^2.

gamma(k) = rho^k for AR(1); gamma(k) = max(1-k/5,0) for overlap-5.

The known-DGP oracle rejects when |mean|/sqrt(V(n)) > z. Let lambda = delta/sqrt(V(n)). Its exact two-sided power is Phi(-z-lambda) + 1-Phi(z-lambda), where Phi is the standard normal CDF. This includes both tails; under delta=0 power is alpha. Solve for the nonnegative lambda yielding 80% power by bracketed bisection. The exact oracle MDE is lambda*sqrt(V(n)). This is an analytical benchmark available only when the assumed covariance is known, not a practical estimator or an estimate of actual market effects.

For each DGP and delta in {0.1, 0.2}, find the smallest integer n for which exact oracle power reaches 0.8, by doubling and binary search (positive short-memory models here have decreasing mean variance). Check the boundary at n and n-1. These planning values depend entirely on the synthetic model and known covariance, not recommended market sample sizes. The variance-equivalent sample size 1/V(n) is specific to the mean and not a general degrees-of-freedom measure.

## Endpoints

- Primary: separate holdout null rejection fractions and complete rejection curves under each shift. Wilson pointwise 95% intervals reflect Monte Carlo uncertainty conditional on frozen calibration thresholds; they do not incorporate variation across newly drawn calibration sets. Evaluation rows are independent within one cell and delta; comparisons are paired, and intervals are not simultaneous.
- Secondary: first grid effect reaching 80% empirical rejection. Also report the preceding grid point and the first grid point whose *pointwise* Wilson lower bound reaches 80%. These are resolution-limited crossing summaries, not a confidence interval for the MDE or an exact interpolated root; minor nonmonotone Monte Carlo curves are possible. If never reached, explicitly record NOT_REACHED. For uncalibrated nominal IID/HAC curves, label crossings as nominal rejection crossings, not valid MDEs. Even a calibrated crossing requires the holdout null diagnostic and is conditional on the specified simulated DGP and threshold.
- Exact oracle MDE, exact power, effective sample size, planning n and corresponding boundary checks.
- Report all outcomes even if calibration is poor. Do not select thresholds after evaluation or use inflated uncalibrated rejection rates as evidence of detection ability.

## Predeclared verification gates

- Validate the design, pinned PUB-004 file hashes, matching four DGPs and sample sizes, disjoint RNG stream identifiers, positive finite SEs, complete cells and grid, integer rejection arithmetic, and calibration rank.
- For each cell, holdout null rejection for oracle and two calibrated tests must lie in the deliberately broad [0.025,0.075] sanity interval; this is not proof of exact size or a formal acceptance test.
- All empirical oracle grid rejection fractions must be within 0.03 absolute of exact Gaussian power; the holdout base sample-mean variance ratio to theory must lie within [0.85,1.15]. These are implementation diagnostics, not a multiplicity-adjusted inference claim.
- Test exact formula, rank and strict boundary, shift invariance, distinct RNG streams, exact MDE and minimum n, output arithmetic and reproduction. Compare all core machine-readable files byte for byte in the tested software environment. Plots are derived.

## Limits

These simulations use stationary Gaussian data with short positive dependence, and a simple constant shift of the mean. They do not measure market prediction, volatility clustering, heavy tails, structural changes, multiple-testing corrections, threshold-selection risk, rare opportunities, nonstationarity or costs. No power result establishes that an effect exists. Power is conditional on the stipulated alternative and decision rule; a negative result at inadequate power does not establish equivalence or absence of an effect. Estimated thresholds from model-matched simulations are deliberately more informative than would generally be available in empirical research. Independent external replication is not claimed.

## References

- NIST/SEMATECH e-Handbook of Statistical Methods, section 7.2.2.2, Sample sizes required: https://itl.nist.gov/div898/handbook/prc/section2/prc222.htm (known-variance mean tests and planning framework). Here exact two-tailed Gaussian power is inverted rather than using a one-tail approximation.
- Newey, W. K., and West, K. D. (1987). A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix. Econometrica, 55(3), 703-708. https://doi.org/10.3386/t0055
- NIST Technical Note 2119, section 2.3, Wilson score intervals. https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2119.pdf
- QuantLab PUB-004, Statistical Validation Under Dependent Observations (pinned source and design in dependency_manifest.json).

The design and analysis are original AI-assisted synthetic illustrations, not copies of reference software or claims of replication of these papers.
