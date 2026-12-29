# Research principles and reproducibility standards

The following standards guide the selection, preparation and evaluation of QuantLab research releases.

## Data quality and provenance

- Record the source, version, instrument, time coverage, time zone and interpretation of timestamps, together with the applicable access and redistribution conditions.
- Preserve original data separately from transformed datasets; document transformations and integrity checks.
- Distinguish missing records from periods with no observations expected. Do not silently fill missing market prices.
- Check for duplicate keys, invalid OHLC values, inconsistent quote fields and incomplete windows where relevant.
- Use only authorised data within the documented development window. Any later reserved evaluation requires separate approval and a locked evaluation protocol.

## Temporal integrity

- Use only information available at the defined observation or decision time.
- Document feature and target horizons, availability times and the timing of any execution assumptions.
- Prevent leakage through transformations, future observations, overlapping windows or inappropriate data partitioning.
- Use chronological evaluation and suitable separation of development and evaluation periods; apply purging or embargo where relevant.

## Statistical and economic evaluation

- State hypotheses, baselines, sample sizes, measures of effect and the intended decision criteria.
- Account for dependence and multiple testing using methods appropriate to the design; do not assume that observations are independent merely because they are numerous.
- Report uncertainty and limitations, including insufficient power, instability, missing data or failed assumptions.
- If economic interpretation is attempted, make cost, spread, latency and implementation assumptions explicit.
- A statistically significant result is not sufficient evidence of practical usefulness; a non-significant result is not proof of no effect.

## Reproducibility

A technical release should include, where applicable:

- A research protocol and clear statement of which analyses are exploratory.
- Runnable code, dependency information and execution instructions.
- Input descriptions, versions, seeds and integrity checks where appropriate.
- Test results and reported outputs, with enough context to interpret them.
- Known limitations and any unresolved issues relevant to the conclusions.

Preparing code, executing it and independently reproducing a result are distinct milestones. A release must not describe a proposed or unexecuted experiment as completed.

## AI-assisted research and accountability

AI tools may assist literature screening, code development, testing, documentation and critical review. Their outputs are treated as suggestions or candidate implementations, not as evidence of correctness. Relevant numerical claims should be checked against actual execution or traceable sources. The maintainer reviews and approves the material selected for publication.

## Responsible dissemination

Publish only material cleared for disclosure. Respect licences and data-provider terms, exclude credentials and private information, and distinguish synthetic illustrations from empirical market evidence. No live trading is performed as part of the research project.

Unsuccessful, blocked and inconclusive investigations are reported accurately rather than omitted merely because their outcomes are unfavourable.
