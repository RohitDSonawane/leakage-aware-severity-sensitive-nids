"""Is O17L the same flows, in the same order, as O17? Compares every shared cell.
Also recounts repeated rows in O17L without Protocol, the one feature O17 lacks.

Usage: python compare_o17.py   (run build_parquet.py O17 and O17L first)
"""
import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import INTERIM, V2, clean_label, family, feature_columns, parse_times, row_digests

codes, labels = [], []
res = {"files": {}, "differing_cells_by_column": {}}
for p in sorted((INTERIM / "O17L").glob("*.parquet")):
    q = INTERIM / "O17" / p.name
    cols = pq.read_schema(q).names
    n, m = pq.read_metadata(p).num_rows, pq.read_metadata(q).num_rows
    r = {"rows_O17L": n, "rows_O17": m, "columns_compared": len(cols), "differing_cells": 0, "max_relative_difference": 0.0}
    if n == m:
        for c in cols:
            a = pq.read_table(p, columns=[c])[c].to_numpy()
            b = pq.read_table(q, columns=[c])[c].to_numpy()
            if c == "Label":
                bad = np.array([clean_label(v) for v in a]) != np.array([clean_label(v) for v in b])
            else:
                bad = ~((a == b) | (np.isnan(a) & np.isnan(b)))
                if bad.any():
                    rel = np.abs(a[bad] - b[bad]) / np.maximum(np.abs(a[bad]), np.abs(b[bad]))
                    r["max_relative_difference"] = max(r["max_relative_difference"], float(np.nanmax(rel)))
            if bad.any():
                r["differing_cells"] += int(bad.sum())
                d = res["differing_cells_by_column"]
                d[c] = d.get(c, 0) + int(bad.sum())
    s = pq.read_table(p, columns=["Timestamp"])["Timestamp"].to_pandas()
    t = parse_times(s, "O17L")
    r["first"], r["last"] = str(t.min()), str(t.max())
    r["with_seconds_pct"] = round(100 * float((s.str.count(":") == 2).mean()), 2)
    r["flows_by_hour"] = {int(k): int(v) for k, v in t.dt.hour.value_counts().sort_index().items()}
    res["files"][p.stem] = r
    feats = [c for c in feature_columns(pq.read_schema(p).names) if c != "Protocol"]
    x = np.column_stack([c.to_numpy(zero_copy_only=False) for c in pq.read_table(p, columns=feats).columns])
    codes += [v.tobytes() for v in row_digests(x)]
    labels += [clean_label(v) for v in pq.read_table(p, columns=["Label"])["Label"].to_pylist()]
    del x
    print(p.stem, r, flush=True)
d = pd.DataFrame({"v": pd.factorize(pd.Series(codes))[0], "l": labels})
rep = int(d.duplicated().sum())
fams = d.assign(l=d["l"].map({v: family(v) for v in d["l"].unique()})).drop_duplicates()
res["O17L_without_protocol"] = {"repeated_rows": rep, "conflicting_vectors": int((fams.groupby("v").size() > 1).sum())}
print(res["O17L_without_protocol"])
print(res["differing_cells_by_column"])
(V2 / "results/phase2/compare_O17_O17L.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
