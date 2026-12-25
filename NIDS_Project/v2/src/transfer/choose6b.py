"""Apply the pre-set choice rule to the development runs. Usage: python choose6b.py"""
import json
from collections import defaultdict

import numpy as np

from run6b import DEV_REPEATS, HOW, KINDS, OUT, WAYS

if __name__ == "__main__":
    out = {}
    for idea, key in (("A", "macro_f1"), ("B", "macro_f1"), ("C", "recall")):
        by, cell = defaultdict(list), defaultdict(list)
        for old, new in WAYS:
            for r in range(DEV_REPEATS):
                d = json.loads((OUT / "dev" / f"{idea}_{old}_{new}_r{r}.json").read_text(encoding="utf-8"))
                assert d.pop("complete")
                for k, v in d.items():
                    by[k.split("/")[-1] if idea != "C" else k].append(v[key])
                    cell[f"{old}->{new} {k}"].append(v[key])
        m = {k: round(100 * float(np.mean(v)), 2) for k, v in by.items()}
        out[idea] = {"mean": m, "cells": {k: round(100 * float(np.mean(v)), 1) for k, v in cell.items()}}
        base = {"A": m.get("random"), "B": m.get("none"), "C": max(m.get("RF", 0), m.get("GB", 0))}[idea]
        best = max({"A": HOW[1:], "B": ("rank", "scale"), "C": KINDS}[idea], key=m.get)
        out[idea] |= {"baseline": base, "best": best, "gain": round(m[best] - base, 2), "goes_to_test": m[best] - base >= 1}
        print(idea, m, "| best", best, "gain", out[idea]["gain"], "test:", out[idea]["goes_to_test"])
    for k, v in out["A"]["cells"].items():
        print(k, v)
    (OUT / "choice.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
