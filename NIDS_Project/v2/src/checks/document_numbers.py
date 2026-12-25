"""Four numbers used in the documents that no other result file holds.

Usage: python document_numbers.py     Reads saved files only. Trains nothing, scores nothing.

1. Version 1: feature vectors that are in both the training and the test part.
2. Version 1: port-scan test rows that match a training row, with and without the destination port.
3. Version 2: flows wrongly called Bot in O17L (split P3, Random Forest), and how many involve the botnet's server.
4. Version 2: the labels that the repaired data (R17) gives to the conversations of those server flows.
"""
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

V2 = Path(__file__).resolve().parents[2]
V1 = V2.parent / "data"
CLEANED = V1 / "cleaned/cleaned_dataset.parquet"
MANIFEST = V1 / "stage_b/partitions/partition_manifest.parquet"
INDEX = V2 / "data/splits/O17L_index.parquet"
INDEX_R17 = V2 / "data/splits/R17_index.parquet"
SPLITS = V2 / "data/splits/O17L_splits.parquet"
SERVER = "205.174.165.73"
FAMILIES = ["Benign", "DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan", "Infiltration", "Heartbleed"]  # as in selection/lib.py


def fingerprints(columns):
    """128-bit fingerprint of each row's exact values, in file order."""
    out = []
    for batch in pq.ParquetFile(CLEANED).iter_batches(batch_size=200_000, columns=columns):
        x = np.column_stack([c.to_numpy(zero_copy_only=False).astype(np.float64) for c in batch.columns])
        assert not np.isnan(x).any()
        x = np.ascontiguousarray(x + 0.0)  # -0.0 becomes 0.0
        out += [hashlib.blake2b(row, digest_size=16).digest() for row in x]
    return np.array(out, dtype="S16").view("V16")


def label_sets(keys, labels):
    d = {}
    for k, y in zip(keys.tolist(), labels.tolist()):
        d.setdefault(k, set()).add(y)
    return d


def version_1():
    features = [c for c in pq.ParquetFile(CLEANED).schema_arrow.names if c not in ("Label", "__source_file__")]
    m = pd.read_parquet(MANIFEST, columns=["row_id", "Label", "partition"])
    label = m["Label"].to_numpy(dtype=object)
    assert (m["row_id"].to_numpy() == np.arange(len(m))).all()
    assert (pd.read_parquet(CLEANED, columns=["Label"])["Label"].to_numpy(dtype=object) == label).all()
    train, test = (m["partition"] == "train").to_numpy(), (m["partition"] == "test").to_numpy()
    scan = test & (label == "PortScan")

    keys = fingerprints(features)
    a, b = label_sets(keys[train], label[train]), label_sets(keys[test], label[test])
    both = a.keys() & b.keys()
    shared = {"features_compared": len(features), "distinct_vectors_in_both": len(both),
              "of_these_with_no_label_in_common": sum(not (a[k] & b[k]) for k in both),
              "training_rows": int(train.sum()), "test_rows": int(test.sum())}

    with_port = sum(k in a for k in keys[scan].tolist())
    keys = fingerprints([c for c in features if c != "Destination Port"])
    a = label_sets(keys[train], label[train])
    hits = [a[k] for k in keys[scan].tolist() if k in a]
    n = int(scan.sum())
    copies = {"port_scan_test_rows": n, "match_a_training_row_with_port": with_port, "match_a_training_row_without_port": len(hits),
              "without_port_pct": round(100 * len(hits) / n, 1), "without_port_and_training_row_is_port_scan": sum("PortScan" in h for h in hits)}
    return shared, copies


def bot_alarms():
    d = pd.read_parquet(INDEX, columns=["family", "src", "dst", "conv"])
    fold = pd.read_parquet(SPLITS, columns=["P3"])["P3"].to_numpy()
    per, convs = [], []
    for r in range(5):
        t = d[fold == r]
        pred = np.load(V2 / f"data/pred/O17L_P3_r{r}_RF.npz")["pred"]
        assert len(pred) == len(t)
        false = t[(pred == FAMILIES.index("Bot")) & (t["family"] != "Bot").to_numpy()]
        server = (false["src"].astype(str) == SERVER) | (false["dst"].astype(str) == SERVER)
        convs += false["conv"][server].tolist()
        per.append({"repeat": r, "false_bot_alarms": len(false), "with_the_server": int(server.sum())})
    n, k = sum(p["false_bot_alarms"] for p in per), sum(p["with_the_server"] for p in per)
    return {"server": SERVER, "false_bot_alarms": n, "with_the_server": k, "with_the_server_pct": round(100 * k / n, 1), "per_repeat": per,
            "labels_in_R17_of_the_server_flows": labels_in_r17(convs)}


def labels_in_r17(convs):
    """How many of these O17L flows have which label(s) in R17, matched by conversation ("conv")."""
    d = pd.read_parquet(INDEX_R17, columns=["label", "conv"])
    d = d[d["conv"].isin(convs)]
    of = d["label"].astype(str).groupby(d["conv"]).agg(lambda s: " + ".join(sorted(set(s))))
    return pd.Series([of.get(c, "not in R17") for c in convs]).value_counts().to_dict()


if __name__ == "__main__":
    shared, copies = version_1()
    res = {"measured_on": date.today().isoformat(),
           "inputs": [p.relative_to(V2.parent).as_posix() for p in (CLEANED, MANIFEST, INDEX, SPLITS, INDEX_R17)] + ["v2/data/pred/O17L_P3_r0_RF.npz to r4"],
           "version_1_shared_vectors": shared, "version_1_port_scan_near_copies": copies, "version_2_false_bot_alarms": bot_alarms()}
    out = V2 / "results/checks/document_numbers.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1))
