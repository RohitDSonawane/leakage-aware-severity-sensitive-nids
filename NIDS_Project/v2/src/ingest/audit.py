"""Phase 2 audit: rows, classes, repeated rows, conflicting labels, conversations.

Usage: python audit.py R17|W17|O17|O17L      (run build_parquet.py first)
Reads only the Parquet copies. Writes results/phase2/audit_<code>.json.
"""
import ctypes
import json
import sys
import time
from ctypes import wintypes

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import INTERIM, PORT, V2, clean_label, day_of, family, feature_columns, is_attempted, row_digests


def peak_gb():
    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (n, ctypes.c_size_t) for n in ("peak", "ws", "a", "b", "c", "d", "pagefile", "peakpagefile")]
    p = PMC(); p.cb = ctypes.sizeof(p)
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    return round(p.peak / 2**30, 2) if k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(p), p.cb) else None


def repeats(codes):
    """Rows whose code already occurred earlier (first occurrence not counted)."""
    return pd.Series(codes).duplicated().to_numpy()


def conflicts(codes, labels):
    n = pd.DataFrame({"v": codes, "l": labels}).drop_duplicates().groupby("v").size()
    bad = n.index[n > 1]
    return {"vectors": int(len(bad)), "rows": int(np.isin(codes, bad).sum())}


def main(code):
    t0 = time.time()
    folder = INTERIM / code
    files = sorted(folder.glob("*.parquet"))
    cols = pq.read_schema(files[0]).names
    feats = feature_columns(cols)
    noport = [i for i, c in enumerate(feats) if c != PORT]
    ip = "Src IP" in cols
    maxlen = next((c for c in ("Packet Length Max", "Max Packet Length") if c in cols), None)
    full, twin, lab, day, conv, cat, big, bad_rows = [], [], [], [], [], [], [], []
    missing, infinite, times = {}, {}, {}
    for f in files:
        x = np.column_stack([c.to_numpy(zero_copy_only=False) for c in pq.read_table(f, columns=feats).columns])
        nan, inf = np.isnan(x), np.isinf(x)
        for i, c in enumerate(feats):
            if nan[:, i].any(): missing[c] = missing.get(c, 0) + int(nan[:, i].sum())
            if inf[:, i].any(): infinite[c] = infinite.get(c, 0) + int(inf[:, i].sum())
        bad_rows.append((nan | inf).any(axis=1))
        del nan, inf
        full.append(row_digests(x)); twin.append(row_digests(x[:, noport]))
        if maxlen: big.append(x[:, feats.index(maxlen)].copy())
        del x
        extra = ["Label"] + [c for c in ("Attempted Category", "Src IP", "Dst IP", "Src Port", "Dst Port", "Protocol", "Timestamp") if c in cols and ip or c == "Attempted Category" and c in cols]
        d = pq.read_table(f, columns=extra).to_pandas()
        lab.append(d["Label"].map({v: clean_label(v) for v in d["Label"].unique()}).to_numpy(dtype=object))
        day.append(np.full(len(d), f.stem, dtype=object))
        if "Attempted Category" in d: cat.append(d["Attempted Category"].to_numpy())
        if ip:
            a = d["Src IP"] + ":" + d["Src Port"].astype("Int64").astype(str)
            b = d["Dst IP"] + ":" + d["Dst Port"].astype("Int64").astype(str)
            lo = np.where(a < b, a + "|" + b, b + "|" + a)
            conv.append(pd.util.hash_array((day_of(f.stem) + "|" + pd.Series(lo) + "|" + d["Protocol"].astype(str)).to_numpy(dtype=object)))
            s = d["Timestamp"].astype(str)
            times[f.stem] = {"first": s.min(), "last": s.max(), "empty": int((s == "").sum())}
    lab, day = np.concatenate(lab), np.concatenate(day)
    full = pd.factorize(pd.Series([v.tobytes() for v in np.concatenate(full)]))[0]
    twin = pd.factorize(pd.Series([v.tobytes() for v in np.concatenate(twin)]))[0]
    att = np.array([is_attempted(v) for v in lab])
    if cat:
        cat = np.concatenate(cat); assert not np.isnan(cat).any()
        flag = cat != -1
    else:
        flag = att
    fam = pd.Series(lab).map({v: family(v) for v in pd.unique(lab)}).to_numpy(dtype=object)
    ruleA = np.where(flag, "Benign", fam)
    lcode = pd.factorize(lab)[0]
    rep = repeats(full.astype(np.int64) * 1000 + lcode)
    vc = lambda v: {str(k): int(n) for k, n in pd.Series(v).value_counts().items()}
    bad = np.concatenate(bad_rows)
    res = {
        "dataset": code, "rows": int(len(lab)), "columns": len(cols), "features": len(feats),
        "rows_by_file": vc(day), "labels": vc(lab),
        "attempted": {"by_label_suffix": int(att.sum()), "by_category_column": int(flag.sum()),
                      "disagree": int((att != flag).sum()), "categories": vc(cat) if len(cat) else None},
        "families_attempted_as_benign": vc(ruleA), "families_attempted_removed": vc(fam[~flag]),
        "nonfinite": {"rows": int(bad.sum()), "missing_cells": missing, "infinite_cells": infinite, "rows_by_family": vc(ruleA[bad])},
        "repeated_rows": {
            "features_and_label": int(rep.sum()), "features_only": int(repeats(full).sum()),
            "features_without_port_and_label": int(repeats(twin.astype(np.int64) * 1000 + lcode).sum()),
            "pct_features_and_label_by_family": {k: round(100 * float(rep[ruleA == k].mean()), 2) for k in sorted(set(ruleA))},
            "distinct_rows_by_family": {k: int((~rep & (ruleA == k)).sum()) for k in sorted(set(ruleA))}},
        "conflicting_labels": {"raw_label": conflicts(full, lab), "family_attempted_as_benign": conflicts(full, ruleA),
                               "family_attempted_removed": conflicts(full[~flag], fam[~flag]),
                               "without_port_family_attempted_as_benign": conflicts(twin, ruleA)},
    }
    if maxlen:
        b = np.concatenate(big)
        res["max_packet_payload_over_1514_pct"] = {k: round(100 * float((b[ruleA == k] > 1514).mean()), 2) for k in sorted(set(ruleA))}
        res["max_packet_payload_over_1460_pct"] = {k: round(100 * float((b[ruleA == k] > 1460).mean()), 2) for k in sorted(set(ruleA))}
    if ip:
        g = pd.DataFrame({"c": np.concatenate(conv), "f": ruleA})
        size = g.groupby("c").size()
        res["conversations"] = {
            "definition": "same day, protocol and address:port pair in either direction",
            "total": int(len(size)), "with_more_than_one_flow": int((size > 1).sum()),
            "rows_in_those": int(size[size > 1].sum()),
            "by_family": {k: int(v) for k, v in g.groupby("f")["c"].nunique().items()},
            "with_more_than_one_family": int((g.drop_duplicates().groupby("c").size() > 1).sum())}
        res["timestamps"] = times
    res["peak_memory_gb"] = peak_gb(); res["seconds"] = round(time.time() - t0, 1)
    out = V2 / "results" / "phase2" / f"audit_{code}.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
