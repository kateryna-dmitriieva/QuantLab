"""Recompute six core files in a temporary directory, compare bytes and run tests."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from power_study import ROOT, PUB004, CORE_FILES, simulate, sha256


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pub004-dir",type=Path,default=PUB004)
    args=parser.parse_args()
    dep=args.pub004_dir.resolve()
    with tempfile.TemporaryDirectory(prefix="pub005_") as tmp:
        target=Path(tmp)
        simulate(target,dep)
        failures=[]
        for name in CORE_FILES:
            expected,actual=ROOT/"results"/name,target/name
            if not expected.exists() or expected.read_bytes()!=actual.read_bytes():
                failures.append(name)
                print(f"MISMATCH {name}: regenerated sha256={sha256(actual)}")
            else:
                print(f"MATCH {name}: {sha256(actual)}")
        print(f"{len(CORE_FILES)-len(failures)}/{len(CORE_FILES)} core files match byte for byte.",flush=True)
        if failures:
            print("Exact reproduction requires the reference Python/NumPy runtime. No file was overwritten.",file=sys.stderr)
            return 1
        env={**os.environ,"PUB005_PUB004_DIR":str(dep)}
        return subprocess.run([sys.executable,"-m","unittest","-v","test_power"],cwd=ROOT,env=env,check=False).returncode


if __name__=="__main__":
    raise SystemExit(main())
