"""The only way later phases should read a split.

roles("R17", "P3", 0) -> int8 array in index row order: 0 train, 1 validation, 2 test, -1 unused.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from common import V2
from make_splits import CFG, K, OUT, TEST, TRAIN, VAL

TOOLS = CFG["P7"]["tools"]


def from_folds(fold, r):
    out = np.full(len(fold), TRAIN, dtype=np.int8)
    out[fold == (r + 1) % K] = VAL
    out[fold == r] = TEST
    out[fold == OUT] = OUT
    return out


def roles(code, protocol, repeat):
    path = V2 / f"data/splits/{code}_splits.parquet"
    if protocol in ("P4", "P5"):
        c = f"{protocol}_{repeat}"
        return pd.read_parquet(path, columns=[c])[c].to_numpy()
    base = "P3" if protocol == "P7" else protocol
    out = from_folds(pd.read_parquet(path, columns=[base])[base].to_numpy(), 0 if protocol == "P7" else repeat)
    if protocol == "P7":  # repeat = position in TOOLS: all its flows are tested, none are trained on
        tool = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet", columns=["tool"])["tool"]
        out[(tool == TOOLS[repeat]).to_numpy()] = TEST
    return out
