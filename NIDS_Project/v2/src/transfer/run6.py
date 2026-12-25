"""Phase 6 runs. Restartable.

python run6.py tune      settings for 2018-trained models, on 2018 training and validation parts
python run6.py freeze    checksums of code, settings and data; once, before the test part is opened
python run6.py final     refuses unless the checksums match; the only place where 2018 test rows are scored
"""
import json
import os
import sys
import time
from datetime import datetime

import numpy as np

from core6 import FAMILIES, K, MODELS, NAMES, RES, SOCKET, SOURCES, T, V2, X, Pool18, Store, confusion, fit, fit_weighted, macro_f1, proba, setting, slowed, test, training, validation
from common import sha256

FILES = ["configs/transfer.json", "configs/experiments.json", "configs/feature_map.json", "src/experiments/core.py", "src/transfer/core6.py", "src/transfer/run6.py",
         "src/transfer/analyse6.py", "src/transfer/pool.py", "reports/Phase6_Design.md", "data/splits/R18_pool.parquet", "data/matrix/R18.npy"]


def tune():
    for r in range(K):
        st = Store(RES / "tune" / f"R18_r{r}.json")
        if len(st.data) == len(MODELS):
            continue
        t, (x, y), (xv, yv, wv) = time.time(), training("R18", r, T["tune_rows"], 50), validation("R18", r)
        for m in MODELS:
            if m not in st:
                s = [macro_f1(confusion(yv, fit(m, g, x, y, 10 * r).predict(xv), wv)) for g in X["settings"][m]]
                st.put(m, {"scores": s, "best": int(np.argmax(s))})
        print("tune", r, {m: (v["best"], round(max(v["scores"]), 4)) for m, v in st.data.items()}, round(time.time() - t), "s", flush=True)


def checksums():
    out = {f: sha256(V2 / f) for f in FILES}
    return out | {f"tune/R18_r{r}": sha256(RES / "tune" / f"R18_r{r}.json") for r in range(K)}


def freeze():
    p = RES / "freeze.json"
    assert not p.exists(), "already frozen"
    p.write_text(json.dumps({"frozen_at": datetime.now().isoformat(timespec="seconds"), "sha256": checksums()}, indent=1), encoding="utf-8")
    print("frozen", len(checksums()), "items")


def open_test():
    fz, now = json.loads((RES / "freeze.json").read_text(encoding="utf-8"))["sha256"], checksums()
    changed = [k for k in fz if fz[k] != now[k]]
    with open(RES / "test_openings.log", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')} {'REFUSED ' + str(changed) if changed else 'opened'}\n")
    if changed:
        sys.exit(f"changed since the freeze: {changed}")
    os.environ["PHASE6_TEST_OPEN"] = "yes"


def cut(p, y, w, rate):
    """Lowest alarm level whose weighted false-alarm rate on benign flows is at most `rate`."""
    s, v = 1 - p[y == 0, 0], w[y == 0]
    o = np.argsort(-s, kind="stable")
    s, share = s[o], np.cumsum(v[o]) / v.sum()
    n = np.searchsorted(share, rate, side="right")   # flows that may raise an alarm
    return float(s[n]) if n < len(s) else -1.0


def alarm(p, y, w, t):
    hit, k = 1 - p[:, 0] > t, len(FAMILIES)
    return {"threshold": t, "caught": np.bincount(y[hit], weights=w[hit], minlength=k).tolist(), "flows": np.bincount(y, weights=w, minlength=k).tolist()}


def auc(p, y, w):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y != 0, 1 - p[:, 0], sample_weight=w))


def report(m, xt, yt, wt, cols=slice(None)):
    p = proba(m, xt[:, cols])
    return p, {"confusion": confusion(yt, p.argmax(1), wt).tolist(), "auc": auc(p, yt, wt)}


def final():
    open_test()
    for r in range(K):
        st = Store(RES / "final" / f"r{r}.json")
        if "complete" in st:
            continue
        begun = time.time()
        te, va = {t: test(t, r) for t in ("R17", "R18")}, {t: validation(t, r) for t in SOURCES}
        for s in SOURCES:
            x, y = training(s, r)
            for m in MODELS:
                name = f"{s}/{m}"
                if name in st:
                    continue
                f = fit(m, setting(s, r, m), x, y, 10 * r)
                pv, out = {t: proba(f, va[t][0]) for t in ({s} | {"R17", "R18"})}, {}
                for t in ("R17", "R18"):
                    p, q = report(f, *te[t])
                    q["alarms"] = {}
                    for rate in T["false_alarm_rates"]:
                        q["alarms"][str(rate)] = {"carried": alarm(p, *te[t][1:], cut(pv[s], *va[s][1:], rate)), "reset": alarm(p, *te[t][1:], cut(pv[t], *va[t][1:], rate))}
                    if s == "R17" and m in ("RF", "GB"):
                        q["slowed"] = {}
                        for k in T["slow_down"]:
                            ps = proba(f, slowed(*te[t][:2], k))
                            q["slowed"][str(k)] = {"confusion": confusion(te[t][1], ps.argmax(1), te[t][2]).tolist(), "alarm": alarm(ps, *te[t][1:], q["alarms"]["0.01"]["carried"]["threshold"])}
                    out[t] = q
                st.put(name, out)
            if s != "O17L":
                keep = np.setdiff1d(np.arange(len(NAMES)), SOCKET)
                for m in ("RF", "GB"):
                    if f"{s}/{m}/no_socket" not in st:
                        f = fit(m, setting(s, r, m), x[:, keep], y, 10 * r)
                        st.put(f"{s}/{m}/no_socket", {t: report(f, *te[t], keep)[1] for t in ("R17", "R18")})
            if s == "R17":
                pool = Pool18(r)
                for n in T["few_labels"]:
                    a, b = pool.few(n)
                    for m in ("LR", "RF", "GB"):
                        if f"few{n}/{m}/alone" not in st:
                            f = fit(m, setting("R17", r, m), a, b, 10 * r) if len(np.unique(b)) > 1 else None
                            st.put(f"few{n}/{m}/alone", {"labels": np.bincount(b, minlength=len(FAMILIES)).tolist(), **({"R18": report(f, *te["R18"])[1]} if f else {})})
                        if f"few{n}/{m}/added" not in st:   # both halves carry the same total weight
                            w = np.concatenate([np.ones(len(y)), np.full(n, len(y) / n)])
                            f = fit_weighted(m, setting("R17", r, m), np.concatenate([x, a]), np.concatenate([y, b]), w, 10 * r)
                            st.put(f"few{n}/{m}/added", {t: report(f, *te[t])[1] for t in ("R17", "R18")})
        st.put("complete", True)
        print("final", r, {k: round(macro_f1(np.array(st.data[k]["R18"]["confusion"])), 3) for k in st.data if k.count("/") == 1}, round(time.time() - begun), "s", flush=True)


if __name__ == "__main__":
    {"tune": tune, "freeze": freeze, "final": final}[sys.argv[1]]()
