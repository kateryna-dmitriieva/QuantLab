# PUB-002: Predefined synthetic experiment protocol

## Purpose

This educational study implements a minimal, fail-closed data quality audit for minute-level OHLC time series. It follows PUB-001's research standards and illustrates general lessons from QuantLab's data validation work, without copying private implementation code, using market archives or resolving historical provider-specific clock conventions.

The protocol and fault oracle were specified before the fixture audit was executed. This is a designed synthetic test, not blinded independent validation and not a market study.

## Inputs and denominator

- Two fictional instruments: SYN_A and SYN_B.
- Two explicitly declared UTC intervals per instrument on 2022-01-03: 09:00–10:00 and 10:15–11:15, half-open [start, end).
- Minute labels are interval starts. Each instrument has 120 expected keys, and the total denominator is 240.
- All intervals are fictional observation schedules; no exchange calendar or historical prices are implied. The planned 15-minute break is outside the expected grid.
- Prices are deterministic, artificial positive decimal values. The six required CSV fields are instrument, timestamp, open, high, low and close.

The control has exactly one valid observation per expected key. The challenge fixture begins with the same control and introduces the following defects (all times UTC).

| Operation | Instrument and key | Expected result |
| --- | --- | --- |
| Remove four rows | A 09:05, A 09:06, B 10:35, B 10:36 | Four missing keys |
| Insert identical copy | A 09:10 | One exact-duplicate key; two quarantined rows |
| Insert conflicting copy with +01:00 offset | B 10:25 | One conflicting-duplicate key; two quarantined rows |
| Invalid high / low / order | A 09:20, A 10:22, B 09:30 | Three OHLC violations |
| Non-finite, zero, blank, nonnumeric price | B 09:42, A 10:18, B 10:40, A 10:48 | Four invalid-price keys |
| Replace timestamp with naive, malformed and off-grid value | A 09:50, B 09:51, B 10:50 | Three rejected records and three additional missing keys |
| Add scheduled-break and exclusive-end rows | A 10:05, B 11:15 | Two outside-session rows |
| Add unknown instrument | SYN_C 09:25 | One unknown-instrument row |
| Swap consecutive in-schedule rows | A 09:15 and 09:16 | One descending timestamp transition; diagnostic only |
| Replace explicit offset, same instant | B 09:12 → 10:12+01:00 | Valid control; no new missing key |

A and B in the table abbreviate SYN_A and SYN_B.

## Independent hand count (acceptance oracle)

| Measure | Clean control | Challenge |
| --- | ---: | ---: |
| Input records | 240 | 241 |
| Expected keys | 240 | 240 |
| Expected keys with ≥1 structurally valid row | 240 | 233 |
| Missing expected keys | 0 | 7 |
| Duplicate expected keys (all members rejected) | 0 | 2 |
| Singleton expected keys with invalid price payload | 0 | 7 |
| Usable expected keys | 240 | 224 |
| Rejected records | 0 | 17 |
| Descending in-session transitions | 0 | 1 |

Expected per-instrument statuses: SYN_A 112 usable, 3 missing, 1 duplicate, 4 invalid; SYN_B 112 usable, 4 missing, 1 duplicate, 3 invalid.

Expected exact challenge reason counts: DUPLICATE_KEY=4; OHLC_ORDER=3; PRICE_NONFINITE=1; PRICE_NONPOSITIVE=1; PRICE_MISSING=1; PRICE_INVALID_FORMAT=1; TIMESTAMP_MISSING_OFFSET=1; TIMESTAMP_INVALID=1; TIMESTAMP_NOT_MINUTE=1; OUTSIDE_SESSION=2; UNKNOWN_INSTRUMENT=1. These count flagged rows, not independent samples. Distinct flags may overlap in other inputs.

## Acceptance criteria

1. The input manifest matches the actual bytes of both CSV files and their calendar.
2. The control is fully usable, with no rejected rows; the challenge matches every oracle count and affected key.
3. No missing key is imputed; no duplicate is silently chosen; invalid or unexpected records are not accepted.
4. Unknown or invalid timestamps are not mapped to an expected key. An explicit offset representing the same UTC instant is normalised correctly.
5. Tests cover relevant edge cases, including malformed schema, hash tampering, boundary conditions, invalid numeric values and duplicate conflicts.
6. Re-running the generator and audit in separate directories reproduces all fixture and core-result bytes. Plot appearance can depend on the plotting environment.
7. Actual execution, limitations and any failures are reported. Do not equate this designed experiment with measured quality of real market data.

## Exclusions

No historical market-data download, provider-licence assertion, price imputation, market hypothesis, backtest, prediction, trading or performance claim. The study does not modify any existing QuantLab research engine, strategy or closed dataset. More advanced temporal causality and leakage controls belong to PUB-003.
