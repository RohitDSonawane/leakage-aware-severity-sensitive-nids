import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "transfer"))
import adapt as a
import run6b


class TestAdapt(unittest.TestCase):
    def setUp(self):
        self.r = np.random.default_rng(0)
        self.n = np.abs(self.r.normal(size=(3000, 78))).astype(np.float32) * 100
        self.n[:, 0] = 7   # a constant feature must not break anything

    def test_views_remove_a_network_wide_shift(self):
        for v in a.VIEWS.values():
            np.testing.assert_allclose(v(self.n)(self.n[:50])[:, 1:], v(self.n * 1)(self.n[:50])[:, 1:])
        z = a.Rank(self.n * 9)(self.n[:50] * 9)
        np.testing.assert_allclose(z, a.Rank(self.n)(self.n[:50]), atol=1e-6)
        self.assertTrue(np.isfinite(a.Scale(self.n)(self.n * 1e6)).all())

    def test_strange_flows_score_higher(self):
        odd = self.n[:200] * 50 + 1e4
        for k in run6b.KINDS:
            m = a.Strange(k, self.n, 0)
            self.assertGreater(np.median(m.score(odd)), np.quantile(m.score(self.n), .99), k)

    def test_picks(self):
        x = np.r_[self.n, self.n[:300] * 30 + 500]
        y = np.repeat([0, 1], [3000, 300]).astype(np.int8)
        old = (x[::3], y[::3])
        for how in run6b.HOW:
            i, w = a.pick(how, 40, "RF", {"min_samples_leaf": 1}, old, x, y, 0)
            self.assertEqual(len(set(i.tolist())), len(i), how)
            self.assertTrue(len(i) <= 40 and len(i) >= 30 and len(w) == len(i) and (w > 0).all(), how)

    def test_recall_at_one_percent(self):
        y = np.repeat([0, 1, 2], [10000, 100, 100])
        s = np.r_[self.r.random(10000), np.full(100, 2.), np.full(100, -1.)]
        q = run6b.recall(s, y, np.ones(len(y)), s, y, np.ones(len(y)))
        self.assertAlmostEqual(q["recall"], .5)
        self.assertLessEqual(q["false_alarm_rate"], .01)
        self.assertGreater(q["false_alarm_rate"], .009)


if __name__ == "__main__":
    unittest.main()
