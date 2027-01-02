# PUB-006 - Local experiment protocol

## Question

How do repeated hypothesis search, correlated candidates, dependent observations and an independent confirmation stage affect false discovery and detection in a controlled analogue of empirical pattern discovery? Separately, can a finite Monte Carlo p-value grid make a multiple-testing gate impossible?

## Design fixed before execution

Use data/design.json unchanged. Each sample represents n stationary unit-marginal-variance Gaussian observations with temporal correlation rho^|i-j| and equicorrelation c between the 64 candidates, separable across time and candidates. Simulate the sample-mean scores directly, not individual observations or prices. For each cell, V(n,rho) = [n + 2 sum_{k=1}^{n-1}(n-k)rho^k]/n^2. The exact standardized sample means have unit variance and cross-correlation c. Use sqrt(c) times a common N(0,1) plus sqrt(1-c) times independent N(0,1) for each candidate. The fixed alternative adds delta/sqrt(V) to candidate 0 only, in both development and confirmation. All other candidates remain null. Candidate identity is not known to the methods.

Eight cells: n=240 or 960, rho=0 or 0.8, c=0 or 0.6. Use independent spawned random streams per cell and purpose: 4,999 null calibration vectors, 5,000 development vectors, 5,000 confirmation vectors. Methods and shifts share development and confirmation noise within a cell; they are paired, not independent. Total 119,992 base score vectors. The confirmation sample is independent of development, unlike merely reusing a historical period. All methods use the known-DGP standardization, intentionally isolating selection and multiplicity.

## Decisions

Two-sided alpha=0.05. Unadjusted: reject each |z| above the standard normal critical value. Bonferroni: alpha/64. Holm: sort absolute z descending, compare against alpha/(64-rank), stop at first failure. maxT: sort the independent null maximum absolute scores; take the ceil((B+1)(1-alpha))-th order statistic (one-indexed) and reject scores strictly greater. Finite calibration uncertainty remains; no claim about unknown market DGPs. Selected holdout: choose only the largest absolute development score (lowest index for exact ties), require nominal development significance and independent nominal confirmation significance in the same direction. Do not select any replacement if it fails. Under the complete null its acceptance probability is at most alpha/2. This method uses a second full sample and targets one selected candidate; compare error and detection descriptively, not as equal-budget power rankings.

Report 8 x 3 x 5 = 120 rows, each 5,000 evaluation decisions. For each report any rejection, any false rejection, true candidate detection where present, mean false rejections, and pointwise 95% Wilson intervals for the rates. Report winning candidate selection and nominal development screening rates separately. Under complete null, family-wise error is any false rejection. For sparse alternatives it is any rejection of one of the 63 null candidates; true detection is distinct. Report the independent-candidate unadjusted exact global-null benchmark 1-(1-alpha)^64, Bonferroni null size upper bound, and rank-based maxT expected global-null size (unconditional over calibration). For B null draws the plus-one grid minimum p=1/(B+1); Holm can begin only if m/(B+1)<=alpha; exact arithmetic for this necessary, not sufficient, condition. Report the fixed resolution examples in design.json.

## Diagnostic gates (not inferential tests)

For each of eight cells require complete finite inputs and 5,000 evaluations per shift; all-null unadjusted scan rate within 0.025 of the exact benchmark when c=0; Bonferroni and Holm global-null rates <=0.075, maxT global-null rate between 0.025 and 0.075, selected-holdout null rate <=0.045. Holm and Bonferroni must give identical any-rejection decisions under all scenarios and Holm must contain Bonferroni's rejection set. No tuning or rerunning with changed seeds to pass the gates. Positive-control detection is reported even if low; no favorable-effect gate. Tests and reproduction compare deterministic outputs; this is not independent replication.

## Disclosure boundary

The private retrospective note is separate from this simulation. Only aggregate process counts, arithmetic and qualitative methodological lessons are proposed for release. No market data, candidate rules, exact market effects, sources of quotes, executable strategies, locked data or performance claims. No new empirical computation.
