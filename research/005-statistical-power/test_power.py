"""Analytic, dependency integrity, calibration and output tests."""
import copy
import csv
import json
import math
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from statistics import NormalDist

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import power_study as s

PUB004_DIR=Path(os.environ.get("PUB005_PUB004_DIR",str(s.PUB004))).resolve()
PREV,BASE,DEP=s.load_dependency(PUB004_DIR)


class DependencyDesignTests(unittest.TestCase):
    def setUp(self):
        self.d=s.read_json(s.DESIGN)

    def test_exact_dependency(self):
        self.assertEqual(DEP["publication"],"PUB-004")
        self.assertEqual(s.sha256(PUB004_DIR/"dependent_study.py"),DEP["files"]["dependent_study.py"])

    def test_modified_dependency_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for name in DEP["files"]:
                dst=p/name; dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(PUB004_DIR/name,dst)
            with (p/"dependent_study.py").open("a") as f: f.write("\n# tampered")
            with self.assertRaises(ValueError): s.load_dependency(p)

    def test_missing_dependency_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): s.load_dependency(tmp)

    def test_design_matches(self):
        self.assertEqual(s.validate_design(self.d,BASE)["dgp"],BASE["dgp"])
        self.assertEqual(self.d["sample_sizes"],[240,960])

    def test_dgp_mismatch_rejected(self):
        self.d["dgp"][1]["rho"]=.6
        with self.assertRaises(ValueError): s.validate_design(self.d,BASE)

    def test_sample_size_mismatch_rejected(self):
        self.d["sample_sizes"]=[240,480]
        with self.assertRaises(ValueError): s.validate_design(self.d,BASE)

    def test_seed_reuse_rejected(self):
        self.d["seed"]=BASE["seed"]
        with self.assertRaises(ValueError): s.validate_design(self.d,BASE)

    def test_stream_collision_rejected(self):
        self.d["evaluation_stream"]=self.d["calibration_stream"]
        with self.assertRaises(ValueError): s.validate_design(self.d,BASE)

    def test_bad_grid_rejected(self):
        self.d["effect_grid"]["step_thousandths"]=37
        with self.assertRaises(ValueError): s.validate_design(self.d,BASE)

    def test_grid_exact_endpoints(self):
        g=s.effect_grid(self.d)
        self.assertEqual(len(g),27)
        assert_allclose(g[[0,1,-1]],[0,.025,.65])


class CalibrationTests(unittest.TestCase):
    def test_rank_exact(self):
        self.assertEqual(s.calibration_rank(4999,.05),4750)

    def test_rank_small(self):
        self.assertEqual(s.calibration_rank(19,.1),18)

    def test_rank_boundary_strict(self):
        a=np.arange(1,20,dtype=float)
        q=s.empirical_critical(a,.1)
        self.assertEqual(q,18.)
        self.assertEqual(int((a>q).sum()),1)

    def test_rank_ties_conservative(self):
        a=np.ones(19)
        self.assertEqual(s.empirical_critical(a,.1),1)
        self.assertEqual(int((a>1).sum()),0)

    def test_insufficient_calibration_rejected(self):
        with self.assertRaises(ValueError): s.empirical_critical(np.ones(4),.05)

    def test_bad_score_rejected(self):
        for a in [[1,np.nan],[-1,1],[[1,2]]]:
            with self.assertRaises(ValueError): s.empirical_critical(a,.5)

    def test_empirical_rank_unconditional_probability(self):
        m=4999; k=s.calibration_rank(m,.05)
        self.assertAlmostEqual((m+1-k)/(m+1),.05)

    def test_stream_reproducibility_and_separation(self):
        d=s.read_json(s.DESIGN)
        a=PREV.rng_for(d["seed"],1,240,d["calibration_stream"]).standard_normal(30)
        b=PREV.rng_for(d["seed"],1,240,d["evaluation_stream"]).standard_normal(30)
        c=PREV.rng_for(d["seed"],1,240,d["calibration_stream"]).standard_normal(30)
        assert_array_equal(a,c)
        self.assertFalse(np.array_equal(a,b))


class PowerMathTests(unittest.TestCase):
    def test_null_exact_alpha(self):
        for v in [1/240,.01,1.]:
            self.assertAlmostEqual(s.exact_power(0,v,.05),.05)

    def test_symmetric_alternative(self):
        self.assertAlmostEqual(s.exact_power(.2,.01,.05),s.exact_power(-.2,.01,.05))

    def test_both_tails(self):
        z=NormalDist().inv_cdf(.975)
        self.assertAlmostEqual(s.exact_power(z,1,.05),.5+NormalDist().cdf(-2*z))

    def test_monotonic_power(self):
        p=[s.exact_power(x,.01,.05) for x in np.linspace(0,1,20)]
        self.assertTrue(all(b>=a for a,b in zip(p,p[1:])))

    def test_invalid_variance(self):
        with self.assertRaises(ValueError): s.exact_power(.1,0,.05)

    def test_exact_mde_root(self):
        for v in [1/240,.03680555555555556,1/960]:
            m=s.oracle_mde(v,.05,.8)
            self.assertAlmostEqual(s.exact_power(m,v,.05),.8,places=12)
            self.assertLess(s.exact_power(m*.999,v,.05),.8)

    def test_iid_mde_scales_inverse_square_root_n(self):
        self.assertAlmostEqual(s.oracle_mde(1/240,.05,.8)/s.oracle_mde(1/960,.05,.8),2)

    def test_required_n_iid_exact_neighbour(self):
        n,p,prior=s.required_n(BASE["dgp"][0],.1,.05,.8,PREV)
        self.assertGreaterEqual(p,.8)
        self.assertLess(prior,.8)
        self.assertEqual(n,math.ceil((s.oracle_mde(1.,.05,.8)/.1)**2))

    def test_required_n_all_positive_dependence_models(self):
        for model in BASE["dgp"]:
            n,p,prior=s.required_n(model,.2,.05,.8,PREV)
            self.assertGreaterEqual(p,.8)
            self.assertLess(prior,.8)

    def test_required_n_rejects_negative_rho(self):
        with self.assertRaises(ValueError):
            s.required_n({"kind":"ar1","rho":-.3},.2,.05,.8,PREV)

    def test_correlation_oracle_vs_dense(self):
        for m in BASE["dgp"]:
            n=12
            corr=lambda k:(m["rho"]**k if m["kind"]=="ar1" else max(1-k/m["window"],0))
            dense=sum(corr(abs(i-j)) for i in range(n) for j in range(n))/n**2
            self.assertAlmostEqual(PREV.oracle_variance(m,n),dense)


class SimulationTests(unittest.TestCase):
    def test_constant_shift_preserves_se(self):
        x=np.array([[1.,-2.,4.,5.,8.],[2.,5.,3.,-4.,1.]])
        assert_allclose(PREV.iid_se(x+.25),PREV.iid_se(x))
        assert_allclose(PREV.hac_se(x+.25,2),PREV.hac_se(x,2))

    def test_shifted_score_matches_direct_recalculation(self):
        x=np.array([[1.,-2.,4.,5.,8.],[2.,5.,3.,-4.,1.]])
        mu=x.mean(axis=1); shift=.35
        assert_allclose((mu+shift)/PREV.hac_se(x,2),(x+shift).mean(axis=1)/PREV.hac_se(x+shift,2))

    def test_reject_strict_and_two_sided(self):
        means=np.array([-2.,-1.,0.,1.,2.])
        ses={k:np.ones(5) for k in s.METHODS}
        q={k:1. for k in s.METHODS}
        r=s.rejection_counts(means,ses,q,[0,.5])
        for method in s.METHODS: assert_array_equal(r[method],[2,3])

    def test_rejection_bad_standard_error(self):
        ses={k:np.zeros(2) for k in s.METHODS}
        q={k:1. for k in s.METHODS}
        with self.assertRaises(ValueError): s.rejection_counts([1,2],ses,q,[0])

    def test_crossing_first_even_if_nonmonotone(self):
        self.assertEqual(s.crossing([0,.1,.2,.3],[.05,.8,.79,.9],.8),(.1,1))

    def test_crossing_not_reached(self):
        self.assertEqual(s.crossing([0,.1],[.05,.7],.8),(None,None))

    def test_scores_small_batch_reproducible(self):
        d=s.read_json(s.DESIGN)
        d["batch_size"]=3
        a=s.scores_summary(PREV,d,d["dgp"][1],1,240,d["evaluation_stream"],7)
        b=s.scores_summary(PREV,d,d["dgp"][1],1,240,d["evaluation_stream"],7)
        for x,y in zip(a,b):
            self.assertEqual(x.shape,(7,))
            assert_array_equal(x,y)

    def test_small_cell_arithmetic_and_threshold_freeze(self):
        d=s.read_json(s.DESIGN)
        d.update(calibration_replicates_per_cell=99,evaluation_replicates_per_cell=23,batch_size=10)
        d["effect_grid"]={"step_thousandths":50,"max_thousandths":100}
        a,b,c,e=s.run_cell(d,d["dgp"][1],1,240,PREV)
        self.assertEqual(len(a),15); self.assertEqual(len(b),5); self.assertEqual(len(c),5)
        for row in a:
            self.assertAlmostEqual(float(row["rejection_rate"]),int(row["rejections"])/23,places=7)
        d["evaluation_stream"]+=1
        _,b2,_,_=s.run_cell(d,d["dgp"][1],1,240,PREV)
        self.assertEqual([x["critical_threshold"] for x in b],[x["critical_threshold"] for x in b2])


class PublishedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=s.ROOT/"results"
        cls.d=s.read_json(s.DESIGN)
        cls.manifest=s.read_json(cls.root/"run_manifest.json")
        def read(name):
            with (cls.root/name).open(newline="") as f: return list(csv.DictReader(f))
        cls.curves=read("power_curves.csv")
        cls.calibration=read("calibration_summary.csv")
        cls.mde=read("mde_summary.csv")
        cls.planning=read("oracle_planning.csv")
        cls.diagnostics=read("cell_diagnostics.csv")

    def test_complete_grid(self):
        target={(m["name"],str(n),k,s.effect(float(delta))) for m in self.d["dgp"]
                for n in self.d["sample_sizes"] for k in s.METHODS for delta in s.effect_grid(self.d)}
        observed={(r["dgp"],r["n"],r["method"],r["effect_sd"]) for r in self.curves}
        self.assertEqual(observed,target)
        self.assertEqual(len(self.curves),len(observed))

    def test_counts_and_wilson_arithmetic(self):
        for row in self.curves:
            k,n=int(row["rejections"]),int(row["replicates"])
            self.assertEqual(n,self.d["evaluation_replicates_per_cell"])
            self.assertAlmostEqual(float(row["rejection_rate"]),k/n,places=7)
            lo,hi=PREV.wilson(k,n)
            self.assertAlmostEqual(float(row["wilson95_low"]),lo,places=7)
            self.assertAlmostEqual(float(row["wilson95_high"]),hi,places=7)

    def test_holdout_null_reconciles(self):
        lookup={(r["dgp"],r["n"],r["method"]):r for r in self.curves if r["effect_sd"]=="0.000"}
        self.assertEqual(len(self.calibration),len(lookup))
        for row in self.calibration:
            r=lookup[row["dgp"],row["n"],row["method"]]
            self.assertEqual(row["holdout_rejections"],r["rejections"])
            self.assertEqual(row["holdout_null_rate"],r["rejection_rate"])
            if row["method"].endswith("calibrated"):
                self.assertEqual(int(row["calibration_rank_one_based"]),4750)
                self.assertEqual(int(row["calibration_exceedances"]),249)
            if row["method"] in ("oracle","iid_calibrated","hac24_calibrated"):
                self.assertEqual(row["holdout_sanity_gate"],"PASS")

    def test_analytical_curve_matches_formula(self):
        models={m["name"]:m for m in self.d["dgp"]}
        for row in self.curves:
            if row["method"]=="oracle":
                v=PREV.oracle_variance(models[row["dgp"]],int(row["n"]))
                self.assertAlmostEqual(float(row["exact_oracle_power"]),s.exact_power(float(row["effect_sd"]),v,.05),places=7)
            else:
                self.assertEqual(row["exact_oracle_power"],"")

    def test_mde_grid_crossings_recompute(self):
        grouped={}
        for row in self.curves:
            grouped.setdefault((row["dgp"],row["n"],row["method"]),[]).append(row)
        for row in self.mde:
            g=grouped[row["dgp"],row["n"],row["method"]]
            first=next((x for x in g if float(x["rejection_rate"])>=.8),None)
            conservative=next((x for x in g if float(x["wilson95_low"])>=.8),None)
            self.assertEqual(row["first_grid_effect"],first["effect_sd"] if first else "")
            self.assertEqual(row["first_grid_effect_wilson_lower_at_target"],conservative["effect_sd"] if conservative else "")
            if row["method"].endswith("nominal"):
                self.assertEqual(row["interpretation"],"nominal_rejection_crossing_not_mde")

    def test_planning_boundary_recomputed(self):
        models={m["name"]:m for m in self.d["dgp"]}
        for row in self.planning:
            n,delta=int(row["minimum_n"]),float(row["effect_sd"])
            model=models[row["dgp"]]
            self.assertGreaterEqual(s.exact_power(delta,PREV.oracle_variance(model,n),.05),.8)
            self.assertLess(s.exact_power(delta,PREV.oracle_variance(model,n-1),.05),.8)

    def test_diagnostics_and_manifest(self):
        self.assertTrue(self.manifest["all_gates_pass"])
        self.assertEqual(self.manifest["total_base_series"],79992)
        self.assertEqual(self.manifest["evaluation_method_decisions"],5400000)
        self.assertEqual(self.manifest["design_sha256"],s.sha256(s.DESIGN))
        self.assertEqual(self.manifest["protocol_sha256"],s.sha256(s.PROTOCOL))
        self.assertEqual(self.manifest["dependency_manifest_sha256"],s.sha256(s.DEPENDENCY))
        for name,digest in self.manifest["csv_sha256"].items():
            self.assertEqual(s.sha256(self.root/name),digest)
        self.assertEqual(len(self.diagnostics),8)
        for row in self.diagnostics:
            self.assertEqual(row["oracle_power_gate"],row["oracle_variance_gate"])
            self.assertEqual(row["oracle_variance_gate"],row["all_three_holdout_null_gates"])
            self.assertEqual(row["oracle_power_gate"],"PASS")


if __name__=="__main__":
    unittest.main()
