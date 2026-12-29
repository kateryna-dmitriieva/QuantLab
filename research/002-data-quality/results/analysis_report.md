# PUB-002 — Synthetic data quality audit report

**Result:** Local controlled experiment passed its predefined acceptance criteria.

## 1. Research question and design

How does a known set of time-series data defects affect record counts, coverage and observation usability, and can a conservative validator distinguish these concepts?

The study uses two fictional instruments, SYN_A and SYN_B, with two explicit half-open UTC observation windows per instrument on a fictional 2022-01-03 schedule. Every minute inside those windows is expected; the planned 15-minute break is excluded. The common denominator is 240 instrument–minute keys. Prices are artificial deterministic decimals, not market observations.

The challenge fixture introduces four deleted rows, timestamp-label errors, exact and conflicting duplicate payloads, invalid prices, an ordering anomaly and unexpected records. See the [predefined protocol](../study_protocol.md) for all affected keys and expected counts. The protocol is a hand-counted designed oracle, not a blinded external preregistration.

## 2. Validation rules

1. Verify the SHA-256 and byte length of each declared input against the supplied manifest. Parse the same verified bytes.
2. Require the exact CSV header; malformed CSV/UTF-8 blocks the audit. Malformed record width is rejected without key admission.
3. Accept explicit ISO-style UTC or numeric-offset timestamps only; normalise to UTC minute starts. Reject unknown or missing offsets, malformed dates and non-minute timestamps. The calendar itself requires canonical UTC labels.
4. Use only declared instruments and the explicit expected grid. Report descending time transitions within expected observations per instrument as a diagnostic; do not treat order alone as a price defect.
5. Require every OHLC value to be plain-decimal, finite and strictly positive. For valid individual values require high ≥ max(open, close, low) and low ≤ min(open, close).
6. Group by canonical instrument–minute key. Reject every member of any duplicate group; distinguish identical payload text from differing payload text. Do not select or repair a candidate silently.
7. Classify each expected key exactly once as usable, missing, duplicate or invalid singleton payload. Separately report rejected source records and potentially overlapping reason flags.

Usable coverage (%) = 100 × usable expected keys / total expected keys.

A key is observed when at least one row has the required width, declared instrument, valid explicit minute timestamp and a key inside the calendar. A row can establish presence while its price payload still fails validation.

## 3. Computed results

| Key/record measure | Clean | Challenge |
| --- | ---: | ---: |
| Raw input records | 240 | 241 |
| Expected keys | 240 | 240 |
| Observed expected keys | 240 | 233 |
| Observed coverage | 100.00% | 97.08% |
| Usable expected keys | 240 | 224 |
| Usable coverage | 100.00% | 93.33% |
| Missing expected keys | 0 | 7 |
| Duplicate expected keys | 0 | 2 |
| Invalid singleton payload keys | 0 | 7 |
| Rejected source records | 0 | 17 |
| Descending in-session transitions | 0 | 1 |

The challenge reconciliation is exact:

- 240 expected keys = 224 usable + 7 missing + 2 duplicate + 7 invalid singleton keys.
- 241 input records = 224 accepted + 17 rejected records.
- 17 rejected records = 4 duplicate members + 7 invalid singleton payloads + 3 invalid timestamp records + 3 unexpected records.

The seven missing keys consist of four deliberately deleted rows and three whose expected timestamps could not be admitted. Two duplicate keys have four rejected member rows (two excess records); one has identical payload text and one has conflicting payload text. The unexpected records comprise two outside-session timestamps and one unknown instrument.

The challenge contains **more rows** than the control while providing **fewer usable keys**. Row count alone is therefore an inadequate indicator of coverage in this designed example.

Observed coverage (233/240) also exceeds usable coverage (224/240) by 3.75 percentage points. The difference comes from two duplicate and seven invalid singleton keys.

## 4. Instrument-level reconciliation

| Instrument | Expected | Usable | Missing | Duplicate | Invalid singleton |
| --- | ---: | ---: | ---: | ---: | ---: |
| SYN_A | 120 | 112 | 3 | 1 | 4 |
| SYN_B | 120 | 112 | 4 | 1 | 3 |
| Total | 240 | 224 | 7 | 2 | 7 |

![Computed synthetic quality comparison](../figures/data_quality.png)

## 5. Source-record rejection reasons

| Reason | Flagged rows |
| --- | ---: |
| DUPLICATE_KEY | 4 |
| OHLC_ORDER | 3 |
| OUTSIDE_SESSION | 2 |
| PRICE_INVALID_FORMAT | 1 |
| PRICE_MISSING | 1 |
| PRICE_NONFINITE | 1 |
| PRICE_NONPOSITIVE | 1 |
| TIMESTAMP_INVALID | 1 |
| TIMESTAMP_MISSING_OFFSET | 1 |
| TIMESTAMP_NOT_MINUTE | 1 |
| UNKNOWN_INSTRUMENT | 1 |

The reason flags happen to be disjoint for this main challenge fixture. In general flags may overlap: a separate unit test demonstrates a duplicate with an invalid price, so reason counts must not be blindly summed as distinct records.

## 6. Reproducibility and acceptance evidence

- The three input hashes and byte lengths matched the supplied manifest. The same-length tamper test rejected a modified input before creating a new output directory.
- Both clean and challenge results matched the predefined numerical and instrument-level oracles.
- The tests compared every expected key with its predefined affected-key set, not just aggregate counts.
- **50/50 tests passed** in Python 3.12.16, including timestamp offsets, calendar boundaries, monetary-value parsing, duplicate groups, schema checks, and manifest integrity.
- **11/11 fixture and core-result files reproduced byte for byte** from a separate work directory.
- The plot was generated from the computed summaries using Matplotlib 3.10.8. The image is not part of the cross-environment byte-equivalence claim.

Evidence: [test log](test_log.txt), [reproduction log](reproduction_log.txt), [environment](environment.json), [integrity report](input_integrity.json), [clean summary](clean_summary.json), [challenge summary](challenge_summary.json), [challenge key classifications](challenge_key_status.csv), [challenge rejected records](challenge_rejected_records.csv).

## 7. Interpretation and limits

This is a deterministic demonstration of the behaviour of one validation policy on intentionally constructed faults. The 93.33% figure is not a measured quality rate of any real instrument, data vendor or period.

A matching manifest is not proof of source authenticity, admissible licensing or economic correctness. A jointly altered file and manifest can appear internally consistent; an independently trusted manifest is required for adversarial integrity use.

The expected grid is supplied, not inferred. Real gaps may reflect closed sessions, no trading, vendor outages or a different quote convention, so an explicit verified source calendar and timestamp contract are essential. Numeric offsets are accepted but their historical correctness is not established by parsing. The validator rejects ambiguous inputs rather than guessing a time zone. Different textual representations of equal prices may be classified conservatively as a conflicting duplicate.

A positive coherent OHLC bar can still be wrong. The implementation does not validate instrument tick size, price scale, crossed bid/ask quotes, volume, exchange calendars, provider provenance or consistency across independent feeds. It loads a small fixture into memory; the one-million-key bound is a resource guard, not a performance benchmark. This is not a production ingestion system. Failed input checks create no new output directory, but pre-existing output files are not cleaned; run in a fresh directory to prevent confusing old outputs with a new run.

The checks were designed and run within this project; independent external replication remains outstanding. No statistical market inference, trading or forecast evaluation was performed.

## 8. Next research step

The output makes the distinction between an expected observation, an observed key and a usable observation explicit. PUB-003 can build on this contract by testing feature availability, chronological alignment, leakage and future-information guards. It must not infer the correctness of a historical time convention from this synthetic example.
