"""Phase 5 tests and tables. Usage: python analyse5.py [--no-bootstrap]"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import beta

from core import FAMILIES, MODELS, PRED, RES, SCORED, V2, X, f1_by_family, macro_f1
from roles import roles
from stats import jackknife, judge, verdicts

R, V, P = range(5), ("O17L", "R17"), X["main"]["protocols"]
WIDEN = np.sqrt(1 + 5 / 3)


def load(name):
    return json.loads((RES / "final" / f"{name}.json").read_text(encoding="utf-8"))


def pooled(cms, keep=None):
    return macro_f1(sum(cms[i] for i in (R if keep is None else keep)))


def contrast(parts, margin):
    """parts: [(sign, [five confusion matrices]), ...]; effect = signed sum of pooled scores."""
    e, se, df = jackknife(lambda keep: sum(s * pooled(c, keep) for s, c in parts), 5)
    return judge(e, se * WIDEN, df, margin)


def two_way(parts, margin):
    up, down = contrast(parts, margin), contrast([(-s, c) for s, c in parts], margin)
    return {**up, "p_supported": min(1, 2 * min(up["p_supported"], down["p_supported"]))}


def exact(k, n):
    return [float(beta.ppf(.025, k, n - k + 1)) if k else 0.0, float(beta.ppf(.975, k + 1, n - k)) if k < n else 1.0] if n else None


def summary(cms):
    t = sum(cms)
    return {"macro_f1": macro_f1(t), "macro_f1_nine": macro_f1(t, list(range(9))), "each": [round(macro_f1(c), 5) for c in cms],
            "f1": dict(zip(FAMILIES, f1_by_family(t).round(4).tolist())),
            "recall": {f: [int(t[i, i]), int(t[i].sum()), exact(int(t[i, i]), int(t[i].sum()))] for i, f in enumerate(FAMILIES)}}


def bootstrap(n=500):
    """Resample whole conversations (the same draw for every version and split); predictions stay fixed."""
    conv = {v: pd.read_parquet(V2 / f"data/splits/{v}_index.parquet", columns=["conv", "family"]) for v in V}
    keys = pd.Index(np.unique(np.concatenate([c["conv"].unique() for c in conv.values()])))
    at = {v: keys.get_indexer(c["conv"]) for v, c in conv.items()}
    y = {v: c["family"].astype(str).map({f: i for i, f in enumerate(FAMILIES)}).to_numpy(np.int64) for v, c in conv.items()}
    te = {(v, p, r): np.flatnonzero(roles(v, p, r) == 2) for v in V for p in ("P1", "P3") for r in R}
    out = {}
    for m in MODELS:
        packed = {}
        for v in V:
            for p in ("P1", "P3"):
                pred = np.full(len(y[v]), -1, np.int64)
                for r in R:
                    pred[te[v, p, r]] = np.load(PRED / f"{v}_{p}_r{r}_{m}.npz")["pred"]
                assert (pred >= 0).all()
                u, k = np.unique(at[v] * 81 + y[v] * 9 + pred, return_counts=True)
                packed[v, p] = u // 81, u % 81, k
        rng, rows = np.random.default_rng([X["seed"], 9]), []
        for _ in range(n):
            w = rng.poisson(1, len(keys)).astype(np.float64)
            s = {k: macro_f1(np.bincount(c, weights=w[g] * q, minlength=81).reshape(9, 9)) for k, (g, c, q) in packed.items()}
            a, b = s["O17L", "P1"] - s["O17L", "P3"], s["R17", "P1"] - s["R17", "P3"]
            rows.append([s["R17", "P3"] - s["O17L", "P3"], a, b, a - b])
        out[m] = {k: np.quantile(c, [.025, .975]).round(5).tolist() for k, c in zip(("T1", "T2a_O17L", "T2a_R17", "T2b"), np.array(rows).T)}
        print("bootstrap", m, out[m], flush=True)
    return out


def main():
    mg = json.loads((RES / "freeze.json").read_text(encoding="utf-8"))["margins"]
    d = {(v, p): [load(f"{v}_{p}_r{r}") for r in R] for v, p in [(v, p) for v in V for p in P] + [("W17", "P2"), ("W17", "P3")]}
    C = lambda v, p, n: [np.array(x[n]["confusion"]) for x in d[v, p]]
    res = {"margins": mg, "T1": [], "T2a": [], "T2b": [], "T2c": [], "T5": [], "cells": {}, "extras": {}}
    inflate = lambda v, p, m, s=1: [(s, C(v, "P1", m)), (-s, C(v, p, m))]
    for m in MODELS:
        res["T1"].append({"model": m, **contrast([(1, C("R17", "P3", m)), (-1, C("O17L", "P3", m))], mg["T1"])})
        res["T2b"].append({"model": m, **contrast(inflate("O17L", "P3", m) + inflate("R17", "P3", m, -1), mg["T2b"])})
        for v in V:
            res["T2a"].append({"version": v, "model": m, **contrast(inflate(v, "P3", m), mg["T2a"])})
            for p in ("P2", "P4", "P6"):
                res["T2c"].append({"version": v, "protocol": p, "model": m, **contrast(inflate(v, p, m), mg["T2c"])})
    for p in ("P2", "P3"):
        for m in ("LR", "RF", "GB"):
            for t in ("weights", "smote"):
                gain = lambda v, s: [(s, C(v, p, f"{m}_{t}")), (-s, C(v, p, m))]
                row = two_way(gain("R17", 1) + gain("O17L", -1), mg["T5"])
                res["T5"].append({"protocol": p, "model": m, "treatment": t, "gain_R17": pooled(C("R17", p, f"{m}_{t}")) - pooled(C("R17", p, m)),
                                  "gain_O17L": pooled(C("O17L", p, f"{m}_{t}")) - pooled(C("O17L", p, m)), **row})
    for k in ("T1", "T2a", "T2b", "T2c", "T5"):
        verdicts(res[k])
    for (v, p), x in d.items():
        for n in x[0]:
            if n != "complete" and n != "RF_shuffled":
                s = summary(C(v, p, n))
                if "alarms" in x[0][n]:
                    s["alarms"] = {}
                    for rate in map(str, X["false_alarm_rates"]):
                        a = [q[n]["alarms"][rate] for q in x]
                        k, f = np.sum([i["caught"] for i in a], 0), np.sum([i["flows"] for i in a], 0)
                        s["alarms"][rate] = {"false_alarm_rate": float(k[0] / f[0]), "attack_recall": float(k[1:].sum() / f[1:].sum()),
                                             "recall": {FAMILIES[i]: round(float(k[i] / f[i]), 4) for i in range(1, 9) if f[i]}}
                res["cells"][f"{v}/{p}/{n}"] = s
        if "RF_shuffled" in x[0]:
            res["extras"][f"{v}_shuffled"] = x[0]["RF_shuffled"]["macro_f1"]
    for v in V:
        for p in ("P5", "P7"):
            res["extras"][f"{v}_{p}"] = load(f"{v}_{p}")
    if "--no-bootstrap" not in sys.argv:
        res["bootstrap95"] = bootstrap()
    (RES / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k in ("T1", "T2a", "T2b", "T2c", "T5"):
        for r in res[k]:
            print(k, [r[c] for c in ("version", "protocol", "model", "treatment") if c in r], round(100 * r["effect"], 2), [round(100 * c, 2) for c in r["ci95"]], r["verdict"])


if __name__ == "__main__":
    main()
