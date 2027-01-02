import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from discovery_study import (HERE, critical, decisions, max_threshold, mean_variance,
                             metric, read_design, resolution, scores, wilson, run)


class DiscoveryTests(unittest.TestCase):
    def test_design(self):
        d=read_design()
        self.assertEqual(d['candidates'],64)
        self.assertEqual(d['calibration_replications'],4999)

    def test_iid_variance(self):
        self.assertAlmostEqual(mean_variance(240,0),1/240)

    def test_ar_variance(self):
        for n in (1,2,7,30):
            for rho in (0,.5,.8):
                matrix=rho**np.abs(np.arange(n)[:,None]-np.arange(n))
                self.assertAlmostEqual(mean_variance(n,rho),matrix.mean())

    def test_ar_inflation(self):
        self.assertGreater(mean_variance(240,.8),mean_variance(240,0))

    def test_variance_bad(self):
        for n,rho in [(0,.5),(5,1),(5,-.5)]:
            with self.assertRaises(ValueError): mean_variance(n,rho)

    def test_scores_covariance(self):
        x=scores(np.random.default_rng(42),40000,4,.6)
        np.testing.assert_allclose(x.mean(axis=0),0,atol=.025)
        np.testing.assert_allclose(np.cov(x,rowvar=False),.4*np.eye(4)+.6,atol=.025)

    def test_scores_reproducibility(self):
        np.testing.assert_array_equal(scores(np.random.default_rng(5),20,4,.6),scores(np.random.default_rng(5),20,4,.6))

    def test_independent_streams(self):
        a,b=np.random.SeedSequence(8).spawn(2)
        self.assertFalse(np.array_equal(scores(np.random.default_rng(a),20,4,0),scores(np.random.default_rng(b),20,4,0)))

    def test_invalid_scores(self):
        with self.assertRaises(ValueError): scores(np.random.default_rng(5),1,2,1)

    def test_critical(self):
        self.assertAlmostEqual(critical(.05),1.959963984540054,places=12)

    def test_max_rank(self):
        cal=np.arange(1,20)[:,None]
        self.assertEqual(max_threshold(cal,.05),(19.,19))

    def test_max_invalid_rank(self):
        with self.assertRaises(ValueError): max_threshold(np.ones((5,2)),.05)

    def test_holm_stops(self):
        x=np.array([[4.,2.,1.99]])
        d,_=decisions(x,x,.05,3)
        np.testing.assert_array_equal(d['holm'],[[True,False,False]])

    def test_holm_stepdown_advantage(self):
        x=np.array([[4.,2.3,2.1]])
        d,_=decisions(x,x,.05,3)
        np.testing.assert_array_equal(d['bonferroni'],[[True,False,False]])
        np.testing.assert_array_equal(d['holm'],[[True,True,True]])

    def test_holm_order_restored(self):
        x=np.array([[2.1,4.,2.3,0.]])
        d,_=decisions(x,x,.05,3)
        np.testing.assert_array_equal(d['holm'],[[False,True,False,False]])

    def test_holdout_direction(self):
        x=np.array([[3.,0.],[-3.,0.],[3.,0.]])
        y=np.array([[-3.,0.],[-3.,0.],[1.,0.]])
        d,_=decisions(x,y,.05,3)
        np.testing.assert_array_equal(d['selected_holdout'][:,0],[False,True,False])

    def test_holdout_no_replacement(self):
        x=np.array([[4.,3.]])
        y=np.array([[0.,5.]])
        d,_=decisions(x,y,.05,3)
        self.assertFalse(d['selected_holdout'].any())

    def test_holdout_development_gate(self):
        d,_=decisions(np.array([[1.,0.]]),np.array([[5.,0.]]),.05,3)
        self.assertFalse(d['selected_holdout'].any())

    def test_tie_break(self):
        _,w=decisions(np.array([[-3.,3.]]),np.array([[-3.,3.]]),.05,4)
        self.assertEqual(w[0],0)

    def test_max_threshold_equality(self):
        d,_=decisions(np.array([[3.,3.1]]),np.zeros((1,2)),.05,3)
        np.testing.assert_array_equal(d['maxT'],[[False,True]])

    def test_bad_shape(self):
        with self.assertRaises(ValueError): decisions(np.zeros((1,2)),np.zeros((1,3)),.05,3)

    def test_nonfinite(self):
        with self.assertRaises(ValueError): decisions(np.array([[np.nan]]),np.zeros((1,1)),.05,3)

    def test_metrics_null(self):
        a=metric(np.array([[True,False],[True,True],[False,False]]),0)
        self.assertEqual(a['any_count'],2)
        self.assertEqual(a['false_any_count'],2)
        self.assertEqual(a['true_rate'],'')
        self.assertEqual(a['mean_false_rejections'],1)

    def test_metrics_alternative(self):
        a=metric(np.array([[True,False],[True,True],[False,False]]),.2)
        self.assertEqual(a['true_count'],2)
        self.assertEqual(a['false_any_count'],1)

    def test_wilson_endpoints(self):
        self.assertAlmostEqual(wilson(0,100)[0],0)
        self.assertAlmostEqual(wilson(100,100)[1],1)

    def test_resolution_impossible(self):
        self.assertFalse(resolution(398,4999,.05)['holm_first_step_possible'])
        self.assertAlmostEqual(resolution(398,4999,.05)['minimum_adjusted_p'],.0796)

    def test_resolution_boundary(self):
        for m in (64,398):
            b=20*m-1
            self.assertTrue(resolution(m,b,.05)['holm_first_step_possible'])
            self.assertFalse(resolution(m,b-1,.05)['holm_first_step_possible'])

    def test_results_complete(self):
        r=list(csv.DictReader((HERE/'results/family_results.csv').read_text().splitlines()))
        self.assertEqual(len(r),120)
        self.assertEqual(len({(x['n'],x['rho'],x['c'],x['shift'],x['method']) for x in r}),120)
        self.assertTrue(all(x['replications']=='5000' for x in r))

    def test_published_diagnostics(self):
        r=list(csv.DictReader((HERE/'results/diagnostics.csv').read_text().splitlines()))
        self.assertEqual(len(r),116)
        self.assertTrue(all(x['passed']=='True' for x in r))

    def test_manifest(self):
        r=json.loads((HERE/'results/run_manifest.json').read_text())
        self.assertEqual(r['base_score_vectors'],119992)
        self.assertEqual(r['method_decisions'],600000)


if __name__=='__main__':
    unittest.main()
