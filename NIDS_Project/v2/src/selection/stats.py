"""Overlap measures, intervals and verdicts used in Phase 4."""
from itertools import combinations

import numpy as np
from scipy import stats as st


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b)


def phi(sets, d):
    """Stability index of Nogueira et al.: 1 = always the same set, 0 = like chance."""
    z = np.zeros((len(sets), d))
    for i, s in enumerate(sets):
        z[i, list(s)] = 1
    m, p, k = len(sets), z.mean(0), z.sum(1).mean()
    return 1 - (m / (m - 1) * p * (1 - p)).mean() / (k / d * (1 - k / d))


def overlap_drop(a, b, keep=None):
    """Mean overlap within versions minus between versions, different repeats only."""
    r = range(len(a)) if keep is None else keep
    within = np.mean([np.mean([jaccard(s[i], s[j]) for i, j in combinations(r, 2)]) for s in (a, b)])
    cross = np.mean([jaccard(a[i], b[j]) for i in r for j in r if i != j])
    return within - cross


def jackknife(f, n):
    whole = f(None)
    v = np.array([n * whole - (n - 1) * f([i for i in range(n) if i != j]) for j in range(n)])
    return whole, v.std(ddof=1) / np.sqrt(n), n - 1


def corrected_t(diff, ratio):
    """Nadeau-Bengio: ratio = test size / training size."""
    d = np.asarray(diff, float)
    return d.mean(), np.sqrt((1 / len(d) + ratio) * d.var(ddof=1)), len(d) - 1


def judge(effect, se, df, margin):
    """p for 'beyond the margin' (two-sided scale) and for 'inside the margin' (two one-sided tests)."""
    if se == 0:
        se = 1e-12
    beyond = min(1, 2 * st.t.sf((effect - margin) / se, df))
    inside = max(st.t.sf((effect + margin) / se, df), st.t.cdf((effect - margin) / se, df))
    ci = lambda q: [effect - st.t.ppf(q, df) * se, effect + st.t.ppf(q, df) * se]
    return {"effect": effect, "se": se, "ci95": ci(.975), "ci90": ci(.95), "p_supported": beyond, "p_negligible": inside}


def holm(p):
    p = np.asarray(p, float)
    order, out, run = np.argsort(p), np.empty(len(p)), 0
    for i, j in enumerate(order):
        run = max(run, (len(p) - i) * p[j])
        out[j] = min(1, run)
    return out


def verdicts(rows):
    a, b = holm([r["p_supported"] for r in rows]), holm([r["p_negligible"] for r in rows])
    for r, x, y in zip(rows, a, b):
        r["p_supported_holm"], r["p_negligible_holm"] = float(x), float(y)
        r["verdict"] = "supported" if x < .05 else "negligible" if y < .05 else "inconclusive"
    return rows
