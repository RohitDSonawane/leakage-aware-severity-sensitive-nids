"""Assign every flow to a fold (P1, P2, P3, P6) or a role (P4, P5).

Usage: python make_splits.py    (needs the three index files)
Writes data/splits/<code>_splits.parquet, in the same row order as the index,
and results/phase3/split_manifest.json with a checksum of every column.
P7 needs no column: roles.py derives it from P3 and the tool name.
"""
import hashlib
import heapq
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from common import V2

CFG = json.loads((V2 / "configs/splits.json").read_text(encoding="utf-8"))
K, SEED = CFG["folds"], CFG["seed"]
TRAIN, VAL, TEST, OUT = 0, 1, 2, -1
CODES = ("O17L", "W17", "R17")


def rng(*name):
    return np.random.default_rng([SEED, *hashlib.sha256("/".join(name).encode()).digest()[:8]])


def spread(stratum, r):
    """Shuffle, then deal items to folds in turn, one stratum after another."""
    order = np.lexsort((r.random(len(stratum)), stratum))
    fold = np.empty(len(stratum), dtype=np.int8)
    fold[order] = (np.arange(len(stratum)) + r.integers(K)) % K
    return fold


def grouped(group, stratum, r):
    """Whole groups to folds, largest first, each to the fold with least of its stratum."""
    g = pd.DataFrame({"g": group, "s": stratum}).groupby("g").agg(s=("s", "min"), n=("s", "size"))
    g = g.iloc[r.permutation(len(g))].sort_values("n", ascending=False, kind="stable")
    s, n, fold = g["s"].to_numpy(), g["n"].to_numpy(), np.empty(len(g), dtype=np.int8)
    heaps = {v: [(0, int(k)) for k in r.permutation(K)] for v in np.unique(s)}
    for i in range(len(g)):
        h = heaps[s[i]]
        load, k = h[0]
        fold[i] = k
        heapq.heapreplace(h, (load + int(n[i]), k))
    return pd.Series(fold, index=g.index)


def rarity(tools):
    """0 = rarest tool, so the minimum over a group is its rarest member."""
    order = tools.value_counts(ascending=True).index
    return tools.map({t: i for i, t in enumerate(order)}).astype(int).to_numpy()


def conversation_folds(index):
    """One fold per conversation, the same in all three releases."""
    keys = None
    for code in CODES:
        d = pd.DataFrame({"conv": index[code]["conv"], code: rarity(index[code]["tool"])})
        s = d.groupby("conv")[code].min().to_frame()
        keys = s if keys is None else keys.join(s, how="outer")
    keys = keys.fillna(99).astype(np.int64).sort_index()
    # Rarest in R17 first, then what the older releases call the same group.
    stratum = keys["R17"] * 10000 + keys["O17L"] * 100 + keys["W17"]
    return pd.Series(spread(stratum.to_numpy(), rng("P3")), index=keys.index)


def minute(t):
    return (t.dt.hour * 60 + t.dt.minute).to_numpy()


def hm(s):
    return int(s[:2]) * 60 + int(s[3:])


def segments(r17):
    """Per day: (first minute, end minute, tool or None, [(validation start, test start) x 5])."""
    c, out = CFG["P4"], {}
    share_val, gap = c["validation_share_of_earlier_part"], c["gap_minutes"]
    m = minute(r17["start"])
    for day in ("monday", "tuesday", "wednesday", "thursday", "friday"):
        rows, last = [], 0
        for tool, a, b in [(t, hm(a), hm(b)) for t, a, b in c["windows"].get(day, [])] + [(None, 1440, 1440)]:
            if a > last:
                rows.append((last, a, None))
            if tool:
                rows.append((a, b, tool))
            last = b
        out[day] = []
        for a, b, tool in rows:
            sel = (r17["day"] == day).to_numpy() & (m >= a) & (m < b)
            if tool:
                sel &= (r17["tool"] == tool).to_numpy()
            ms = np.sort(m[sel])
            if not len(ms):
                continue
            if tool:
                before = np.array([np.searchsorted(ms, x) for x in range(a, b + 1)]) / len(ms)
            else:  # quiet period: by clock time between its first and last flow
                lo, hi = ms[0], ms[-1] + 1
                before = np.clip((np.arange(a, b + 1) - lo) / (hi - lo), 0, 1)
            cuts = []
            for share in c["test_starts_after_share"]:
                t = a + int(np.argmin(np.abs(before - share)))
                train_end = before[max(t - gap - a, 0)]
                v = a + int(np.argmin(np.abs(before[: max(t - gap - a, 0) + 1] - (1 - share_val) * train_end)))
                cuts.append((v, t))
            out[day].append((a, b, tool, cuts))
    return out


def time_roles(d, segs):
    gap, allowed = CFG["P4"]["gap_minutes"], CFG["P4"]["also_allowed"]
    m, day, tool = minute(d["start"]), d["day"].astype(str).to_numpy(), d["tool"].astype(str).to_numpy()
    whole = d["start"].dt.floor("min").eq(d["start"]).groupby(d["file"], observed=True).transform("all").to_numpy()
    sec = (d["start"] - d["start"].dt.normalize()).dt.total_seconds().to_numpy()
    # Latest possible end: files with minute-only times may start up to 60 s later.
    end = sec + np.where(whole, 60, 0) + np.maximum(d["duration"].to_numpy(), 0)
    roles = np.full((len(d), 5), OUT, dtype=np.int8)
    stray = np.zeros(len(d), dtype=bool)
    for dname, rows in segs.items():
        for a, b, t0, cuts in rows:
            s = (day == dname) & (m >= a) & (m < b)
            bad = s & (tool != "benign") & (tool != t0) & np.array([allowed.get(x) != t0 or t0 is None for x in tool])
            stray |= bad
            s &= ~bad
            for i, (v, t) in enumerate(cuts):
                roles[s & (m < v), i] = TRAIN
                roles[s & (m >= v) & (m < t - gap), i] = VAL
                roles[s & (m < t) & (end >= t * 60), i] = OUT   # still running when the test begins
                roles[s & (m < v) & (end >= v * 60), i] = OUT   # still running when validation begins
                roles[s & (m >= t), i] = TEST
    return roles, stray


def host_roles(d):
    hosts = CFG["P5"]["hosts"]
    use = ((d["day"] == CFG["P5"]["day"]) & d["family"].isin(["Benign", "Bot"])).to_numpy()
    src, dst = d["src"].astype(str).to_numpy(), d["dst"].astype(str).to_numpy()
    on = [use & ((src == h) | (dst == h)) for h in hosts]
    roles = np.full((len(d), 5), OUT, dtype=np.int8)
    for i in range(5):
        roles[use, i] = TRAIN
        roles[on[(i + 1) % 5], i] = VAL
        roles[on[i], i] = TEST
    return roles


def main():
    index = {}
    for code in CODES:
        index[code] = pd.read_parquet(V2 / f"data/splits/{code}_index.parquet")
        index[code]["start"] += pd.Timedelta(hours=CFG["clock_hours_to_local"].get(code, 0))
    conv, segs = conversation_folds(index), segments(index["R17"])
    man = {"seed": SEED, "P4_segments": {d: [{"from": f"{a//60:02}:{a%60:02}", "to": f"{b//60:02}:{b%60:02}", "tool": t,
           "test_starts": [f"{y//60:02}:{y%60:02}" for _, y in c], "validation_starts": [f"{x//60:02}:{x%60:02}" for x, _ in c]}
           for a, b, t, c in rows] for d, rows in segs.items()}, "sets": {}}
    for code, d in index.items():
        rare, out = rarity(d["tool"]), pd.DataFrame(index=d.index)
        if code != "W17":  # W17 is a middle step, used with P2 and P3 only
            out["P1"] = spread(rare, rng("P1", code))
        first = ~pd.DataFrame({"v": d["vec"], "l": d["label"]}).duplicated().to_numpy()
        vf = grouped(d["vec"].to_numpy()[first], rare[first], rng("P2", code))
        out["P2"] = np.where(first, d["vec"].map(vf).to_numpy(), OUT).astype(np.int8)
        out["P3"] = d["conv"].map(conv).to_numpy().astype(np.int8)
        if code != "W17":
            out["P6"] = d["twin"].map(grouped(d["twin"].to_numpy(), rare, rng("P6", code))).to_numpy().astype(np.int8)
            roles, stray = time_roles(d, segs)
            hosts = host_roles(d)
            for i in range(5):
                out[f"P4_{i}"], out[f"P5_{i}"] = roles[:, i], hosts[:, i]
        out.to_parquet(V2 / f"data/splits/{code}_splits.parquet", compression="zstd")
        man["sets"][code] = {"rows": len(d), "P4_attack_rows_outside_their_window": d["tool"][stray].value_counts()[lambda v: v > 0].to_dict() if code != "W17" else None,
                             "sha256": {c: hashlib.sha256(out[c].to_numpy().tobytes()).hexdigest() for c in out}}
        print(code, man["sets"][code]["P4_attack_rows_outside_their_window"], flush=True)
    (V2 / "results/phase3/split_manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    for day, rows in man["P4_segments"].items():
        for r in rows:
            if r["tool"]:
                print(day, r["tool"], r["from"], r["to"], "test", r["test_starts"], "val", r["validation_starts"])


if __name__ == "__main__":
    main()
