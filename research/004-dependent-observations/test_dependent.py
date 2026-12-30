"""Small analytic and deterministic checks; not dependent on desired study findings."""
import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
from statistics import NormalDist

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

import dependent_study as s


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(s.DESIGN.read_text())

    def test_registered_design(self):
        self.assertEqual(len(s.validate_design(self.d)["dgp"]), 4)
        self.assertEqual(len(s.method_names(self.d)), 6)

    def test_duplicate_models(self):
        self.d["dgp"].append(self.d["dgp"][0])
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_rho(self):
        self.d["dgp"][1]["rho"] = 1.0
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_block_length(self):
        self.d["block_lengths"] = [7]
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_lag(self):
        self.d["hac_lags"] = [240]
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_overlap(self):
        self.d["dgp"][-1]["window"] = 0
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_alpha(self):
        self.d["alpha"] = 1
        with self.assertRaises(ValueError):
            s.validate_design(self.d)

    def test_invalid_batch(self):
        self.d["batch_size"] = self.d["replicates_per_cell"]+1
        with self.assertRaises(ValueError):
            s.validate_design(self.d)


class GenerationTests(unittest.TestCase):
    def test_iid_returns_innovations(self):
        z = np.array([[1., 2., -1.]])
        assert_array_equal(s.ar1_from_innovations(z, 0), z)

    def test_ar1_exact_steps_and_stationary_start(self):
        z = np.array([[2., 0., 1.]])
        assert_allclose(s.ar1_from_innovations(z, 0.5), [[2., 1., 0.5+math.sqrt(0.75)]])

    def test_overlap_known_windows(self):
        z = np.array([[1., 2., 3., 4., 5.]])
        assert_allclose(s.overlap_from_innovations(z, 3), [[6/math.sqrt(3), 9/math.sqrt(3), 12/math.sqrt(3)]])

    def test_reject_nonfinite_innovations(self):
        with self.assertRaises(ValueError):
            s.ar1_from_innovations([[1., np.nan]], .5)

    def test_reject_nonstationary(self):
        with self.assertRaises(ValueError):
            s.ar1_from_innovations([[1., 2.]], 1.)

    def test_rng_replay(self):
        a = s.rng_for(12, 1, 240, 2).standard_normal((2, 4))
        b = s.rng_for(12, 1, 240, 2).standard_normal((2, 4))
        assert_array_equal(a, b)

    def test_stream_separation(self):
        a = s.rng_for(12, 1, 240, 0).standard_normal(10)
        for args in [(12, 1, 240, 100), (12, 0, 240, 0), (12, 1, 960, 0)]:
            self.assertFalse(np.array_equal(a, s.rng_for(*args).standard_normal(10)))

    def test_batch_shape(self):
        for model in ({"kind":"ar1","rho":.8}, {"kind":"overlap","window":5}):
            self.assertEqual(s.generate(model, 24, 3, s.rng_for(5,0,24,0)).shape, (3,24))


class OracleTests(unittest.TestCase):
    def test_iid_oracle(self):
        self.assertAlmostEqual(s.oracle_variance({"kind":"ar1","rho":0}, 240), 1/240)

    def test_ar1_dense_covariance(self):
        for rho in [0., .5, .8, -.3]:
            for n in [3, 10, 30]:
                expected = sum(rho**abs(i-j) for i in range(n) for j in range(n))/n**2
                self.assertAlmostEqual(s.oracle_variance({"kind":"ar1","rho":rho}, n), expected)

    def test_overlap_dense_covariance(self):
        for n in [5, 10, 30]:
            expected = sum(max(1-abs(i-j)/5,0) for i in range(n) for j in range(n))/n**2
            self.assertAlmostEqual(s.oracle_variance({"kind":"overlap","window":5}, n), expected)

    def test_overlap_acf(self):
        assert_allclose(s.population_acf({"kind":"overlap","window":5}, 7), [1,.8,.6,.4,.2,0,0])

    def test_exact_oracle_critical_value(self):
        z = NormalDist().inv_cdf(.975)
        self.assertAlmostEqual(2*(1-NormalDist().cdf(z)), .05)
        assert_array_equal(s.normal_reject(np.array([0,2,-2]), np.ones(3), z), [False,True,True])


class EstimationTests(unittest.TestCase):
    def test_iid_known_se(self):
        assert_allclose(s.iid_se([[1,2,3]]), [1/math.sqrt(3)])

    def test_iid_fails_on_constant(self):
        with self.assertRaises(ValueError):
            s.iid_se([[1,1,1]])

    def test_nonfinite_series_rejected(self):
        with self.assertRaises(ValueError):
            s.iid_se([[1,2,np.inf]])

    def test_hac_hand_calculation(self):
        # x demeaned: [-1,0,1], gamma0=2/3, gamma1=0, gamma2=-1/3.
        assert_allclose(s.bartlett_lrv([[1,2,3]], 2), [4/9])
        assert_allclose(s.hac_se([[1,2,3]], 2), [math.sqrt(4/27)])

    def test_hac_lag0(self):
        assert_allclose(s.bartlett_lrv([[1,2,3]], 0), [2/3])

    def test_hac_dense_bartlett_matrix(self):
        x = np.array([[1.,3.,5.,8.,12.], [-1.,5.,8.,-3.,2.]])
        u = x-x.mean(axis=1, keepdims=True)
        for L in [0,1,2,4]:
            weights = np.array([[max(1-abs(i-j)/(L+1), 0) for j in range(5)] for i in range(5)])
            expected = np.array([a @ weights @ a/5 for a in u])
            assert_allclose(s.bartlett_lrv(x,L), expected)

    def test_hac_translation_invariance(self):
        x = np.array([[1.,2.,4.,8.]])
        assert_allclose(s.hac_se(x,2), s.hac_se(x+20,2))

    def test_hac_invalid_lag(self):
        with self.assertRaises(ValueError):
            s.hac_se([[1,2,3]],3)

    def test_hac_fails_on_constant(self):
        with self.assertRaises(ValueError):
            s.hac_se([[1,1,1]],1)

    def test_normal_reject_invalid_variance(self):
        with self.assertRaises(ValueError):
            s.normal_reject([1],[0],1.96)


class BootstrapTests(unittest.TestCase):
    def test_circular_wrap(self):
        assert_allclose(s.circular_block_sums([[1,2,3,4]],3), [[6,9,8,7]])

    def test_bootstrap_exact_starts(self):
        # start [3,0] -> [4,1,1,2]; [1,2] -> [2,3,3,4]
        starts = np.array([[[3,0],[1,2]]])
        assert_allclose(s.bootstrap_means_from_starts([[1,2,3,4]],2,starts), [[2,3]])

    def test_bootstrap_matches_direct_index_expansion(self):
        x = np.array([[1,2,3,4,5,6], [9,-2,7,-4,5,1]], dtype=float)
        starts = s.rng_for(5,0,6,0).integers(0,6,size=(2,10,3))
        expected = [[np.mean([x[i,(t+j)%6] for t in row for j in range(2)])
                     for row in starts[i]] for i in range(2)]
        assert_allclose(s.bootstrap_means_from_starts(x,2,starts),expected)

    def test_circular_starts_balanced_under_centering(self):
        x = np.array([[1,2,9,4,8,5]], dtype=float)
        centered = x-x.mean(axis=1,keepdims=True)
        self.assertAlmostEqual(float(s.circular_block_sums(centered,3).mean()),0)

    def test_bootstrap_p_includes_ties_and_plus_one(self):
        p = s.bootstrap_pvalue([2.,-2.], [[-2,1,2,0], [1,0,0,-1]])
        assert_allclose(p, [3/5,1/5])

    def test_bootstrap_p_rejects_bad_shape(self):
        with self.assertRaises(ValueError):
            s.bootstrap_pvalue([1.,2.], [[1.,2.]])

    def test_bootstrap_rejects_illegal_start(self):
        with self.assertRaises(ValueError):
            s.bootstrap_means_from_starts([[1,2,3,4]],2,np.array([[[4,1],[1,2]]]))

    def test_bootstrap_rejects_nondivisor(self):
        with self.assertRaises(ValueError):
            s.cbb([[1,2,3,4]],3,9,s.rng_for(1,1,4,1),.05)

    def test_bootstrap_reproducibility(self):
        x = np.array([[1.,-3.,4.,-2.,1.,-1.]])
        a = s.cbb(x,2,39,s.rng_for(10,0,6,2),.05)
        b = s.cbb(x,2,39,s.rng_for(10,0,6,2),.05)
        assert_array_equal(a[0], b[0])
        assert_array_equal(a[1], b[1])


class ReportingTests(unittest.TestCase):
    def test_wilson_known_value(self):
        assert_allclose(s.wilson(5,100), [0.02154368,0.11175047], atol=1e-8)

    def test_wilson_edge(self):
        lo,hi = s.wilson(0,100)
        self.assertAlmostEqual(lo,0)
        self.assertGreater(hi,0)
        lo,hi = s.wilson(100,100)
        self.assertLess(lo,1)
        self.assertAlmostEqual(hi,1)

    def test_wilson_rejects_bad_counts(self):
        with self.assertRaises(ValueError):
            s.wilson(11,10)

    def test_small_run_shape_and_pairing(self):
        d = json.loads(s.DESIGN.read_text())
        d["replicates_per_cell"] = 13
        d["batch_size"] = 5
        d["bootstrap_resamples"] = 19
        rows, diag, pairs = s.run_cell(d, d["dgp"][0], 0, 240)
        self.assertEqual(len(rows),6)
        self.assertEqual(len(pairs),5)
        self.assertEqual(diag["replicates"],13)
        by_method = {a["method"]: a["rejections"] for a in rows}
        for p in pairs:
            self.assertEqual(p["both_reject"]+p["naive_only"]+p["method_only"]+p["neither_rejects"],13)
            self.assertEqual(p["both_reject"]+p["naive_only"],by_method["iid_normal"])
            self.assertEqual(p["both_reject"]+p["method_only"],by_method[p["method"]])

    def test_small_simulation_repeatable_and_manifest(self):
        d = json.loads(s.DESIGN.read_text())
        d.update(sample_sizes=[24], hac_lags=[2], block_lengths=[3], dgp=[d["dgp"][0]],
                 replicates_per_cell=11, bootstrap_resamples=19, batch_size=4,
                 oracle_rejection_rate_bounds=[0,1],oracle_empirical_variance_ratio_bounds=[0,1000])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            design = p/"design.json"
            design.write_text(json.dumps(d))
            m = s.simulate(p/"a", design, progress=False)
            s.simulate(p/"b", design, progress=False)
            self.assertEqual(m["series"],11)
            self.assertEqual(m["method_evaluations"],44)
            self.assertEqual(m["bootstrap_means"],209)
            for name in s.CORE_FILES:
                self.assertEqual((p/"a"/name).read_bytes(),(p/"b"/name).read_bytes())
            with (p/"a"/"calibration_summary.csv").open(newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))),4)


class PublishedOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = s.ROOT/"results"
        cls.design = json.loads(s.DESIGN.read_text())
        cls.manifest = json.loads((cls.root/"run_manifest.json").read_text())
        def read(name):
            with (cls.root/name).open(newline="") as f:
                return list(csv.DictReader(f))
        cls.summary = read("calibration_summary.csv")
        cls.diagnostics = read("cell_diagnostics.csv")
        cls.paired = read("paired_rejections.csv")

    def test_published_complete_cells_and_methods(self):
        target = {(m["name"],str(n),method) for m in self.design["dgp"]
                  for n in self.design["sample_sizes"] for method in s.method_names(self.design)}
        observed = {(r["dgp"],r["n"],r["method"]) for r in self.summary}
        self.assertEqual(target, observed)
        self.assertEqual(len(self.summary), len(observed))

    def test_published_counts_rates_and_intervals(self):
        for r in self.summary:
            n,k = int(r["replicates"]),int(r["rejections"])
            self.assertEqual(n, self.design["replicates_per_cell"])
            self.assertAlmostEqual(float(r["rejection_rate"]),k/n,places=7)
            lo,hi = s.wilson(k,n)
            self.assertAlmostEqual(float(r["wilson95_low"]),lo,places=7)
            self.assertAlmostEqual(float(r["wilson95_high"]),hi,places=7)
            self.assertGreater(float(r["mean_estimated_se"]),0)

    def test_published_pairs_reconcile_with_marginals(self):
        counts = {(r["dgp"],r["n"],r["method"]):int(r["rejections"]) for r in self.summary}
        self.assertEqual(len(self.paired),len(self.diagnostics)*(len(s.method_names(self.design))-1))
        for r in self.paired:
            g,n,m = r["dgp"],r["n"],r["method"]
            both,naive,other,neither = [int(r[k]) for k in ("both_reject","naive_only","method_only","neither_rejects")]
            self.assertEqual(both+naive+other+neither,self.design["replicates_per_cell"])
            self.assertEqual(both+naive,counts[g,n,"iid_normal"])
            self.assertEqual(both+other,counts[g,n,m])
            self.assertAlmostEqual(float(r["method_minus_naive_rate"]),(other-naive)/self.design["replicates_per_cell"],places=7)

    def test_published_analytical_diagnostics(self):
        models = {m["name"]:m for m in self.design["dgp"]}
        for r in self.diagnostics:
            n=int(r["n"])
            v=s.oracle_variance(models[r["dgp"]],n)
            self.assertAlmostEqual(float(r["true_mean_variance"]),v,places=7)
            self.assertAlmostEqual(float(r["variance_inflation_vs_iid"]),n*v,places=7)
            self.assertAlmostEqual(float(r["effective_sample_size"]),1/v,places=7)
            self.assertEqual(r["oracle_rate_gate"],"PASS")
            self.assertEqual(r["oracle_variance_gate"],"PASS")

    def test_published_manifest_hashes_and_totals(self):
        m=self.manifest
        self.assertEqual(m["design_sha256"],s.sha256(s.DESIGN))
        self.assertEqual(m["protocol_sha256"],s.sha256(s.PROTOCOL))
        for name,digest in m["core_csv_sha256"].items():
            self.assertEqual(s.sha256(self.root/name),digest)
        self.assertEqual(m["cells"],len(self.diagnostics))
        self.assertEqual(m["series"],sum(int(r["replicates"]) for r in self.diagnostics))
        self.assertEqual(m["method_evaluations"],sum(int(r["replicates"]) for r in self.summary))
        self.assertEqual(m["bootstrap_means"],m["series"]*len(self.design["block_lengths"])*self.design["bootstrap_resamples"])
        self.assertTrue(m["all_oracle_gates_pass"])


if __name__ == "__main__":
    unittest.main()
