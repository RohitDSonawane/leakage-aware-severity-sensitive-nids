#!/usr/bin/env python3
"""
stage_e1_tier_recall.py — Sub-stage E.1: Severity Taxonomy & Tier-Level Recall
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_E_Implementation_Spec.md (§1)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.8.3)
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage_e_utils import (
    ALL_15_CLASSES,
    TIER_NAMES,
    PRIMARY_CLASS_TO_TIER,
    get_stage_e_paths,
    get_environment_metadata,
    load_and_verify_confusion_matrix,
    aggregate_to_tier_matrix,
    build_tier_index_array,
)


def run_e1_tier_recall(project_root: Path = None) -> dict:
    start_time = time.time()
    paths = get_stage_e_paths(project_root)

    print("=" * 80)
    print("STAGE E.1: SEVERITY TAXONOMY & TIER-LEVEL RECALL")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # -------------------------------------------------------------------
    # 1. Precondition verification & confusion matrix load
    # -------------------------------------------------------------------
    print("\n[STEP 1/4] Verifying preconditions and loading authoritative confusion matrix...")
    df_cm = load_and_verify_confusion_matrix(paths)
    C = df_cm.values.astype(int)

    # -------------------------------------------------------------------
    # 2. Build tier index array and aggregate to 5×5
    # -------------------------------------------------------------------
    print("\n[STEP 2/4] Building tier mapping and aggregating to 5×5 tier confusion matrix...")
    tau = build_tier_index_array(PRIMARY_CLASS_TO_TIER)

    C_tier = aggregate_to_tier_matrix(C, tau)
    print("  [OK] 5×5 Tier Confusion Matrix (rows=True Tier, cols=Predicted Tier):")
    tier_labels = [f"{TIER_NAMES[u]}({u})" for u in range(5)]
    df_tier = pd.DataFrame(C_tier, index=tier_labels, columns=tier_labels)
    print(df_tier.to_string())

    # Save tier-level confusion matrix
    df_tier.to_parquet(paths["tier_cm_parquet"])
    print(f"\n  [OUTPUT] Tier confusion matrix saved: {paths['tier_cm_parquet']}")

    # -------------------------------------------------------------------
    # 3. Compute tier-level recall, precision, FNR-to-BENIGN
    # -------------------------------------------------------------------
    print("\n[STEP 3/4] Computing tier-level metrics...")

    tier_metrics = {}
    for u in range(5):
        row_sum = int(C_tier[u, :].sum())
        col_sum = int(C_tier[:, u].sum())
        true_positive = int(C_tier[u, u])

        recall = true_positive / row_sum if row_sum > 0 else float("nan")
        precision = true_positive / col_sum if col_sum > 0 else float("nan")
        # FNR-to-BENIGN: fraction of tier-u attack flows predicted as BENIGN
        fnr_to_benign = float(C_tier[u, 0]) / row_sum if (row_sum > 0 and u > 0) else 0.0

        tier_metrics[TIER_NAMES[u]] = {
            "tier_index":        u,
            "true_positive_count": true_positive,
            "total_true_flows":  row_sum,
            "total_predicted_flows": col_sum,
            "recall":            round(recall, 6),
            "precision":         round(precision, 6),
            "fnr_to_benign":     round(fnr_to_benign, 6),
            "predicted_as_benign_count": int(C_tier[u, 0]) if u > 0 else 0,
        }

        tier_name = TIER_NAMES[u]
        if u == 0:
            print(f"  Tier {u} ({tier_name:10s}): Recall = {recall:.4%} | "
                  f"Precision = {precision:.4%} | Flows = {row_sum:>8,}")
        else:
            print(f"  Tier {u} ({tier_name:10s}): Recall = {recall:.4%} | "
                  f"Precision = {precision:.4%} | "
                  f"FNR->BENIGN = {fnr_to_benign:.4%} | Flows = {row_sum:>8,}")

    # -------------------------------------------------------------------
    # 4. Per-class breakdown within tiers
    # -------------------------------------------------------------------
    print("\n[STEP 4/4] Per-class recall breakdown (all 15 classes)...")
    per_class = {}
    for idx_i, cls in enumerate(ALL_15_CLASSES):
        row_sum = int(C[idx_i, :].sum())
        recall_cls = C[idx_i, idx_i] / row_sum if row_sum > 0 else float("nan")
        tier_u = PRIMARY_CLASS_TO_TIER[cls]
        per_class[cls] = {
            "tier":          TIER_NAMES[tier_u],
            "tier_index":    tier_u,
            "support":       row_sum,
            "true_positive": int(C[idx_i, idx_i]),
            "recall":        round(float(recall_cls), 6),
        }
        print(f"  [{TIER_NAMES[tier_u]:9s}] {cls:35s}: Recall = {recall_cls:.4%}  (support={row_sum:>7,})")

    # -------------------------------------------------------------------
    # 5. Serialise results
    # -------------------------------------------------------------------
    elapsed = time.time() - start_time
    report = {
        "metadata": {
            "stage":               "E.1",
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "status":              "COMPLETED & SEALED",
            "elapsed_seconds":     round(elapsed, 3),
            "environment":         get_environment_metadata(),
        },
        "taxonomy": {
            cls: {
                "tier_name":  TIER_NAMES[PRIMARY_CLASS_TO_TIER[cls]],
                "tier_index": PRIMARY_CLASS_TO_TIER[cls],
            }
            for cls in ALL_15_CLASSES
        },
        "tier_level_metrics": tier_metrics,
        "per_class_metrics":  per_class,
        "tier_confusion_matrix": {
            "row_labels":    tier_labels,
            "column_labels": tier_labels,
            "data":          C_tier.tolist(),
        },
    }

    with open(paths["e1_report_json"], "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n  [OUTPUT] JSON report saved: {paths['e1_report_json']}")

    # Markdown report
    md = [
        "# Sub-stage E.1 Report — Severity Taxonomy & Tier-Level Recall",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {report['metadata']['execution_timestamp']}  ",
        f"**Runtime:** {elapsed:.2f}s  ",
        "**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§1)  ",
        "",
        "---",
        "",
        "## 1. Primary Locked Severity Taxonomy (Chapter 6 Table 6.3)",
        "",
        "| Tier | Index | Constituent Classes | Test Support |",
        "|---|:---:|---|:---:|",
    ]
    tier_classes = {u: [] for u in range(5)}
    tier_support = {u: 0 for u in range(5)}
    for cls in ALL_15_CLASSES:
        u = PRIMARY_CLASS_TO_TIER[cls]
        tier_classes[u].append(f"`{cls}`")
        idx_i = ALL_15_CLASSES.index(cls)
        tier_support[u] += int(C[idx_i, :].sum())
    for u in range(4, -1, -1):
        classes_str = ", ".join(tier_classes[u])
        md.append(f"| **{TIER_NAMES[u]}** | {u} | {classes_str} | {tier_support[u]:,} |")

    md += [
        "",
        "---",
        "",
        "## 2. Tier-Level Confusion Matrix (5×5)",
        "",
        "Rows = True Tier, Columns = Predicted Tier.",
        "",
        "| True \\ Predicted | " + " | ".join(tier_labels) + " |",
        "|---|" + "|".join([":---:"] * 5) + "|",
    ]
    for u in range(5):
        row_vals = " | ".join(f"{C_tier[u, v]:,}" for v in range(5))
        md.append(f"| **{tier_labels[u]}** | {row_vals} |")

    md += [
        "",
        "---",
        "",
        "## 3. Tier-Level Performance Metrics",
        "",
        "| Tier | Recall | Precision | FNR→BENIGN | True Flows | Missed as BENIGN |",
        "|---|:---:|:---:|:---:|:---:|:---:|",
    ]
    for u in range(4, -1, -1):
        m = tier_metrics[TIER_NAMES[u]]
        fnr_str = f"{m['fnr_to_benign']:.4%}" if u > 0 else "N/A"
        missed_str = str(m["predicted_as_benign_count"]) if u > 0 else "N/A"
        md.append(
            f"| **{TIER_NAMES[u]}** | {m['recall']:.4%} | {m['precision']:.4%} | "
            f"{fnr_str} | {m['total_true_flows']:,} | {missed_str} |"
        )

    md += [
        "",
        "---",
        "",
        "## 4. Per-Class Recall Breakdown (All 15 Classes)",
        "",
        "| Severity Tier | Class | Recall | Support (Test Flows) |",
        "|---|---|:---:|:---:|",
    ]
    for u in range(4, -1, -1):
        for cls in ALL_15_CLASSES:
            if PRIMARY_CLASS_TO_TIER[cls] == u:
                m = per_class[cls]
                md.append(
                    f"| **{TIER_NAMES[u]}** | `{cls}` | {m['recall']:.4%} | {m['support']:,} |"
                )

    md += ["", "---", "", "**Sub-stage E.1 is formally COMPLETED.**", ""]

    with open(paths["e1_report_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"  [OUTPUT] Markdown report saved: {paths['e1_report_md']}")

    print("\n" + "=" * 80)
    print("STAGE E.1 COMPLETE: TIER-LEVEL RECALL SEALED")
    print("=" * 80)
    return report


if __name__ == "__main__":
    run_e1_tier_recall()
