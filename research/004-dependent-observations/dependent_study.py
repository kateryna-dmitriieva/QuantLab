"""PUB-004 synthetic null calibration. No file or network data inputs except design."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT / "data/design.json"
PROTOCOL = ROOT / "study_protocol.md"
CORE_FILES = (
    "calibration_summary.csv", "cell_diagnostics.csv",
    "paired_rejections.csv", "run_manifest.json",
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_design(d):
    def integer(x):
        return isinstance(x, int) and not isinstance(x, bool)

    if d["study_id"] != "PUB-004" or d["design_version"] != 1:
        raise ValueError("unexpected study or design version")
    if not integer(d["seed"]) or d["seed"] < 0:
        raise ValueError("seed must be a nonnegative integer")
    for key in ("replicates_per_cell", "bootstrap_resamples", "batch_size"):
        if not integer(d[key]) or d[key] < 2:
            raise ValueError(f"{key} must be an integer >= 2")
    if d["batch_size"] > d["replicates_per_cell"]:
        raise ValueError("batch size exceeds replicate count")
    if not (0 < d["alpha"] < 1):
        raise ValueError("invalid alpha")
    for key in ("sample_sizes", "hac_lags", "block_lengths"):
        values = d[key]
        if not values or any(not integer(v) or v < 1 for v in values):
            raise ValueError(f"invalid {key}")
        if len(set(values)) != len(values):
            raise ValueError(f"duplicate {key}")
    for n in d["sample_sizes"]:
        if n < 3 or max(d["hac_lags"]) >= n:
            raise ValueError("sample size or HAC lag invalid")
        if any(b <= 1 or b >= n or n % b for b in d["block_lengths"]):
            raise ValueError("block length must divide n and lie strictly between 1 and n")
    names = []
    for model in d["dgp"]:
        names.append(model["name"])
        if model["kind"] == "ar1":
            if not -1 < model["rho"] < 1:
                raise ValueError("nonstationary AR(1)")
        elif model["kind"] == "overlap":
            if not integer(model["window"]) or not 1 <= model["window"] <= min(d["sample_sizes"]):
                raise ValueError("invalid overlap window")
        else:
            raise ValueError("unknown DGP")
    if not names or len(set(names)) != len(names):
        raise ValueError("empty or duplicate DGP names")
    for key in ("oracle_rejection_rate_bounds", "oracle_empirical_variance_ratio_bounds"):
        lo, hi = d[key]
        if not (0 <= lo < hi and math.isfinite(hi)):
            raise ValueError(f"invalid {key}")
    return d


def rng_for(seed, model_index, n, stream):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, model_index, n, stream])))


def ar1_from_innovations(innovations, rho):
    innovations = np.asarray(innovations, dtype=float)
    if innovations.ndim != 2 or innovations.shape[1] < 2 or not np.isfinite(innovations).all():
        raise ValueError("invalid innovation matrix")
    if not -1 < rho < 1:
        raise ValueError("nonstationary AR(1)")
    if rho == 0:
        return innovations.copy()
    x = np.empty_like(innovations)
    x[:, 0] = innovations[:, 0]
    scale = math.sqrt(1 - rho * rho)
    for t in range(1, x.shape[1]):
        x[:, t] = rho * x[:, t-1] + scale * innovations[:, t]
    return x


def overlap_from_innovations(innovations, window):
    innovations = np.asarray(innovations, dtype=float)
    if (innovations.ndim != 2 or not 1 <= window <= innovations.shape[1]
            or not np.isfinite(innovations).all()):
        raise ValueError("invalid innovations/window")
    windows = np.lib.stride_tricks.sliding_window_view(innovations, window, axis=1)
    return windows.sum(axis=-1) / math.sqrt(window)


def generate(model, n, rows, rng):
    if model["kind"] == "ar1":
        return ar1_from_innovations(rng.standard_normal((rows, n)), model["rho"])
    if model["kind"] == "overlap":
        w = model["window"]
        return overlap_from_innovations(rng.standard_normal((rows, n+w-1)), w)
    raise ValueError("unknown DGP")


def population_acf(model, n):
    k = np.arange(n)
    if model["kind"] == "ar1":
        return np.power(float(model["rho"]), k)
    if model["kind"] == "overlap":
        return np.maximum(1 - k / model["window"], 0)
    raise ValueError("unknown DGP")


def oracle_variance(model, n):
    acf = population_acf(model, n)
    k = np.arange(1, n)
    return float((n + 2 * np.sum((n-k) * acf[1:])) / n**2)


def checked_series(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[0] == 0 or x.shape[1] < 2 or not np.isfinite(x).all():
        raise ValueError("expected finite nonempty series matrix")
    return x


def iid_se(x):
    x = checked_series(x)
    se = x.std(axis=1, ddof=1) / math.sqrt(x.shape[1])
    if not np.all(np.isfinite(se) & (se > 0)):
        raise ValueError("invalid iid standard error")
    return se


def bartlett_lrv(x, lag):
    x = checked_series(x)
    n = x.shape[1]
    if not 0 <= lag < n:
        raise ValueError("lag outside [0,n)")
    u = x - x.mean(axis=1, keepdims=True)
    lrv = np.sum(u*u, axis=1) / n
    for k in range(1, lag+1):
        gamma = np.sum(u[:, k:] * u[:, :-k], axis=1) / n
        lrv += 2 * (1-k/(lag+1)) * gamma
    return lrv


def hac_se(x, lag):
    x = checked_series(x)
    v = bartlett_lrv(x, lag) / x.shape[1]
    if not np.all(np.isfinite(v) & (v > 0)):
        raise ValueError("invalid HAC variance")
    return np.sqrt(v)


def circular_block_sums(x, b):
    x = checked_series(x)
    n = x.shape[1]
    if not 1 <= b <= n:
        raise ValueError("invalid block length")
    extended = np.concatenate((x, x[:, :b-1]), axis=1)
    accum = np.concatenate((np.zeros((x.shape[0], 1)), extended.cumsum(axis=1)), axis=1)
    return accum[:, b:] - accum[:, :-b]


def bootstrap_means_from_starts(x, b, starts):
    """x is already centred. starts: (series, resamples, n/b)."""
    x = checked_series(x)
    n = x.shape[1]
    starts = np.asarray(starts)
    if not 1 <= b <= n or n % b:
        raise ValueError("block length must divide series length")
    if (starts.ndim != 3 or starts.shape[0] != x.shape[0] or starts.shape[1] < 2
            or starts.shape[2] != n//b or not np.issubdtype(starts.dtype, np.integer)
            or np.any(starts < 0) or np.any(starts >= n)):
        raise ValueError("invalid bootstrap starts")
    sums = circular_block_sums(x, b)
    return sums[np.arange(x.shape[0])[:, None, None], starts].sum(axis=2) / n


def bootstrap_pvalue(observed, draws):
    observed = np.asarray(observed, dtype=float)
    draws = np.asarray(draws, dtype=float)
    if (draws.ndim != 2 or draws.shape[0] != observed.size or observed.ndim != 1
            or draws.shape[1] < 2 or not np.isfinite(draws).all() or not np.isfinite(observed).all()):
        raise ValueError("invalid observed means or bootstrap draws")
    return (1 + (np.abs(draws) >= np.abs(observed[:, None])).sum(axis=1)) / (1 + draws.shape[1])


def cbb(x, b, resamples, rng, alpha):
    x = checked_series(x)
    n = x.shape[1]
    if not 1 < b < n or n % b or resamples < 2:
        raise ValueError("invalid bootstrap settings")
    m = x.mean(axis=1)
    starts = rng.integers(0, n, size=(x.shape[0], resamples, n//b))
    draws = bootstrap_means_from_starts(x - m[:, None], b, starts)
    p = bootstrap_pvalue(m, draws)
    se = draws.std(axis=1, ddof=1)
    if not np.all(np.isfinite(se) & (se > 0)):
        raise ValueError("invalid bootstrap standard error")
    return p <= alpha, se


def normal_reject(m, se, critical):
    m, se = np.asarray(m), np.asarray(se)
    if not np.all(np.isfinite(m)) or not np.all(np.isfinite(se) & (se > 0)):
        raise ValueError("invalid mean or standard error")
    return np.abs(m)/se > critical


def wilson(k, n, level=0.95):
    if not 0 <= k <= n or n <= 0 or not 0 < level < 1:
        raise ValueError("invalid binomial count/level")
    z = NormalDist().inv_cdf((1+level)/2)
    p = k/n
    den = 1+z*z/n
    centre = (p+z*z/(2*n))/den
    half = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.0, centre-half), min(1.0, centre+half)


def method_names(d):
    return ["iid_normal"] + [f"hac_{lag}" for lag in d["hac_lags"]] + [
        f"cbb_{b}" for b in d["block_lengths"]] + ["oracle"]


def fmt(x):
    return f"{x:.8f}"


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run_cell(d, model, model_index, n):
    r = d["replicates_per_cell"]
    z = NormalDist().inv_cdf(1-d["alpha"]/2)
    methods = method_names(d)
    source_rng = rng_for(d["seed"], model_index, n, 0)
    bootstrap_rngs = {b: rng_for(d["seed"], model_index, n, 100+i)
                      for i, b in enumerate(d["block_lengths"])}
    true_var = oracle_variance(model, n)
    true_se = math.sqrt(true_var)
    all_means = []
    reject_parts = {m: [] for m in methods}
    se_parts = {m: [] for m in methods}

    def append(method, decision, se):
        reject_parts[method].append(np.asarray(decision, dtype=bool))
        se_parts[method].append(np.asarray(se, dtype=float))

    for start in range(0, r, d["batch_size"]):
        rows = min(d["batch_size"], r-start)
        x = generate(model, n, rows, source_rng)
        if x.shape != (rows, n) or not np.isfinite(x).all():
            raise ValueError("invalid generated series")
        m = x.mean(axis=1)
        all_means.append(m)
        se = iid_se(x)
        append("iid_normal", normal_reject(m, se, z), se)
        for lag in d["hac_lags"]:
            se = hac_se(x, lag)
            append(f"hac_{lag}", normal_reject(m, se, z), se)
        for b in d["block_lengths"]:
            decision, se = cbb(x, b, d["bootstrap_resamples"], bootstrap_rngs[b], d["alpha"])
            append(f"cbb_{b}", decision, se)
        se = np.full(rows, true_se)
        append("oracle", normal_reject(m, se, z), se)

    means = np.concatenate(all_means)
    actual_var = float(means.var(ddof=1))
    ratio = actual_var/true_var
    decisions = {m: np.concatenate(reject_parts[m]) for m in methods}
    ses = {m: np.concatenate(se_parts[m]) for m in methods}
    if len(means) != r or any(decisions[m].shape != (r,) or ses[m].shape != (r,)
                             or not np.all(np.isfinite(ses[m]) & (ses[m] > 0)) for m in methods):
        raise RuntimeError("incomplete or invalid replicate results")
    o_rate = float(decisions["oracle"].mean())
    gate_rate = d["oracle_rejection_rate_bounds"][0] <= o_rate <= d["oracle_rejection_rate_bounds"][1]
    gate_var = d["oracle_empirical_variance_ratio_bounds"][0] <= ratio <= d["oracle_empirical_variance_ratio_bounds"][1]
    cell = {"dgp": model["name"], "n": n}
    summary = []
    pairs = []
    baseline = decisions["iid_normal"]
    for method in methods:
        dec = decisions[method]
        k = int(dec.sum())
        lo, hi = wilson(k, r)
        summary.append({**cell, "method": method, "replicates": r, "rejections": k,
                        "rejection_rate": fmt(k/r), "wilson95_low": fmt(lo),
                        "wilson95_high": fmt(hi), "nominal_rate": fmt(d["alpha"]),
                        "mean_estimated_se": fmt(float(ses[method].mean())),
                        "true_se": fmt(true_se),
                        "mean_se_ratio": fmt(float(ses[method].mean())/true_se)})
        if method != "iid_normal":
            both = int((baseline & dec).sum())
            naive_only = int((baseline & ~dec).sum())
            other_only = int((~baseline & dec).sum())
            neither = int((~baseline & ~dec).sum())
            assert both+naive_only+other_only+neither == r
            pairs.append({**cell, "method": method, "both_reject": both,
                          "naive_only": naive_only, "method_only": other_only,
                          "neither_rejects": neither,
                          "method_minus_naive_rate": fmt((other_only-naive_only)/r)})
    diagnostics = {**cell, "replicates": r, "true_mean_variance": fmt(true_var),
                   "empirical_mean_variance": fmt(actual_var),
                   "empirical_to_true_variance": fmt(ratio),
                   "variance_inflation_vs_iid": fmt(n*true_var),
                   "effective_sample_size": fmt(1/true_var),
                   "oracle_rejection_rate": fmt(o_rate),
                   "oracle_rate_gate": "PASS" if gate_rate else "FAIL",
                   "oracle_variance_gate": "PASS" if gate_var else "FAIL"}
    return summary, diagnostics, pairs


def simulate(output_dir, design_path=DESIGN, protocol_path=PROTOCOL, *, progress=True):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    d = validate_design(json.loads(Path(design_path).read_text(encoding="utf-8")))
    summary, diagnostics, paired = [], [], []
    for idx, model in enumerate(d["dgp"]):
        for n in d["sample_sizes"]:
            s, a, p = run_cell(d, model, idx, n)
            summary.extend(s)
            diagnostics.append(a)
            paired.extend(p)
            if progress:
                print(f"Completed {model['name']} n={n}: oracle={a['oracle_rejection_rate']}", flush=True)
    if len(summary) != len(d["dgp"])*len(d["sample_sizes"])*len(method_names(d)):
        raise RuntimeError("incomplete calibration table")
    write_csv(output_dir/CORE_FILES[0], list(summary[0]), summary)
    write_csv(output_dir/CORE_FILES[1], list(diagnostics[0]), diagnostics)
    write_csv(output_dir/CORE_FILES[2], list(paired[0]), paired)
    manifest = {
        "study_id": d["study_id"], "design_sha256": sha256(design_path),
        "protocol_sha256": sha256(protocol_path), "python": platform.python_version(),
        "numpy": np.__version__, "prng": "PCG64 with SeedSequence",
        "cells": len(diagnostics), "series": sum(a["replicates"] for a in diagnostics),
        "method_evaluations": len(method_names(d))*sum(a["replicates"] for a in diagnostics),
        "bootstrap_means": len(d["block_lengths"])*d["bootstrap_resamples"]*sum(a["replicates"] for a in diagnostics),
        "all_oracle_gates_pass": all(a["oracle_rate_gate"] == a["oracle_variance_gate"] == "PASS" for a in diagnostics),
        "core_csv_sha256": {name: sha256(output_dir/name) for name in CORE_FILES[:3]},
    }
    (output_dir/CORE_FILES[3]).write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    if not manifest["all_oracle_gates_pass"]:
        raise RuntimeError("one or more predefined oracle sanity checks failed; outputs retained")
    if progress:
        print(json.dumps(manifest, indent=2, sort_keys=True))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"results")
    parser.add_argument("--design", type=Path, default=DESIGN)
    args = parser.parse_args()
    simulate(args.output_dir, args.design)


if __name__ == "__main__":
    main()
