#!/usr/bin/env python3
"""
stage_d3_imbalance_benchmark.py - Sub-stage D.3: Class-Imbalance Mitigation Benchmark
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_D_Implementation_Spec.md (§5)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.4.3)
- Documents/07_Evaluation_Protocol.md (Chapter 5 §5.5, §5.7)

Evaluates all 21 model-feature configurations across 5 CV folds with cost-sensitive
balanced weighting (class_weight='balanced'). Computes exact paired Wilcoxon signed-rank
tests against the D.2 natural baseline, assesses minority recall shifts, and ranks all
42 evaluated configurations to prepare for Top-3 selection in Sub-stage D.4.
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

# Local imports
from stage_d_utils import (
    get_stage_d_paths,
    get_environment_metadata,
    load_handoff_feature_configurations,
    load_fold_manifests,
    prepare_fold_arrays,
    build_model,
    compute_multiclass_metrics,
    ALL_15_CLASSES,
    CANDIDATE_MODEL_NAMES,
)


def run_d3_imbalance_benchmark(project_root: Path = None) -> Dict[str, Any]:
    start_time = time.time()
    paths = get_stage_d_paths(project_root)

    print("=" * 80)
    print("STAGE D.3: CLASS-IMBALANCE MITIGATION BENCHMARK (BALANCED WEIGHTING)")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # 1. Ingest D.2 Baseline Metrics
    if not paths["tier1_fold_metrics"].exists():
        raise FileNotFoundError(f"[ERROR] Sub-stage D.2 metrics missing: {paths['tier1_fold_metrics']}. Run stage_d2 first.")
    df_d2 = pd.read_parquet(paths["tier1_fold_metrics"])
    print(f"[INFO] Ingested {len(df_d2)} natural baseline fold evaluations from Sub-stage D.2.")

    checkpoint_dir = paths["stage_d_dir"] / "checkpoints_d3"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    # 2. Ingest Feature Configurations & Manifests
    feature_configs = load_handoff_feature_configurations(paths["stage_d_handoff_contract"])
    part_df, cv_df = load_fold_manifests(paths["partition_manifest"], paths["cv_fold_manifest"])

    num_folds = 5
    models_to_evaluate = CANDIDATE_MODEL_NAMES
    feature_cfg_keys = list(feature_configs.keys())
    total_runs = len(models_to_evaluate) * len(feature_cfg_keys) * num_folds

    print(f"[INFO] Evaluating {len(models_to_evaluate)} models × {len(feature_cfg_keys)} feature sets × {num_folds} folds = {total_runs} fold fits.")
    print(f"[INFO] Class weighting: COST-SENSITIVE BALANCED (class_weight='balanced')")

    # Check for existing checkpoints
    completed_records = []
    checkpoint_file = checkpoint_dir / "completed_fold_metrics_d3.json"
    if checkpoint_file.exists():
        with open(checkpoint_file, "r", encoding="utf-8") as f:
            completed_records = json.load(f)
        print(f"  [RESUME] Found {len(completed_records)} existing completed fold evaluations in checkpoint.")

    completed_keys = set(
        (rec["model_name"], rec["feature_config_id"], rec["fold_idx"])
        for rec in completed_records
    )

    # Pre-load needed columns
    all_needed_features = set()
    for cfg in feature_configs.values():
        all_needed_features.update(cfg["features"])
    all_needed_features = sorted(list(all_needed_features))
    cols_to_load = all_needed_features + ["Label"]

    print(f"\n[INFO] Loading {len(cols_to_load)} required feature/target columns into memory...")
    t_load0 = time.time()
    cleaned_subset = pd.read_parquet(paths["cleaned_data"], columns=cols_to_load)
    print(f"[INFO] Dataset loaded in {time.time() - t_load0:.2f}s ({len(cleaned_subset):,} rows)")

    # 3. Factorial Benchmark Loop with class_weight='balanced'
    run_idx = len(completed_keys)

    for model_name in models_to_evaluate:
        scale = (model_name == "Logistic_Regression")

        for f_cfg_id in feature_cfg_keys:
            f_cfg = feature_configs[f_cfg_id]
            f_names = f_cfg["features"]
            budget_k = f_cfg["budget_k"]

            print(f"\n>>> Model: {model_name:20s} | Feature Config: {f_cfg_id:15s} (k={budget_k:2d}, balanced, scaled={scale})")

            for fold_idx in range(num_folds):
                if (model_name, f_cfg_id, fold_idx) in completed_keys:
                    continue

                run_idx += 1
                t_f_start = time.time()
                print(f"  [{run_idx:3d}/{total_runs:3d}] Running Fold {fold_idx}...", end="", flush=True)

                # Slice fold row IDs
                val_mask = (cv_df["cv_fold"].to_numpy() == fold_idx)
                val_row_ids = cv_df.loc[val_mask, "row_id"].to_numpy()
                train_row_ids = cv_df.loc[~val_mask, "row_id"].to_numpy()

                # Extract and scale fold data strictly inside training portion
                t_prep0 = time.time()
                X_tr, y_tr, X_va, y_va, scaler = prepare_fold_arrays(
                    cleaned_subset, train_row_ids, val_row_ids, f_names, scale_features=scale
                )
                t_prep = time.time() - t_prep0

                # Fit model with class_weight='balanced'
                clf = build_model(model_name, class_weight="balanced", random_state=42)
                t_fit0 = time.time()
                clf.fit(X_tr, y_tr)
                t_fit = time.time() - t_fit0

                # Predict on held-out validation fold (retains natural imbalance)
                t_inf0 = time.time()
                y_pred = clf.predict(X_va)
                t_inf = time.time() - t_inf0
                latency_us = (t_inf / len(y_va)) * 1e6

                # Evaluate metrics
                metrics = compute_multiclass_metrics(y_va, y_pred, y_prob=None, class_labels=ALL_15_CLASSES)
                total_fold_s = time.time() - t_f_start

                print(f" Done in {total_fold_s:.1f}s | Macro-F1: {metrics['macro_f1']:.4f} | MCC: {metrics['mcc']:.4f} | Worst-Class: {metrics['worst_class_recall']:.4f} ({metrics['worst_class_name']})")

                rec = {
                    "model_name": model_name,
                    "feature_config_id": f_cfg_id,
                    "budget_k": budget_k,
                    "fold_idx": fold_idx,
                    "class_weight": "balanced",
                    "scaled_features": scale,
                    "prep_time_s": round(t_prep, 3),
                    "fit_time_s": round(t_fit, 3),
                    "inference_time_s": round(t_inf, 3),
                    "latency_per_sample_us": round(latency_us, 2),
                    "macro_f1": round(metrics["macro_f1"], 5),
                    "mcc": round(metrics["mcc"], 5),
                    "accuracy": round(metrics["accuracy"], 5),
                    "macro_precision": round(metrics["macro_precision"], 5),
                    "macro_recall": round(metrics["macro_recall"], 5),
                    "worst_class_recall": round(metrics["worst_class_recall"], 5),
                    "worst_class_name": metrics["worst_class_name"],
                    "per_class": metrics["per_class"],
                    "confusion_matrix": metrics["confusion_matrix"],
                }
                completed_records.append(rec)
                completed_keys.add((model_name, f_cfg_id, fold_idx))

                with open(checkpoint_file, "w", encoding="utf-8") as f:
                    json.dump(completed_records, f)

    # 4. Statistical Wilcoxon Comparison (D.2 Natural vs D.3 Balanced)
    print("\n[INFO] Conducting exact paired Wilcoxon signed-rank comparisons (n=5 folds)...")
    df_d3 = pd.DataFrame([
        {k: v for k, v in r.items() if k not in ("per_class", "confusion_matrix")}
        for r in completed_records
    ])

    comparison_results = []
    for model_name in models_to_evaluate:
        for f_cfg_id in feature_cfg_keys:
            d2_sub = df_d2[(df_d2["model_name"] == model_name) & (df_d2["feature_config_id"] == f_cfg_id)].sort_values("fold_idx")
            d3_sub = df_d3[(df_d3["model_name"] == model_name) & (df_d3["feature_config_id"] == f_cfg_id)].sort_values("fold_idx")

            f1_nat = d2_sub["macro_f1"].to_numpy()
            f1_bal = d3_sub["macro_f1"].to_numpy()
            diff_f1 = f1_bal - f1_nat

            mcc_nat = d2_sub["mcc"].to_numpy()
            mcc_bal = d3_sub["mcc"].to_numpy()
            diff_mcc = mcc_bal - mcc_nat

            # Wilcoxon test on Macro-F1
            try:
                w_stat, p_val = wilcoxon(diff_f1, alternative="two-sided")
                w_stat, p_val = float(w_stat), float(p_val)
            except Exception:
                w_stat, p_val = 0.0, 1.0

            median_diff = float(np.median(diff_f1))
            mean_diff = float(np.mean(diff_f1))

            k = feature_configs[f_cfg_id]["budget_k"]
            comparison_results.append({
                "model_name": model_name,
                "feature_config_id": f_cfg_id,
                "budget_k": int(k),
                "natural_macro_f1_mean": round(float(np.mean(f1_nat)), 5),
                "balanced_macro_f1_mean": round(float(np.mean(f1_bal)), 5),
                "macro_f1_mean_delta": round(mean_diff, 5),
                "macro_f1_median_delta": round(median_diff, 5),
                "wilcoxon_w": round(w_stat, 2),
                "wilcoxon_p_value": round(p_val, 4),
                "natural_mcc_mean": round(float(np.mean(mcc_nat)), 5),
                "balanced_mcc_mean": round(float(np.mean(mcc_bal)), 5),
                "mcc_mean_delta": round(float(np.mean(diff_mcc)), 5),
                "natural_worst_recall_mean": round(float(d2_sub["worst_class_recall"].mean()), 5),
                "balanced_worst_recall_mean": round(float(d3_sub["worst_class_recall"].mean()), 5),
                "preferred_weighting": "balanced" if mean_diff > 0 else "natural",
            })

    comp_df = pd.DataFrame(comparison_results).sort_values("macro_f1_mean_delta", ascending=False)
    comp_df.to_parquet(paths["imbalance_summary"], index=False)
    print(f"  [OUTPUT] Imbalance comparison summary saved: {paths['imbalance_summary']}")

    # 5. Global 42-Configuration League Table
    all_42_configs = []
    # Natural configs (from D.2)
    for (mname, f_cfg_id), grp in df_d2.groupby(["model_name", "feature_config_id"]):
        all_42_configs.append({
            "model_name": mname,
            "feature_config_id": f_cfg_id,
            "budget_k": int(grp["budget_k"].iloc[0]),
            "class_weight": "None (Natural)",
            "macro_f1_mean": round(float(grp["macro_f1"].mean()), 5),
            "macro_f1_std": round(float(grp["macro_f1"].std()), 5),
            "mcc_mean": round(float(grp["mcc"].mean()), 5),
            "worst_class_recall_mean": round(float(grp["worst_class_recall"].mean()), 5),
            "accuracy_mean": round(float(grp["accuracy"].mean()), 5),
        })
    # Balanced configs (from D.3)
    for (mname, f_cfg_id), grp in df_d3.groupby(["model_name", "feature_config_id"]):
        all_42_configs.append({
            "model_name": mname,
            "feature_config_id": f_cfg_id,
            "budget_k": int(grp["budget_k"].iloc[0]),
            "class_weight": "balanced",
            "macro_f1_mean": round(float(grp["macro_f1"].mean()), 5),
            "macro_f1_std": round(float(grp["macro_f1"].std()), 5),
            "mcc_mean": round(float(grp["mcc"].mean()), 5),
            "worst_class_recall_mean": round(float(grp["worst_class_recall"].mean()), 5),
            "accuracy_mean": round(float(grp["accuracy"].mean()), 5),
        })

    league_df = pd.DataFrame(all_42_configs).sort_values(
        by=["macro_f1_mean", "mcc_mean", "worst_class_recall_mean"], ascending=False
    ).reset_index(drop=True)

    top3_candidates = league_df.head(3).to_dict(orient="records")

    elapsed_total = time.time() - start_time
    d3_report = {
        "metadata": {
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stage": "D.3",
            "status": "COMPLETED & SEALED",
            "total_elapsed_seconds": round(elapsed_total, 2),
            "total_fold_evaluations": len(completed_records),
            "environment": get_environment_metadata(),
        },
        "statistical_comparisons": comparison_results,
        "top3_candidates_for_tuning": top3_candidates,
    }

    with open(paths["d3_report_json"], "w", encoding="utf-8") as f:
        json.dump(d3_report, f, indent=2)
    print(f"  [OUTPUT] JSON report saved: {paths['d3_report_json']}")

    # Build Markdown Report
    md_lines = [
        "# Sub-stage D.3 Report — Class-Imbalance Mitigation Benchmark & Top-3 Selection",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {d3_report['metadata']['execution_timestamp']}  ",
        f"**Total Runtime:** {elapsed_total / 3600:.2f} hours ({elapsed_total:.1f}s)  ",
        "**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§5)  ",
        "",
        "---",
        "",
        "## 1. Top 3 Configurations Advancing to Tier-2 Targeted Tuning",
        "",
        "Ranked across all 42 candidates (21 Natural vs 21 Balanced) via Macro-F1 → MCC → Worst-Class Recall:",
        "",
        "| Rank | Model | Feature Configuration | $k$ | Class Weighting | Macro-F1 (Mean ± SD) | MCC (Mean) | Worst-Class Recall |",
        "|:---:|---|---|:---:|:---:|:---:|:---:|:---:|",
    ]

    for rank, cand in enumerate(top3_candidates, 1):
        md_lines.append(
            f"| **{rank}** | `{cand['model_name']}` | `{cand['feature_config_id']}` | {cand['budget_k']} | "
            f"`{cand['class_weight']}` | **{cand['macro_f1_mean']:.4f} ± {cand['macro_f1_std']:.4f}** | "
            f"{cand['mcc_mean']:.4f} | {cand['worst_class_recall_mean']:.4f} |"
        )

    md_lines.extend([
        "",
        "---",
        "",
        "## 2. Statistical Wilcoxon Paired Comparison (Balanced vs Natural Baseline)",
        "",
        "| Model | Feature Config | $k$ | Natural Macro-F1 | Balanced Macro-F1 | $\\Delta$ Macro-F1 | Wilcoxon $W$ | Exact $p$-value | Preferred |",
        "|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ])

    for r in comp_df.to_dict(orient="records"):
        md_lines.append(
            f"| `{r['model_name']}` | `{r['feature_config_id']}` | {r['budget_k']} | {r['natural_macro_f1_mean']:.4f} | "
            f"{r['balanced_macro_f1_mean']:.4f} | **{'+' if r['macro_f1_mean_delta'] > 0 else ''}{r['macro_f1_mean_delta']:.4f}** | "
            f"{r['wilcoxon_w']} | {r['wilcoxon_p_value']:.4f} | `{r['preferred_weighting']}` |"
        )

    md_lines.extend([
        "",
        "---",
        "",
        "## 3. Hand-off to Sub-stage D.4",
        "",
        "Top 3 configurations sealed for Tier-2 targeted hyperparameter optimization in Sub-stage D.4.",
        "",
        "**Sub-stage D.3 is formally COMPLETED.**",
        ""
    ])

    with open(paths["d3_report_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"  [OUTPUT] Markdown report saved: {paths['d3_report_md']}")

    print("\n" + "=" * 80)
    print("STAGE D.3 COMPLETE: CLASS-IMBALANCE BENCHMARK SEALED")
    print("=" * 80)
    return d3_report


if __name__ == "__main__":
    run_d3_imbalance_benchmark()
