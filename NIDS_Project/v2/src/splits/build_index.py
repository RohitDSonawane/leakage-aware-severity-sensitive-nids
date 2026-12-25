"""One light row per flow with everything the splits need. No feature values.

Usage: python build_index.py O17L|W17|R17   -> data/splits/<code>_index.parquet
Row order = Parquet files in name order, then row order inside each file.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from common import INTERIM, PORT, V2, clean_label, day_of, family, feature_columns, is_attempted, parse_times, row_digests


def tool(label):
    """Attack tool with one spelling across releases."""
    if is_attempted(label) or label.lower().startswith("benign"):
        return "benign"
    return re.sub(r"[^a-z]+", " ", label.lower().replace("botnet", "bot")).strip()


def conversation(d, day):
    a = d["Src IP"] + ":" + d["Src Port"].astype(int).astype(str)
    b = d["Dst IP"] + ":" + d["Dst Port"].astype(int).astype(str)
    k = day + "|" + pd.Series(np.where(a < b, a + "|" + b, b + "|" + a)) + "|" + d["Protocol"].astype(int).astype(str)
    return pd.util.hash_array(k.to_numpy(dtype=object))


def main(code):
    parts, vec, twin = [], [], []
    for f in sorted((INTERIM / code).glob("*.parquet")):
        feats = feature_columns(pq.read_schema(f).names)
        x = np.column_stack([c.to_numpy(zero_copy_only=False) for c in pq.read_table(f, columns=feats).columns])
        vec += [v.tobytes() for v in row_digests(x)]
        twin += [v.tobytes() for v in row_digests(x[:, [i for i, c in enumerate(feats) if c != PORT]])]
        finite, dur = np.isfinite(x).all(axis=1), x[:, feats.index("Flow Duration")] / 1e6
        del x
        d = pq.read_table(f, columns=["Label", "Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol", "Timestamp"]).to_pandas()
        lab = d["Label"].map({v: clean_label(v) for v in d["Label"].unique()})
        u = lab.unique()
        parts.append(pd.DataFrame({
            "file": f.stem, "row": np.arange(len(d), dtype=np.int32), "day": day_of(f.stem), "label": lab,
            "family": lab.map({v: "Benign" if is_attempted(v) else family(v) for v in u}),
            "tool": lab.map({v: tool(v) for v in u}), "attempted": lab.map({v: is_attempted(v) for v in u}),
            "finite": finite, "src": d["Src IP"], "dst": d["Dst IP"],
            "start": parse_times(d["Timestamp"], code), "duration": dur, "conv": conversation(d, day_of(f.stem))}))
    d = pd.concat(parts, ignore_index=True)
    d["vec"] = pd.factorize(pd.Series(vec))[0].astype(np.int32)
    d["twin"] = pd.factorize(pd.Series(twin))[0].astype(np.int32)
    for c in ("file", "day", "label", "family", "tool", "src", "dst"):
        d[c] = d[c].astype("category")
    out = V2 / "data" / "splits"
    out.mkdir(parents=True, exist_ok=True)
    d.to_parquet(out / f"{code}_index.parquet", compression="zstd")
    print(code, len(d), "rows", d["conv"].nunique(), "conversations", d["vec"].nunique(), "vectors", d["twin"].nunique(), "twins")
    print(d["tool"].value_counts().to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
