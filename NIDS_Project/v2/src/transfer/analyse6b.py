"""Phase 6B estimates. No verdicts: everything here is exploratory. Usage: python analyse6b.py"""
import json

import numpy as np

from core6 import FAMILIES, K, RES, SCORED, T
from analyse5 import contrast
from lib import f1_by_family, macro_f1
from run6b import OUT, WAYS


def main():
    old6 = [json.loads((RES / "final" / f"r{r}.json").read_text(encoding="utf-8")) for r in range(K)]
    out = {"gain": [], "cells": {}}
    for old, new in WAYS:
        d = [json.loads((OUT / "final" / f"{old}_{new}_r{r}.json").read_text(encoding="utf-8")) for r in range(K)]
        C = lambda n: [np.array(x[n]["confusion"]) for x in d]
        for m in ("RF", "GB"):
            zero = [np.array(x[f"{old}/{m}"][new]["confusion"]) for x in old6]
            home = [np.array(x[f"{new}/{m}"][new]["confusion"]) for x in old6]
            out["cells"][f"{old}->{new}/{m}"] = {"no_labels": macro_f1(sum(zero)), "home_model": macro_f1(sum(home))}
            for n in T["few_labels"][:2]:
                for how in ("random", "cluster"):
                    q = f"{m}/{n}/{how}"
                    cm, a = sum(C(q)), [np.sum([x[q]["alarm"][k] for x in d], 0) for k in ("caught", "flows")]
                    k = [i for i in SCORED if i]
                    out["cells"][f"{old}->{new}/{q}"] = {"macro_f1": macro_f1(cm), "each": [round(macro_f1(c), 4) for c in C(q)], "f1": dict(zip(FAMILIES, f1_by_family(cm).round(4).tolist())),
                        "alarm_1pct": {"false_alarm_rate": float(a[0][0] / a[1][0]), "family_recall": float((a[0][k] / a[1][k]).mean()), "by_family": {FAMILIES[i]: round(float(a[0][i] / a[1][i]), 4) for i in k}},
                        "labels": np.mean([x[q]["labels"] for x in d], 0).round(1).tolist()}
                e = contrast([(1, C(f"{m}/{n}/cluster")), (-1, C(f"{m}/{n}/random"))], T["margin"])
                out["gain"].append({"way": f"{old}->{new}", "model": m, "labels": n, "effect": e["effect"], "ci95": [float(c) for c in e["ci95"]]})
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for g in out["gain"]:
        print(g["way"], g["model"], g["labels"], round(100 * g["effect"], 1), [round(100 * c, 1) for c in g["ci95"]])
    for k, v in out["cells"].items():
        print(k, {a: (round(100 * b, 1) if isinstance(b, float) else b) for a, b in v.items() if a not in ("each",)})


if __name__ == "__main__":
    main()
