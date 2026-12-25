"""Check configs/feature_map.json on real values.

Uses conversations that are exactly one flow in both releases with the same packet
counts, so both rows describe the same packets. Agreement = equal within 0.1%.
For every O17L column it also searches all R17 columns for a better match.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from common import INTERIM, V2, day_of, feature_columns

M = json.loads((V2 / "configs/feature_map.json").read_text(encoding="utf-8"))


def load(code, day):
    fs = [f for f in sorted((INTERIM / code).glob("*.parquet")) if day_of(f.stem) == day]
    ix = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet", columns=["file", "conv", "finite", "start"])
    ix = ix[ix["file"].isin([f.stem for f in fs])].reset_index(drop=True)
    x = pd.concat([pq.read_table(f, columns=feature_columns(pq.read_schema(f).names)).to_pandas() for f in fs], ignore_index=True)
    assert len(x) == len(ix)
    keep = (~ix["conv"].duplicated(keep=False)) & ix["finite"]
    x = x[keep.to_numpy()].set_index(ix.loc[keep, "conv"].to_numpy())
    return x, ix[keep].set_index("conv")["start"]


def agree(a, b):
    return np.isclose(a, b, rtol=1e-3, atol=1e-6)


a, ta = load("O17L", "wednesday")
b, tb = load("R17", "wednesday")
a = a.drop(columns=M["drop_from_O17L"]).rename(columns=M["rename"])
missing = set(a.columns) - set(b.columns)
extra = set(b.columns) - set(a.columns)
assert not missing, missing
assert extra == set(M["only_in_R17"]), extra
both = a.index.intersection(b.index)
a, b = a.loc[both], b.loc[both]
same = ((a["Total Fwd Packet"] == b["Total Fwd Packet"]) & (a["Total Bwd packets"] == b["Total Bwd packets"])).to_numpy()
off = (tb.loc[both][same] - ta.loc[both][same]).dt.total_seconds()
a, b = a[same], b[same]
res = {"pairs": int(same.sum()), "clock_offset_s": {k: float(np.quantile(off.to_numpy(), v)) for k, v in {"p01": .01, "median": .5, "p99": .99}.items()}, "protocols": {}}
for name, num in {"TCP": 6, "UDP": 17}.items():
    m = (a["Protocol"] == num).to_numpy()
    x, y = a[m], b[m]
    s = np.random.default_rng(0).permutation(len(x))[:30000]
    x, y = x.iloc[s], y.iloc[s]
    out = {}
    for c in x.columns:
        v = x[c].to_numpy()
        own = float(agree(v, y[c].to_numpy()).mean())
        score = {k: float(agree(v, y[k].to_numpy()).mean()) for k in y.columns}
        best = max(score, key=score.get)
        zero = bool((v == 0).all())
        out[c] = {"agree_pct": round(100 * own, 2), "all_zero_O17L": zero, "median_O17L": float(np.median(v)), "median_R17": float(np.median(y[c])),
                  "better_match": [best, round(100 * score[best], 2)] if score[best] > own + .02 and not zero else None}
    res["protocols"][name] = {"flows": int(m.sum()), "compared": len(x), "features": out}
    print("==", name, int(m.sum()), "at least 99%:", sum(r["agree_pct"] >= 99 for r in out.values()), "of", len(out))
    for c, r in sorted(out.items(), key=lambda t: t[1]["agree_pct"]):
        if r["agree_pct"] < 99:
            print(f"{c:28}", *r.values())
(V2 / "results/phase3/feature_map_check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(res["pairs"], res["clock_offset_s"])
