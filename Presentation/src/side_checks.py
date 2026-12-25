"""Small extra measurements that explain results on the slides. Training and validation rows only; the test parts stay closed.
usage: side_checks.py data | swap | swap2   ->  side_<name>.json"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE = Path(__file__).resolve().parent
V2 = HERE.parents[1] / "NIDS_Project/v2"
sys.path.insert(0, str(V2 / "src/transfer"))
from core6 import NAMES, Pool18, Cell, fit, training, setting

N = {c: i for i, c in enumerate(NAMES)}


def facts():
    out, srv = {}, "205.174.165.73"
    X = {v: np.load(V2 / f"data/matrix/{v}.npy", mmap_mode="r") for v in ("O17L", "R17", "R18")}
    ix = {v: pd.read_parquet(V2 / f"data/splits/{v}_index.parquet") for v in ("O17L", "R17")}
    ix["R18"] = pd.read_parquet(V2 / "data/splits/R18_pool.parquet")
    for v in ("O17L", "R17"):
        d = ix[v]; m = (d["src"].astype(str) == srv) | (d["dst"].astype(str) == srv)
        out[f"server_flows_{v}"] = d[m].groupby([d["day"].astype(str), d["label"].astype(str)], observed=True).size().rename(lambda x: str(x)).to_dict()
        out[f"server_flows_{v}"] = {" / ".join(k) if isinstance(k, tuple) else k: int(n) for k, n in out[f"server_flows_{v}"].items()}
        s = d[d.family.astype(str) == "Port Scan"]
        out[f"scan_rows_per_conv_{v}"] = {str(t): [int(len(g)), int(g["conv"].nunique()), round(100 * float(g["conv"].duplicated(keep=False).mean()), 2)] for t, g in s.groupby(s.tool.astype(str))}
    # conversations of the 1,966 original Bot rows: what are they in the repaired release?
    o, r = ix["O17L"], ix["R17"]
    bc = set(o.loc[o.family.astype(str) == "Bot", "conv"])
    out["orig_bot_conversations"] = len(bc)
    q = r[r["conv"].isin(bc)]
    out["same_conversations_in_R17"] = {str(k): int(n) for k, n in q["label"].astype(str).value_counts().items()}
    # large packets by flow length
    mx, pk = N["Packet Length Max"], [N["Total Fwd Packet"], N["Total Bwd packets"]]
    for v in ("O17L", "R17"):
        for f in ("DoS", "DDoS"):
            i = np.flatnonzero(ix[v].family.astype(str) == f); big = X[v][:, mx][i] > 1460; n = X[v][:, pk[0]][i] + X[v][:, pk[1]][i]
            b = X[v][:, N["Total Length of Bwd Packet"]][i]
            out[f"big_{v}_{f}"] = {"all": round(100 * big.mean(), 1), "share_no_reply_bytes": round(100 * float((b == 0).mean()), 1), "big_if_reply": round(100 * float(big[b > 0].mean()), 1), "big_if_no_reply": round(100 * float(big[b == 0].mean()), 1) if (b == 0).any() else None, "median_packets": float(np.median(n))}
    for v, t in (("R17", "ssh patator"), ("R18", "ssh bruteforce"), ("R17", "bot"), ("R18", "bot ares"), ("R17", "dos hulk"), ("R18", "dos hulk"), ("R17", "dos slowloris"), ("R18", "dos slowloris")):
        i = np.flatnonzero(ix[v].tool.astype(str) == t); x = np.asarray(X[v][i])
        out[f"median_{v}_{t}"] = {c: float(np.median(x[:, N[c]])) for c in ("Flow Duration", "Total Fwd Packet", "Total Bwd packets", "Total Length of Fwd Packet", "Total Length of Bwd Packet", "Flow IAT Max", "Flow IAT Mean")}
    d = ix["R18"]; d = d[d.family.astype(str).isin(["DoS", "DDoS"])]
    out["flood_flows_2018"] = {str(k): int(round(n)) for k, n in d.groupby(d.tool.astype(str))["weight"].sum().items()}
    return out


def swap():
    """Give 2018 Hulk flows the 2017 reply sizes (and the reverse). If the size carries the lesson, the answer must flip."""
    size = [i for c, i in N.items() if c in ("Total Length of Bwd Packet", "Bwd Packet Length Max", "Bwd Packet Length Min", "Bwd Packet Length Mean", "Bwd Packet Length Std", "Bwd Segment Size Avg", "Subflow Bwd Bytes",
            "Packet Length Max", "Packet Length Min", "Packet Length Mean", "Packet Length Std", "Packet Length Variance", "Average Packet Size", "Flow Bytes/s", "Bwd Bytes/Bulk Avg", "Bwd Bulk Rate Avg", "Bwd Packet/Bulk Avg")]
    time = [i for c, i in N.items() if "IAT" in c or c == "Flow Duration" or c.startswith(("Active", "Idle"))]
    out = {"size_features": [NAMES[i] for i in size], "time_features": [NAMES[i] for i in time], "runs": []}
    t17 = pd.read_parquet(V2 / "data/splits/R17_index.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
    t18 = pd.read_parquet(V2 / "data/splits/R18_pool.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
    for rep in range(3):
        rng = np.random.default_rng([7, rep]); c17, p18 = Cell("R17", "P3", rep), Pool18(rep)
        pick = lambda idx, t, name: rng.choice(idx[t[idx] == name], 5000, replace=(t[idx] == name).sum() < 5000)
        a17, a18 = c17.rows(np.sort(pick(c17.val, t17, "dos hulk"))), p18.rows(np.sort(pick(p18.val, t18, "dos hulk")))
        ben = p18.rows(np.sort(rng.choice(p18.val[t18[p18.val] == "benign"], 20000, replace=False)))
        x, y = training("R17", rep)
        keep = [i for i in range(len(NAMES)) if i not in size]
        for m in ("RF", "GB"):
            f, g = fit(m, setting("R17", rep, m), x, y, rep), fit(m, setting("R17", rep, m), x[:, keep], y, rep)
            hit = lambda z: round(100 * float((f.predict(z) != 0).mean()), 1)
            def give(z, src, cols): z = z.copy(); z[:, cols] = src[:, cols]; return z
            row = {"repeat": rep, "model": m, "hulk17": hit(a17), "hulk18": hit(a18), "hulk18_with_2017_sizes": hit(give(a18, a17, size)), "hulk18_with_2017_times": hit(give(a18, a17, time)),
                   "hulk17_with_2018_sizes": hit(give(a17, a18, size)), "hulk17_with_2018_times": hit(give(a17, a18, time)), "benign18": hit(ben),
                   "without_sizes_hulk17": round(100 * float((g.predict(a17[:, keep]) != 0).mean()), 1), "without_sizes_hulk18": round(100 * float((g.predict(a18[:, keep]) != 0).mean()), 1), "without_sizes_benign18": round(100 * float((g.predict(ben[:, keep]) != 0).mean()), 1)}
            out["runs"].append(row); print(row, flush=True)
    return out


def hist():
    """Reply sizes of Hulk flows in both years, and of normal web traffic: share of flows per size bin (12 bins for each factor of ten)."""
    out, j = {"log10_edges": [round(k / 12, 4) for k in range(12, 61)]}, N["Total Length of Bwd Packet"]
    for v, f, t in (("R17", "R17_index", "dos hulk"), ("R18", "R18_pool", "dos hulk"), ("R17", "R17_index", "benign"), ("R18", "R18_pool", "benign")):
        d = pd.read_parquet(V2 / f"data/splits/{f}.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
        X = np.load(V2 / f"data/matrix/{v}.npy", mmap_mode="r"); i = np.flatnonzero(d == t); x = np.asarray(X[:, j])[i]
        if t == "benign": x = x[np.asarray(X[:, N["Dst Port"]])[i] == 80]
        h = np.histogram(np.log10(np.maximum(x, 1)), np.arange(12, 61) / 12)[0]
        out[f"{v} {t}"] = {"flows": len(x), "median": float(np.median(x)), "below_10_bytes_pct": round(100 * float((x < 10).mean()), 1), "share_pct": [round(100 * float(k) / len(x), 2) for k in h]}
    return out


def swap2():
    """Same idea for SSH guessing and Bot: give the 2018 flows the 2017 times, or the 2017 sizes."""
    size = [i for c, i in N.items() if any(w in c for w in ("Length of", "Packet Length", "Segment Size Avg", "Packet Size", "Subflow Fwd Bytes", "Subflow Bwd Bytes", "Flow Bytes/s", "Bytes/Bulk", "Bulk Rate"))]
    time = [i for c, i in N.items() if "IAT" in c or c == "Flow Duration" or c.startswith(("Active", "Idle")) or c.endswith("Packets/s")]
    count = [i for c, i in N.items() if c in ("Total Fwd Packet", "Total Bwd packets", "Fwd Header Length", "Bwd Header Length", "Fwd Act Data Pkts", "Subflow Fwd Packets", "Subflow Bwd Packets") or c.endswith("Flag Count") or c.endswith("Flags")]
    port = [i for c, i in N.items() if c in ("Dst Port", "FWD Init Win Bytes", "Bwd Init Win Bytes", "Fwd Seg Size Min")]
    out = {"groups": {k: [NAMES[i] for i in v] for k, v in (("size", size), ("time", time), ("count", count), ("port and window", port))}, "runs": []}
    t17 = pd.read_parquet(V2 / "data/splits/R17_index.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
    t18 = pd.read_parquet(V2 / "data/splits/R18_pool.parquet", columns=["tool"])["tool"].astype(str).to_numpy()
    for rep in range(3):
        rng = np.random.default_rng([8, rep]); c17, p18 = Cell("R17", "P3", rep), Pool18(rep)
        pick = lambda idx, t, name: rng.choice(idx[t[idx] == name], 5000, replace=(t[idx] == name).sum() < 5000)
        x, y = training("R17", rep)
        for m in ("RF", "GB"):
            f = fit(m, setting("R17", rep, m), x, y, rep)
            hit = lambda z: round(100 * float((f.predict(z) != 0).mean()), 1)
            for a, b in (("ssh patator", "ssh bruteforce"), ("bot", "bot ares")):
                u, v = c17.rows(pick(c17.val, t17, a)), p18.rows(pick(p18.val, t18, b))
                row = {"repeat": rep, "model": m, "attack": a, "home17": hit(u), "as_is18": hit(v)}
                for k, g in (("size", size), ("time", time), ("count", count), ("port and window", port), ("time and size", time + size), ("time, size and count", time + size + count)):
                    z = v.copy(); z[:, g] = u[:, g]; row["2018 with 2017 " + k] = hit(z)
                out["runs"].append(row); print(row, flush=True)
    return out


if __name__ == "__main__":
    k = sys.argv[1]; (HERE / f"side_{k}.json").write_text(json.dumps({"data": facts, "swap": swap, "swap2": swap2, "hist": hist}[k](), indent=1), encoding="utf-8")
