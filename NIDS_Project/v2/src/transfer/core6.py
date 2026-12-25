"""Data access and shared steps for Phase 6."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / "experiments"), str(SRC / "selection"), str(SRC / "ingest"), str(SRC / "splits")]
from core import FAMILIES, MODELS, NAMES, SCORED, V2, WINDOWS, X, Cell, Store, confusion, fit, macro_f1, make, proba, slog
from roles import roles

T = json.loads((V2 / "configs/transfer.json").read_text(encoding="utf-8"))
RES = V2 / "results/phase6"
K = T["folds"]
SOURCES = ("R17", "R18", "O17L")
SOCKET = [NAMES.index(c) for c in X["drop"]["no_socket"]]
SLOWER = [i for i, c in enumerate(NAMES) if "IAT" in c or c == "Flow Duration" or c.startswith(("Active", "Idle"))]
FASTER = [i for i, c in enumerate(NAMES) if c.endswith("/s") or "Bulk Rate" in c]


def is_open():
    return os.environ.get("PHASE6_TEST_OPEN") == "yes"


class Pool18:
    """2018 pool, one repeat. Rows carry weights that restore the full data's counts."""

    def __init__(self, repeat):
        ix = pd.read_parquet(V2 / "data/splits/R18_pool.parquet", columns=["family", "fold", "weight"])
        self.X = np.load(V2 / "data/matrix/R18.npy", mmap_mode="r")
        assert len(ix) == len(self.X)
        self.y = ix["family"].astype(str).map({f: i for i, f in enumerate(FAMILIES)}).to_numpy(np.int8)
        self.w, self.repeat = ix["weight"].to_numpy(), repeat
        role = np.zeros(len(ix), np.int8)
        role[ix["fold"] == (repeat + 1) % K], role[ix["fold"] == repeat] = 1, 2
        self.train, self.val, self._test = (np.flatnonzero(role == k) for k in range(3))

    def rows(self, i):
        x = np.asarray(self.X[i])
        for c in WINDOWS:
            x[x[:, c] == -1, c] = 0
        return x

    def test(self):
        assert is_open(), "2018 test part is closed"
        return self._test

    def sample(self, n, draw=0):
        """Same rule as the 2017 sample: family shares of the full training part, with a floor."""
        rng, y, w = np.random.default_rng([T["seed"], 2, self.repeat, draw]), self.y[self.train], self.w[self.train]
        true = np.bincount(y, weights=w, minlength=len(FAMILIES))
        want = np.minimum(np.maximum(np.round(true * n / true.sum()), T["floor_per_family"]), np.round(true)).astype(int)
        return self._draw(rng, y, w, np.minimum(want, np.bincount(y, minlength=len(FAMILIES))))

    def _draw(self, rng, y, w, want):
        pick = [rng.choice(self.train[y == k], n, replace=False, p=w[y == k] / w[y == k].sum()) for k, n in enumerate(want) if n]
        i = np.sort(np.concatenate(pick))
        return self.rows(i), self.y[i]

    def few(self, n):
        """n flows labelled at random, as a new site would get them. No floor for rare families."""
        rng, w = np.random.default_rng([T["seed"], 3, self.repeat, n]), self.w[self.train]
        i = np.sort(rng.choice(self.train, n, replace=False, p=w / w.sum()))
        return self.rows(i), self.y[i]


def training(source, repeat, n=None, draw=0):
    n = n or T["train_rows"]
    if source == "R18":
        return Pool18(repeat).sample(n, draw)
    _, x, y = Cell(source, "P3", repeat).training(n, draw)
    return x, y


def validation(target, repeat):
    if target == "R18":
        p = Pool18(repeat)
        return p.rows(p.val), p.y[p.val], p.w[p.val]
    c = Cell(target, "P3", repeat)
    return c.rows(c.val), c.y[c.val], np.ones(len(c.val))


def test(target, repeat):
    assert is_open(), "test part is closed"
    if target == "R18":
        p = Pool18(repeat)
        i = p.test()
        return p.rows(i), p.y[i], p.w[i]
    c = Cell(target, "P3", repeat)
    i = np.flatnonzero(roles(target, "P3", repeat) == 2)
    return c.rows(i), c.y[i], np.ones(len(i))


def setting(source, repeat, model):
    folder = RES / "tune" / f"R18_r{repeat}.json" if source == "R18" else V2 / f"results/phase5/tune/{source}_P3_r{repeat}.json"
    return X["settings"][model][json.loads(folder.read_text(encoding="utf-8"))[model]["best"]]


def slowed(x, y, k):
    """Attack flows stretched k times in time: durations and gaps grow, rates shrink. Sizes and counts stay."""
    x, a = x.copy(), np.flatnonzero(y != 0)
    for c in SLOWER:
        x[a, c] *= k
    for c in FASTER:
        x[a, c] /= k
    return x


def fit_weighted(model, setting, x, y, w, seed):
    return make(model, setting, seed).fit(x, y, **{("logisticregression__" if model == "LR" else "") + "sample_weight": w})
