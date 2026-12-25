import os
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "transfer"))
import core6 as c
import pool
import run6
from index18 import date_of


class TestTransfer(unittest.TestCase):
    def setUp(self):
        r = np.random.default_rng(0)
        self.conv = r.integers(0, 2**63, 6000, dtype=np.uint64)[r.integers(0, 6000, 40000)]
        self.tool = np.where(r.random(40000) < .9, 0, np.where(r.random(40000) < .9, 2, 1)).astype(np.int8)

    def test_conversation_keeps_one_fold(self):
        f = pool.fold_of(self.conv, self.tool, 0)
        for i in np.unique(self.conv)[:300]:
            self.assertEqual(len(np.unique(f[self.conv == i])), 1)
        n = np.bincount(f)
        self.assertTrue(len(n) == 5 and n.min() > .8 * n.mean())

    def test_weights_restore_counts(self):
        f = pool.fold_of(self.conv, self.tool, 0)
        code = self.tool
        k, w = pool.choose(f, code, {"benign_per_fold": 500, "attack_per_tool_per_fold": 100}, np.random.default_rng(1))
        self.assertEqual(len(np.unique(k)), len(k))
        for g in range(5):
            for t in range(3):
                self.assertAlmostEqual(w[(f[k] == g) & (code[k] == t)].sum(), ((f == g) & (code == t)).sum(), places=6)

    def test_alarm_level(self):
        r = np.random.default_rng(2)
        p, y, w = np.zeros((5000, 9), np.float32), np.repeat([0, 1], [4000, 1000]), r.random(5000) + .1
        for ties in (False, True):
            p[:, 0] = r.random(5000).round(1 if ties else 7)
            for rate in (.01, .001, .2):
                t = run6.cut(p, y, w, rate)
                a = run6.alarm(p, y, w, t)
                self.assertLessEqual(a["caught"][0] / a["flows"][0], rate + 1e-9)
            if not ties:
                self.assertGreater(a["caught"][0] / a["flows"][0], .19)

    def test_slowed_changes_attacks_only(self):
        x, y = np.ones((4, 78), np.float32), np.array([0, 1, 0, 2])
        z = c.slowed(x, y, 2)
        self.assertTrue((z[y == 0] == 1).all() and (x == 1).all())
        self.assertTrue((z[1, c.SLOWER] == 2).all() and (z[1, c.FASTER] == .5).all())
        self.assertEqual(len(set(c.SLOWER) & set(c.FASTER)), 0)
        self.assertEqual((z[1] == 1).sum(), 78 - len(c.SLOWER) - len(c.FASTER))
        print("slower", [c.NAMES[i] for i in c.SLOWER], "faster", [c.NAMES[i] for i in c.FASTER])

    def test_dates(self):
        self.assertEqual(date_of("Friday-02-03-2018"), "2018-03-02")

    @unittest.skipUnless((c.V2 / "data/splits/R18_pool.parquet").exists(), "pool not built")
    def test_real_pool(self):
        os.environ.pop("PHASE6_TEST_OPEN", None)
        p = c.Pool18(0)
        with self.assertRaises(AssertionError):
            p.test()
        with self.assertRaises(AssertionError):
            c.test("R17", 0)
        self.assertFalse(set(p.train) & set(p.val) | set(p.train) & set(p._test) | set(p.val) & set(p._test))
        x, y = p.sample(60000)
        n = np.bincount(y, minlength=9)
        self.assertTrue(np.isfinite(x).all() and (n[:6] > 0).all())
        self.assertEqual(len(p.few(200)[0]), 200)
        print("sample", n.tolist(), "few 10000", np.bincount(p.few(10000)[1], minlength=9).tolist())


if __name__ == "__main__":
    unittest.main()
