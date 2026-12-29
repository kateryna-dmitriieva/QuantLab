"""Audit explicitly scheduled minute-level OHLC observations. Standard library only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ("instrument", "timestamp", "open", "high", "low", "close")
PRICES = FIELDS[2:]
INPUTS = {"calendar.json", "clean.csv", "challenge.csv"}
STATUSES = ("usable", "missing", "duplicate", "invalid_payload")
MINUTE = timedelta(minutes=1)
UTC = timezone.utc
MAX_EXPECTED_KEYS = 1_000_000  # explicit resource bound for this demonstration
CLOCK = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
AWARE = re.compile(CLOCK + r"(?:Z|[+-][0-9]{2}:[0-9]{2})\Z")
NAIVE = re.compile(CLOCK + r"\Z")
DECIMAL = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")
Key = tuple[str, str]


class InputError(ValueError):
    """The input contract or integrity check failed; no audit may be reported."""


def parse_minute(value: str) -> tuple[str | None, str | None]:
    """Return canonical UTC string or one explicit rejection reason."""
    if NAIVE.fullmatch(value) or value.endswith("-00:00"):
        return None, "TIMESTAMP_MISSING_OFFSET"
    if not AWARE.fullmatch(value):
        return None, "TIMESTAMP_INVALID"
    # datetime.fromisoformat accepts some non-canonical offset fields by
    # normalising them. Reject out-of-range HH/MM explicitly first.
    if value[-1] != "Z" and (int(value[-5:-3]) > 23 or int(value[-2:]) > 59):
        return None, "TIMESTAMP_INVALID"
    try:
        dt = datetime.fromisoformat(value).astimezone(UTC)
    except (ValueError, OverflowError):
        return None, "TIMESTAMP_INVALID"
    if dt.second != 0 or dt.microsecond != 0:
        return None, "TIMESTAMP_NOT_MINUTE"
    return dt.isoformat(timespec="seconds").replace("+00:00", "Z"), None


def expected_grid(calendar: object) -> set[Key]:
    """Expand explicit half-open UTC intervals; reject ambiguous contracts."""
    if not isinstance(calendar, dict):
        raise InputError("Calendar must be an object.")
    if (calendar.get("minute_label") != "interval_start"
            or calendar.get("interval_end") != "exclusive"):
        raise InputError("Unsupported calendar convention.")
    intervals = calendar.get("intervals")
    if not isinstance(intervals, list) or not intervals:
        raise InputError("Calendar must contain nonempty intervals.")
    grid: set[Key] = set()
    for entry in intervals:
        if not isinstance(entry, dict):
            raise InputError("Calendar interval must be an object.")
        instrument = entry.get("instrument")
        start, end = entry.get("start"), entry.get("end")
        if (not isinstance(instrument, str) or not instrument
                or instrument != instrument.strip()
                or not isinstance(start, str) or not isinstance(end, str)):
            raise InputError("Invalid calendar instrument or time fields.")
        # Calendar itself must be explicit canonical UTC, independent of input offsets.
        s, se = parse_minute(start)
        e, ee = parse_minute(end)
        if se or ee or s != start or e != end:
            raise InputError("Calendar boundaries must be canonical UTC minute labels.")
        t, finish = datetime.fromisoformat(s), datetime.fromisoformat(e)
        if t >= finish:
            raise InputError("Calendar interval must have positive length.")
        count = (finish - t) // MINUTE
        if count + len(grid) > MAX_EXPECTED_KEYS:
            raise InputError("Calendar exceeds demonstration grid limit.")
        while t < finish:
            k = (instrument, t.isoformat(timespec="seconds").replace("+00:00", "Z"))
            if k in grid:
                raise InputError("Overlapping calendar intervals duplicate a key.")
            grid.add(k)
            t += MINUTE
    return grid


def price_flags(raw_prices: tuple[str, ...]) -> list[str]:
    """Validate all four values; never coerce malformed prices or impute."""
    numbers: list[Decimal] = []
    flags: list[str] = []
    for value in raw_prices:
        if value == "":
            flags.append("PRICE_MISSING")
            continue
        try:
            number = Decimal(value)
        except InvalidOperation:
            flags.append("PRICE_INVALID_FORMAT")
            continue
        if not number.is_finite():
            flags.append("PRICE_NONFINITE")
        elif not DECIMAL.fullmatch(value):
            flags.append("PRICE_INVALID_FORMAT")
        elif number <= 0:
            flags.append("PRICE_NONPOSITIVE")
        else:
            numbers.append(number)
    if not flags:
        op, hi, lo, cl = numbers
        if hi < lo or hi < max(op, cl) or lo > min(op, cl):
            flags.append("OHLC_ORDER")
    return sorted(set(flags))


@dataclass
class Record:
    number: int
    instrument: str
    raw_timestamp: str
    payload: tuple[str, ...]
    canonical_timestamp: str = ""
    key: Key | None = None
    reasons: list[str] = field(default_factory=list)


@dataclass
class Audit:
    summary: dict
    key_rows: list[dict]
    rejected_rows: list[dict]


def parse_csv(raw: bytes) -> list[list[str]]:
    try:
        reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
        header = next(reader, None)
        if header is None or tuple(header) != FIELDS:
            raise InputError("CSV header must exactly match the specified six fields.")
        return list(reader)
    except (UnicodeDecodeError, csv.Error) as exc:
        raise InputError("Malformed UTF-8 or CSV input.") from exc


def audit(raw: bytes, grid: set[Key]) -> Audit:
    """Audit expected keys and source rows, preserving the distinction."""
    if not grid:
        raise InputError("Expected grid cannot be empty.")
    raw_rows = parse_csv(raw)
    known = {symbol for symbol, _ in grid}
    grouped: dict[Key, list[Record]] = defaultdict(list)
    records: list[Record] = []
    last: dict[str, str] = {}
    descending: Counter[str] = Counter()

    for number, row in enumerate(raw_rows, 1):
        rec = Record(number, row[0] if row else "", row[1] if len(row) > 1 else "", tuple(row[2:]))
        records.append(rec)
        if len(row) != len(FIELDS):
            rec.reasons.append("ROW_WIDTH")
            continue
        if rec.instrument not in known:
            rec.reasons.append("UNKNOWN_INSTRUMENT")
        normalized, flag = parse_minute(rec.raw_timestamp)
        if flag:
            rec.reasons.append(flag)
        else:
            rec.canonical_timestamp = normalized
        if rec.instrument in known and normalized is not None:
            k = rec.instrument, normalized
            if k not in grid:
                rec.reasons.append("OUTSIDE_SESSION")
            else:
                rec.key = k
                grouped[k].append(rec)
                if rec.instrument in last and normalized < last[rec.instrument]:
                    descending[rec.instrument] += 1
                last[rec.instrument] = normalized
        rec.reasons.extend(price_flags(rec.payload))

    key_rows: list[dict] = []
    per_symbol: dict[str, Counter] = defaultdict(Counter)
    statuses: Counter[str] = Counter()
    duplicate_kinds: Counter[str] = Counter()
    excess_rows = 0

    for symbol, timestamp in sorted(grid):
        members = grouped.get((symbol, timestamp), [])
        kind = ""
        if not members:
            status = "missing"
        elif len(members) > 1:
            status = "duplicate"
            # Compare the four payload strings, independently of time offset.
            # Differing text is conservatively considered conflicting.
            kind = ("same_payload_text" if len({r.payload for r in members}) == 1
                    else "conflicting_payload_text")
            duplicate_kinds[kind] += 1
            excess_rows += len(members) - 1
            for record in members:
                record.reasons.append("DUPLICATE_KEY")
        elif members[0].reasons:
            status = "invalid_payload"
        else:
            status = "usable"
        statuses[status] += 1
        per_symbol[symbol][status] += 1
        key_rows.append({
            "instrument": symbol, "timestamp_utc": timestamp, "status": status,
            "observed_records": len(members), "duplicate_kind": kind,
        })

    rejected = []
    reason_counts: Counter[str] = Counter()
    for rec in records:
        if rec.reasons:
            reasons = sorted(set(rec.reasons))
            reason_counts.update(reasons)
            rejected.append({"record_number": rec.number, "instrument": rec.instrument,
                             "timestamp_input": rec.raw_timestamp,
                             "timestamp_utc": rec.canonical_timestamp,
                             "reasons": "|".join(reasons)})

    def measures(counts: Counter) -> dict:
        expected = sum(counts.values())
        return {
            "expected_keys": expected,
            "observed_expected_keys": expected - counts["missing"],
            "usable_keys": counts["usable"],
            "missing_keys": counts["missing"],
            "duplicate_keys": counts["duplicate"],
            "invalid_payload_keys": counts["invalid_payload"],
            "usable_coverage_pct": round(100 * counts["usable"] / expected, 6),
        }

    summary = measures(statuses)
    summary.update({
        "input_records": len(records),
        "rejected_records": len(rejected),
        "duplicate_excess_records": excess_rows,
        "duplicate_key_kinds": {k: duplicate_kinds[k] for k in ("same_payload_text", "conflicting_payload_text")},
        "descending_in_session_transitions": sum(descending.values()),
        "reason_counts": dict(sorted(reason_counts.items())),
        "by_instrument": {
            symbol: {**measures(per_symbol[symbol]), "descending_in_session_transitions": descending[symbol]}
            for symbol in sorted(known)
        },
    })
    # These are implementation invariants, not statistical independence claims.
    if sum(statuses.values()) != len(grid):
        raise RuntimeError("Key accounting invariant failed.")
    if summary["usable_keys"] + summary["rejected_records"] != len(records):
        raise RuntimeError("Record accounting invariant failed.")
    return Audit(summary, key_rows, rejected)


def verified_inputs(directory: Path) -> tuple[dict[str, bytes], dict]:
    """Read each fixed input once; verify size and digest before parsing it."""
    try:
        manifest = json.loads((directory / "manifest.json").read_bytes())
        if not isinstance(manifest, dict) or manifest.get("algorithm") != "SHA-256":
            raise InputError("Expected a SHA-256 manifest.")
        entries = manifest.get("files")
        if not isinstance(entries, dict) or set(entries) != INPUTS:
            raise InputError("Manifest must describe the three exact input paths.")
        inputs = {}
        for name in sorted(INPUTS):
            entry = entries[name]
            if (not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str)
                    or not DIGEST.fullmatch(entry["sha256"])
                    or type(entry.get("bytes")) is not int or entry["bytes"] < 0):
                raise InputError(f"Invalid manifest entry for {name}.")
            raw = (directory / name).read_bytes()
            if len(raw) != entry["bytes"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise InputError(f"Integrity mismatch: {name}")
            inputs[name] = raw
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError("Input or manifest could not be read.") from exc
    return inputs, manifest


def write_json(path: Path, obj: object) -> None:
    path.write_bytes((json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def write_csv(path: Path, rows: list[dict], columns: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(data_dir: Path, output_dir: Path) -> dict:
    inputs, manifest = verified_inputs(data_dir)
    try:
        grid = expected_grid(json.loads(inputs["calendar.json"]))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError("Calendar is not valid UTF-8 JSON.") from exc
    audits = {name: audit(inputs[f"{name}.csv"], grid) for name in ("clean", "challenge")}
    # All inputs have been verified and both audits completed before writing.
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, result in audits.items():
        write_json(output_dir / f"{name}_summary.json", result.summary)
        write_csv(output_dir / f"{name}_key_status.csv", result.key_rows,
                  ("instrument", "timestamp_utc", "status", "observed_records", "duplicate_kind"))
        write_csv(output_dir / f"{name}_rejected_records.csv", result.rejected_rows,
                  ("record_number", "instrument", "timestamp_input", "timestamp_utc", "reasons"))
    write_json(output_dir / "input_integrity.json",
               {"algorithm": "SHA-256", "verified_files": manifest["files"],
                "status": "MATCHED_SUPPLIED_MANIFEST"})
    return {name: result.summary for name, result in audits.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    try:
        results = run(args.data_dir, args.output_dir)
    except InputError as exc:
        parser.exit(2, f"Audit blocked: {exc}\n")
    for name, values in results.items():
        print(f"{name}: {values['usable_keys']}/{values['expected_keys']} usable keys; "
              f"{values['rejected_records']} rejected records; "
              f"{values['usable_coverage_pct']:.2f}% usability")


if __name__ == "__main__":
    main()
