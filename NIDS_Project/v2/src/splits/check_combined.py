"""Could one split block both conversations and feature twins? Usage: python check_combined.py O17L|R17
Links every pair of flows that share either, and measures the largest linked block."""
import json
import sys

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from make_splits import V2

code = sys.argv[1]
d = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet", columns=["conv", "twin", "family"])
a, b = pd.factorize(d["conv"])[0], d["twin"].to_numpy()
n = a.max() + 1
_, lab = connected_components(coo_matrix((np.ones(len(d), np.int8), (a, b + n)), shape=(n + b.max() + 1,) * 2), directed=False)
c = lab[a]
size = np.bincount(c)
big = c == size.argmax()
res = {"largest_block_rows": int(size.max()), "pct_of_rows": round(100 * size.max() / len(d), 2),
       "pct_of_family_in_it": (100 * pd.Series(big).groupby(d["family"].astype(str)).mean()).round(2).to_dict()}
(V2 / f"results/phase3/combined_{code}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(code, res)
