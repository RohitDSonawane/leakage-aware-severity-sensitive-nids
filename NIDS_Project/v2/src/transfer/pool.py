"""Folds for the 2018 data and a weighted pool that fits in memory.

Usage: python pool.py       needs data/splits/R18/*.parquet and data/interim/R18
- A conversation keeps one fold. Conversations with attacks are dealt out by rarest tool;
  the rest go by their (uniform) hash.
- Each fold keeps up to a fixed number of rows per attack tool and of benign rows, drawn at
  random. weight = rows the kept row stands for, so weighted counts match the full data.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

SRC = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SRC / "experiments"), str(SRC / "selection"), str(SRC / "ingest"), str(SRC / "splits")]
from common import INTERIM, V2
from index18 import OUT, date_of
from lib import FAMILIES, shared_features
from make_splits import spread

T = json.loads((V2 / "configs/transfer.json").read_text(encoding="utf-8"))
K = T["folds"]


def fold_of(conv, code, seed):
    """One entry per row. code: 0 = benign, 1 = rarest attack tool, 2 = next rarest. Returns one fold per row."""
    fold = ((conv >> np.uint64(7)) % np.uint64(K)).astype(np.int8)
    bad = code > 0
    g = pd.Series(code[bad], index=conv[bad]).groupby(level=0).min().sort_index()
    f = pd.Series(spread(g.to_numpy(), np.random.default_rng([T["seed"], seed])), index=g.index)
    for i in range(0, len(conv), 5_000_000):   # a conversation with an attack goes where its rarest tool was dealt
        at = f.index.get_indexer(conv[i:i + 5_000_000])
        fold[i:i + 5_000_000] = np.where(at >= 0, f.to_numpy()[at], fold[i:i + 5_000_000])
    return fold


def choose(fold, tools, cap, rng):
    """Rows kept and the number of rows each stands for."""
    keep, weight = [], []
    for k in range(K):
        for t in np.unique(tools):
            i = np.flatnonzero((fold == k) & (tools == t))
            n = min(len(i), cap["benign_per_fold" if t == 0 else "attack_per_tool_per_fold"])
            if n:
                keep.append(rng.choice(i, n, replace=False))
                weight.append(np.full(n, len(i) / n))
    keep, weight = np.concatenate(keep), np.concatenate(weight)
    o = np.argsort(keep)
    return keep[o], weight[o]


def main():
    days = sorted(OUT.glob("*.parquet"))
    assert len(days) == 10
    n, conv, size = {}, [], []
    for p in days:
        d = pd.read_parquet(p, columns=["conv", "tool"])
        conv.append(d["conv"].to_numpy())
        size.append(len(d))
        for t, c in d["tool"].value_counts().items():
            n[t] = n.get(t, 0) + int(c)
    order = ["benign"] + sorted((t for t in n if t != "benign"), key=n.get)
    code = np.concatenate([pd.read_parquet(p, columns=["tool"])["tool"].map({t: i for i, t in enumerate(order)}).to_numpy(np.int8) for p in days])
    conv = np.concatenate(conv)
    fold = fold_of(conv, code, 0)
    keep, weight = choose(fold, code, T["pool"], np.random.default_rng([T["seed"], 1]))
    names = shared_features()
    mat = np.lib.format.open_memmap(V2 / "data/matrix/R18.npy", mode="w+", dtype=np.float32, shape=(len(keep), len(names)))
    rows, start, bad = [], 0, 0
    files = {date_of(f.stem): f for f in (INTERIM / "R18").glob("*.parquet")}
    for p, m in zip(days, size):
        a, b = np.searchsorted(keep, [start, start + m])
        want, at = keep[a:b] - start, 0
        d = pd.read_parquet(p).iloc[want]
        rows.append(d.assign(day=p.stem, row=want.astype(np.int32), fold=fold[keep[a:b]], weight=weight[a:b]))
        for t in pq.ParquetFile(files[p.stem]).iter_batches(500_000, columns=names):
            i, j = np.searchsorted(want, [at, at + len(t)])
            for c in range(len(names)):
                v = t.column(c).to_numpy(zero_copy_only=False)[want[i:j] - at]
                ok = np.isfinite(v)
                bad += int((~ok).sum())
                mat[a + i:a + j, c] = np.where(ok, v, 0)
            at += len(t)
        assert at == m
        start += m
        print(p.stem, b - a, "rows kept", flush=True)
    mat.flush()
    ix = pd.concat(rows, ignore_index=True)
    for c in ("label", "tool", "family", "src", "dst", "day"):
        ix[c] = ix[c].astype("category")
    ix.to_parquet(V2 / "data/splits/R18_pool.parquet", compression="zstd")
    full = np.bincount(fold.astype(np.int64) * len(order) + code, minlength=K * len(order)).reshape(K, -1)
    got = np.bincount(ix["fold"].to_numpy(np.int64) * len(order) + ix["tool"].astype(str).map({t: i for i, t in enumerate(order)}).to_numpy(), weights=ix["weight"], minlength=K * len(order)).reshape(K, -1)
    np.testing.assert_allclose(got, full, rtol=1e-9)
    out = {"rows": len(conv), "kept": len(ix), "non_finite_cells": bad, "conversations": int(len(np.unique(conv))),
           "kept_by_tool": ix["tool"].value_counts().to_dict(), "all_by_tool": n, "all_by_fold": {t: full[:, i].tolist() for i, t in enumerate(order)}}
    (V2 / "results/phase6/pool.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
