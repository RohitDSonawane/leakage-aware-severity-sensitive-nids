"""Try to break every split. Usage: python check_splits.py O17L|W17|R17

1. Guarantee: each protocol must show zero of the overlap it is meant to prevent.
2. Leak table: how much of every overlap the other protocols still contain.
3. Independent groups per family in the test part.
Exits with an error if any guarantee fails.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from common import INTERIM, V2
from make_splits import CFG
from roles import TOOLS, roles

code = sys.argv[1]
d = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet")
fam, tool = d["family"].astype(str).to_numpy(), d["tool"].astype(str).to_numpy()
fails, res = [], {"dataset": code, "guarantees": {}, "overlap_pct_of_test_rows": {}, "family_rows": {}, "independent_test_groups": {}}


def check(name, bad):
    res["guarantees"][name] = int(bad)
    if bad:
        fails.append(f"{name}: {bad}")


# Rebuild conversations from the raw columns, without the index code or its hashes.
raw = []
for f in sorted((INTERIM / code).glob("*.parquet")):
    t = pq.read_table(f, columns=["Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol"]).to_pandas()
    ips = pd.factorize(pd.concat([t["Src IP"], t["Dst IP"]], ignore_index=True))[1]
    s = pd.Index(ips).get_indexer(t["Src IP"]).astype(np.int64) * 65536 + t["Src Port"].astype(np.int64).to_numpy()
    e = pd.Index(ips).get_indexer(t["Dst IP"]).astype(np.int64) * 65536 + t["Dst Port"].astype(np.int64).to_numpy()
    raw.append(pd.DataFrame({"day": f.stem.split("-")[0].split(".")[0].lower(), "ip": t["Src IP"].astype(str).to_numpy(),
                             "lo": np.minimum(s, e), "hi": np.maximum(s, e), "p": t["Protocol"].astype(np.int16).to_numpy(), "f": f.stem}))
raw = pd.concat(raw, ignore_index=True)
check("index rows line up with the raw files", int((raw["ip"].to_numpy() != d["src"].astype(str).to_numpy()).sum()) + abs(len(raw) - len(d)))
own = raw.groupby(["f", "lo", "hi", "p"], sort=False).ngroup().to_numpy()   # per file: ip codes are per file
del raw
pairs = pd.DataFrame({"o": own, "c": d["conv"]}).drop_duplicates()
check("one conversation id per raw address pair", int(pairs["o"].duplicated().sum()))

plabel = pd.factorize(d["label"])[0]
KEYS = {"conversation": pd.factorize(d["conv"])[0], "identical_features": d["vec"].to_numpy(), "features_without_port": d["twin"].to_numpy()}
MUST = {"P2": "identical_features", "P3": "conversation", "P6": "features_without_port"}


def seen(key, part, other):
    flag = np.zeros(key.max() + 1, dtype=bool)
    flag[key[other]] = True
    return flag[key[part]]


plan = {p: 5 for p in (("P2", "P3") if code == "W17" else ("P1", "P2", "P3", "P4", "P5", "P6"))}
if code != "W17":
    plan["P7"] = len(TOOLS)
local = d["start"] + pd.Timedelta(hours=CFG["clock_hours_to_local"].get(code, 0))
sec = (local - local.dt.normalize()).dt.total_seconds().to_numpy()
last = np.floor(sec) + np.maximum(d["duration"].to_numpy(), 0)   # P4 is re-checked below from the raw clock
man = json.loads((V2 / "results/phase3/split_manifest.json").read_text(encoding="utf-8"))
day = d["day"].astype(str).to_numpy()

for p, n in plan.items():
    over, counts, groups, tested = {k: [] for k in KEYS}, [], [], np.zeros(len(d), dtype=np.int8)
    for r in range(n):
        role = roles(code, p, r)
        tr, va, te = role == 0, role == 1, role == 2
        tested += te
        name = f"{p} repeat {r}"
        if not (tr.any() and va.any() and te.any()):
            fails.append(name + " has an empty part")
        if p in MUST:
            k = KEYS[MUST[p]]
            check(f"{name}: test flows sharing {MUST[p]} with training or validation", seen(k, te, tr | va).sum())
            check(f"{name}: validation flows sharing {MUST[p]} with training", seen(k, va, tr).sum())
        if p == "P5":
            h = CFG["P5"]["hosts"][r]
            check(f"{name}: training or validation flows touching the held-out host", ((tr | va) & ((d["src"] == h) | (d["dst"] == h)).to_numpy()).sum())
        if p == "P7":
            check(f"{name}: training or validation flows of {TOOLS[r]}", ((tr | va) & (tool == TOOLS[r])).sum())
        if p == "P4":
            bad = badv = 0
            for dn, rows in man["P4_segments"].items():
                for s in rows:
                    lo, hi = (int(s[x][:2]) * 3600 + int(s[x][3:]) * 60 for x in ("from", "to"))
                    w = (day == dn) & (sec >= lo) & (sec < hi)
                    if (w & te).any():
                        bad += int((last[w & (tr | va)] >= sec[w & te].min()).sum())
                    if (w & va).any():
                        badv += int((last[w & tr] >= sec[w & va].min()).sum())
            check(f"{name}: training or validation flows still active when the test begins", bad)
            check(f"{name}: training flows still active when validation begins", badv)
        for k, v in KEYS.items():
            s = pd.Series(seen(v, te, tr | va)).groupby(fam[te]).mean() * 100
            s["All"] = 100 * seen(v, te, tr | va).mean()
            over[k].append(s)
        counts.append(pd.DataFrame({"train": pd.Series(fam[tr]).value_counts(), "val": pd.Series(fam[va]).value_counts(), "test": pd.Series(fam[te]).value_counts()}))
        # For P6 the independent unit is the feature twin; otherwise the conversation.
        g = KEYS["features_without_port" if p == "P6" else "conversation"]
        groups.append(pd.DataFrame({"f": fam[te], "g": g[te]}).drop_duplicates().groupby("f").size())
    if p in ("P1", "P3", "P6"):
        check(f"{p}: rows not tested exactly once over the five repeats", (tested != 1).sum())
    if p == "P2":
        dup = pd.DataFrame({"v": d["vec"], "l": plabel}).duplicated().to_numpy()
        check("P2: rows kept or dropped wrongly by deduplication", (tested != ~dup).sum())
    frame = lambda x: pd.concat(x, axis=1).fillna(0)
    res["overlap_pct_of_test_rows"][p] = {k: frame(v).mean(axis=1).round(2).to_dict() for k, v in over.items()}
    res["family_rows"][p] = [c.fillna(0).astype(int).T.to_dict() for c in counts]
    res["independent_test_groups"][p] = frame(groups).astype(int).T.agg(["min", "max", "sum"]).to_dict()

res["failed"] = fails
(V2 / f"results/phase3/check_{code}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(code, "guarantees checked:", len(res["guarantees"]), "failed:", fails or "none")
