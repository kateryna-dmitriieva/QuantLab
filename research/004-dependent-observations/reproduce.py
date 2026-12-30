"""Recompute the four core files in a temporary directory, compare bytes, run tests."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from dependent_study import ROOT, CORE_FILES, simulate, sha256


def main():
    with tempfile.TemporaryDirectory(prefix="pub004_") as tmp:
        target = Path(tmp)
        simulate(target)
        mismatches = []
        for name in CORE_FILES:
            expected, actual = ROOT/"results"/name, target/name
            if not expected.exists() or expected.read_bytes() != actual.read_bytes():
                mismatches.append(name)
                print(f"MISMATCH {name}: regenerated sha256={sha256(actual)}")
            else:
                print(f"MATCH {name}: {sha256(actual)}")
        print(f"{len(CORE_FILES)-len(mismatches)}/{len(CORE_FILES)} core files match byte for byte.", flush=True)
        if mismatches:
            print("Exact reproduction requires the reference Python/NumPy runtime. No file was overwritten.", file=sys.stderr)
            return 1
        return subprocess.run([sys.executable,"-m","unittest","-v","test_dependent"], cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
