import os
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "experiments"))
import analyse5 as a
import core as c
import freeze
import final


class TestExperiments(unittest.TestCase):
    def setUp(self):
        r = np.random.default_rng(0)
        self.y = np.repeat([0, 1, 4, 8], [3000, 1000, 40, 2]).astype(np.int8)
        self.x = (r.normal(size=(len(self.y), 78)) + self.y[:, None]).astype(np.float32)

    def test_scores_match_sklearn(self):
        from sklearn.metrics import matthews_corrcoef
        r = np.random.default_rng(1)
        t, p = r.integers(0, 9, 3000), r.integers(0, 9, 3000)
        p[:1500] = t[:1500]
        self.assertAlmostEqual(c.scores(c.confusion(t, p))["mcc"], matthews_corrcoef(t, p))

    def test_smote(self):
        x, y = c.smote(self.x, self.y, 0)
        self.assertEqual(np.bincount(y, minlength=9).tolist(), [10000, 10000, 0, 0, 10000, 0, 0, 0, 10000])
        np.testing.assert_array_equal(x[:len(self.x)], self.x)
        own, new = self.x[self.y == 8], x[len(self.x):][y[len(self.x):] == 8]
        self.assertTrue((new >= own.min(0) - 1e-4).all() and (new <= own.max(0) + 1e-4).all())

    def test_weights(self):
        w = c.weights(self.y)
        self.assertEqual(w.max(), c.X["weight_cap"])
        self.assertAlmostEqual(w[0], len(self.y) / (4 * 3000))

    def test_every_model_and_treatment_runs(self):
        for m in c.MODELS:
            for t in ("none", "weights", "smote"):
                p = c.proba(c.fit(m, c.X["settings"][m][0], self.x, self.y, 0, t), self.x)
                self.assertEqual(p.shape, (len(self.x), 9))
                np.testing.assert_allclose(p.sum(1), 1, atol=1e-3)
                self.assertGreater((p.argmax(1) == self.y).mean(), .9)

    def test_test_part_is_closed(self):
        os.environ.pop("PHASE5_TEST_OPEN", None)
        cell = c.Cell("R17", "P3", 0)
        with self.assertRaises(AssertionError):
            cell.test_rows()
        x = cell.rows(cell.val[:50000])
        self.assertFalse((x[:, c.WINDOWS] == -1).any())
        os.environ["PHASE5_TEST_OPEN"] = "yes"
        te = cell.test_rows()
        os.environ.pop("PHASE5_TEST_OPEN")
        self.assertFalse(set(te) & (set(cell.train) | set(cell.val)))

    def test_alarm_threshold_respects_rate(self):
        r = np.random.default_rng(0)
        y = np.repeat([0, 1], [100000, 100])
        p = np.zeros((len(y), 9), np.float32)
        p[:, 0] = np.where(y == 0, 1 - r.random(len(y)) / 2, .1)
        out = final.alarms(y, p, y, p)
        self.assertLessEqual(out["0.01"]["test_false_alarm_rate"], .01)
        self.assertEqual(out["0.001"]["attack_recall"], 1)

    def test_contrast(self):
        good, bad = np.diag([1000] * 9), np.full((9, 9), 10) + np.diag([900] * 9)
        r = a.verdicts([a.contrast([(1, [good] * 5), (-1, [bad] * 5)], .005), a.contrast([(1, [good] * 5), (-1, [good] * 5)], .005)])
        self.assertEqual([i["verdict"] for i in r], ["supported", "negligible"])
        self.assertAlmostEqual(r[0]["effect"], 1 - 910 / 990)
        self.assertEqual(a.verdicts([a.two_way([(1, [bad] * 5), (-1, [good] * 5)], .005)])[0]["verdict"], "supported")

    def test_exact_interval_matches_paper(self):
        self.assertEqual([round(100 * v, 1) for v in a.exact(2, 13)], [1.9, 45.4])

    def test_margin_rule(self):
        self.assertEqual([freeze.margin(.01, .004), freeze.margin(.005, .0061), freeze.margin(.01, .012)], [.01, .01, .015])


if __name__ == "__main__":
    unittest.main()
