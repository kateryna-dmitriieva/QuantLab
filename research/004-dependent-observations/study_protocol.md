# PUB-004 - Statistical Validation Under Dependent Observations

## Design and hypotheses

This is a null-calibration simulation, not a financial backtest. The design file and this protocol are fixed locally before the main simulation. This is not an externally timestamped preregistration. The null hypothesis in every experiment is a zero population mean. We examine the empirical false-rejection probability of two-sided tests at nominal 5%, not strategy performance, alternatives, or statistical power (reserved for PUB-005).

The preceding publications establish the data-quality and point-in-time standards. PUB-004 applies the same reproducibility principles to fresh synthetic series with *known* dependence structures, rather than estimating correlation from the small PUB-002 fixtures.

## Data-generating processes

All innovations are independent standard Gaussian draws. Each observation has marginal variance one and mean zero.

1. IID: independent Gaussian observations.
2. AR(1) with rho = 0.5: stationary x[0] ~ N(0,1), x[t] = rho*x[t-1] + sqrt(1-rho^2)*epsilon[t].
3. AR(1) with rho = 0.8: same construction, stronger persistence.
4. Overlap-5: x[t] is the sum of five consecutive independent innovations divided by sqrt(5). This can be interpreted as a statistic constructed from a trailing window; adjacent observations share four inputs. This is dependence, not leakage from future values.

Each DGP is simulated at n = 240 and n = 960. Each of the eight cells has 2,500 independent replicates; every method within a cell uses the same series. There are 20,000 series in total. The independent random streams use NumPy SeedSequence with [master seed, DGP index, sample length, stream identifier], PCG64 and distinct streams for input series and each bootstrap block length. Design values, identifiers, iteration order and batch size are fixed; no post-result optimisation of lags, block sizes or reporting cells is allowed.

## Methods

Let m be the sample mean and u[t] = x[t] - m. All non-bootstrap tests use the same standard normal two-sided critical value z = Phi^-1(0.975).

- **IID normal approximation:** standard error s/sqrt(n), with s computed using denominator n-1. This deliberately ignores dependence. It is an asymptotic normal test, not a Student t test.
- **HAC 12 and HAC 24:** Newey-West-style Bartlett weighted estimate of the long-run variance, gamma[0] + 2 sum from k=1 to L of (1-k/(L+1))*gamma[k], where gamma[k] = sum(u[t]*u[t-k])/n. Divide by n and take the square root for the standard error of the mean. Fixed lag L=12 or 24; no small-sample adjustment, automatic lag selection or prewhitening. Use the same normal critical value. Estimate uncertainty, not the causal mechanism.
- **Circular block bootstrap (CBB) 12 and 24:** resample circular blocks of length b=12 or 24 with uniformly chosen starting indices and replacement; concatenate exactly n/b full blocks (both lengths divide both n values). Resample from the demeaned observations, so the bootstrap mean is centred under the null. Compute 399 bootstrap means for each series and block size. Use approximate two-sided p=(1+count(abs(bootstrap mean)>=abs(m)))/(399+1), reject at p<=0.05; inequality includes ties. The plus-one convention avoids a zero reported p-value, not proof of exact finite-sample calibration. Non-studentised bootstrap.
- **Known-DGP oracle:** exact Gaussian reference test. If acf[k] denotes the population correlation at lag k, Var(m) = (n+2 sum from k=1 to n-1 of (n-k)*acf[k])/n^2. For AR(1), acf[k]=rho^k. For Overlap-5, acf[k]=max(1-k/5,0). The oracle uses the true DGP, unavailable in real research; it is a simulation benchmark, not an implementable market estimator.

The design includes all six tests in every cell. Dependence-aware methods can be imperfect in finite samples. Report all results, including when a correction worsens calibration or nominal size remains inaccurate.

## Endpoints and validation

Primary endpoint: number and fraction of replicated true-null tests rejected. Provide pointwise 95% Wilson score intervals for Monte Carlo uncertainty. The methods are paired within cells; intervals are not independent method-comparison tests and are not simultaneous across cells.

Secondary endpoints: mean estimated standard error (for CBB, empirical standard deviation of the 399 bootstrap means, ddof=1; this is descriptive and is not the decision rule); true analytical standard error, realised sample-mean variance vs its theoretical value, theoretical variance inflation vs the iid assumption and implied effective sample size n/(n*Var(m)). Record paired excess rejection counts vs the naive test (naive-only rejections and method-only rejections); these are descriptive.

Predefined execution gates:
- design validation; inputs finite and output cells complete; no silent invalid estimates or missing replicates;
- independent exact small-array tests for HAC weights, circular wrap and bootstrap decision rule, Gaussian covariance via dense summation, Wilson interval and random-stream reproducibility;
- in each cell the oracle rejection fraction must lie in [0.02,0.08] and empirical variance/theoretical variance in [0.85,1.15]. These deliberately broad simulation diagnostics are sanity checks, not a formal goodness-of-fit test or a requirement that each 95% Wilson interval contain the nominal rate;
- the reproduction script checks all machine-readable core outputs byte for byte in the tested environment and runs the unit tests. Plots are derived, not additional independent evidence.

The estimates from HAC and CBB are not required to pass an arbitrary near-5% threshold. Their observed departures from nominal are the research result. No selection by p-value, realised size or calibration is permitted. No historical prices, provider data, private QuantLab algorithms or real orders are used. Short memory, Gaussian innovations, positive autocorrelation and stationary means are deliberately limited assumptions; no structural breaks, fat tails, heteroskedasticity, long memory, irregular time grids, selection across hypotheses, or trading costs are evaluated here.

## Method references

- Newey, W. K., and West, K. D. (1987). A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix. *Econometrica*, 55(3), 703-708. Working paper: https://doi.org/10.3386/t0055
- Politis, D. N., and Romano, J. P. (1992). A circular block-resampling procedure for stationary data. In *Exploring the Limits of Bootstrap*. For an accessible discussion of block resampling: Politis (2003), *The Impact of Bootstrap Methods on Time Series Analysis*, https://mathweb.ucsd.edu/~politis/StatSci03.pdf
- NIST Technical Note 2119, *Estimating Instrument Performance: with Confidence Intervals and Confidence Bounds*, section 2.3. https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2119.pdf

The implementation and synthetic design are original AI-assisted illustrations, not copies of reference software or a replication of the cited papers.
