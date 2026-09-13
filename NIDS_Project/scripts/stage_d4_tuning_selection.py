#!/usr/bin/env python3
"""
stage_d4_tuning_selection.py - Sub-stage D.4: Tier-2 Targeted Tuning & Model Selection
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_D_Implementation_Spec.md (§6)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.5, §6.6)
- Documents/07_Evaluation_Protocol.md (Chapter 5 §5.4, §5.7)

Ingests the Top 3 configurations identified in Sub-stage D.3, executes targeted
hyperparameter optimization across 5 CV folds, and applies the locked 5-level
selection hierarchy to select and freeze the single winning model pipeline.
"""

import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd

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
)


def run_d4_tuning_selection(project_root: Path = None) -> Dict[str, Any]:
    start_time = time.time()
    paths = get_stage_d_paths(project_root)

    print("=" * 80)
    print("STAGE D.4: TIER-2 TARGETED TUNING & FINAL MODEL SELECTION")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # 1. Ingest D.3 Top 3 Candidates
    if not paths["d3_report_json"].exists():
        raise FileNotFoundError(f"[ERROR] Sub-stage D.3 report missing: {paths['d3_report_json']}. Run stage_d3 first.")

    with open(paths["d3_report_json"], "r", encoding="utf-8") as f:
        d3_data = json.load(f)

    top3_candidates = d3_data["top3_candidates_for_tuning"]
    print(f"[INFO] Ingested Top 3 candidate configurations from Sub-stage D.3:")
    for i, cand in enumerate(top3_candidates, 1):
        print(f"  {i}. {cand['model_name']:18s} | {cand['feature_config_id']:15s} | k={cand['budget_k']:2d} | weight={cand['class_weight']} | F1={cand['macro_f1_mean']:.4f}")

    checkpoint_dir = paths["stage_d_dir"] / "checkpoints_d4"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    # 2. Ingest Manifests and Features
    feature_configs = load_handoff_feature_configurations(paths["stage_d_handoff_contract"])
    part_df, cv_df = load_fold_manifests(paths["partition_manifest"], paths["cv_fold_manifest"])
    num_folds = 5

    # Pre-load needed features
    candidate_features = set()
    for cand in top3_candidates:
        candidate_features.update(feature_configs[cand["feature_config_id"]]["features"])
    cols_to_load = sorted(list(candidate_features)) + ["Label"]

    print(f"\n[INFO] Loading {len(cols_to_load)} required feature/target columns...")
    t_load0 = time.time()
    cleaned_subset = pd.read_parquet(paths["cleaned_data"], columns=cols_to_load)
    print(f"[INFO] Loaded in {time.time() - t_load0:.2f}s ({len(cleaned_subset):,} rows)")

    # 3. Define Targeted Grids for Top 3 Candidates
    def get_candidate_grid(model_name: str) -> List[Dict[str, Any]]:
        if model_name == "Random_Forest":
            return [
                {"n_estimators": 100, "max_depth": None, "min_samples_split": 2},
                {"n_estimators": 200, "max_depth": None, "min_samples_split": 2},
                {"n_estimators": 100, "max_depth": 30, "min_samples_split": 2},
                {"n_estimators": 100, "max_depth": None, "min_samples_split": 5},
            ]
        elif model_name == "Decision_Tree":
            return [
                {"max_depth": None, "min_samples_split": 2},
                {"max_depth": 25, "min_samples_split": 2},
                {"max_depth": None, "min_samples_split": 5},
                {"max_depth": None, "min_samples_split": 10},
            ]
        elif model_name == "Logistic_Regression":
            return [
                {"C": 0.1, "max_iter": 1000},
                {"C": 1.0, "max_iter": 1000},
                {"C": 10.0, "max_iter": 1000},
            ]
        return [{}]

    # Check for existing checkpoint
    completed_tuning = []
    checkpoint_file = checkpoint_dir / "completed_tuning_metrics.json"
    if checkpoint_file.exists():
        with open(checkpoint_file, "r", encoding="utf-8") as f:
            completed_tuning = json.load(f)
        print(f"  [RESUME] Found {len(completed_tuning)} existing tuning fold evaluations.")

    completed_keys = set(
        (rec["candidate_id"], rec["param_idx"], rec["fold_idx"])
        for rec in completed_tuning
    )

    # 4. Execute Targeted Grid Search across 5 Folds
    variant_records = []
    variant_id_counter = 0

    for cand_idx, cand in enumerate(top3_candidates, 1):
        mname = cand["model_name"]
        f_cfg_id = cand["feature_config_id"]
        c_weight = None if cand["class_weight"] == "None (Natural)" else "balanced"
        f_names = feature_configs[f_cfg_id]["features"]
        scale = (mname == "Logistic_Regression")

        param_grid = get_candidate_grid(mname)
        print(f"\n>>> Tuning Candidate #{cand_idx}: {mname} + {f_cfg_id} ({len(param_grid)} hyperparameter variants)...")

        for param_idx, params in enumerate(param_grid):
            variant_id_counter += 1
            param_str = ", ".join(f"{k}={v}" for k, v in params.items())
            print(f"  Variant #{param_idx+1}: {param_str}")

            fold_f1s, fold_mccs, fold_worst_recs, fold_lats = [], [], [], []

            for fold_idx in range(num_folds):
                key = (f"cand_{cand_idx}", param_idx, fold_idx)
                if key in completed_keys:
                    continue

                # Slice fold row IDs
                val_mask = (cv_df["cv_fold"].to_numpy() == fold_idx)
                val_row_ids = cv_df.loc[val_mask, "row_id"].to_numpy()
                train_row_ids = cv_df.loc[~val_mask, "row_id"].to_numpy()

                # Extract and scale
                X_tr, y_tr, X_va, y_va, scaler = prepare_fold_arrays(
                    cleaned_subset, train_row_ids, val_row_ids, f_names, scale_features=scale
                )

                # Fit
                clf = build_model(mname, class_weight=c_weight, custom_params=params, random_state=42)
                t_f0 = time.time()
                clf.fit(X_tr, y_tr)
                t_fit = time.time() - t_f0

                # Predict
                t_i0 = time.time()
                y_pred = clf.predict(X_va)
                t_inf = time.time() - t_i0
                lat_us = (t_inf / len(y_va)) * 1e6

                # Metrics
                metrics = compute_multiclass_metrics(y_va, y_pred, y_prob=None, class_labels=ALL_15_CLASSES)

                tune_rec = {
                    "candidate_id": f"cand_{cand_idx}",
                    "param_idx": param_idx,
                    "fold_idx": fold_idx,
                    "model_name": mname,
                    "feature_config_id": f_cfg_id,
                    "budget_k": feature_configs[f_cfg_id]["budget_k"],
                    "class_weight": cand["class_weight"],
                    "params": params,
                    "fit_time_s": round(t_fit, 3),
                    "latency_us": round(lat_us, 2),
                    "macro_f1": round(metrics["macro_f1"], 5),
                    "mcc": round(metrics["mcc"], 5),
                    "worst_class_recall": round(metrics["worst_class_recall"], 5),
                    "worst_class_name": metrics["worst_class_name"],
                    "accuracy": round(metrics["accuracy"], 5),
                }
                completed_tuning.append(tune_rec)
                completed_keys.add(key)

                with open(checkpoint_file, "w", encoding="utf-8") as f:
                    json.dump(completed_tuning, f)

    # 5. Aggregate 5-Fold Distributions per Tuned Variant
    tune_df = pd.DataFrame(completed_tuning)
    variant_summaries = []

    for (cid, pidx), grp in tune_df.groupby(["candidate_id", "param_idx"]):
        row0 = grp.iloc[0]
        variant_summaries.append({
            "candidate_id": cid,
            "model_name": row0["model_name"],
            "feature_config_id": row0["feature_config_id"],
            "budget_k": int(row0["budget_k"]),
            "class_weight": row0["class_weight"],
            "params": row0["params"],
            "macro_f1_mean": round(float(grp["macro_f1"].mean()), 5),
            "macro_f1_std": round(float(grp["macro_f1"].std()), 5),
            "macro_f1_min": round(float(grp["macro_f1"].min()), 5),
            "macro_f1_max": round(float(grp["macro_f1"].max()), 5),
            "mcc_mean": round(float(grp["mcc"].mean()), 5),
            "worst_class_recall_mean": round(float(grp["worst_class_recall"].mean()), 5),
            "accuracy_mean": round(float(grp["accuracy"].mean()), 5),
            "avg_fit_time_s": round(float(grp["fit_time_s"].mean()), 2),
            "avg_latency_us": round(float(grp["latency_us"].mean()), 2),
        })

    # 6. Apply Locked 5-Level Model Selection Hierarchy
    # 1. Macro-F1 (descending)
    # 2. MCC (descending)
    # 3. Worst-Class Recall (descending)
    # 4. Fold SD (ascending)
    # 5. Budget k (ascending) -> Latency (ascending)
    ranked_variants = sorted(
        variant_summaries,
        key=lambda x: (
            -x["macro_f1_mean"],
            -x["mcc_mean"],
            -x["worst_class_recall_mean"],
            x["macro_f1_std"],
            x["budget_k"],
            x["avg_latency_us"]
        )
    )

    winner = ranked_variants[0]
    print("\n" + "=" * 80)
    print("WINNING FROZEN MODEL PIPELINE SELECTED:")
    print(f"  • Model Architecture : {winner['model_name']}")
    print(f"  • Feature Subset     : {winner['feature_config_id']} (k={winner['budget_k']})")
    print(f"  • Class Weighting    : {winner['class_weight']}")
    print(f"  • Optimal Parameters : {winner['params']}")
    print(f"  • 5-Fold Macro-F1    : {winner['macro_f1_mean']:.4f} ± {winner['macro_f1_std']:.4f}")
    print(f"  • 5-Fold MCC         : {winner['mcc_mean']:.4f}")
    print(f"  • Worst-Class Recall : {winner['worst_class_recall_mean']:.4f}")
    print("=" * 80)

    # 7. Export Frozen Model Specification
    frozen_spec = {
        "metadata": {
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stage": "D.4",
            "status": "SEALED",
        },
        "winning_pipeline": {
            "model_name": winner["model_name"],
            "feature_config_id": winner["feature_config_id"],
            "budget_k": winner["budget_k"],
            "feature_names": feature_configs[winner["feature_config_id"]]["features"],
            "class_weight": None if winner["class_weight"] == "None (Natural)" else "balanced",
            "hyperparameters": winner["params"],
            "scaling_required": (winner["model_name"] == "Logistic_Regression"),
            "scaling_method": "RobustScaler" if (winner["model_name"] == "Logistic_Regression") else "None",
        },
        "validation_performance": {
            "macro_f1_mean": winner["macro_f1_mean"],
            "macro_f1_std": winner["macro_f1_std"],
            "mcc_mean": winner["mcc_mean"],
            "worst_class_recall_mean": winner["worst_class_recall_mean"],
            "accuracy_mean": winner["accuracy_mean"],
            "avg_latency_us": winner["avg_latency_us"],
        }
    }

    with open(paths["frozen_model_spec"], "w", encoding="utf-8") as f:
        json.dump(frozen_spec, f, indent=2)
    print(f"  [OUTPUT] Frozen model specification saved: {paths['frozen_model_spec']}")

    elapsed_total = time.time() - start_time
    d4_report = {
        "metadata": {
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stage": "D.4",
            "status": "COMPLETED & SEALED",
            "total_elapsed_seconds": round(elapsed_total, 2),
            "environment": get_environment_metadata(),
        },
        "top3_candidates": top3_candidates,
        "tuned_variants_ranked": ranked_variants,
        "winning_frozen_model": winner,
    }

    with open(paths["d4_report_json"], "w", encoding="utf-8") as f:
        json.dump(d4_report, f, indent=2)
    print(f"  [OUTPUT] JSON report saved: {paths['d4_report_json']}")

    # Build Markdown Report
    md_lines = [
        "# Sub-stage D.4 Report — Tier-2 Targeted Tuning & Model Selection",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {d4_report['metadata']['execution_timestamp']}  ",
        f"**Runtime:** {elapsed_total:.1f}s  ",
        "**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§6)  ",
        "",
        "---",
        "",
        "## 1. Winning Frozen Model Pipeline",
        "",
        f"- **Model Architecture:** `{winner['model_name']}`",
        f"- **Feature Configuration:** `{winner['feature_config_id']}` ($k = {winner['budget_k']}$)",
        f"- **Class Weighting:** `{winner['class_weight']}`",
        f"- **Hyperparameters:** `{json.dumps(winner['params'])}`",
        f"- **5-Fold Macro-F1:** **{winner['macro_f1_mean']:.4f} ± {winner['macro_f1_std']:.4f}**",
        f"- **5-Fold MCC:** **{winner['mcc_mean']:.4f}**",
        f"- **Worst-Class Recall:** **{winner['worst_class_recall_mean']:.4f}**",
        "",
        "---",
        "",
        "## 2. Ranked Tuned Variants League Table",
        "",
        "| Rank | Model | Feature Config | $k$ | Hyperparameters | Macro-F1 (Mean ± SD) | MCC | Worst-Class Recall | Latency |",
        "|:---:|---|---|:---:|---|:---:|:---:|:---:|:---:|",
    ]

    for rank, v in enumerate(ranked_variants, 1):
        param_snippet = ", ".join(f"{k}={val}" for k, val in v["params"].items())
        is_win = (rank == 1)
        md_lines.append(
            f"| **{rank}{' (WINNER)' if is_win else ''}** | `{v['model_name']}` | `{v['feature_config_id']}` | {v['budget_k']} | "
            f"`{param_snippet}` | **{v['macro_f1_mean']:.4f} ± {v['macro_f1_std']:.4f}** | {v['mcc_mean']:.4f} | "
            f"{v['worst_class_recall_mean']:.4f} | {v['avg_latency_us']:.2f} μs |"
        )

    md_lines.extend([
        "",
        "---",
        "",
        "## 3. Hand-off to Sub-stage D.5 (Quarantined Test Evaluation)",
        "",
        "The winning model configuration has been locked in `frozen_model_spec.json`. Ready to proceed to Sub-stage D.5 to fit the full training set and evaluate the test partition exactly once.",
        "",
        "**Sub-stage D.4 is formally COMPLETED.**",
        ""
    ])

    with open(paths["d4_report_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"  [OUTPUT] Markdown report saved: {paths['d4_report_md']}")

    print("\n" + "=" * 80)
    print("STAGE D.4 COMPLETE: TARGETED TUNING & SELECTION SEALED")
    print("=" * 80)
    return d4_report


if __name__ == "__main__":
    run_d4_tuning_selection()
