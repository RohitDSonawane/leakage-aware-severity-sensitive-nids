"""Checks flows before they reach the model. Bad rows are counted and set aside, never dropped in silence.

check(table, flow_tool) -> clean float32 rows in model order, True for each kept row, reasons.
`table`: a data frame, a dict of columns, or an array that already has the model's columns in order.
"""
import numpy as np
import pandas as pd

from base import CFG, NAMES, WINDOWS
from detector import Refused


def check(table, flow_tool=CFG["flow_tool"]):
    if flow_tool != CFG["flow_tool"]:
        raise Refused(f"flows must come from {CFG['flow_tool']!r}, not {flow_tool!r}")
    if isinstance(table, np.ndarray):
        if table.ndim != 2 or table.shape[1] != len(NAMES):
            raise Refused(f"expected {len(NAMES)} columns, got shape {table.shape}")
        x, text = table, np.zeros(len(table), bool)
    else:
        table = pd.DataFrame(table)
        gone = [c for c in NAMES if c not in table]
        if gone:
            raise Refused(f"{len(gone)} missing columns, for example {gone[:3]}")
        if table.columns.duplicated().any():
            raise Refused("a column name appears twice")
        cols, text = [], np.zeros(len(table), bool)
        for c in NAMES:   # extra columns are ignored; the order in the file does not matter
            v = pd.to_numeric(table[c], errors="coerce").to_numpy(np.float64, na_value=np.nan)
            text |= np.isnan(v) & table[c].notna().to_numpy() & ~table[c].isin([np.nan]).to_numpy()
            cols.append(v)
        x = np.stack(cols, 1) if len(table) else np.zeros((0, len(NAMES)))
    with np.errstate(over="ignore", invalid="ignore"):
        x = np.array(x, np.float32)   # a copy; too large for 32 bits becomes infinite and is set aside
    empty, huge = np.isnan(x).any(1) & ~text, np.isinf(x).any(1) & ~text
    ok = ~(text | np.isnan(x).any(1) | huge)
    x = x[ok]
    for c in WINDOWS:   # -1 means "no window seen"; training used 0
        x[x[:, c] == -1, c] = 0
    return x, ok, {"text": int(text.sum()), "empty": int((empty & ~huge).sum()), "infinite": int(huge.sum())}
