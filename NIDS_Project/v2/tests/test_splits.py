import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "splits"))
import make_splits as m
from roles import from_folds


class TestSplits(unittest.TestCase):
    def test_spread_balances_every_stratum(self):
        s = np.repeat([0, 1, 2], [10, 25, 1000])
        f = m.spread(s, m.rng("t"))
        for v in range(3):
            n = np.bincount(f[s == v], minlength=5)
            self.assertLessEqual(n.max() - n.min(), 1)

    def test_grouped_never_splits_a_group_and_balances(self):
        r = np.random.default_rng(1)
        g = np.concatenate([np.repeat(np.arange(50), 20), np.arange(50, 2000)])
        r.shuffle(g)
        f = m.grouped(g, np.zeros(len(g), int), m.rng("t"))
        rows = pd.Series(g).map(f)
        self.assertTrue((rows.groupby(g).nunique() == 1).all())
        self.assertLessEqual(np.ptp(np.bincount(rows, minlength=5)), 1)

    def test_same_seed_same_result(self):
        s = np.zeros(100, int)
        np.testing.assert_array_equal(m.spread(s, m.rng("a")), m.spread(s, m.rng("a")))
        self.assertFalse((m.spread(s, m.rng("a")) == m.spread(s, m.rng("b"))).all())

    def test_roles_from_folds(self):
        f = np.array([0, 1, 2, 3, 4, -1], dtype=np.int8)
        self.assertEqual(from_folds(f, 0).tolist(), [2, 1, 0, 0, 0, -1])
        self.assertEqual(from_folds(f, 4).tolist(), [1, 0, 0, 0, 2, -1])

    def test_time_roles(self):
        t = lambda s: pd.Timestamp("2017-07-05 " + s)
        # validation from 10:05, test from 10:10, one-minute gap
        segs = {"wednesday": [(600, 620, "dos hulk", [(605, 610)] * 5)]}
        rows = [("10:01:00.5", 1, "dos hulk", 0), ("10:01:00.5", 600, "dos hulk", -1),  # second one runs into the test part
                ("10:04:59", 5, "benign", -1), ("10:06:00", 1, "benign", 1),            # first one runs into validation
                ("10:09:10", 1, "dos hulk", -1), ("10:10:00", 1, "dos hulk", 2),        # gap, then test
                ("10:12:00", 1, "ddos", -1), ("11:00:00", 1, "benign", -1)]              # stray tool, outside window
        d = pd.DataFrame({"start": [t(r[0]) for r in rows], "duration": [r[1] for r in rows], "tool": [r[2] for r in rows]})
        d["day"], d["file"] = "wednesday", "w"
        roles, stray = m.time_roles(d, segs)
        self.assertEqual(roles[:, 0].tolist(), [r[3] for r in rows])
        self.assertEqual(int(stray.sum()), 1)
        # Minute-only clock: a 1 s flow starting 10:08 is safe, a 70 s flow may still be running at 10:10.
        d = pd.DataFrame({"start": [t("10:08:00")] * 2, "duration": [1, 70], "tool": "dos hulk", "day": "wednesday", "file": "w"})
        self.assertEqual(m.time_roles(d, segs)[0][:, 0].tolist(), [1, -1])


if __name__ == "__main__":
    unittest.main()
