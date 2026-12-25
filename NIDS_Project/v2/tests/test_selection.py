import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "selection"))
import ga
import lib


class TestSelection(unittest.TestCase):
    def test_macro_f1_matches_sklearn(self):
        from sklearn.metrics import f1_score
        r = np.random.default_rng(0)
        t, p, w = r.integers(0, 9, 5000), r.integers(0, 9, 5000), r.random(5000)
        self.assertAlmostEqual(lib.macro_f1(lib.confusion(t, p, w), list(range(9))), f1_score(t, p, average="macro", sample_weight=w))
        self.assertAlmostEqual(lib.macro_f1(lib.confusion(t, p)), f1_score(t, p, average=None)[:7].mean())

    def test_information_gain(self):
        y = np.repeat([0, 1], 5000)
        x = np.column_stack([y, np.zeros(10000), np.random.default_rng(0).random(10000)]).astype(np.float32)
        s = lib.rank_ig(x, y, 0)
        self.assertAlmostEqual(s[0], np.log(2), places=6)
        self.assertAlmostEqual(s[1], 0)
        self.assertLess(s[2], .02)

    def test_operators_keep_size(self):
        r = np.random.default_rng(0)
        pop = [ga.repair(np.zeros(78, bool), 23, r) for _ in range(25)]
        for _ in range(20):
            pop = ga.next_generation(pop, r.random(25), 23, r)
            self.assertTrue(all(p.sum() == 23 for p in pop) and len(pop) == 25)

    def test_elites_survive(self):
        r = np.random.default_rng(0)
        pop = [ga.repair(np.zeros(78, bool), 23, r) for _ in range(25)]
        fit = r.random(25)
        self.assertTrue((ga.next_generation(pop, fit, 23, r)[0] == pop[int(fit.argmax())]).all())

    def test_inner_folds_keep_conversations(self):
        r = np.random.default_rng(0)
        conv, y = r.integers(0, 300, 3000), r.integers(0, 9, 3000)
        f = ga.inner_folds(conv, y, r)
        self.assertTrue(all(len(set(f[conv == c])) == 1 for c in range(300)))

    def test_sample_stays_in_training_part(self):
        d = lib.Data("R17", 1)
        p, w = d.sample(20000, 1, 0)
        self.assertTrue(np.isin(p, d.train).all() and len(np.unique(p)) == len(p))
        self.assertAlmostEqual(w.sum() / len(d.train), 1, places=6)
        self.assertFalse(set(d.conv[p]) & set(d.conv[d.val]))


if __name__ == "__main__":
    unittest.main()
