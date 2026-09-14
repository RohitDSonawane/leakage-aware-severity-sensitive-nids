#!/usr/bin/env python3
"""
stage_e2_cost_matrix.py — Sub-stage E.2: Transparent Ordinal Cost Matrix & Cost Quantification
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_E_Implementation_Spec.md (§2, §3)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.8.4)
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
    W_BASELINE,
    get_stage_e_paths,
    get_environment_metadata,
    load_and_verify_confusion_matrix,
    build_tier_index_array,
    compute_total_cost,
)

N_TEST = 378_112


def run_e2_cost_matrix(project_root: Path = None) -> dict:
    start_time = time.time()
    paths = get_stage_e_paths(project_root)

    print("=" * 80)
    print("STAGE E.2: TRANSPARENT ORDINAL COST MATRIX & COST QUANTIFICATION")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # -------------------------------------------------------------------
    # 1. Load confusion matrix (E.1 must have run first)
    # -------------------------------------------------------------------
    print("\n[STEP 1/4] Loading authoritative confusion matrix...")
    df_cm = load_and_verify_confusion_matrix(paths)
    C = df_cm.values.astype(int)
    tau = build_tier_index_array(PRIMARY_CLASS_TO_TIER)

    # -------------------------------------------------------------------
    # 2. Print frozen baseline cost matrix
    # -------------------------------------------------------------------
    print("\n[STEP 2/4] Displaying frozen baseline 5x5 cost matrix W_base...")
    tier_labels = [f"{TIER_NAMES[u]}({u})" for u in range(5)]
    df_W = pd.DataFrame(W_BASELINE.astype(int), index=tier_labels, columns=tier_labels)
    print("  Frozen Baseline W_base (rows=True Tier, cols=Predicted Tier):")
    print(df_W.to_string())
    print("  Note: Diagonal=0; same-tier wrong-class cost=1 applied separately (Term 2).")

    # Save baseline cost matrix as parquet
    df_W.to_parquet(paths["baseline_cost_parquet"])
    print(f"\n  [OUTPUT] Baseline cost matrix saved: {paths['baseline_cost_parquet']}")

    # -------------------------------------------------------------------
    # 3. Compute two-term total cost
    # -------------------------------------------------------------------
    print("\n[STEP 3/4] Computing two-term total misclassification cost...")

    total_cost, normalised_cost, per_tier_cost = compute_total_cost(C, W_BASELINE, tau)

    # Also compute term-by-term breakdown for reporting
    term1 = 0.0
    term2 = 0.0
    for i in range(15):
        for j in range(15):
            count = float(C[i, j])
            if count == 0:
                continue
            ti, tj = int(tau[i]), int(tau[j])
            term1 += count * W_BASELINE[ti, tj]
            if i != j and ti == tj:
                term2 += count * 1.0

    print(f"  Term 1 (cross-tier W costs)         : {term1:>12,.1f}")
    print(f"  Term 2 (same-tier wrong-class, x1)  : {term2:>12,.1f}")
    print(f"  --------------------------------------------------------")
    print(f"  Total Misclassification Cost         : {total_cost:>12,.1f}")
    print(f"  Normalised Cost per Test Flow        : {normalised_cost:>12.6f}")
    print(f"  Test Set Size                        : {N_TEST:>12,}")

    print("\n  Per-Tier Cost Contributions:")
    for u in range(4, -1, -1):
        tier_name = TIER_NAMES[u]
        cost_u = per_tier_cost[u]
        pct = 100.0 * cost_u / total_cost if total_cost > 0 else 0.0
        tier_support = sum(
            int(C[idx_i, :].sum())
            for idx_i, cls in enumerate(ALL_15_CLASSES)
            if PRIMARY_CLASS_TO_TIER[cls] == u
        )
        print(f"    {tier_name:10s} (Tier {u}): Cost = {cost_u:>10,.1f}  ({pct:5.1f}%)  [Flows: {tier_support:>8,}]")

    # -------------------------------------------------------------------
    # 4. Cell-level cost breakdown (non-zero off-diagonal cells)
    # -------------------------------------------------------------------
    print("\n[STEP 4/4] Identifying error cells and their cost contributions...")
    error_cells = []
    for i in range(15):
        for j in range(15):
            if i == j:
                continue
            count = int(C[i, j])
            if count == 0:
                continue
            ti, tj = int(tau[i]), int(tau[j])
            w_val = W_BASELINE[ti, tj]
            same_tier = (ti == tj)
            cell_cost = count * w_val + (count * 1.0 if same_tier else 0.0)
            error_cells.append({
                "true_class":       ALL_15_CLASSES[i],
                "predicted_class":  ALL_15_CLASSES[j],
                "true_tier":        TIER_NAMES[ti],
                "predicted_tier":   TIER_NAMES[tj],
                "count":            count,
                "w_value":          w_val,
                "same_tier":        same_tier,
                "cell_cost":        cell_cost,
                "pct_of_total":     round(100.0 * cell_cost / total_cost, 3) if total_cost > 0 else 0.0,
            })

    error_cells.sort(key=lambda x: -x["cell_cost"])
    print(f"  Total error cells (off-diagonal, non-zero): {len(error_cells)}")
    print(f"  Top 10 cost-contributing error cells:")
    print(f"  {'True Class':35s} -> {'Predicted Class':35s} | Count | W | Cost  | %Total")
    for ec in error_cells[:10]:
        print(f"    {ec['true_class']:35s} -> {ec['predicted_class']:35s} | "
              f"{ec['count']:5d} | {int(ec['w_value']):2d} | {ec['cell_cost']:6.1f} | "
              f"{ec['pct_of_total']:5.1f}%")

    # -------------------------------------------------------------------
    # 5. Serialise results
    # -------------------------------------------------------------------
    elapsed = time.time() - start_time
    report = {
        "metadata": {
            "stage":               "E.2",
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "status":              "COMPLETED & SEALED",
            "elapsed_seconds":     round(elapsed, 3),
            "environment":         get_environment_metadata(),
        },
        "cost_formula": {
            "description":  "Two-term formula: Term1 (cross-tier W) + Term2 (same-tier wrong-class x1)",
            "term1_cross_tier": round(term1, 3),
            "term2_same_tier_wrong_class": round(term2, 3),
        },
        "total_misclassification_cost": round(total_cost, 3),
        "normalised_cost_per_flow":     round(normalised_cost, 6),
        "n_test":                       N_TEST,
        "per_tier_cost": {
            TIER_NAMES[u]: {
                "cost":           round(per_tier_cost[u], 3),
                "pct_of_total":   round(100.0 * per_tier_cost[u] / total_cost, 3) if total_cost > 0 else 0.0,
            }
            for u in range(5)
        },
        "baseline_cost_matrix_W": W_BASELINE.tolist(),
        "top_error_cells": error_cells[:20],
    }

    with open(paths["e2_report_json"], "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n  [OUTPUT] JSON report saved: {paths['e2_report_json']}")

    # Markdown
    md = [
        "# Sub-stage E.2 Report — Transparent Ordinal Cost Matrix & Cost Quantification",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {report['metadata']['execution_timestamp']}  ",
        f"**Runtime:** {elapsed:.2f}s  ",
        "**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§2, §3)  ",
        "",
        "---",
        "",
        "## 1. Frozen Baseline 5x5 Cost Matrix (W_base)",
        "",
        "Rows = True Tier, Columns = Predicted Tier. Diagonal = 0 (cross-tier only; same-tier wrong-class cost = 1 applied via Term 2).",
        "",
        "| True \\ Predicted | " + " | ".join(tier_labels) + " |",
        "|---|" + "|".join([":---:"] * 5) + "|",
    ]
    for u in range(5):
        row_vals = " | ".join(str(int(W_BASELINE[u, v])) for v in range(5))
        md.append(f"| **{tier_labels[u]}** | {row_vals} |")

    md += [
        "",
        "**Additional same-tier wrong-class cost:** 1 per flow (handled by Term 2).",
        "",
        "---",
        "",
        "## 2. Two-Term Cost Formula",
        "",
        "```",
        "C_total = Term1 + Term2",
        f"        = {term1:,.1f} (cross-tier W costs)",
        f"        + {term2:,.1f} (same-tier wrong-class x1)",
        f"        = {total_cost:,.1f}",
        "```",
        "",
        f"**Raw Total Misclassification Cost:** **{total_cost:,.1f}**  ",
        f"**Normalised Cost per Test Flow:** **{normalised_cost:.6f}**  ",
        f"**Test Set Size:** {N_TEST:,} flows  ",
        "",
        "---",
        "",
        "## 3. Per-Tier Cost Contribution",
        "",
        "| Severity Tier | Cost | % of Total | True Flows |",
        "|---|:---:|:---:|:---:|",
    ]
    for u in range(4, -1, -1):
        support_u = sum(
            int(C[idx_i, :].sum())
            for idx_i, cls in enumerate(ALL_15_CLASSES)
            if PRIMARY_CLASS_TO_TIER[cls] == u
        )
        cost_u = per_tier_cost[u]
        pct_u = 100.0 * cost_u / total_cost if total_cost > 0 else 0.0
        md.append(f"| **{TIER_NAMES[u]}** | {cost_u:,.1f} | {pct_u:.1f}% | {support_u:,} |")

    md += [
        "",
        "---",
        "",
        "## 4. Top 10 Error Cells by Cost Contribution",
        "",
        "| True Class | Predicted Class | True Tier | Predicted Tier | Count | W | Cell Cost | % Total |",
        "|---|---|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]
    for ec in error_cells[:10]:
        md.append(
            f"| `{ec['true_class']}` | `{ec['predicted_class']}` | {ec['true_tier']} | "
            f"{ec['predicted_tier']} | {ec['count']} | {int(ec['w_value'])} | "
            f"{ec['cell_cost']:.1f} | {ec['pct_of_total']:.1f}% |"
        )

    md += ["", "---", "", "**Sub-stage E.2 is formally COMPLETED.**", ""]

    with open(paths["e2_report_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"  [OUTPUT] Markdown report saved: {paths['e2_report_md']}")

    print("\n" + "=" * 80)
    print("STAGE E.2 COMPLETE: COST QUANTIFICATION SEALED")
    print("=" * 80)
    return report


if __name__ == "__main__":
    run_e2_cost_matrix()
