# PUB-003 - Temporal integrity audit report

**Result:** All predefined local synthetic checks passed.

## 1. Research design and relation to PUB-002

Data-quality checks alone cannot prove that a price or external observation was known at the time it is used. PUB-003 adds an explicit temporal contract to the two synthetic PUB-002 datasets. Five exact previously published dependencies were verified against SHA-256, byte length and Git blob identifiers. The published validator was run on those synthetic inputs and admitted 240 clean and 224 challenge keys. No real market archive was opened and the existing validator was not modified.

The experiment compares an intentionally faulty timestamp-only implementation with one that tracks source availability. The three experiments and their hand-derived expected outcomes are defined in the [protocol](../study_protocol.md).

## 2. Experiment A: bar-feature availability

Each minute bar is labelled by its opening time, closes 60 seconds later and is assumed to become available after an additional 30 seconds.

For a decision at time t:

- The naive latest-close feature uses the expected slot labelled at t; the naive trailing mean includes that slot.
- The causal feature selects the latest scheduled slot satisfying availability <= t. With the declared delay and whole-minute decisions, this is two labels earlier.
- The three-bar feature requires three consecutive expected slots from the same session. Invalid or missing slots suppress the feature rather than being imputed or bypassed.

| Feature evaluation | Naive present | Naive violating | Causal present | Causal violating |
| --- | ---: | ---: | ---: | ---: |
| Clean latest close | 240 | 240 | 232 | 0 |
| Clean 3-bar mean | 232 | 232 | 224 | 0 |
| Challenge latest close | 224 | 224 | 216 | 0 |
| Challenge 3-bar mean | 188 | 188 | 180 | 0 |
| Total (960 decision-feature combinations per method) | 884 | 884 | 852 | 0 |

The 108 absent causal feature evaluations comprise insufficient within-session history and missing required quality-approved input slots. Naive absence is not evidence of correctness: all 884 present naive evaluations contain at least one unavailable source.

### Prefix checks

At each of the 240 decision keys in each fixture, both feature widths are evaluated twice: once with the complete quality-approved fixture and once using only sources with availability at or before the decision. For the causal implementation, **960/960** evaluations match exactly, including intentional absence. All 884 present naive evaluations differ under the prefix restriction (the other 76 are absent in both versions).

This check is specific to the source-selection logic and the quality-approved fixture. It does not show that an entire research pipeline is causal; in particular, quality flags are derived from the fixed full fixture and are treated as given here. A real streaming implementation must establish when each quality decision and duplicate flag itself becomes available.

![Computed violations and illustrative source-availability timeline](../figures/temporal_integrity.png)

## 3. Experiment B: point-in-time revision join

Seven artificial source records include later revisions and publication of an older observation after newer information is known. The causal join uses both observation and availability timestamps. Among eligible records it chooses the latest observation and then the latest available revision.

| Decision UTC | Naive value | Causal value | Naive future violation |
| --- | ---: | ---: | --- |
| 09:00 | 101 | unavailable | yes |
| 09:02 | 101 | 100 | yes |
| 09:05 | 106 | 100 | yes |
| 09:07 | 106 | 105 | yes |
| 09:09 | 106 | 105 | yes |
| 09:10 | 110 | 105 | yes |
| 09:11 | 110 | 106 | yes |
| 09:12 | 110 | 110 | no |
| 09:13 | 110 | 110 | no |
| 09:15 | 115 | 110 | yes |
| 09:18 | 115 | 115 | no |

The naive join has eight future-publication violations. The causal join has zero violations and ten available values. All eleven causal comparisons remain identical when future-published records are removed. A late older observation does not displace a newer eligible one.

An inclusive availability tie is a declared synthetic convention. A real data source requires evidence that a record was actually observable at that boundary, including processing latency and synchronization uncertainty.

## 4. Experiment C: chronological label boundary

Eight candidate training decisions precede the first evaluation decision at 09:08 UTC. They have a hypothetical three-minute label horizon plus 30-second delay. Requiring label availability strictly before the evaluation boundary admits five decisions and excludes the final three, even though their decision timestamps precede the split.

This illustrates a narrow timestamp-based training guard. It does not implement a general purge/embargo scheme, create target returns, estimate dependence or train a model.

## 5. Executed checks and reproducibility

- Five pinned PUB-002 dependencies matched.
- All predefined count oracles, including revision values, matched.
- 35/35 local unit tests passed.
- 960/960 causal bar prefix comparisons and 11/11 causal revision prefix comparisons passed.
- 4/4 core result files matched byte for byte in a fresh output directory.
- The figure was generated from the actual summary and an explicitly labelled synthetic timing illustration; cross-platform image-byte equality is not claimed.

Evidence: [summary](summary.json), [bar evaluation lineage](bar_decisions.csv), [revision decisions](revision_join.csv), [split decisions](split_guard.csv), [test log](test_log.txt), [reproduction log](reproduction_log.txt), [environment](environment.json).

## 6. Limitations and future work

This is a deliberately constructed controlled comparison rather than an externally verified market study. The assumed bar delay, fixed expected schedule, predefined candidate feature widths and revision ordering are test conditions. The naive method is intentionally invalid. The violation counts do not estimate the prevalence or economic effect of leakage in any genuine dataset.

Prefix invariance is necessary for many causal transforms but insufficient to verify all potential leaks, such as a fitted preprocessing step, retrospectively selected model parameters, late data quality information, revised calendars or hidden data-derived choices. A point-in-time join needs real availability metadata, a verified source clock, and a justified treatment of same-time ties. The verified dependency manifest provides integrity relative to known bytes, not protection against alterations to both a manifest and its associated code.

No model is fit. The research does not evaluate price predictability, returns, transaction costs or statistical significance. The next publication, PUB-004, will address reliability of inference when observations are dependent. Temporal validity and statistical validity are separate requirements.
