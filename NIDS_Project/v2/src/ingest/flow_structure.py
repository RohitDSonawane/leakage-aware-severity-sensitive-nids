"""How the original tool cut DoS and DDoS connections, compared with W17.

Usage: python flow_structure.py   (needs O17L and W17 parquet files)
"""
import json

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import INTERIM, V2, clean_label, family, is_attempted, parse_times

KEEP = ["Label", "Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol", "Timestamp", "Flow Duration", "Flow IAT Max", "FIN Flag Count", "SYN Flag Count"]
res = {}
for code in ("O17L", "W17"):
    res[code] = {}
    for day in ("Wednesday*", "Friday*"):
        parts = []
        for f in sorted((INTERIM / code).glob(day + ".parquet")):
            have = pq.read_schema(f).names
            fwd = "Total Fwd Packets" if "Total Fwd Packets" in have else "Total Fwd Packet"
            bwd = "Total Backward Packets" if "Total Backward Packets" in have else "Total Bwd packets"
            d = pq.read_table(f, columns=KEEP + [fwd, bwd]).to_pandas()
            d["packets"] = d[fwd] + d[bwd]
            lab = d["Label"].map({v: clean_label(v) for v in d["Label"].unique()})
            d["fam"] = lab.map({v: "Benign" if is_attempted(v) else family(v) for v in lab.unique()})
            parts.append(d)
        d = pd.concat(parts, ignore_index=True)
        d["t"] = parse_times(d["Timestamp"], code)
        a = d["Src IP"] + ":" + d["Src Port"].astype(int).astype(str)
        b = d["Dst IP"] + ":" + d["Dst Port"].astype(int).astype(str)
        d["conv"] = np.where(a < b, a + "|" + b, b + "|" + a) + "|" + d["Protocol"].astype(str)
        fam = "DoS" if day[0] == "W" else "DDoS"
        ids = d.loc[d["fam"] == fam, "conv"].unique()
        g = d[d["conv"].isin(ids)]  # every flow of any group that holds the attack
        k = g[g["fam"] == fam]
        dur, iat = k["Flow Duration"] / 1e6, k["Flow IAT Max"] / 1e6
        res[code][fam] = {
            "groups": int(len(ids)), "attack_flows": int(len(k)), "other_flows_in_groups": int(len(g) - len(k)),
            "duration_s_quartiles": [round(float(v), 2) for v in dur.quantile([.25, .5, .75])],
            "duration_over_60s_pct": round(100 * float((dur > 60).mean()), 1),
            "longest_silence_over_60s_pct": round(100 * float((iat > 60).mean()), 1),
            "packets_quartiles": k["packets"].quantile([.25, .5, .75]).tolist(),
            "packets_3_or_fewer_pct": round(100 * float((k["packets"] <= 3).mean()), 1),
            "packets_total_in_groups": int(g["packets"].sum()),
            "median_flows_per_group": float(g.groupby("conv").size().median())}
        print(code, fam, res[code][fam], flush=True)
(V2 / "results/phase2/flow_structure.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
