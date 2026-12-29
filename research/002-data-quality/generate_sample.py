"""Generate deterministic, fictional OHLC fixtures and an integrity manifest."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

FIELDS = ("instrument", "timestamp", "open", "high", "low", "close")
SYMBOLS = ("SYN_A", "SYN_B")
UTC = timezone.utc
DAY = "2022-01-03"
INTERVALS = (("09:00:00", "10:00:00"), ("10:15:00", "11:15:00"))


def stamp(clock: str) -> str:
    return f"{DAY}T{clock}Z"


def calendar() -> dict:
    return {
        "description": "Fictional observation schedule, not an exchange calendar.",
        "minute_label": "interval_start",
        "interval_end": "exclusive",
        "intervals": [
            {"instrument": symbol, "start": stamp(start), "end": stamp(end)}
            for symbol in SYMBOLS for start, end in INTERVALS
        ],
    }


def decimal_price(units: int) -> str:
    return f"{units // 10000}.{units % 10000:04d}"


def clean_rows() -> list[dict[str, str]]:
    rows = []
    for instrument_i, symbol in enumerate(SYMBOLS):
        minute_i = 0
        for start, end in INTERVALS:
            t = datetime.fromisoformat(stamp(start))
            finish = datetime.fromisoformat(stamp(end))
            while t < finish:
                # Integer arithmetic makes the demonstration stable across runs.
                op = 100000 + 2700 * instrument_i + (minute_i * 17) % 991
                cl = op + (minute_i * 11) % 23 - 11
                hi = max(op, cl) + 10 + minute_i % 7
                lo = min(op, cl) - 9 - minute_i % 5
                rows.append(dict(zip(FIELDS, (symbol, t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                               *map(decimal_price, (op, hi, lo, cl))))))
                minute_i += 1
                t += timedelta(minutes=1)
    return rows


def key(symbol: str, clock: str) -> tuple[str, str]:
    return symbol, stamp(clock + ":00")


def challenge_rows(control: list[dict[str, str]]) -> list[dict[str, str]]:
    absent = {key("SYN_A", "09:05"), key("SYN_A", "09:06"),
              key("SYN_B", "10:35"), key("SYN_B", "10:36")}
    rows = []
    for original in control:
        k = original["instrument"], original["timestamp"]
        if k in absent:
            continue
        row = dict(original)
        if k == key("SYN_A", "09:20"):
            row["high"] = "0.0010"
        elif k == key("SYN_A", "10:22"):
            row["low"] = "99.0000"
        elif k == key("SYN_B", "09:30"):
            row["high"], row["low"] = row["low"], row["high"]
        elif k == key("SYN_B", "09:42"):
            row["close"] = "NaN"
        elif k == key("SYN_A", "10:18"):
            row["open"] = "0.0000"
        elif k == key("SYN_B", "10:40"):
            row["close"] = ""
        elif k == key("SYN_A", "10:48"):
            row["high"] = "not-a-price"
        elif k == key("SYN_A", "09:50"):
            row["timestamp"] = f"{DAY}T09:50:00"
        elif k == key("SYN_B", "09:51"):
            row["timestamp"] = "invalid-timestamp"
        elif k == key("SYN_B", "10:50"):
            row["timestamp"] = stamp("10:50:30")
        elif k == key("SYN_B", "09:12"):
            row["timestamp"] = f"{DAY}T10:12:00+01:00"
        rows.append(row)
        if k == key("SYN_A", "09:10"):
            rows.append(dict(row))
        elif k == key("SYN_B", "10:25"):
            conflict = dict(row)
            conflict["timestamp"] = f"{DAY}T11:25:00+01:00"
            # Original prices are positive; changing the high preserves valid OHLC.
            conflict["high"] = "12.0000"
            rows.append(conflict)
    a = next(i for i, row in enumerate(rows)
             if (row["instrument"], row["timestamp"]) == key("SYN_A", "09:15"))
    rows[a], rows[a + 1] = rows[a + 1], rows[a]
    for symbol, clock in (("SYN_A", "10:05"), ("SYN_B", "11:15"), ("SYN_C", "09:25")):
        row = dict(control[0])
        row.update(instrument=symbol, timestamp=stamp(clock + ":00"))
        rows.append(row)
    return rows


def csv_bytes(rows: list[dict[str, str]]) -> bytes:
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode()


def generate(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    control = clean_rows()
    inputs = {
        "calendar.json": json_bytes(calendar()),
        "clean.csv": csv_bytes(control),
        "challenge.csv": csv_bytes(challenge_rows(control)),
    }
    manifest = {"algorithm": "SHA-256", "files": {
        name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in inputs.items()
    }}
    for name, data in inputs.items():
        (directory / name).write_bytes(data)
    (directory / "manifest.json").write_bytes(json_bytes(manifest))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    generate(args.output_dir)
    print(f"Generated fictional fixtures in {args.output_dir}")


if __name__ == "__main__":
    main()
