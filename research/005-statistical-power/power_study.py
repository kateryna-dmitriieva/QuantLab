"""PUB-005: synthetic power, calibrated rejection curves and exact mean-test planning."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import platform
import sys
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT/"data/design.json"
DEPENDENCY = ROOT/"data/dependency_manifest.json"
PROTOCOL = ROOT/"study_protocol.md"
PUB004 = ROOT.parent/"004-dependent-observations"
CORE_FILES = (
    "power_curves.csv", "calibration_summary.csv", "mde_summary.csv",
    "oracle_planning.csv", "cell_diagnostics.csv", "run_manifest.json",
)
METHODS = (
    "oracle", "iid_nominal", "hac24_nominal", "iid_calibrated", "hac24_calibrated",
)
NORMAL = NormalDist()


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_dependency(pub004_dir, dependency_path=DEPENDENCY):
    """Only import the exact previously published, digest-pinned Python file."""
    manifest = read_json(dependency_path)
    expected = manifest["files"]
    if set(expected) != {"dependent_study.py", "data/design.json"}:
        raise ValueError("unexpected dependency file list")
    pub004_dir = Path(pub004_dir).resolve()
    for name,digest in expected.items():
        path=pub004_dir/name
        if not path.is_file() or sha256(path)!=digest:
            raise ValueError(f"PUB-004 dependency mismatch: {name}")
    base_design=read_json(pub004_dir/"data/design.json")
    spec=importlib.util.spec_from_file_location("pub004_pinned",pub004_dir/"dependent_study.py")
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod, base_design, manifest


def validate_design(d, base):
    def integer(x):
        return isinstance(x,int) and not isinstance(x,bool)
    if d["study_id"]!="PUB-005" or d["design_version"]!=1:
        raise ValueError("unexpected version")
    if d["dgp"]!=base["dgp"] or d["sample_sizes"]!=base["sample_sizes"]:
        raise ValueError("PUB-004 DGPs and sample sizes must be reused exactly")
    if d["hac_lag"] not in base["hac_lags"] or d["hac_lag"]!=24:
        raise ValueError("unexpected lag")
    for key in ("seed","calibration_stream","evaluation_stream"):
        if not integer(d[key]) or d[key]<0:
            raise ValueError("negative or noninteger seed/stream")
    if d["calibration_stream"]==d["evaluation_stream"]:
        raise ValueError("calibration and evaluation stream collision")
    if d["seed"]==base["seed"]:
        raise ValueError("PUB-005 master seed must differ from PUB-004")
    for key in ("calibration_replicates_per_cell","evaluation_replicates_per_cell","batch_size"):
        if not integer(d[key]) or d[key]<2:
            raise ValueError(f"invalid {key}")
    if d["batch_size"]>min(d["calibration_replicates_per_cell"],d["evaluation_replicates_per_cell"]):
        raise ValueError("invalid batch size")
    if not 0<d["alpha"]<d["target_power"]<1 or d["alpha"]!=base["alpha"]:
        raise ValueError("invalid alpha or target")
    rank=calibration_rank(d["calibration_replicates_per_cell"],d["alpha"])
    if rank>d["calibration_replicates_per_cell"]:
        raise ValueError("rank outside calibration sample")
    g=d["effect_grid"]
    if not all(integer(g[k]) and g[k]>0 for k in ("step_thousandths","max_thousandths")):
        raise ValueError("invalid grid")
    if g["max_thousandths"]%g["step_thousandths"]:
        raise ValueError("effect grid must end on step")
    if not d["oracle_planning_effects"] or any(not math.isfinite(x) or x<=0 for x in d["oracle_planning_effects"]):
        raise ValueError("invalid planning effects")
    for key in ("oracle_and_calibrated_holdout_null_bounds","oracle_variance_ratio_bounds"):
        lo,hi=d[key]
        if not (0<=lo<hi and math.isfinite(hi)):
            raise ValueError(f"invalid bounds: {key}")
    if not 0<d["oracle_max_absolute_power_error"]<1:
        raise ValueError("invalid power tolerance")
    return d


def effect_grid(d):
    g=d["effect_grid"]
    return np.arange(0,g["max_thousandths"]+1,g["step_thousandths"],dtype=np.int64)/1000


def critical(alpha):
    return NORMAL.inv_cdf(1-alpha/2)


def calibration_rank(m, alpha):
    if not isinstance(m,int) or m<1 or not 0<alpha<1:
        raise ValueError("invalid calibration count/alpha")
    return int((Decimal(m+1)*(Decimal(1)-Decimal(str(alpha)))).to_integral_value(rounding=ROUND_CEILING))


def empirical_critical(scores, alpha):
    scores=np.asarray(scores,dtype=float)
    if scores.ndim!=1 or not np.isfinite(scores).all() or np.any(scores<0):
        raise ValueError("invalid calibration scores")
    k=calibration_rank(len(scores),alpha)
    if k>len(scores):
        raise ValueError("insufficient calibration series")
    return float(np.partition(scores,k-1)[k-1])


def exact_power(delta, variance, alpha):
    if not math.isfinite(delta) or not math.isfinite(variance) or variance<=0 or not 0<alpha<1:
        raise ValueError("invalid power parameters")
    l=delta/math.sqrt(variance)
    z=critical(alpha)
    return NORMAL.cdf(-z-l)+NORMAL.cdf(l-z)


def oracle_mde(variance, alpha, target):
    if not (0<alpha<target<1) or not math.isfinite(variance) or variance<=0:
        raise ValueError("invalid MDE parameters")
    lo,hi=0.,1.
    while exact_power(hi,1.,alpha)<target:
        hi*=2
    for _ in range(80):
        mid=(lo+hi)/2
        if exact_power(mid,1.,alpha)>=target:
            hi=mid
        else:
            lo=mid
    return hi*math.sqrt(variance)


def required_n(model, delta, alpha, target, prev):
    if delta<=0 or not math.isfinite(delta) or not 0<alpha<target<1:
        raise ValueError("invalid planning parameters")
    if model["kind"]=="ar1" and not 0<=model["rho"]<1:
        raise ValueError("planning monotonicity only assumed for nonnegative rho")
    def power(n):
        return exact_power(delta,prev.oracle_variance(model,n),alpha)
    if power(1)>=target:
        return 1, power(1), None
    lo,hi=1,2
    while power(hi)<target:
        lo,hi=hi,hi*2
        if hi>1_000_000:
            raise ValueError("planning bound exceeded")
    while hi-lo>1:
        mid=(lo+hi)//2
        if power(mid)>=target:
            hi=mid
        else:
            lo=mid
    return hi,power(hi),power(hi-1)


def scores_summary(prev, d, model, model_index, n, stream, count):
    """Return base means, IID and HAC SE arrays; no cross-stream sharing."""
    rng=prev.rng_for(d["seed"],model_index,n,stream)
    means,iid,hac=[],[],[]
    for start in range(0,count,d["batch_size"]):
        rows=min(d["batch_size"],count-start)
        x=prev.generate(model,n,rows,rng)
        if x.shape!=(rows,n) or not np.isfinite(x).all():
            raise ValueError("invalid synthetic matrix")
        means.append(x.mean(axis=1))
        iid.append(prev.iid_se(x))
        hac.append(prev.hac_se(x,d["hac_lag"]))
    result=tuple(np.concatenate(x) for x in (means,iid,hac))
    if any(v.shape!=(count,) or not np.isfinite(v).all() for v in result) or any(np.any(v<=0) for v in result[1:]):
        raise RuntimeError("invalid score summary")
    return result


def rejection_counts(means, ses, thresholds, effects):
    """Rows are independent base replicates; grid uses shared noise, not new draws."""
    m=np.asarray(means,dtype=float)
    grid=np.asarray(effects,dtype=float)
    if m.ndim!=1 or grid.ndim!=1 or not np.isfinite(m).all() or not np.isfinite(grid).all():
        raise ValueError("invalid mean or effect array")
    shifted=m[:,None]+grid[None,:]
    result={}
    for method in METHODS:
        se=np.asarray(ses[method],dtype=float)
        threshold=thresholds[method]
        if se.shape!=m.shape or not np.all(np.isfinite(se)&(se>0)) or not math.isfinite(threshold) or threshold<=0:
            raise ValueError("invalid SE or critical threshold")
        result[method]=(np.abs(shifted)/se[:,None]>threshold).sum(axis=0)
    return result


def crossing(effects, probabilities, target):
    hits=np.flatnonzero(np.asarray(probabilities)>=target)
    if not len(hits):
        return None,None
    k=int(hits[0])
    return float(effects[k]),k


def fmt(x):
    return "" if x is None else f"{x:.8f}"


def effect(x):
    return "" if x is None else f"{x:.3f}"


def write_csv(path,rows):
    with Path(path).open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_cell(d,model,idx,n,prev):
    alpha,target=d["alpha"],d["target_power"]
    m,r=d["calibration_replicates_per_cell"],d["evaluation_replicates_per_cell"]
    grid=effect_grid(d)
    z=critical(alpha)
    true_v=prev.oracle_variance(model,n)
    true_se=math.sqrt(true_v)
    cm,ci,ch=scores_summary(prev,d,model,idx,n,d["calibration_stream"],m)
    calib_scores={"iid_calibrated":np.abs(cm)/ci,"hac24_calibrated":np.abs(cm)/ch}
    q={key:empirical_critical(val,alpha) for key,val in calib_scores.items()}
    thresholds={"oracle":z,"iid_nominal":z,"hac24_nominal":z,**q}
    em,ei,eh=scores_summary(prev,d,model,idx,n,d["evaluation_stream"],r)
    ses={"oracle":np.full(r,true_se),"iid_nominal":ei,"hac24_nominal":eh,
         "iid_calibrated":ei,"hac24_calibrated":eh}
    counts=rejection_counts(em,ses,thresholds,grid)
    analytical=np.array([exact_power(float(delta),true_v,alpha) for delta in grid])
    max_error=float(np.max(np.abs(counts["oracle"]/r-analytical)))
    variance_ratio=float(em.var(ddof=1)/true_v)
    low,high=d["oracle_and_calibrated_holdout_null_bounds"]
    gate_methods=("oracle","iid_calibrated","hac24_calibrated")
    gate={key:low<=counts[key][0]/r<=high for key in gate_methods}
    cell={"dgp":model["name"],"n":n}
    curve,calibrations,mde=[],[],[]
    for method in METHODS:
        fractions=counts[method]/r
        intervals=[prev.wilson(int(k),r) for k in counts[method]]
        for j,delta in enumerate(grid):
            curve.append({**cell,"method":method,"effect_sd":effect(float(delta)),
                          "replicates":r,"rejections":int(counts[method][j]),"rejection_rate":fmt(float(fractions[j])),
                          "wilson95_low":fmt(intervals[j][0]),"wilson95_high":fmt(intervals[j][1]),
                          "exact_oracle_power":fmt(float(analytical[j])) if method=="oracle" else ""})
        cal=method in q
        k=calibration_rank(m,alpha) if cal else None
        calibrations.append({**cell,"method":method,"critical_threshold":fmt(thresholds[method]),
                             "calibration_replicates":m if cal else 0,
                             "calibration_rank_one_based":k if cal else "",
                             "calibration_exceedances":int((calib_scores[method]>thresholds[method]).sum()) if cal else "",
                             "unconditional_rank_null_rate":fmt((m+1-k)/(m+1)) if cal else "",
                             "holdout_rejections":int(counts[method][0]),"holdout_replicates":r,
                             "holdout_null_rate":fmt(float(fractions[0])),
                             "holdout_wilson95_low":fmt(intervals[0][0]),"holdout_wilson95_high":fmt(intervals[0][1]),
                             "holdout_sanity_gate":"PASS" if gate.get(method) else ("FAIL" if method in gate else "NOT_APPLICABLE")})
        first,j=crossing(grid,fractions,target)
        conservative,_=crossing(grid,[x[0] for x in intervals],target)
        label=("oracle_grid_crossing" if method=="oracle" else
               "conditional_calibrated_grid_crossing" if cal else "nominal_rejection_crossing_not_mde")
        mde.append({**cell,"method":method,"interpretation":label,
                    "crossing_status":"REACHED" if j is not None else "NOT_REACHED",
                    "first_grid_effect":effect(first),
                    "rejection_rate_at_crossing":fmt(float(fractions[j])) if j is not None else "",
                    "preceding_grid_effect":effect(float(grid[j-1])) if j is not None and j>0 else "",
                    "preceding_rejection_rate":fmt(float(fractions[j-1])) if j is not None and j>0 else "",
                    "first_grid_effect_wilson_lower_at_target":effect(conservative),
                    "exact_oracle_mde":fmt(oracle_mde(true_v,alpha,target)) if method=="oracle" else ""})
    var_ok=d["oracle_variance_ratio_bounds"][0]<=variance_ratio<=d["oracle_variance_ratio_bounds"][1]
    power_ok=max_error<=d["oracle_max_absolute_power_error"]
    diagnostic={**cell,"true_mean_variance":fmt(true_v),"effective_sample_size":fmt(1/true_v),
                "oracle_mde":fmt(oracle_mde(true_v,alpha,target)),
                "holdout_empirical_variance":fmt(float(em.var(ddof=1))),
                "empirical_to_true_variance_ratio":fmt(variance_ratio),
                "max_abs_oracle_curve_error":fmt(max_error),
                "oracle_power_gate":"PASS" if power_ok else "FAIL",
                "oracle_variance_gate":"PASS" if var_ok else "FAIL",
                "all_three_holdout_null_gates":"PASS" if all(gate.values()) else "FAIL"}
    return curve,calibrations,mde,diagnostic


def simulate(output_dir, pub004_dir=PUB004, design_path=DESIGN, *, progress=True):
    out=Path(output_dir)
    out.mkdir(parents=True,exist_ok=True)
    prev,base,dep=load_dependency(pub004_dir)
    d=validate_design(read_json(design_path),base)
    r,m=d["evaluation_replicates_per_cell"],d["calibration_replicates_per_cell"]
    curve,calibrations,mde,planning,diagnostics=[],[],[],[],[]
    for idx,model in enumerate(d["dgp"]):
        for n in d["sample_sizes"]:
            a,b,c,e=run_cell(d,model,idx,n,prev)
            curve.extend(a); calibrations.extend(b); mde.extend(c); diagnostics.append(e)
            if progress:
                print(f"Completed {model['name']} n={n}: exact MDE {e['oracle_mde']}; max oracle error {e['max_abs_oracle_curve_error']}",flush=True)
        for delta in d["oracle_planning_effects"]:
            n,p,prior=required_n(model,delta,d["alpha"],d["target_power"],prev)
            planning.append({"dgp":model["name"],"effect_sd":effect(delta),"minimum_n":n,
                             "exact_power_at_n":fmt(p),"exact_power_at_n_minus_1":fmt(prior)})
    cells=len(d["dgp"])*len(d["sample_sizes"])
    if len(curve)!=cells*len(METHODS)*len(effect_grid(d)) or len(calibrations)!=cells*len(METHODS) or len(mde)!=len(calibrations) or len(diagnostics)!=cells:
        raise RuntimeError("missing designed outputs")
    for name,rows in zip(CORE_FILES[:5],(curve,calibrations,mde,planning,diagnostics)):
        write_csv(out/name,rows)
    g=sum(row["holdout_sanity_gate"]=="PASS" for row in calibrations)
    v=sum(row["oracle_variance_gate"]=="PASS" for row in diagnostics)
    p=sum(row["oracle_power_gate"]=="PASS" for row in diagnostics)
    manifest={"study_id":d["study_id"],"python":platform.python_version(),"numpy":np.__version__,
              "design_sha256":sha256(design_path),"protocol_sha256":sha256(PROTOCOL),
              "dependency_manifest_sha256":sha256(DEPENDENCY),"pub004_dependencies":dep["files"],
              "cells":cells,"grid_points":len(effect_grid(d)),"calibration_series":cells*m,
              "evaluation_base_series":cells*r,"total_base_series":cells*(m+r),
              "calibration_scores":cells*m*2,"evaluation_method_decisions":len(curve)*r,
              "holdout_null_gates_passed":g,"oracle_variance_gates_passed":v,"oracle_power_gates_passed":p,
              "all_gates_pass":g==cells*3 and v==p==cells,
              "csv_sha256":{name:sha256(out/name) for name in CORE_FILES[:5]}}
    (out/CORE_FILES[5]).write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    if not manifest["all_gates_pass"]:
        raise RuntimeError("predefined simulation gates failed; all results retained")
    if progress:
        print(json.dumps(manifest,indent=2,sort_keys=True))
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"results")
    parser.add_argument("--pub004-dir",type=Path,default=PUB004)
    parser.add_argument("--design",type=Path,default=DESIGN)
    args=parser.parse_args()
    simulate(args.output_dir,args.pub004_dir,args.design)
