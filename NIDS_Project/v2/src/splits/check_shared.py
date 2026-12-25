"""Is the P3 assignment really the same in every release? Usage: python check_shared.py"""
import json

import pandas as pd

from make_splits import CODES
from roles import V2, roles

f = {}
for c in CODES:
    d = pd.read_parquet(V2 / f"data/splits/{c}_index.parquet", columns=["conv", "tool"])
    d["fold"] = pd.read_parquet(V2 / f"data/splits/{c}_splits.parquet", columns=["P3"])["P3"]
    f[c] = d
one = pd.concat([x[["conv", "fold"]].drop_duplicates() for x in f.values()]).drop_duplicates()
res = {"conversations": int(one["conv"].nunique()), "with_different_folds": int(one["conv"].duplicated().sum()), "O17L_train_to_R17_test": {}}
for r in range(5):
    a, b = roles("O17L", "P3", r), roles("R17", "P3", r)
    train = f["O17L"].loc[(a == 0) | (a == 1), "conv"].unique()
    res["O17L_train_to_R17_test"][r] = int(f["R17"].loc[b == 2, "conv"].isin(train).sum())
scan = f["R17"].loc[f["R17"]["tool"] == "infiltration portscan", "conv"].unique()
o = f["O17L"][f["O17L"]["conv"].isin(scan)]
res["R17_infiltration_portscan_groups"] = len(scan)
res["same_groups_in_O17L_by_label"] = {k: int(v) for k, v in o["tool"].value_counts().items() if v}
(V2 / "results/phase3/check_shared.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(res)
assert res["with_different_folds"] == 0 and not any(res["O17L_train_to_R17_test"].values())
