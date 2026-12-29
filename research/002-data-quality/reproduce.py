"""Regenerate in a temporary directory, compare 11 checked-in inputs/results and run tests."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from data_validator import run
from generate_sample import generate

ROOT = Path(__file__).resolve().parent
DATA = ("calendar.json", "clean.csv", "challenge.csv", "manifest.json")
RESULTS = ("clean_summary.json", "clean_key_status.csv", "clean_rejected_records.csv",
           "challenge_summary.json", "challenge_key_status.csv", "challenge_rejected_records.csv",
           "input_integrity.json")


def main() -> None:
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        build = root / "build"
        generate(build / "data")
        run(build / "data", build / "results")
        checked = [Path("data") / n for n in DATA] + [Path("results") / n for n in RESULTS]
        for relative in checked:
            if (ROOT / relative).read_bytes() != (build / relative).read_bytes():
                raise SystemExit(f"Byte mismatch: {relative}")
        print(f"PASS: {len(checked)}/{len(checked)} checked-in fixture/core output files match.", flush=True)
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_validator.py"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
