"""Phase 6B, development runs. Usage: python run6b.py A|B|C     Restartable; validation rows only."""
import sys
import time

import numpy as np

from adapt import VIEWS, Site, Strange, mixed_fit, pick
from core6 import FAMILIES, RES, SCORED, Store, confusion, fit, macro_f1, proba, setting, training, validation
from run6 import alarm, cut

OUT = RES.parent / "phase6b"
WAYS = (("R17", "R18"), ("R18", "R17"))
SITE, DEV_ROWS, DEV_VAL, DEV_REPEATS = 50000, 60000, 150000, 3
HOW = ("random", "cluster", "unsure", "cluster+unsure")
KINDS = ("forest", "pca", "near")


def halves(new, r):
    """Validation rows split in two: one half sets the alarm level, the other is scored."""
    x, y, w = validation(new, r)
    rng = np.random.default_rng([6, r])
    i = rng.permutation(len(y))[:DEV_VAL]
    k = len(i) // 3
    a, b = np.sort(i[:k]), np.sort(i[k:])
    return (x[a], y[a], w[a]), (x[b], y[b], w[b])


def recall(score, y, w, level, ylevel, wlevel):
    """score, level: strangeness of scored and of level-setting rows. Family-average recall at 1% false alarms."""
    fake = lambda s: np.stack([-s], 1)   # cut() and alarm() expect P(benign) in column 0; 1 - (-s) keeps the order
    a = alarm(fake(score), y, w, cut(fake(level), ylevel, wlevel, .01))
    c, f = np.array(a["caught"]), np.array(a["flows"])
    k = [i for i in SCORED if i and f[i]]
    return {"recall": float((c[k] / f[k]).mean()), "false_alarm_rate": float(c[0] / f[0]), "by_family": {FAMILIES[i]: float(c[i] / f[i]) for i in k}}


def f1(m, x, y, w):
    cm = confusion(y, proba(m, x).argmax(1), w)
    return {"macro_f1": macro_f1(cm), "confusion": cm.tolist()}


def dev(idea):
    for r in range(DEV_REPEATS):
        for old, new in WAYS:
            st, t = Store(OUT / "dev" / f"{idea}_{old}_{new}_r{r}.json"), time.time()
            if "complete" in st:
                continue
            x, y = training(old, r, DEV_ROWS, 70)
            level, val = halves(new, r)
            s = Site(new, r)
            if idea == "A":
                pool = s.draw(SITE, "mix", 1)
                for m in ("RF", "GB"):
                    for n in (200, 2000):
                        for how in HOW:
                            if f"{m}/{n}/{how}" not in st:
                                i, w = pick(how, n, m, setting(old, r, m), (x, y), *pool, 10 * r)
                                st.put(f"{m}/{n}/{how}", {**f1(mixed_fit(m, setting(old, r, m), (x, y), pool[0][i], pool[1][i], w, 10 * r), *val), "labels": np.bincount(pool[1][i], minlength=9).tolist()})
            else:
                normal, _ = s.draw(SITE, "normal", 2)
                home, _ = Site(old, r).draw(SITE, "normal", 2)
                if idea == "B":
                    for v in ("none", *VIEWS):
                        f, g = (VIEWS[v](home), VIEWS[v](normal)) if v != "none" else (lambda q: q,) * 2
                        a, b = f(x), g(val[0])
                        for m in ("RF", "GB"):
                            if f"{m}/{v}" not in st:
                                st.put(f"{m}/{v}", f1(fit(m, setting(old, r, m), a, y, 10 * r), b, *val[1:]))
                else:
                    for m in ("RF", "GB"):
                        if m not in st:
                            f = fit(m, setting(old, r, m), x, y, 10 * r)
                            st.put(m, recall(1 - proba(f, val[0])[:, 0], *val[1:], 1 - proba(f, level[0])[:, 0], *level[1:]))
                    for k in KINDS:
                        if k not in st:
                            f = Strange(k, normal, 10 * r)
                            st.put(k, recall(f.score(val[0]), *val[1:], f.score(level[0]), *level[1:]))
            st.put("complete", True)
            print(idea, old, new, r, {k: round(v.get("macro_f1", v.get("recall", 0)), 3) for k, v in st.data.items() if k != "complete"}, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    dev(sys.argv[1])
