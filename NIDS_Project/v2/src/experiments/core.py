"""Models, treatments and data access for Phase 5."""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.tree import DecisionTreeClassifier

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC / "selection"))
from lib import FAMILIES, SCORED, V2, Data, confusion, f1_by_family, macro_f1, rank_ig, shared_features, top
from roles import roles

X = json.loads((V2 / "configs/experiments.json").read_text(encoding="utf-8"))
RES, PRED = V2 / "results/phase5", V2 / "data/pred"
NAMES = shared_features()
WINDOWS = [NAMES.index(c) for c in ("FWD Init Win Bytes", "Bwd Init Win Bytes")]
MODELS = ("LR", "DT", "RF", "GB")
JOBS = 10


def slog(x):
    return np.sign(x) * np.log1p(np.abs(x))


def make(model, setting, seed):
    if model == "LR":
        return make_pipeline(FunctionTransformer(slog), StandardScaler(), LogisticRegression(max_iter=3000, tol=1e-4, **setting))
    if model == "DT":
        return DecisionTreeClassifier(random_state=seed, **setting)
    if model == "RF":
        return RandomForestClassifier(100, random_state=seed, n_jobs=JOBS, **setting)
    return HistGradientBoostingClassifier(random_state=seed, early_stopping=False, **setting)


def weights(y):
    n = np.bincount(y, minlength=len(FAMILIES))
    w = len(y) / ((n > 0).sum() * np.maximum(n, 1))
    return np.minimum(w, X["weight_cap"])[y]


def smote(x, y, seed):
    """New rows between a rare-family row and one of its nearest same-family rows (standardised distance)."""
    rng, sx, sy = np.random.default_rng([X["seed"], 5, seed]), [x], [y]
    scale = x.std(0)
    scale[scale == 0] = 1
    for k, n in enumerate(np.bincount(y)):
        need = X["smote_rows"] - n
        if n < 2 or need <= 0:
            continue
        own = x[y == k]
        near = NearestNeighbors(n_neighbors=min(X["smote_neighbours"], n - 1) + 1).fit(own / scale).kneighbors(own / scale, return_distance=False)[:, 1:]
        i = rng.integers(n, size=need)
        j = near[i, rng.integers(near.shape[1], size=need)]
        sx.append((own[i] + rng.random((need, 1), dtype=np.float32) * (own[j] - own[i])).astype(np.float32))
        sy.append(np.full(need, k, y.dtype))
    return np.concatenate(sx), np.concatenate(sy)


def fit(model, setting, x, y, seed, treatment="none"):
    m = make(model, setting, seed)
    if treatment == "smote":
        x, y = smote(x, y, seed)
    if treatment == "weights":
        return m.fit(x, y, **{("logisticregression__" if model == "LR" else "") + "sample_weight": weights(y)})
    return m.fit(x, y)


def proba(m, x):
    p = np.zeros((len(x), len(FAMILIES)), np.float32)
    p[:, m.classes_.astype(int)] = m.predict_proba(x)
    return p




class Cell(Data):
    """One version, split and repeat. Test rows can only be read through final.py."""

    def __init__(self, code, protocol, repeat):
        super().__init__(code, repeat, protocol)
        self.code, self.protocol, self.repeat = code, protocol, repeat

    def rows(self, i):
        x = np.asarray(self.X[i])
        for c in WINDOWS:
            x[x[:, c] == -1, c] = 0
        return x

    def training(self, n, draw=0):
        pick, _ = self.sample(n, self.repeat, draw)
        return pick, self.rows(pick), self.y[pick]

    def test_rows(self):
        assert os.environ.get("PHASE5_TEST_OPEN") == "yes", "test part is closed"
        return np.flatnonzero(roles(self.code, self.protocol, self.repeat) == 2)


class Store:
    def __init__(self, path):
        self.path, self.data = path, json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def __contains__(self, k):
        return k in self.data

    def put(self, k, v):
        self.data[k] = v
        t = self.path.with_suffix(".tmp")
        with open(t, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.data))
            f.flush()
            os.fsync(f.fileno())
        os.replace(t, self.path)


def cells():
    out = [(v, p, r) for r in range(X["main"]["repeats"]) for p in X["main"]["protocols"] for v in X["main"]["versions"]]
    return out + [(v, p, r) for r in range(X["main"]["repeats"]) for p in X["middle"]["protocols"] for v in X["middle"]["versions"]]


def scores(cm):
    n, d = cm.sum(), np.diag(cm).sum()
    t, p = cm.sum(1).astype(float), cm.sum(0).astype(float)
    den = np.sqrt((n**2 - (p**2).sum()) * (n**2 - (t**2).sum()))
    return {"macro_f1": macro_f1(cm), "macro_f1_nine": macro_f1(cm, list(range(len(FAMILIES)))), "mcc": float((d * n - (t * p).sum()) / den) if den else 0.0,
            "confusion": cm.astype(int).tolist()}
