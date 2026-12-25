import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "severity"))
import cost as c

F = c.FAMILIES


def paper(false_alarms, probe_recall, infil_recall):
    cm = np.zeros((9, 9))
    cm[0, 0], cm[0, 6] = 9500 - false_alarms, false_alarms
    cm[6, 6], cm[6, 0] = 490 * probe_recall, 490 * (1 - probe_recall)
    cm[7, 7], cm[7, 0] = 10 * infil_recall, 10 * (1 - infil_recall)
    return cm


class TestCost(unittest.TestCase):
    def test_paper_example(self):
        a, b = paper(95, 1, 0), paper(143, .8, .9)
        m = c.matrix(c.miss_costs(0))
        self.assertAlmostEqual((a * m).sum(), 100095)
        self.assertAlmostEqual((b * m).sum(), 11123)
        p = np.zeros(9)
        p[6], p[7] = 1e-4, 1e-6
        p[0] = 1 - p.sum()
        self.assertAlmostEqual(c.expected(a, p, m), .0200, 4)
        self.assertAlmostEqual(c.expected(b, p, m), .0163, 4)
        self.assertTrue(c.reversed_pair([c.accuracy(a), c.accuracy(b)], [c.expected(a, p, m), c.expected(b, p, m)], 0, 1))

    def test_bands(self):
        lo, hi = c.miss_costs(0), c.miss_costs(1)
        self.assertEqual([lo[F.index(f)] for f in ("Port Scan", "DoS", "Bot", "Infiltration")], [10, 100, 1000, 10000])
        np.testing.assert_allclose(hi[1:], lo[1:] * 10)
        self.assertEqual(c.miss_costs(0, {"Bot": "exploit"})[F.index("Bot")], 100)

    def test_priors(self):
        for q in (c.priors(.01), c.priors(.01, infiltration=.01), c.priors(.01, mix=range(9))):
            self.assertAlmostEqual(q.sum(), 1)
            self.assertAlmostEqual(q[1:].sum(), .01)
        self.assertAlmostEqual(c.priors(.01, infiltration=.01)[7], 1e-4)

    def test_costs_by_hand(self):
        cm = np.diag(np.full(9, 100.))
        cm[1, 1], cm[1, 0], cm[1, 2] = 80, 10, 10   # DoS: 10% missed, 10% called DDoS
        p = c.priors(.06)                           # each family 1%
        self.assertAlmostEqual(c.expected(cm, p, c.matrix(c.miss_costs(0))), .01 * (.1 * 100 + .1 * 1))
        self.assertAlmostEqual(c.expected(cm, p, c.every_mistake()), .01 * .2)
        self.assertEqual(c.expected(np.diag(np.full(9, 5.)), p, c.matrix(c.miss_costs(1))), 0)

    def test_alarm_matrix(self):
        m = c.alarm_matrix([5, 90] + [100] * 7, [1000, 100] + [100] * 7)
        self.assertEqual(m.sum(), 1800)
        self.assertAlmostEqual(c.expected(m, c.priors(.06), c.matrix(c.miss_costs(0))), .94 * .005 + .01 * .1 * 100)


if __name__ == "__main__":
    unittest.main()
