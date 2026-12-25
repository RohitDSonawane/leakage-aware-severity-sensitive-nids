"""Phase 2 follow-up: published counts, conversation structure and feature twins.

Usage: python audit_checks.py R17|W17|O17L   (run audit.py first)
"""
import json
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from common import INTERIM, V2, clean_label, day_of, family, feature_columns, is_attempted, parse_times, row_digests

# WTMC-2021 page: counts after removing rows with missing or infinite values.
WTMC = {"BENIGN": 1657069, "FTP-Patator": 3973, "FTP-Patator - Attempted": 11, "SSH-Patator": 2980, "SSH-Patator - Attempted": 8,
        "DoS GoldenEye": 7567, "DoS GoldenEye - Attempted": 80, "DoS Hulk": 158469, "DoS Hulk - Attempted": 579,
        "DoS Slowhttptest": 1742, "DoS Slowhttptest - Attempted": 3367, "DoS slowloris": 4001, "DoS slowloris - Attempted": 1706,
        "Heartbleed": 11, "Web Attack - Brute Force": 151, "Web Attack - Brute Force - Attempted": 1214, "Web Attack - XSS": 27,
        "Web Attack - XSS - Attempted": 652, "Web Attack - Sql Injection": 12, "Infiltration": 32, "Infiltration - Attempted": 16,
        "Bot": 738, "Bot - Attempted": 1470, "PortScan": 159023, "DDoS": 95123}
# RobustNIDS results page (Kotnis 2026), CNS-2022 release, Attempted as Benign.
KOTNIS = {"DDoS": 95144, "DoS": 171634, "Brute Force": 6933, "Bot": 736, "Web Attack": 104, "Port Scan": 230833,
          "Heartbleed": 11, "Infiltration": 36}


def main(code):
    parts = []
    for f in sorted((INTERIM / code).glob("*.parquet")):
        feats = feature_columns(pq.read_schema(f).names)
        x = np.column_stack([c.to_numpy(zero_copy_only=False) for c in pq.read_table(f, columns=feats).columns])
        d = pq.read_table(f, columns=["Src IP", "Src Port", "Dst IP", "Dst Port", "Protocol", "Timestamp", "Label"]).to_pandas()
        d["finite"] = np.isfinite(x).all(axis=1)
        d["dur"] = x[:, feats.index("Flow Duration")] / 1e6
        twin = row_digests(x[:, [i for i, c in enumerate(feats) if c != "Dst Port"]])
        del x
        d["twin"] = [v.tobytes() for v in twin]
        d["Label"] = d["Label"].map({v: clean_label(v) for v in d["Label"].unique()})
        d["t"] = parse_times(d["Timestamp"], code)
        a = d["Src IP"] + ":" + d["Src Port"].astype(int).astype(str)
        b = d["Dst IP"] + ":" + d["Dst Port"].astype(int).astype(str)
        d["conv"] = pd.util.hash_array((day_of(f.stem) + "|" + pd.Series(np.where(a < b, a + "|" + b, b + "|" + a)) + "|" + d["Protocol"].astype(str)).to_numpy(dtype=object))
        parts.append(d[["Label", "finite", "dur", "twin", "t", "conv"]])
    d = pd.concat(parts, ignore_index=True)
    d["fam"] = d["Label"].map({v: "Benign" if is_attempted(v) else family(v) for v in d["Label"].unique()})
    d["twin"] = pd.factorize(d["twin"])[0]
    res = {"dataset": code}
    if code == "W17":
        n = d[d["finite"]]["Label"].value_counts()
        res["published_vs_ours"] = {k: [v, int(n.get(k, 0))] for k, v in WTMC.items()}
    else:
        n = d["fam"].value_counts()
        ref = KOTNIS
        if code == "O17L":  # reference is the MachineLearningCSV copy of the same flows
            ref = json.loads((V2 / "results/phase2/audit_O17.json").read_text(encoding="utf-8"))["families_attempted_as_benign"]
        res["published_vs_ours"] = {k: [v, int(n.get(k, 0))] for k, v in ref.items()}
    res["mismatches"] = {k: v for k, v in res["published_vs_ours"].items() if v[0] != v[1]}
    # Gap between the end of one flow and the start of the next in the same conversation.
    s = d.sort_values(["conv", "t"], kind="stable")
    same = s["conv"].eq(s["conv"].shift())
    gap = (s["t"] - s["t"].shift()).dt.total_seconds() - s["dur"].shift()
    res["conversation_structure"] = {}
    for fam, g in s.assign(gap=gap.where(same)).groupby("fam"):
        size = g.groupby("conv").size()
        q = g["gap"].dropna()
        res["conversation_structure"][fam] = {
            "flows": int(len(g)), "conversations": int(len(size)), "largest": int(size.max()),
            "gap_seconds_median": None if q.empty else round(float(q.median()), 2),
            "share_of_gaps_over_1s_pct": None if q.empty else round(100 * float((q > 1).mean()), 1),
            "share_of_gaps_over_60s_pct": None if q.empty else round(100 * float((q > 60).mean()), 1),
            "distinct_feature_twins": int(g["twin"].nunique()),
            "rows_sharing_a_twin_pct": round(100 * float(g["twin"].duplicated(keep=False).mean()), 2)}
    mix = d.drop_duplicates(["conv", "fam"]).groupby("conv")["fam"].agg(lambda v: " + ".join(sorted(v)))
    res["mixed_conversations"] = {k: int(v) for k, v in mix[mix.str.contains(r"\+")].value_counts().items()}
    (V2 / "results" / "phase2" / f"checks_{code}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    del res["published_vs_ours"]
    print(json.dumps(res, indent=None).replace('}, "', '},\n "'))


if __name__ == "__main__":
    main(sys.argv[1])
