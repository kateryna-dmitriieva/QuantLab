"""Public synthetic tests with predefined key and count oracles."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from data_validator import (InputError, audit, expected_grid, parse_minute,
                            price_flags, run, verified_inputs)
from generate_sample import calendar, clean_rows, challenge_rows, csv_bytes, generate

A, B = "SYN_A", "SYN_B"
DAY = "2022-01-03T"


def k(symbol, clock):
    return symbol, DAY + clock + ":00Z"


MISSING = {k(A, "09:05"), k(A, "09:06"), k(A, "09:50"), k(B, "10:35"),
           k(B, "10:36"), k(B, "09:51"), k(B, "10:50")}
DUPLICATE = {k(A, "09:10"), k(B, "10:25")}
INVALID = {k(A, "09:20"), k(A, "10:22"), k(A, "10:18"), k(A, "10:48"),
           k(B, "09:30"), k(B, "09:42"), k(B, "10:40")}
REASONS = {"DUPLICATE_KEY": 4, "OHLC_ORDER": 3, "PRICE_NONFINITE": 1,
           "PRICE_NONPOSITIVE": 1, "PRICE_MISSING": 1, "PRICE_INVALID_FORMAT": 1,
           "TIMESTAMP_MISSING_OFFSET": 1, "TIMESTAMP_INVALID": 1,
           "TIMESTAMP_NOT_MINUTE": 1, "OUTSIDE_SESSION": 2, "UNKNOWN_INSTRUMENT": 1}
HEADER = b"instrument,timestamp,open,high,low,close\n"
SINGLE = b"SYN_A,2022-01-03T09:00:00Z,10.0,11.0,9.0,10.5\n"


def one_calendar():
    return {"minute_label": "interval_start", "interval_end": "exclusive",
            "intervals": [{"instrument": A, "start": DAY + "09:00:00Z", "end": DAY + "09:03:00Z"}]}


class ClockTests(unittest.TestCase):
    def test_utc(self):
        self.assertEqual(parse_minute(DAY + "09:00:00Z"), (DAY + "09:00:00Z", None))

    def test_positive_offset(self):
        self.assertEqual(parse_minute(DAY + "10:00:00+01:00"), (DAY + "09:00:00Z", None))

    def test_negative_offset_date_boundary(self):
        self.assertEqual(parse_minute("2022-01-02T23:00:00-02:00"), (DAY + "01:00:00Z", None))

    def test_naive(self):
        self.assertEqual(parse_minute(DAY + "09:00:00")[1], "TIMESTAMP_MISSING_OFFSET")

    def test_unknown_offset(self):
        self.assertEqual(parse_minute(DAY + "09:00:00-00:00")[1], "TIMESTAMP_MISSING_OFFSET")

    def test_malformed(self):
        self.assertEqual(parse_minute("not-a-date")[1], "TIMESTAMP_INVALID")

    def test_impossible_date(self):
        self.assertEqual(parse_minute("2022-02-30T09:00:00Z")[1], "TIMESTAMP_INVALID")

    def test_invalid_offset_minutes(self):
        self.assertEqual(parse_minute(DAY + "09:00:00+01:60")[1], "TIMESTAMP_INVALID")

    def test_invalid_offset_hours(self):
        self.assertEqual(parse_minute(DAY + "09:00:00+24:00")[1], "TIMESTAMP_INVALID")

    def test_off_grid_seconds(self):
        self.assertEqual(parse_minute(DAY + "09:00:30Z")[1], "TIMESTAMP_NOT_MINUTE")

    def test_fractional_seconds_out_of_contract(self):
        self.assertEqual(parse_minute(DAY + "09:00:00.001Z")[1], "TIMESTAMP_INVALID")


class CalendarTests(unittest.TestCase):
    def test_half_open(self):
        grid = expected_grid(one_calendar())
        self.assertEqual(grid, {k(A, "09:00"), k(A, "09:01"), k(A, "09:02")})

    def test_planned_break_and_endpoint(self):
        grid = expected_grid(calendar())
        self.assertEqual(len(grid), 240)
        self.assertNotIn(k(A, "10:00"), grid)
        self.assertNotIn(k(A, "10:05"), grid)
        self.assertIn(k(A, "10:15"), grid)
        self.assertNotIn(k(B, "11:15"), grid)

    def test_overlap_rejected(self):
        c = one_calendar()
        c["intervals"].append(dict(c["intervals"][0]))
        with self.assertRaises(InputError):
            expected_grid(c)

    def test_empty_rejected(self):
        c = one_calendar()
        c["intervals"] = []
        with self.assertRaises(InputError):
            expected_grid(c)

    def test_reversed_rejected(self):
        c = one_calendar()
        c["intervals"][0]["end"] = DAY + "08:59:00Z"
        with self.assertRaises(InputError):
            expected_grid(c)

    def test_noncanonical_rejected(self):
        c = one_calendar()
        c["intervals"][0]["start"] = DAY + "09:00:00+00:00"
        with self.assertRaises(InputError):
            expected_grid(c)

    def test_zero_length_rejected(self):
        c = one_calendar()
        c["intervals"][0]["end"] = c["intervals"][0]["start"]
        with self.assertRaises(InputError):
            expected_grid(c)

    def test_contract_convention_checked(self):
        c = one_calendar()
        c["interval_end"] = "inclusive"
        with self.assertRaises(InputError):
            expected_grid(c)


class PriceTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(price_flags(("10", "11", "9", "10.5")), [])

    def test_flat_valid(self):
        self.assertEqual(price_flags(("10", "10", "10", "10")), [])

    def test_high_below_close(self):
        self.assertEqual(price_flags(("10", "10", "9", "10.5")), ["OHLC_ORDER"])

    def test_low_above_open(self):
        self.assertEqual(price_flags(("10", "12", "10.2", "11")), ["OHLC_ORDER"])

    def test_nonfinite(self):
        for value in ("NaN", "sNaN", "Infinity", "-Infinity"):
            with self.subTest(value=value):
                self.assertEqual(price_flags((value, "11", "9", "10")), ["PRICE_NONFINITE"])

    def test_nonpositive(self):
        for value in ("0", "-1", "-0.00"):
            with self.subTest(value=value):
                self.assertEqual(price_flags((value, "11", "9", "10")), ["PRICE_NONPOSITIVE"])

    def test_blank(self):
        self.assertEqual(price_flags(("10", "11", "9", "")), ["PRICE_MISSING"])

    def test_bad_numeric(self):
        for value in ("bad", "1_0", "1e1", " 10"):
            with self.subTest(value=value):
                self.assertEqual(price_flags((value, "11", "9", "10")), ["PRICE_INVALID_FORMAT"])

    def test_multiple_numeric_flags(self):
        self.assertEqual(price_flags(("NaN", "bad", "0", "")),
                         ["PRICE_INVALID_FORMAT", "PRICE_MISSING", "PRICE_NONFINITE", "PRICE_NONPOSITIVE"])


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.grid = expected_grid(calendar())
        self.clean = audit(csv_bytes(clean_rows()), self.grid)
        self.challenge = audit(csv_bytes(challenge_rows(clean_rows())), self.grid)

    def test_clean_oracle(self):
        s = self.clean.summary
        for field, value in {"input_records": 240, "expected_keys": 240,
                             "observed_expected_keys": 240, "usable_keys": 240,
                             "missing_keys": 0, "duplicate_keys": 0, "invalid_payload_keys": 0,
                             "rejected_records": 0, "descending_in_session_transitions": 0}.items():
            self.assertEqual(s[field], value, field)
        self.assertEqual(s["usable_coverage_pct"], 100)
        self.assertEqual(self.clean.rejected_rows, [])

    def test_challenge_counts(self):
        s = self.challenge.summary
        for field, value in {"input_records": 241, "expected_keys": 240,
                             "observed_expected_keys": 233, "usable_keys": 224,
                             "missing_keys": 7, "duplicate_keys": 2, "invalid_payload_keys": 7,
                             "rejected_records": 17, "descending_in_session_transitions": 1,
                             "duplicate_excess_records": 2}.items():
            self.assertEqual(s[field], value, field)
        self.assertAlmostEqual(s["usable_coverage_pct"], 100 * 224 / 240, places=5)

    def test_every_affected_key(self):
        status = {(x["instrument"], x["timestamp_utc"]): x["status"] for x in self.challenge.key_rows}
        self.assertEqual({key for key, s in status.items() if s == "missing"}, MISSING)
        self.assertEqual({key for key, s in status.items() if s == "duplicate"}, DUPLICATE)
        self.assertEqual({key for key, s in status.items() if s == "invalid_payload"}, INVALID)
        self.assertEqual({key for key, s in status.items() if s == "usable"},
                         self.grid - MISSING - DUPLICATE - INVALID)

    def test_reason_oracle(self):
        self.assertEqual(self.challenge.summary["reason_counts"], REASONS)

    def test_duplicate_classification(self):
        self.assertEqual(self.challenge.summary["duplicate_key_kinds"],
                         {"same_payload_text": 1, "conflicting_payload_text": 1})
        rows = [r for r in self.challenge.rejected_rows if "DUPLICATE_KEY" in r["reasons"]]
        self.assertEqual(len(rows), 4)
        self.assertEqual({(r["instrument"], r["timestamp_utc"]) for r in rows}, DUPLICATE)

    def test_per_instrument_oracle(self):
        for symbol, values in ((A, (112, 3, 1, 4, 1)), (B, (112, 4, 1, 3, 0))):
            row = self.challenge.summary["by_instrument"][symbol]
            self.assertEqual(row["expected_keys"], 120)
            self.assertEqual(tuple(row[f] for f in ("usable_keys", "missing_keys", "duplicate_keys",
                                                   "invalid_payload_keys", "descending_in_session_transitions")), values)

    def test_normalised_offset_control(self):
        row = next(r for r in self.challenge.key_rows
                   if (r["instrument"], r["timestamp_utc"]) == k(B, "09:12"))
        self.assertEqual(row["status"], "usable")
        self.assertEqual(row["observed_records"], 1)

    def test_no_fill_no_silent_dedup(self):
        for row in self.challenge.key_rows:
            if row["status"] == "missing":
                self.assertEqual(row["observed_records"], 0)
            elif row["status"] == "duplicate":
                self.assertEqual(row["observed_records"], 2)

    def test_bad_header(self):
        with self.assertRaises(InputError):
            audit(b"ticker,timestamp,open,high,low,close\n", self.grid)

    def test_bad_csv(self):
        with self.assertRaises(InputError):
            audit(HEADER + b'"unclosed\n', self.grid)

    def test_bad_utf8(self):
        with self.assertRaises(InputError):
            audit(HEADER + b"\xff", self.grid)

    def test_bad_width(self):
        result = audit(HEADER + b"SYN_A,2022-01-03T09:00:00Z,10\n", expected_grid(one_calendar()))
        self.assertEqual(result.summary["reason_counts"], {"ROW_WIDTH": 1})
        self.assertEqual(result.summary["missing_keys"], 3)

    def test_empty_rows(self):
        result = audit(HEADER, expected_grid(one_calendar()))
        self.assertEqual(result.summary["missing_keys"], 3)
        self.assertEqual(result.summary["input_records"], 0)
        self.assertEqual(result.summary["usable_keys"], 0)

    def test_same_payload_different_offset(self):
        data = HEADER + SINGLE + SINGLE.replace(b"09:00:00Z", b"10:00:00+01:00")
        result = audit(data, expected_grid(one_calendar()))
        self.assertEqual(result.summary["duplicate_keys"], 1)
        self.assertEqual(result.summary["duplicate_key_kinds"]["same_payload_text"], 1)
        self.assertEqual(result.summary["rejected_records"], 2)

    def test_invalid_payload_duplicate_with_overlapping_reasons(self):
        data = HEADER + SINGLE + SINGLE.replace(b",10.5", b",NaN")
        result = audit(data, expected_grid(one_calendar()))
        self.assertEqual(result.summary["duplicate_keys"], 1)
        self.assertEqual(result.summary["reason_counts"], {"DUPLICATE_KEY": 2, "PRICE_NONFINITE": 1})
        self.assertEqual(result.summary["rejected_records"], 2)

    def test_order_diagnostic_not_rejection(self):
        data = HEADER + SINGLE.replace(b"09:00:00", b"09:01:00") + SINGLE
        result = audit(data, expected_grid(one_calendar()))
        self.assertEqual(result.summary["usable_keys"], 2)
        self.assertEqual(result.summary["descending_in_session_transitions"], 1)
        self.assertEqual(result.summary["rejected_records"], 0)

    def test_outside_expected_end(self):
        result = audit(HEADER + SINGLE.replace(b"09:00:00", b"09:03:00"), expected_grid(one_calendar()))
        self.assertEqual(result.summary["missing_keys"], 3)
        self.assertEqual(result.summary["reason_counts"], {"OUTSIDE_SESSION": 1})


class IntegrityTests(unittest.TestCase):
    def test_manifest_and_bad_market_quality_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate(p / "data")
            data, manifest = verified_inputs(p / "data")
            self.assertEqual(set(data), {"calendar.json", "clean.csv", "challenge.csv"})
            self.assertEqual(hashlib.sha256(data["challenge.csv"]).hexdigest(),
                             manifest["files"]["challenge.csv"]["sha256"])
            self.assertEqual(run(p / "data", p / "results")["challenge"]["rejected_records"], 17)

    def test_same_length_tamper_blocks_before_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate(p / "data")
            f = p / "data" / "challenge.csv"
            raw = f.read_bytes()
            f.write_bytes(raw.replace(b"not-a-price", b"bad-a-price", 1))
            self.assertEqual(len(raw), len(f.read_bytes()))
            with self.assertRaisesRegex(InputError, "Integrity mismatch"):
                run(p / "data", p / "results")
            self.assertFalse((p / "results").exists())

    def test_wrong_manifest_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate(p)
            f = p / "manifest.json"
            m = json.loads(f.read_text())
            m["files"]["../unexpected.csv"] = m["files"].pop("clean.csv")
            f.write_text(json.dumps(m))
            with self.assertRaisesRegex(InputError, "three exact input paths"):
                verified_inputs(p)

    def test_missing_data_file_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            generate(p)
            (p / "clean.csv").unlink()
            with self.assertRaises(InputError):
                verified_inputs(p)

    def test_byte_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a", Path(tmp) / "b"
            for p in (a, b):
                generate(p / "data")
                run(p / "data", p / "results")
            af = {str(f.relative_to(a)): f.read_bytes() for f in a.rglob("*") if f.is_file()}
            bf = {str(f.relative_to(b)): f.read_bytes() for f in b.rglob("*") if f.is_file()}
            self.assertEqual(af, bf)
            self.assertEqual(len(af), 11)


if __name__ == "__main__":
    unittest.main(verbosity=2)
