"""Score GA subsets and swapped subsets with the same judge, sample and seed as quick.py (draw 0).

Usage: python score_ga.py O17L|R17 repeat     (after quick.py and ga.py for both versions)
"""
import json
import sys

import numpy as np

from lib import CFG, OUT, Data
from quick import Judge, Store


def load(name):
    return json.loads((OUT / "runs" / f"{name}.json").read_text(encoding="utf-8"))


def main(code, r):
    k, other = CFG["main_size"], {"O17L": "R17", "R17": "O17L"}[code]
    st = Store(OUT / "runs" / f"ga_scores_{code}_r{r}.json")
    d = Data(code, r)
    pick, _ = d.sample(CFG["sample"]["rows"], r, 0)
    x, y, j, seed = np.asarray(d.X[pick]), d.y[pick], Judge(d), 1000 * r
    ours, theirs = load(f"ga_{code}_r{r}_k{k}")["columns"], load(f"ga_{other}_r{r}_k{k}")["columns"]
    swap = load(f"quick_{other}_r{r}")["scores"]
    todo = [("GA", ours, "rf"), ("GA_boost", ours, "boost"), ("GA_swapped", theirs, "rf")]
    todo += [(f"{s}_swapped", swap[f"{s}_k{k}_d0"]["columns"], "rf") for s in ("IG", "RF")]
    for name, cols, model in todo:
        if name not in st.data["scores"]:
            st.data["scores"][name] = {"columns": cols, **j.score(x, y, cols, seed, model)}
            st.save()
            print(code, r, name, round(st.data["scores"][name]["macro_f1"], 4), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
