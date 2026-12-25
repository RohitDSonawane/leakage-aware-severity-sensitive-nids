"""Shared pieces of Phase 4: data, sampling, scoring, selectors."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / "ingest"), str(SRC / "splits")]
from common import INTERIM, V2, feature_columns
from roles import roles

CFG = json.loads((V2 / "configs/selection.json").read_text(encoding="utf-8"))
FMAP = json.loads((V2 / "configs/feature_map.json").read_text(encoding="utf-8"))
FAMILIES = ["Benign", "DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan", "Infiltration", "Heartbleed"]
SCORED = [FAMILIES.index(f) for f in CFG["scored_families"]]
MATRIX = V2 / "data" / "matrix"
OUT = V2 / "results" / "phase4"


def shared_features():
    f = next((INTERIM / "R17").glob("*.parquet"))
    return [c for c in feature_columns(pq.read_schema(f).names) if c not in FMAP["only_in_R17"]]


def build_matrix(code):
    """Shared features under R17 names, float32, index row order."""
    MATRIX.mkdir(parents=True, exist_ok=True)
    names = shared_features()
    back = {v: k for k, v in FMAP["rename"].items()} if code == "O17L" else {}
    files = sorted((INTERIM / code).glob("*.parquet"))
    n = sum(pq.read_metadata(f).num_rows for f in files)
    m = np.lib.format.open_memmap(MATRIX / f"{code}.npy", mode="w+", dtype=np.float32, shape=(n, len(names)))
    at = fixed = 0
    for f in files:
        t = pq.read_table(f, columns=[back.get(c, c) for c in names])
        for j, c in enumerate(t.columns):
            v = c.to_numpy()
            bad = ~np.isfinite(v)
            fixed += int(bad.sum())
            m[at:at + len(v), j] = np.where(bad, 0, v)
        at += t.num_rows
    m.flush()
    print(code, m.shape, "non-finite cells set to 0:", fixed)


class Data:
    def __init__(self, code, repeat, protocol=CFG["protocol"]):
        self.X = np.load(MATRIX / f"{code}.npy", mmap_mode="r")
        ix = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet", columns=["family", "conv"])
        self.y = ix["family"].astype(str).map({f: i for i, f in enumerate(FAMILIES)}).to_numpy(np.int8)
        self.conv = ix["conv"].to_numpy()
        assert len(self.X) == len(self.y)
        r = roles(code, protocol, repeat)
        self.train, self.val = np.flatnonzero(r == 0), np.flatnonzero(r == 1)

    def sample(self, rows, *seed):
        """Proportional sample of the training part with a floor for small families."""
        rng = np.random.default_rng([CFG["seed"], *seed])
        y = self.y[self.train]
        n = np.bincount(y, minlength=len(FAMILIES))
        want = np.minimum(n, np.maximum(np.round(n * rows / n.sum()).astype(int), CFG["sample"]["floor_per_family"]))
        pick = np.concatenate([rng.choice(self.train[y == k], want[k], replace=False) for k in range(len(n)) if want[k]])
        pick.sort()
        weight = (n / np.maximum(want, 1))[self.y[pick]]  # gives the training part's own class shares back
        return pick, weight


def confusion(true, pred, weight=None):
    k = len(FAMILIES)
    return np.bincount(true.astype(np.int64) * k + pred, weights=weight, minlength=k * k).reshape(k, k)


def f1_by_family(cm):
    d = cm.sum(0) + cm.sum(1)
    return np.divide(2 * np.diag(cm), d, out=np.zeros(len(cm)), where=d > 0)


def macro_f1(cm, families=SCORED):
    return float(f1_by_family(cm)[families].mean())


def rank_ig(x, y, seed, jobs=-1):
    """Information gain in nats, each feature cut into at most 256 equal-frequency bins."""
    p = np.bincount(y, minlength=len(FAMILIES)) / len(y)
    out = np.zeros(x.shape[1])
    for j in range(x.shape[1]):
        edges = np.unique(np.quantile(x[:, j], np.linspace(0, 1, 257)[1:-1], method="lower"))
        b = np.searchsorted(edges, x[:, j], side="left")
        t = np.bincount(b * len(FAMILIES) + y, minlength=(len(edges) + 1) * len(FAMILIES)).reshape(-1, len(FAMILIES)) / len(y)
        e = t.sum(1, keepdims=True) * p
        ok = t > 0
        out[j] = (t[ok] * np.log(t[ok] / e[ok])).sum()
    return out


def rank_ig_neighbours(x, y, seed, jobs=-1):
    """Stage B's estimate; used only for a one-off comparison."""
    return mutual_info_classif(x, y, discrete_features=False, random_state=seed, n_jobs=jobs)


def rank_rf(x, y, seed, jobs=-1):
    return RandomForestClassifier(100, random_state=seed, n_jobs=jobs).fit(x, y).feature_importances_


def top(score, k):
    return np.sort(np.argsort(-score, kind="stable")[:k])
