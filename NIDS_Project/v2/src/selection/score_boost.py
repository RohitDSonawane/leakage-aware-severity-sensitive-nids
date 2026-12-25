"""Second judge again, with regularisation. The defaults diverged because some classes have very few rows.

Usage: python score_boost.py     (after quick.py and ga.py; restartable)
"""
import numpy as np

from lib import CFG, OUT, Data
from quick import Judge, Store
from score_ga import load

k = CFG["main_size"]
for r in CFG["repeats"]:
    for code in ("R17", "O17L"):
        st = Store(OUT / "runs" / f"boost_{code}_r{r}.json")
        s = load(f"quick_{code}_r{r}")["scores"]
        sets = {"all": s["all"]["columns"], "IG": s[f"IG_k{k}_d0"]["columns"], "RF": s[f"RF_k{k}_d0"]["columns"], "GA": load(f"ga_{code}_r{r}_k{k}")["columns"]}
        sets = {n: c for n, c in sets.items() if n not in st.data["scores"]}
        if sets:
            d = Data(code, r)
            pick, _ = d.sample(CFG["sample"]["rows"], r, 0)
            x, y, j = np.asarray(d.X[pick]), d.y[pick], Judge(d)
            for n, c in sets.items():
                st.data["scores"][n] = {"columns": c, **j.score(x, y, c, 1000 * r, "boost")}
                st.save()
                print(code, r, n, round(st.data["scores"][n]["macro_f1"], 4), flush=True)
