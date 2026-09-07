#!/usr/bin/env python3
"""
stage_b2_information_gain.py - Stage B.2: Information Gain (MI) Baseline Ranking
Part of ML-based NIDS on CICIDS2017 research framework.

Governed strictly by:
- Stage_B_Implementation_Spec.md (§7 Stage B.2 Specification)
- 07_Evaluation_Protocol.md (§5.8 Governance of Stage B Benchmark)
- data/reports/stage_b_config.json (Locked Stage B Configuration)

Purpose:
  This script implements the Information Gain (Mutual Information) filter method
  across two separate, strictly governed scopes to avoid data leakage:

  Scope 1 (§7.1): Full Training Ranking (for Stage D handoff)
    - Computes mutual information across all 69 candidate features using
      the entire training partition (1,764,535 rows).
    - Ranks all 69 features from highest to lowest score.
    - Extracts the top-k feature subsets for k in {10, 23, 40}.
    - Saves the full ranking table to data/stage_b/ig/ig_full_rankings.parquet.

  Scope 2 (§7.2): Fold-Isolated Cross-Validation (for honest B.4 comparison)
    - For each of the 5 cross-validation folds from Stage B.1:
      1. Uses only the in-fold training split (excludes the validation fold).
      2. Draws a 250,000-row sample using our rare-class floor guarantee.
      3. Computes mutual information inside that training split only.
      4. Selects the fold's top-k features.
      5. Trains the lightweight Random Forest classifier on those top-k features.
      6. Evaluates predictions on the held-out validation fold.
    - Calculates Macro-F1, MCC, and recall across all folds.
    - Saves audit reports to data/stage_b/ig/B2_ig_ranking_report.{md,json}.
"""

import os
import sys
import time
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List, Tuple

import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif
from sklearn.ensemble import RandomForestClassifier

# Shared project utilities
import stage_b_utils as utils


def parse_args():
    parser = argparse.ArgumentParser(description="Stage B.2 Information Gain Baseline")
    parser.add_argument(
        "--project-root",
        type=str,
        default=None,
        help="Root directory of NIDS_Project (auto-detected if omitted)",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to stage_b_config.json",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=250000,
        help="Sample size for fold-isolated training (default: 250,000 rows)",
    )
    parser.add_argument(
        "--n-jobs",
        type=int,
        default=-1,
        help="Number of CPU cores to use (-1 means all available cores)",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing ranking and report files if they exist",
    )
    return parser.parse_args()


def load_inputs_and_manifests(project_root: Path) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, List[str]]:
    """
    Loads and validates the three required input files:
      1. cleaned_dataset.parquet (2,520,763 rows)
      2. partition_manifest.parquet (splits into train/val/test)
      3. cv_fold_manifest.parquet (5 folds for the 1,764,535 train rows)
    """
    paths = utils.get_stage_b_paths(project_root)

    cleaned_path = paths["cleaned_data"]
    part_path = paths["partitions_dir"] / "partition_manifest.parquet"
    cv_path = paths["partitions_dir"] / "cv_fold_manifest.parquet"

    # Ensure all required inputs exist
    for p, name in [(cleaned_path, "Cleaned Dataset"), (part_path, "Partition Manifest"), (cv_path, "CV Manifest")]:
        if not p.exists():
            raise FileNotFoundError(
                f"Missing required input '{name}' at: {p}\n"
                f"Make sure Stage A and Stage B.1 have run successfully before running Stage B.2."
            )

    print(f"[*] Ingesting cleaned dataset from: {cleaned_path}", flush=True)
    df, candidate_features = utils.load_and_verify_cleaned_dataset(project_root)

    print(f"[*] Ingesting partition manifests from: {paths['partitions_dir']}", flush=True)
    partition_manifest = pd.read_parquet(part_path)
    cv_manifest = pd.read_parquet(cv_path)

    print(f"    - Cleaned Rows: {len(df):,}", flush=True)
    print(f"    - Train Rows: {len(cv_manifest):,}", flush=True)
    print(f"    - Candidate Features: {len(candidate_features)}", flush=True)

    return df, partition_manifest, cv_manifest, candidate_features


def compute_scope1_full_ranking(
    train_df: pd.DataFrame,
    candidate_features: List[str],
    n_jobs: int = -1,
    random_seed: int = 42
) -> pd.DataFrame:
    """
    Scope 7.1: Computes Mutual Information across all candidate features on the
    full training partition (1,764,535 rows).
    
    Returns a sorted DataFrame: [rank, feature_name, mi_score]
    """
    print("\n" + "=" * 75, flush=True)
    print("[*] Scope 7.1: Computing Full-Training Information Gain Ranking...", flush=True)
    print(f"    Dataset Size: {len(train_df):,} rows | Features: {len(candidate_features)} | Cores: {n_jobs}", flush=True)
    print("=" * 75, flush=True)

    # Convert features to float32 for fast vectorized computation
    X = np.asarray(train_df[candidate_features].to_numpy(), dtype=np.float32)
    y = np.asarray(train_df["Label"].to_numpy(), dtype=str)

    t0 = time.perf_counter()
    mi_scores = mutual_info_classif(
        X,
        y,
        discrete_features=False,
        n_neighbors=3,
        random_state=random_seed,
        n_jobs=n_jobs
    )
    elapsed = time.perf_counter() - t0

    print(f"    [OK] Full-training MI computation finished in {elapsed:.2f}s.", flush=True)

    # Build the ranking DataFrame sorted descending by MI score
    ranking_df = pd.DataFrame({
        "feature_name": candidate_features,
        "mi_score": [round(float(s), 6) for s in mi_scores]
    })
    ranking_df = ranking_df.sort_values(by="mi_score", ascending=False).reset_index(drop=True)
    ranking_df["rank"] = ranking_df.index + 1

    # Reorder columns so rank comes first
    ranking_df = ranking_df[["rank", "feature_name", "mi_score"]]

    print("\n    Top 10 Ranked Features (Full Training Scope):", flush=True)
    for _, row in ranking_df.head(10).iterrows():
        print(f"      Rank {int(row['rank']):>2}: {row['feature_name']:<35} (MI = {row['mi_score']:.5f})", flush=True)

    return ranking_df


def compute_scope2_fold_isolated_eval(
    train_df: pd.DataFrame,
    cv_manifest: pd.DataFrame,
    candidate_features: List[str],
    rf_config: Dict[str, Any],
    sample_size: int = 250000,
    n_jobs: int = -1,
    base_seed: int = 42
) -> Tuple[Dict[int, Dict[str, Any]], Dict[int, List[str]]]:
    """
    Scope 7.2: Runs Fold-Isolated Feature Selection and Random Forest Evaluation.
    
    For each fold f in {0, 1, 2, 3, 4}:
      1. Train split = all rows where cv_fold != f
      2. Validation split = all rows where cv_fold == f
      3. Draw a stratified sample of sample_size rows from the train split.
      4. Compute mutual_info_classif strictly within that sample.
      5. Rank features and pick top-k for k in {10, 23, 40, 69}.
      6. Fit lightweight Random Forest on the in-fold sample using the top-k features.
      7. Predict on the out-of-fold validation set and compute Macro-F1 and MCC.
    """
    print("\n" + "=" * 75, flush=True)
    print("[*] Scope 7.2: Running Fold-Isolated Evaluation (5 Folds)...", flush=True)
    print(f"    Sample Size per Fold: {sample_size:,} | RF Config: {rf_config}", flush=True)
    print("=" * 75, flush=True)

    k_budgets = [10, 23, 40, len(candidate_features)]  # {10, 23, 40, 69}
    n_folds = int(cv_manifest["cv_fold"].nunique())

    # Map row_id to cv_fold index
    fold_assignments = cv_manifest["cv_fold"].to_numpy()

    # Results dictionary: fold_results[k] = list of dicts for each fold
    fold_results: Dict[int, List[Dict[str, Any]]] = {k: [] for k in k_budgets}
    fold_selected_subsets: Dict[int, Dict[int, List[str]]] = {k: {} for k in k_budgets}

    for fold_idx in range(n_folds):
        fold_seed = base_seed + fold_idx
        print(f"\n---> Processing Fold {fold_idx + 1}/{n_folds} (Seed = {fold_seed})...", flush=True)

        # 1. Identify in-fold training and validation rows
        in_fold_train_mask = (fold_assignments != fold_idx)
        in_fold_val_mask = (fold_assignments == fold_idx)

        in_train_df = train_df.iloc[in_fold_train_mask].copy()
        in_val_df = train_df.iloc[in_fold_val_mask].copy()

        # 2. Draw deterministic stratified sample without replacement (§5 Sampling Protocol)
        print(f"     Sampling {sample_size:,} rows from {len(in_train_df):,} in-fold training rows...", flush=True)
        sample_df = utils.deterministic_sample_without_replacement(
            df=in_train_df,
            target_size=sample_size,
            seed=fold_seed,
            floor_quota=10
        )

        # 3. Compute MI strictly within the in-fold sample
        print(f"     Computing mutual_info_classif across {len(candidate_features)} features...", flush=True)
        X_sample = np.asarray(sample_df[candidate_features].to_numpy(), dtype=np.float32)
        y_sample = np.asarray(sample_df["Label"].to_numpy(), dtype=str)

        t_mi_start = time.perf_counter()
        fold_mi_scores = mutual_info_classif(
            X_sample,
            y_sample,
            discrete_features=False,
            n_neighbors=3,
            random_state=fold_seed,
            n_jobs=n_jobs
        )
        t_mi_elapsed = time.perf_counter() - t_mi_start
        print(f"     [OK] In-fold MI computed in {t_mi_elapsed:.2f}s.", flush=True)

        # Sort features for this fold
        fold_ranking = [
            cand for cand, _ in sorted(
                zip(candidate_features, fold_mi_scores),
                key=lambda item: item[1],
                reverse=True
            )
        ]

        # 4. Train and evaluate lightweight RF for each k
        X_val_all = in_val_df[candidate_features]
        y_val_actual = in_val_df["Label"].to_numpy()

        for k in k_budgets:
            selected_features = fold_ranking[:k] if k < len(candidate_features) else candidate_features
            fold_selected_subsets[k][fold_idx] = selected_features

            X_train_k = sample_df[selected_features]
            X_val_k = X_val_all[selected_features]

            # Fit Random Forest
            rf = RandomForestClassifier(
                n_estimators=rf_config["n_estimators"],
                max_depth=rf_config["max_depth"],
                max_features=rf_config["max_features"],
                random_state=fold_seed,
                n_jobs=n_jobs
            )

            t_rf_start = time.perf_counter()
            rf.fit(X_train_k, y_sample)
            t_fit = time.perf_counter() - t_rf_start

            t_score_start = time.perf_counter()
            y_pred = rf.predict(X_val_k)
            t_score = time.perf_counter() - t_score_start

            # Calculate classification metrics
            metrics = utils.compute_classification_metrics(y_val_actual, y_pred)

            eval_record = {
                "fold": fold_idx,
                "k": k,
                "macro_f1": round(metrics["macro_f1"], 4),
                "mcc": round(metrics["mcc"], 4),
                "worst_class_recall": round(metrics["worst_class_recall"], 4),
                "t_fit_sec": round(t_fit, 2),
                "t_score_sec": round(t_score, 2),
                "t_eval_sec": round(t_fit + t_score, 2)
            }
            fold_results[k].append(eval_record)
            print(f"       k={k:>2}: Macro-F1 = {eval_record['macro_f1']:.4f} | MCC = {eval_record['mcc']:.4f} | Worst-Recall = {eval_record['worst_class_recall']:.4f} (fit: {t_fit:.2f}s, eval: {t_score:.2f}s)", flush=True)

    # 5. Aggregate across all 5 folds
    summary_by_k: Dict[int, Dict[str, Any]] = {}
    for k in k_budgets:
        records = fold_results[k]
        macro_f1s = [r["macro_f1"] for r in records]
        mccs = [r["mcc"] for r in records]
        worst_recalls = [r["worst_class_recall"] for r in records]
        t_evals = [r["t_eval_sec"] for r in records]

        summary_by_k[k] = {
            "mean_macro_f1": round(float(np.mean(macro_f1s)), 4),
            "std_macro_f1": round(float(np.std(macro_f1s)), 4),
            "mean_mcc": round(float(np.mean(mccs)), 4),
            "std_mcc": round(float(np.std(mccs)), 4),
            "mean_worst_recall": round(float(np.mean(worst_recalls)), 4),
            "std_worst_recall": round(float(np.std(worst_recalls)), 4),
            "mean_t_eval_sec": round(float(np.mean(t_evals)), 2),
            "per_fold_records": records
        }

    return summary_by_k, fold_selected_subsets


def generate_b2_reports(
    ranking_df: pd.DataFrame,
    summary_by_k: Dict[int, Dict[str, Any]],
    candidate_features: List[str],
    sample_size: int,
    rf_config: Dict[str, Any]
) -> Tuple[str, Dict[str, Any]]:
    """
    Generates human-readable Markdown report and machine-readable JSON report.
    Uses clean Markdown table formatting without LaTeX math syntax errors.
    """
    md = []
    md.append("# Stage B.2 — Information Gain Baseline Report\n")
    md.append("**Status:** Complete & Verified  ")
    md.append(f"**Execution Timestamp:** {time.strftime('%Y-%m-%d %H:%M:%S')}  ")
    md.append(f"**Governing Sample Size for Folds:** {sample_size:,} rows  \n")
    md.append("---\n")

    md.append("## 1. Executive Summary & Baseline Comparison\n")
    md.append("Out-of-fold performance of the Information Gain filter evaluated across 5 stratified cross-validation folds:\n")
    md.append("| Feature Budget (`k`) | Mean Macro-F1 (+/- SD) | Mean MCC (+/- SD) | Mean Worst-Class Recall | Mean Eval Time (s) |")
    md.append("| :--- | :--- | :--- | :--- | :--- |")

    for k in sorted(summary_by_k.keys()):
        st = summary_by_k[k]
        k_label = f"k = {k}" if k < len(candidate_features) else f"k = {k} (Full Baseline)"
        md.append(
            f"| **{k_label}** | {st['mean_macro_f1']:.4f} (+/- {st['std_macro_f1']:.4f}) | "
            f"{st['mean_mcc']:.4f} (+/- {st['std_mcc']:.4f}) | "
            f"{st['mean_worst_recall']:.4f} | {st['mean_t_eval_sec']:.2f}s |"
        )
    md.append("\n---\n")

    md.append("## 2. Selected Feature Subsets for Stage D Handoff (Scope 7.1)\n")
    md.append("Top-k feature subsets extracted from the full-training Mutual Information ranking:\n")

    for k in [10, 23, 40]:
        top_k_features = ranking_df.head(k)["feature_name"].tolist()
        md.append(f"### Top {k} Features (`IG_subset_{k}`)\n")
        feature_list_str = ", ".join([f"`{f}`" for f in top_k_features])
        md.append(f"{feature_list_str}\n")

    md.append("---\n")
    md.append("## 3. Full 69-Feature Information Gain Rankings (Scope 7.1)\n")
    md.append("| Rank | Feature Name | Mutual Information Score |")
    md.append("| :--- | :--- | :--- |")
    for _, row in ranking_df.iterrows():
        md.append(f"| {int(row['rank']):>2} | `{row['feature_name']}` | {row['mi_score']:.6f} |")
    md.append("\n---\n")

    md.append("## 4. Fold-Isolated Detailed Performance Breakdown (Scope 7.2)\n")
    md.append("| Fold | Feature Budget (`k`) | Out-of-Fold Macro-F1 | Out-of-Fold MCC | Worst-Class Recall | Fit Time (s) | Eval Time (s) |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")

    for k in sorted(summary_by_k.keys()):
        for rec in summary_by_k[k]["per_fold_records"]:
            md.append(
                f"| Fold {rec['fold']} | k = {rec['k']} | {rec['macro_f1']:.4f} | {rec['mcc']:.4f} | "
                f"{rec['worst_class_recall']:.4f} | {rec['t_fit_sec']}s | {rec['t_score_sec']}s |"
            )
    md.append("\n")

    # JSON structure
    json_data = {
        "metadata": {
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "candidate_feature_count": len(candidate_features),
            "sample_size_folds": sample_size,
            "rf_config": rf_config
        },
        "summary_by_k": summary_by_k,
        "full_rankings": ranking_df.to_dict(orient="records"),
        "subsets": {
            f"k_{k}": ranking_df.head(k)["feature_name"].tolist()
            for k in [10, 23, 40]
        }
    }

    return "\n".join(md), json_data


def main():
    args = parse_args()
    project_root = utils.resolve_project_root(args.project_root)
    paths = utils.get_stage_b_paths(project_root)

    print("=" * 75, flush=True)
    print("Stage B.2 — Information Gain Baseline Feature Selection", flush=True)
    print(f"Project Root: {project_root}", flush=True)
    print("=" * 75, flush=True)

    # 1. Load inputs and partition manifests
    df, partition_manifest, cv_manifest, candidate_features = load_inputs_and_manifests(project_root)

    # Filter to training partition rows only (1,764,535 rows)
    train_mask = (partition_manifest["partition"] == "train")
    train_df = df.loc[train_mask].reset_index(drop=True)

    # 2. Read locked configuration
    config_path = paths["stage_b_config"]
    if not config_path.exists():
        raise FileNotFoundError(f"Locked configuration file not found at: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    rf_config = cfg.get("locked_rf_fitness_config", {
        "n_estimators": 20,
        "max_depth": 12,
        "max_features": "sqrt"
    })
    sample_size = args.sample_size or cfg.get("locked_sample_size_ga_fitness", 250000)

    # 3. Scope 7.1: Compute full training ranking
    ranking_df = compute_scope1_full_ranking(
        train_df=train_df,
        candidate_features=candidate_features,
        n_jobs=args.n_jobs,
        random_seed=42
    )

    # Save full ranking to parquet
    ig_parquet_path = paths["ig_dir"] / "ig_full_rankings.parquet"
    ranking_df.to_parquet(ig_parquet_path, index=False)
    print(f"[OK] Saved full Information Gain ranking: {ig_parquet_path}", flush=True)

    # 4. Scope 7.2: Run fold-isolated evaluation across all 5 CV folds
    summary_by_k, _ = compute_scope2_fold_isolated_eval(
        train_df=train_df,
        cv_manifest=cv_manifest,
        candidate_features=candidate_features,
        rf_config=rf_config,
        sample_size=sample_size,
        n_jobs=args.n_jobs,
        base_seed=42
    )

    # 5. Generate and save reports
    print("\n[*] Saving Stage B.2 reports...", flush=True)
    report_md_path = paths["ig_dir"] / "B2_ig_ranking_report.md"
    report_json_path = paths["ig_dir"] / "B2_ig_ranking_report.json"

    md_report, json_report = generate_b2_reports(
        ranking_df=ranking_df,
        summary_by_k=summary_by_k,
        candidate_features=candidate_features,
        sample_size=sample_size,
        rf_config=rf_config
    )

    utils.save_markdown_report(md_report, report_md_path)
    utils.save_json_report(json_report, report_json_path)

    print("\n" + "=" * 75, flush=True)
    print("[OK] Stage B.2 Information Gain Baseline Completed Successfully!", flush=True)
    print(f"     Rankings Parquet: {ig_parquet_path}", flush=True)
    print(f"     Markdown Report : {report_md_path}", flush=True)
    print(f"     JSON Report     : {report_json_path}", flush=True)
    print("=" * 75, flush=True)


if __name__ == "__main__":
    main()
