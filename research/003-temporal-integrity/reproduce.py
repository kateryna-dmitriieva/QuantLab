"""Reproduce the exact four core outputs and run the synthetic tests."""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from temporal_study import HERE, run

FILES=("summary.json","bar_decisions.csv","revision_join.csv","split_guard.csv")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pub002-dir",type=Path,default=HERE.parent/"002-data-quality")
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        result=Path(work)/"results"
        run(args.pub002_dir,result)
        for name in FILES:
            if (HERE/"results"/name).read_bytes()!=(result/name).read_bytes():
                raise SystemExit(f"Byte mismatch: {name}")
        print(f"PASS: {len(FILES)}/{len(FILES)} checked-in core results match.",flush=True)
    env=dict(os.environ,PUB003_PUB002_DIR=str(args.pub002_dir.resolve()))
    subprocess.run([sys.executable,"-m","unittest","-v","test_temporal.py"],cwd=HERE,env=env,check=True)


if __name__=="__main__":
    main()
