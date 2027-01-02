"""Public synthetic family-level discovery experiment; no market inputs."""
import argparse
import csv
import hashlib
import itertools
import json
import math
import platform
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np

HERE = Path(__file__).resolve().parent
NORMAL = NormalDist()


def read_design():
    for line in (HERE / 'data/protocol_before_run.sha256').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Protocol integrity failure: {name}')
    return json.loads((HERE / 'data/design.json').read_text())


def mean_variance(n, rho):
    if n < 1 or not 0 <= rho < 1:
        raise ValueError('Require positive n and 0 <= rho < 1')
    k = np.arange(1, n)
    return float((n + 2 * np.sum((n-k)*rho**k))/n**2)


def scores(rng, rows, m, c):
    if not 0 <= c < 1 or rows < 1 or m < 1:
        raise ValueError('Invalid score design')
    return np.sqrt(c)*rng.standard_normal((rows, 1)) + np.sqrt(1-c)*rng.standard_normal((rows, m))


def critical(alpha):
    return NORMAL.inv_cdf(1-alpha/2)


def max_threshold(cal, alpha):
    rank = math.ceil((len(cal)+1)*(1-alpha))
    if not 1 <= rank <= len(cal):
        raise ValueError('Calibration rank not attainable')
    return float(np.sort(np.max(np.abs(cal), axis=1))[rank-1]), rank


def decisions(dev, hold, alpha, tmax):
    if dev.ndim != 2 or dev.shape != hold.shape or not np.isfinite(dev).all() or not np.isfinite(hold).all():
        raise ValueError('Aligned finite score matrices required')
    m = dev.shape[1]
    absolute = np.abs(dev)
    order = np.argsort(-absolute, axis=1, kind='stable')
    sorted_abs = np.take_along_axis(absolute, order, axis=1)
    step = np.logical_and.accumulate(sorted_abs > np.array([critical(alpha/(m-i)) for i in range(m)]), axis=1)
    holm = np.zeros_like(step)
    np.put_along_axis(holm, order, step, axis=1)
    winner = order[:, 0]
    row = np.arange(len(dev))
    first = dev[row, winner]
    second = hold[row, winner]
    confirm = (np.abs(first) > critical(alpha)) & (np.abs(second) > critical(alpha)) & (np.sign(first) == np.sign(second))
    selected = np.zeros_like(holm)
    selected[row, winner] = confirm
    return {'unadjusted': absolute > critical(alpha),
            'bonferroni': absolute > critical(alpha/m),
            'holm': holm,
            'maxT': absolute > tmax,
            'selected_holdout': selected}, winner


def wilson(k, n):
    z = critical(.05)
    p = k/n
    denom = 1+z*z/n
    mid = (p+z*z/(2*n))/denom
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/denom
    return max(0., mid-half), min(1., mid+half)


def metric(mask, shift):
    false = mask.copy()
    if shift != 0:
        false[:, 0] = False
    n = len(mask)
    out = {'replications': n, 'mean_false_rejections': float(false.sum()/n)}
    for label, indicator in [('any',mask.any(axis=1)), ('false_any',false.any(axis=1)), ('true',mask[:,0] if shift else None)]:
        k = int(indicator.sum()) if indicator is not None else None
        lo, hi = wilson(k, n) if k is not None else ('','')
        out.update({label+'_count': k if k is not None else '', label+'_rate': k/n if k is not None else '',
                    label+'_lower':lo, label+'_upper':hi})
    return out


def resolution(m, b, alpha):
    a = Fraction(str(alpha))
    need = math.ceil(Fraction(m)/a)-1
    floor = Fraction(m,b+1)
    return dict(family=m,draws=b,minimum_p=1/(b+1),minimum_adjusted_p=min(1.,float(floor)),
                minimum_draws=need,holm_first_step_possible=floor<=a)


def write_csv(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(output):
    d=read_design()
    output.mkdir(parents=True,exist_ok=True)
    m,a,B,R=d['candidates'],d['alpha'],d['calibration_replications'],d['evaluation_replications']
    cells=list(itertools.product(d['sample_sizes'],d['serial_rhos'],d['cross_correlations']))
    rows=[]; calrows=[]; winners=[]; gates=[]
    for (n,rho,c),cellseed in zip(cells,np.random.SeedSequence(d['seed']).spawn(len(cells))):
        rngs=[np.random.default_rng(s) for s in cellseed.spawn(3)]
        cal,dev,hold=[scores(rng,size,m,c) for rng,size in zip(rngs,[B,R,R])]
        v=mean_variance(n,rho)
        t,rank=max_threshold(cal,a)
        key=dict(n=n,rho=rho,c=c)
        calrows.append(dict(**key,mean_variance=v,critical_maxT=t,rank=rank,calibration_replications=B,
                            expected_unconditional_size=(B+1-rank)/(B+1),iid_scan_benchmark=1-(1-a)**m if c==0 else ''))
        def gate(name,passed,shift=''):
            gates.append(dict(**key,shift=shift,gate=name,passed=bool(passed)))
        gate('finite_and_shape',all(x.shape==(length,m) and np.isfinite(x).all() for x,length in zip([cal,dev,hold],[B,R,R])))
        for shift in d['mean_shifts']:
            x,y=dev.copy(),hold.copy()
            x[:,0]+=shift/math.sqrt(v); y[:,0]+=shift/math.sqrt(v)
            masks,winner=decisions(x,y,a,t)
            winners.append(dict(**key,shift=shift,replications=R,nominal_development_screen_count=int(masks['unadjusted'].any(axis=1).sum()),
                                true_winner_count=int((winner==0).sum()) if shift else '',
                                true_winner_rate=float((winner==0).mean()) if shift else ''))
            gate('evaluation_shape',all(z.shape==(R,m) for z in masks.values()),shift)
            gate('holm_contains_bonferroni',not np.any(masks['bonferroni'] & ~masks['holm']),shift)
            gate('holm_same_any',np.array_equal(masks['bonferroni'].any(axis=1),masks['holm'].any(axis=1)),shift)
            for method,mask in masks.items():
                result=metric(mask,shift)
                rows.append(dict(**key,shift=shift,method=method,**result))
                if shift==0:
                    rate=result['false_any_rate']
                    if method=='unadjusted' and c==0:
                        gate('iid_scan_benchmark',abs(rate-(1-(1-a)**m))<=.025,shift)
                    if method in ('bonferroni','holm'):
                        gate(method+'_null_size',rate<=.075,shift)
                    if method=='maxT':
                        gate('maxT_null_size',.025<=rate<=.075,shift)
                    if method=='selected_holdout':
                        gate('holdout_null_size',rate<=.045,shift)
    res=[resolution(x['family'],x['draws'],a) for x in d['resolution_examples']]
    for name,value in [('family_results.csv',rows),('calibration.csv',calrows),('selection.csv',winners),('resolution.csv',res),('diagnostics.csv',gates)]:
        write_csv(output/name,value)
    manifest=dict(python=platform.python_version(),numpy=np.__version__,design_sha256=hashlib.sha256((HERE/'data/design.json').read_bytes()).hexdigest(),
                  cells=len(cells),base_score_vectors=len(cells)*(B+2*R),method_rows=len(rows),method_decisions=len(rows)*R,
                  gates_passed=sum(x['passed'] for x in gates),gates_total=len(gates),
                  file_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(output.glob('*.csv')) if p.name in ['family_results.csv','calibration.csv','selection.csv','resolution.csv','diagnostics.csv']})
    (output/'run_manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps(manifest,indent=2))
    if not all(x['passed'] for x in gates):
        raise RuntimeError('Predeclared diagnostic gate failed')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path,required=True)
    run(parser.parse_args().output_dir)
