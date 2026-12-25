"""Phase 6B: three ways to adapt to a new network. No test rows are read here."""
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from core6 import FAMILIES, T, Cell, Pool18, fit_weighted, proba, slog


class Site:
    """The new network's training part, drawn in its natural mix."""

    def __init__(self, code, repeat):
        self.d, self.repeat, self.code = Pool18(repeat) if code == "R18" else Cell(code, "P3", repeat), repeat, code
        self.w = self.d.w[self.d.train] if code == "R18" else np.ones(len(self.d.train))

    def draw(self, n, what, seed):
        """what: 'mix' = traffic as it comes, 'normal' = benign flows only."""
        rng, i, w = np.random.default_rng([T["seed"], 60, self.repeat, seed]), self.d.train, self.w
        if what == "normal":
            keep = self.d.y[i] == 0
            i, w = i[keep], w[keep]
        k = np.sort(rng.choice(i, n, replace=False, p=w / w.sum()))
        return self.d.rows(k), self.d.y[k]


# B. Local normal ---------------------------------------------------------------------------
class Rank:
    def __init__(self, normal):
        self.q = np.sort(normal, axis=0)

    def __call__(self, x):
        out, n = np.empty_like(x, np.float32), len(self.q)
        for j in range(x.shape[1]):   # middle of the ties, so a common value gets one stable position
            out[:, j] = (np.searchsorted(self.q[:, j], x[:, j], "left") + np.searchsorted(self.q[:, j], x[:, j], "right")) / (2 * n)
        return out


class Scale:
    def __init__(self, normal):
        z = slog(normal)
        self.m = np.median(z, 0)
        s = np.quantile(z, .75, axis=0) - np.quantile(z, .25, axis=0)
        s = np.where(s > 1e-6, s, z.std(0))
        self.s = np.where(s > 1e-6, s, 1)

    def __call__(self, x):
        return np.clip((slog(x) - self.m) / self.s, -50, 50).astype(np.float32)


VIEWS = {"rank": Rank, "scale": Scale}


# C. Anomaly detectors: higher score = stranger ------------------------------------------------
class Strange:
    def __init__(self, kind, normal, seed):
        self.kind, self.sc = kind, StandardScaler().fit(slog(normal))
        z = self.z(normal)
        if kind == "forest":
            self.m = IsolationForest(n_estimators=200, max_samples=1024, random_state=seed, n_jobs=8).fit(z)
        elif kind == "pca":
            self.m = PCA(.95, random_state=seed).fit(z)
        else:
            i = np.random.default_rng(seed).choice(len(z), min(20000, len(z)), replace=False)
            self.m = NearestNeighbors(n_neighbors=5, n_jobs=8, algorithm="brute").fit(z[i])

    def z(self, x):
        return np.clip(self.sc.transform(slog(x)), -20, 20).astype(np.float32)

    def score(self, x):
        z = self.z(x)
        if self.kind == "forest":
            return -self.m.score_samples(z)
        if self.kind == "pca":
            return ((z - self.m.inverse_transform(self.m.transform(z))) ** 2).mean(1)
        return np.concatenate([self.m.kneighbors(z[i:i + 20000])[0].mean(1) for i in range(0, len(z), 20000)])


# A. Smart labelling ---------------------------------------------------------------------------
def clusters(x, n, seed):
    """One flow per group (the one nearest the centre) and the group's size."""
    z = np.clip(StandardScaler().fit_transform(slog(x)), -20, 20).astype(np.float32)
    km = MiniBatchKMeans(n, random_state=seed, batch_size=8192, n_init=1, max_iter=30).fit(z)
    dist, lab = ((z - km.cluster_centers_[km.labels_]) ** 2).sum(1), km.labels_
    o = np.lexsort((dist, lab))
    first = o[np.r_[True, np.diff(lab[o]) > 0]]
    return first, np.bincount(lab, minlength=n)[lab[first]].astype(float)


def mixed_fit(model, setting, old, x, y, w, seed):
    """Old and new flows, each side with the same total weight."""
    a, b = old
    ww = np.concatenate([np.ones(len(b)), w * len(b) / w.sum()])
    return fit_weighted(model, setting, np.concatenate([a, x]), np.concatenate([b, y]), ww, seed)


def pick(how, n, model, setting, old, x, y, seed):
    """Indices of flows to label and their weights. y is read only for flows already picked."""
    rng = np.random.default_rng([T["seed"], 61, seed, n])
    if how == "random":
        return rng.choice(len(x), n, replace=False), np.ones(n)
    if how == "cluster":
        return clusters(x, n, seed)
    q = n // 4
    if how == "cluster+unsure":
        got, w = clusters(x, q, seed)
        w = w * len(got) / w.sum()
    else:
        got, w = rng.choice(len(x), q, replace=False), np.ones(q)
    while len(got) < n:
        p = np.sort(proba(mixed_fit(model, setting, old, x[got], y[got], w, seed), x), 1)
        gap = p[:, -1] - p[:, -2] + rng.random(len(x)) * 1e-6
        gap[got] = np.inf
        new = np.argsort(gap)[:min(q, n - len(got))]
        got, w = np.r_[got, new], np.r_[w, np.ones(len(new))]
    return got, w
