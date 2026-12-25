import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "selection"))
import stats as s


class TestStats(unittest.TestCase):
    def test_jaccard_matches_paper_example(self):
        self.assertAlmostEqual(s.jaccard(range(15), list(range(14)) + [99]), .875)

    def test_phi(self):
        self.assertAlmostEqual(s.phi([range(10)] * 5, 78), 1)
        r = np.random.default_rng(0)
        self.assertLess(abs(s.phi([r.choice(78, 23, False) for _ in range(500)], 78)), .02)

    def test_overlap_drop(self):
        a = [range(10)] * 5
        self.assertAlmostEqual(s.overlap_drop(a, a), 0)
        self.assertAlmostEqual(s.overlap_drop(a, [range(10, 20)] * 5), 1)

    def test_verdicts(self):
        j = lambda e, se: s.judge(e, se, 4, .1)
        rows = s.verdicts([j(.5, .02), j(0, .01), j(.1, .1)])
        self.assertEqual([r["verdict"] for r in rows], ["supported", "negligible", "inconclusive"])
        # one test alone must agree with its intervals
        for e, se in ((.2, .03), (.2, .04), (.02, .03), (.05, .03)):
            r = s.verdicts([j(e, se)])[0]
            self.assertEqual(r["verdict"] == "supported", r["ci95"][0] > .1)
            self.assertEqual(r["p_negligible"] < .05, r["ci90"][0] > -.1 and r["ci90"][1] < .1)

    def test_holm(self):
        np.testing.assert_allclose(s.holm([.01, .04, .03]), [.03, .06, .06])


if __name__ == "__main__":
    unittest.main()
