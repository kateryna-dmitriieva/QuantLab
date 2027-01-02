"""Recompute all six core result files without changing the saved results."""
import subprocess
import sys
import tempfile
from pathlib import Path
from discovery_study import HERE

FILES = ['family_results.csv','calibration.csv','selection.csv','resolution.csv','diagnostics.csv','run_manifest.json']
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable,str(HERE/'discovery_study.py'),'--output-dir',tmp],check=True,cwd=HERE)
    for name in FILES:
        if (Path(tmp)/name).read_bytes() != (HERE/'results'/name).read_bytes():
            raise SystemExit(f'Byte mismatch: {name}')
        print(f'PASS byte equality: {name}',flush=True)
subprocess.run([sys.executable,'-m','unittest','-v','test_discovery.py'],check=True,cwd=HERE)
print('PASS: all six core files reproduced and all tests passed.')
