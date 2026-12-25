"""Do O17L and R17 contain the same conversation groups? Usage: python shared_groups.py"""
import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import INTERIM, V2, clean_label, day_of, family, is_attempted

keys = {}
for code in ("O17L", "R17"):
    parts = []
    for f in sorted((INTERIM / code).glob("*.parquet")):
        d = pq.read_table(f, columns=["Label", "Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol"]).to_pandas()
        fam = d["Label"].map({v: "Benign" if is_attempted(clean_label(v)) else family(clean_label(v)) for v in d["Label"].unique()})
        a = d["Src IP"] + ":" + d["Src Port"].astype(int).astype(str)
        b = d["Dst IP"] + ":" + d["Dst Port"].astype(int).astype(str)
        k = day_of(f.stem) + "|" + pd.Series(np.where(a < b, a + "|" + b, b + "|" + a)) + "|" + d["Protocol"].astype(int).astype(str)
        parts.append(pd.DataFrame({"k": pd.util.hash_array(k.to_numpy(dtype=object)), "f": fam}))
    keys[code] = pd.concat(parts, ignore_index=True)
res = {}
for x, y in (("O17L", "R17"), ("R17", "O17L")):
    other = pd.unique(keys[y]["k"])
    d = keys[x].assign(hit=keys[x]["k"].isin(other))
    g = d.drop_duplicates(["k", "f"])
    res[f"{x}_groups_also_in_{y}_pct"] = {"All": round(100 * float(d.drop_duplicates("k")["hit"].mean()), 3),
                                         **{k: round(100 * float(v), 3) for k, v in g.groupby("f")["hit"].mean().items()}}
print(json.dumps(res, indent=1))
(V2 / "results/phase2/shared_groups.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
