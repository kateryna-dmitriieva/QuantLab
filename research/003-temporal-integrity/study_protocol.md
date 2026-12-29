# PUB-003 - Predefined temporal-integrity experiment

## Scope and dependencies

This designed synthetic study extends PUB-002. It uses the two published, fictional OHLC fixtures and the existing validator, pinned by SHA-256 and Git blob identifiers. It does not open real market histories, infer provider-specific timestamp conventions, train a model or modify the PUB-002 code.

This protocol specifies the expected results before the experiment is executed. All counts below are design oracles, not empirical market estimates.

## Experiment A: bar timestamp vs availability

Reuse the PUB-002 calendar of two fictional instruments, each with two half-open minute sessions and 120 keys in total. Decisions occur at every scheduled minute start (240 decision keys per fixture). A bar label denotes its opening timestamp; its artificial close becomes available after 60 seconds plus an assumed 30-second delay. That delay is a fixture assumption, not a measured feed property.

Compare:

- **Naive current-labelled features:** use the close at the decision time, and the trailing three expected labels ending at that decision, irrespective of availability. This intentionally faulty construction illustrates look-ahead.
- **Causal strict-slot features:** use the latest scheduled label whose availability is at or before the decision. For this fixture that means two minute labels earlier. Use three consecutive expected labels for the rolling mean. Require every selected slot to be usable according to PUB-002. No backward search, forward-fill or carry across sessions.

A feature has a future-information violation if any of its selected input bars becomes available after the decision. Count feature evaluations, not independent samples. Every missing or rejected slot suppresses the feature; separately count absence of sufficient session history and invalid/unavailable required inputs.

### Hand-derived oracle

| Fixture / feature | Naive present | Naive violations | Causal present | Causal violations |
| --- | ---: | ---: | ---: | ---: |
| Clean, latest close | 240 | 240 | 232 | 0 |
| Clean, 3-bar mean | 232 | 232 | 224 | 0 |
| Challenge, latest close | 224 | 224 | 216 | 0 |
| Challenge, 3-bar mean | 188 | 188 | 180 | 0 |

Derivation: four independent sessions each lose two initial decisions for causal latest-close and four for causal 3-bar mean. PUB-002 rejects 16 expected keys in the challenge, all with a subsequent causal decision inside the session. For three-slot windows, their affected decision ranges overlap; the union removes 44 otherwise-eligible decisions (22 per instrument). The naive 3-bar feature loses two initial decisions per session, plus the same 44 challenge windows.

Check causal prefix invariance at every decision: compare the full-input evaluation with a copy restricted to records whose artificial availability time is no later than that decision. Check both causal features on each of the 240 decision keys for each fixture: 960 comparisons. Naive features should change or disappear under the same restriction whenever present.

## Experiment B: point-in-time revision join

Use the seven deliberately synthetic records in data/revision_events.csv and eleven decisions in data/revision_decisions.csv. Each event has an observation timestamp and a distinct availability timestamp. Do not equate the two.

The naive hindsight join selects the latest observation timestamp at or before decision time and the latest revision regardless of publication time. The causal join filters by both observation time and availability time at or before the decision before selecting the latest observation, then its most recently available revision. Exact duplicate (observation, availability) keys and publication before observation are rejected.

The expected causal values in decision order are: null, 100, 100, 105, 105, 105, 106, 110, 110, 110, 115. The late publication of an older observation at 09:13 does not replace the newer eligible 09:10 observation. At an exact availability tie the record is usable under the declared inclusive convention.

Expected outcome: naive 11/11 values with 8 future-publication violations; causal 10/11 values with 0 violations; causal prefix invariance 11/11. These are row-level counts, not a measured leak probability.

## Experiment C: label availability at a chronological split

A miniature timestamp-only guard places the first evaluation decision at 09:08 UTC. Eight candidate training decisions occur at minute starts 09:00 through 09:07. Their labels hypothetically become available after a 3-minute horizon and 30-second delay. To preserve the frozen training set before evaluation begins, admit training labels only if decision time AND label availability are strictly before 09:08. Expect 5 admitted (09:00 through 09:04), 3 purged (09:05 through 09:07). No target values or model are computed.

## Acceptance and limits

- All expected counts, decision-level revision values and split decisions match their predefined oracles.
- Actual source lineage demonstrates zero future-availability violations in causal constructions; prefix checks pass.
- The input hashes match the five exact PUB-002 dependencies. Tests exercise invalid input contracts, time boundaries, missing slots, revisions and split rules.
- Repeating the core analysis in a fresh directory reproduces its results byte for byte.
- Explicitly distinguish designed synthetic checks from independent external replication, market inference, forecast results and a full production leakage audit. No investment or trading claims.
