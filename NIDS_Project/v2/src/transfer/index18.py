"""Light index of the 2018 data, one file at a time, in blocks (63 million rows do not fit in memory).

Usage: python index18.py            all days that are not indexed yet
Writes data/splits/R18/<date>.parquet: row number, label, tool, family, hosts, time, conversation.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / "ingest"), str(SRC / "splits")]
from build_index import conversation, tool
from common import INTERIM, V2, clean_label, family, is_attempted, parse_times

OUT = V2 / "data/splits/R18"
COLS = ["Label", "Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol", "Timestamp", "Flow Duration"]


def date_of(stem):
    """Weekdays repeat in 2018, so a day is named by its date."""
    d, m, y = re.search(r"(\d\d)-(\d\d)-(\d{4})", stem).groups()
    return f"{y}-{m}-{d}"


def block(d, day):
    lab = d["Label"].map({v: clean_label(v) for v in d["Label"].unique()})
    u = lab.unique()
    port = d["Dst Port"].to_numpy()
    return pd.DataFrame({
        "label": lab, "tool": lab.map({v: tool(v) for v in u}),
        "family": lab.map({v: "Benign" if is_attempted(v) else family(v) for v in u}),
        "attempted": lab.map({v: is_attempted(v) for v in u}).astype(bool),
        "src": d["Src IP"], "dst": d["Dst IP"], "dport": port.astype(np.int32),
        "start": parse_times(d["Timestamp"], "R17"), "duration": d["Flow Duration"].to_numpy() / 1e6, "conv": conversation(d, day)})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in sorted((INTERIM / "R18").glob("*.parquet"), key=lambda f: date_of(f.stem)):
        day, w, n = date_of(f.stem), None, 0
        if (OUT / f"{day}.parquet").exists():
            continue
        tmp = OUT / f"{day}.tmp"
        for b in pq.ParquetFile(f).iter_batches(1_000_000, columns=COLS):
            t = pa.Table.from_pandas(block(b.to_pandas(), day), preserve_index=False)
            w = w or pq.ParquetWriter(tmp, t.schema, compression="zstd")
            w.write_table(t)
            n += len(t)
        w.close()
        assert n == pq.read_metadata(f).num_rows
        tmp.replace(OUT / f"{day}.parquet")
        c = pd.read_parquet(OUT / f"{day}.parquet", columns=["label"])["label"].value_counts()
        print(day, n, c.to_dict(), flush=True)


if __name__ == "__main__":
    main()
