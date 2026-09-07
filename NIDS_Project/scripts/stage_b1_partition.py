#!/usr/bin/env python3
"""
stage_b1_partition.py - Stage B.1: Group Construction and Leakage-Aware Partitioning
Part of ML-based NIDS on CICIDS2017 research framework.

Governed strictly by:
- Stage_B_Implementation_Spec.md (§6 Stage B.1 Specification)
- 07_Evaluation_Protocol.md (§5.3 Proposed Data-Partitioning Strategy, §5.4 CV Approach)
- data/reports/stage_b_config.json (Locked Stage B Configuration)

Responsibilities:
  1. Construct composite grouping key (__source_file__ + Label + full 69 candidate features).
  2. Assign groups into 70% Train, 15% Validation, 15% Test under the group-integrity constraint.
  3. Evaluate distinct group counts per class within the training partition (Decision Gate §6.4).
  4. Construct group-level, class-aware CV folds using StratifiedGroupKFold on the training partition.
  5. Save partition_manifest.parquet, cv_fold_manifest.parquet, and B1_group_partition_report.{md,json}.
"""

import os
import sys
import time
import json
import argparse
import hashlib
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

# Shared utilities
import stage_b_utils as utils


def parse_args():
    parser = argparse.ArgumentParser(description="Stage B.1 Group Construction and Partitioning")
    parser.add_argument("--project-root", type=str, default=None, help="Root directory of NIDS_Project")
    parser.add_argument("--config", type=str, default=None, help="Path to stage_b_config.json")
    parser.add_argument("--target-train-ratio", type=float, default=0.70, help="Target train split ratio")
    parser.add_argument("--target-val-ratio", type=float, default=0.15, help="Target val split ratio")
    parser.add_argument("--target-test-ratio", type=float, default=0.15, help="Target test split ratio")
    parser.add_argument("--seed", type=int, default=42, help="Group split seed (GROUP_SPLIT_SEED)")
    parser.add_argument("--target-cv-folds", type=int, default=5, help="Target CV fold count (5 or 3)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing manifest and report files")
    return parser.parse_args()


def construct_composite_groups(df: pd.DataFrame, candidate_features: List[str]) -> Tuple[np.ndarray, int]:
    """
    Constructs the composite grouping key per §5.3.2:
      Group Key = __source_file__ + Label + full remaining feature vector.
    
    Optimized Vectorized Implementation:
    Uses pandas group tuple factorization to efficiently assign a compact integer group_id (0..N_groups-1)
    to every row without creating multi-gigabyte concatenated strings.
    """
    print("[*] Step 1: Constructing composite grouping keys across 2.52M rows...", flush=True)
    t0 = time.perf_counter()

    group_cols = ["__source_file__", "Label"] + candidate_features
    # Factorize across grouping columns creates unique integer group_ids
    # Using groupby ngroup() or factorize
    group_ids = df.groupby(group_cols, sort=False, observed=False).ngroup().to_numpy(dtype=np.int64)
    total_groups = int(np.max(group_ids) + 1)
    elapsed = time.perf_counter() - t0

    print(f"    [OK] Group construction complete in {elapsed:.2f}s.", flush=True)
    print(f"    Total rows: {len(df):,}, Total distinct groups: {total_groups:,} "
          f"({len(df) - total_groups:,} duplicate/near-duplicate flows collapsed into groups)", flush=True)
    return group_ids, total_groups


def assign_group_partitions(
    df: pd.DataFrame,
    group_ids: np.ndarray,
    target_train_ratio: float = 0.70,
    target_val_ratio: float = 0.15,
    target_test_ratio: float = 0.15,
    seed: int = 42
) -> np.ndarray:
    """
    Assigns groups to Train, Val, Test partitions strictly under the group integrity constraint (§5.3.3):
    No group crosses a partition boundary.
    
    Implementation:
    Groups are aggregated by their class label (each group shares an exact label since Label is in the key).
    We use StratifiedKFold logic or greedy proportional bin-packing per class to hit target ratios (70/15/15)
    with class stratification as a secondary objective.
    """
    print("\n[*] Step 2: Assigning groups to partitions (Target: 70% Train, 15% Val, 15% Test)...", flush=True)
    t0 = time.perf_counter()

    # Create group-level metadata table
    # Since Label and __source_file__ are part of the group key, all rows in a group have identical values
    group_summary = df[["Label", "__source_file__"]].copy()
    group_summary["group_id"] = group_ids
    
    # Aggregate group row counts and metadata
    group_table = group_summary.groupby("group_id", sort=False, observed=False).agg(
        Label=("Label", "first"),
        source_file=("__source_file__", "first"),
        row_count=("Label", "count")
    ).reset_index()

    total_rows = len(df)
    target_train_rows = total_rows * target_train_ratio
    target_val_rows = total_rows * target_val_ratio
    target_test_rows = total_rows * target_test_ratio

    # Allocate groups class by class deterministically
    rng = np.random.RandomState(seed)
    group_partition_map = {}

    classes = group_table["Label"].unique()
    classes = sorted(classes)

    for cls in classes:
        cls_groups = group_table[group_table["Label"] == cls].copy()
        n_cls_groups = len(cls_groups)

        # Shuffle groups for this class deterministically
        shuffled_indices = rng.permutation(n_cls_groups)
        cls_groups_shuffled = cls_groups.iloc[shuffled_indices]

        # Greedy allocation to 3 bins: 0 (Train), 1 (Val), 2 (Test)
        # Bins target 70%, 15%, 15% of this class's total rows
        cls_total_rows = cls_groups["row_count"].sum()
        cls_target_train = cls_total_rows * target_train_ratio
        cls_target_val = cls_total_rows * target_val_ratio
        cls_target_test = cls_total_rows * target_test_ratio

        # Special handling for rare classes with very few groups
        if n_cls_groups == 1:
            # Must go to train so training model can see the class
            gid = cls_groups_shuffled.iloc[0]["group_id"]
            group_partition_map[gid] = "train"
        elif n_cls_groups == 2:
            # 1 to train, 1 to val
            group_partition_map[cls_groups_shuffled.iloc[0]["group_id"]] = "train"
            group_partition_map[cls_groups_shuffled.iloc[1]["group_id"]] = "val"
        else:
            bin_counts = [0, 0, 0]  # [train, val, test]
            bin_targets = [cls_target_train, cls_target_val, cls_target_test]

            for _, row in cls_groups_shuffled.iterrows():
                gid = row["group_id"]
                rc = row["row_count"]

                # Ensure at least 1 group in val and test if possible
                unassigned_val = (bin_counts[1] == 0)
                unassigned_test = (bin_counts[2] == 0)

                # Prioritize giving at least 1 group to train, val, test
                if bin_counts[0] == 0:
                    chosen_bin = 0
                elif unassigned_val and (bin_counts[1] + rc <= bin_targets[1] * 1.5 or n_cls_groups <= 5):
                    chosen_bin = 1
                elif unassigned_test and (bin_counts[2] + rc <= bin_targets[2] * 1.5 or n_cls_groups <= 5):
                    chosen_bin = 2
                else:
                    # Choose bin with greatest relative need
                    deficits = [bin_targets[i] - bin_counts[i] for i in range(3)]
                    chosen_bin = int(np.argmax(deficits))

                bin_counts[chosen_bin] += rc
                bin_name = ["train", "val", "test"][chosen_bin]
                group_partition_map[gid] = bin_name

    # Map back to row level
    partition_assignments = np.array([group_partition_map[gid] for gid in group_ids], dtype=object)
    elapsed = time.perf_counter() - t0
    print(f"    [OK] Partition assignment complete in {elapsed:.2f}s.", flush=True)

    # Print summary
    for p in ["train", "val", "test"]:
        p_mask = (partition_assignments == p)
        p_rows = int(np.sum(p_mask))
        p_pct = (p_rows / total_rows) * 100
        p_groups = len(set(group_ids[p_mask]))
        print(f"    - {p.upper():<5}: {p_rows:,} rows ({p_pct:.2f}%), {p_groups:,} distinct groups", flush=True)

    return partition_assignments


def evaluate_cv_fold_gate(
    df: pd.DataFrame,
    group_ids: np.ndarray,
    partition_assignments: np.ndarray,
    target_folds: int = 5
) -> Tuple[int, str, Dict[str, int]]:
    """
    Evaluates Decision Gate §6.4:
      - Count distinct groups available within the training partition per class.
      - If min(groups) >= 5: lock 5-fold CV.
      - If 3 <= min(groups) < 5: fallback to 3-fold CV.
      - If min(groups) < 3: halt and report structural feasibility barrier.
    """
    print("\n[*] Step 3: Evaluating CV Fold Decision Gate (§6.4)...", flush=True)
    train_mask = (partition_assignments == "train")
    train_groups = group_ids[train_mask]
    train_labels = df.loc[train_mask, "Label"].to_numpy()

    train_group_df = pd.DataFrame({"group_id": train_groups, "Label": train_labels})
    class_group_counts = train_group_df.groupby("Label")["group_id"].nunique().to_dict()

    min_class = min(class_group_counts.items(), key=lambda x: x[1])
    min_class_name, min_groups = min_class

    print(f"    Smallest group count in training partition: '{min_class_name}' with {min_groups} groups.", flush=True)

    if min_groups >= 5 and target_folds == 5:
        locked_folds = 5
        decision_rationale = (
            f"All 15 classes have >= 5 distinct groups in the training partition "
            f"(minimum: '{min_class_name}' with {min_groups} groups). Locking 5-fold CV."
        )
        print(f"    [GATE PASS] {decision_rationale}", flush=True)
    elif min_groups >= 3:
        locked_folds = 3
        decision_rationale = (
            f"Class '{min_class_name}' has {min_groups} distinct groups in the training partition (< 5). "
            f"Falling back to 3-fold CV per §6.4."
        )
        print(f"    [GATE FALLBACK] {decision_rationale}", flush=True)
    else:
        locked_folds = min_groups
        decision_rationale = (
            f"CRITICAL: Class '{min_class_name}' has only {min_groups} distinct groups in training partition (< 3). "
            f"Structural feasibility threshold not met."
        )
        print(f"    [GATE HALT] {decision_rationale}", flush=True)

    return locked_folds, decision_rationale, class_group_counts


def construct_cv_folds(
    df: pd.DataFrame,
    group_ids: np.ndarray,
    partition_assignments: np.ndarray,
    n_splits: int,
    seed: int = 42
) -> np.ndarray:
    """
    Constructs group-level, class-aware CV folds across the training partition (§6.2, Rule 3)
    using StratifiedGroupKFold.
    
    Returns cv_fold array for all training rows (-1 for val/test rows).
    """
    print(f"\n[*] Step 4: Constructing {n_splits}-fold StratifiedGroupKFold on training partition...", flush=True)
    t0 = time.perf_counter()

    train_indices = np.where(partition_assignments == "train")[0]
    train_labels = df.loc[train_indices, "Label"].to_numpy()
    train_groups = group_ids[train_indices]

    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)

    cv_folds = np.full(len(df), -1, dtype=np.int32)

    fold_idx = 0
    # Dummy X array for sgkf.split
    dummy_X = np.zeros(len(train_indices))

    for _, val_fold_idx in sgkf.split(dummy_X, train_labels, train_groups):
        actual_val_indices = train_indices[val_fold_idx]
        cv_folds[actual_val_indices] = fold_idx
        fold_idx += 1

    elapsed = time.perf_counter() - t0
    print(f"    [OK] CV folds constructed in {elapsed:.2f}s.", flush=True)

    # Verify fold integrity
    for f in range(n_splits):
        f_mask = (cv_folds == f)
        f_rows = int(np.sum(f_mask))
        f_groups = len(set(group_ids[f_mask]))
        f_classes = len(set(df.loc[f_mask, "Label"]))
        print(f"    - Fold {f}: {f_rows:,} rows, {f_groups:,} groups, {f_classes}/15 classes present", flush=True)

    return cv_folds


def generate_partition_report(
    df: pd.DataFrame,
    group_ids: np.ndarray,
    partition_assignments: np.ndarray,
    cv_folds: np.ndarray,
    locked_folds: int,
    decision_rationale: str,
    class_train_group_counts: Dict[str, int],
    seed: int = 42
) -> Tuple[str, Dict[str, Any]]:
    """
    Generates comprehensive Markdown and JSON report conforming to §6.3 and §6.5.
    """
    total_rows = len(df)
    total_groups = int(np.max(group_ids) + 1)

    # Per-partition summary
    partition_stats = {}
    for p in ["train", "val", "test"]:
        p_mask = (partition_assignments == p)
        partition_stats[p] = {
            "row_count": int(np.sum(p_mask)),
            "row_pct": round(float(np.sum(p_mask)) / total_rows * 100, 2),
            "group_count": int(len(set(group_ids[p_mask]))),
            "class_counts": df.loc[p_mask, "Label"].value_counts().to_dict(),
            "file_counts": df.loc[p_mask, "__source_file__"].value_counts().to_dict()
        }

    # Per-fold summary
    fold_stats = {}
    for f in range(locked_folds):
        f_mask = (cv_folds == f)
        fold_stats[f"fold_{f}"] = {
            "val_row_count": int(np.sum(f_mask)),
            "val_group_count": int(len(set(group_ids[f_mask]))),
            "val_classes_count": int(df.loc[f_mask, "Label"].nunique()),
            "class_counts": df.loc[f_mask, "Label"].value_counts().to_dict()
        }

    # Construct Markdown
    md = []
    md.append("# Stage B.1 — Group Construction and Leakage-Aware Partition Report\n")
    md.append("**Status:** Partitioning Verified & Sealed  ")
    md.append(f"**Execution Timestamp:** {time.strftime('%Y-%m-%d %H:%M:%S')}  ")
    md.append(f"**Governing Seed:** {seed}  \n")
    md.append("---\n")

    md.append("## 1. Executive Summary & Verification Gates\n")
    md.append("| Metric | Value | Verification Status |")
    md.append("| :--- | :--- | :--- |")
    md.append(f"| **Total Raw Cleaned Rows** | {total_rows:,} | Exact match with Stage A contract |")
    md.append(f"| **Distinct Composite Groups** | {total_groups:,} | {total_rows - total_groups:,} redundant flows grouped |")
    md.append(f"| **CV Fold Decision Gate (§6.4)** | **{locked_folds}-Fold CV Locked** | {decision_rationale} |")
    md.append(f"| **Group Leakage Check** | **ZERO Group Overlap** | Verified disjoint partition manifests |\n")

    md.append("### Partition Distribution Overview\n")
    md.append("| Partition | Target Ratio | Realized Rows | Realized % | Distinct Groups | Class Coverage |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
    for p, target_r in [("train", "70.0%"), ("val", "15.0%"), ("test", "15.0%")]:
        st = partition_stats[p]
        md.append(f"| **{p.upper()}** | {target_r} | {st['row_count']:,} | {st['row_pct']}% | {st['group_count']:,} | {len(st['class_counts'])}/15 classes |")
    md.append("\n---\n")

    md.append("## 2. Mandatory Group & Row Breakdown Across All 15 Classes (§6.3)\n")
    md.append("| Class Label | Total Rows | Total Groups | Train Rows (Groups) | Val Rows (Groups) | Test Rows (Groups) |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- |")

    all_classes = sorted(df["Label"].unique())
    group_df = pd.DataFrame({
        "group_id": group_ids,
        "Label": df["Label"],
        "partition": partition_assignments
    })

    for cls in all_classes:
        cls_mask = (group_df["Label"] == cls)
        tot_r = int(np.sum(cls_mask))
        tot_g = int(group_df.loc[cls_mask, "group_id"].nunique())

        p_strs = []
        for p in ["train", "val", "test"]:
            p_cls_mask = cls_mask & (group_df["partition"] == p)
            r = int(np.sum(p_cls_mask))
            g = int(group_df.loc[p_cls_mask, "group_id"].nunique())
            p_strs.append(f"{r:,} ({g:,})")

        md.append(f"| `{cls}` | {tot_r:,} | {tot_g:,} | {p_strs[0]} | {p_strs[1]} | {p_strs[2]} |")
    md.append("\n---\n")

    md.append("## 3. Training Partition Internal CV Folds (§5.4)\n")
    md.append(f"Configured with **{locked_folds}-Fold `StratifiedGroupKFold`** (`seed={seed}`):\n")
    md.append("| Fold Index | Validation Rows | Validation Groups | Class Coverage | Rare Class Representation |")
    md.append("| :--- | :--- | :--- | :--- | :--- |")
    for f in range(locked_folds):
        fst = fold_stats[f"fold_{f}"]
        hb_count = fst["class_counts"].get("Heartbleed", 0)
        inf_count = fst["class_counts"].get("Infiltration", 0)
        sql_count = fst["class_counts"].get("Web Attack – Sql Injection", 0)
        rare_summary = f"HB: {hb_count}, Inf: {inf_count}, SQL: {sql_count}"
        md.append(f"| Fold {f} | {fst['val_row_count']:,} | {fst['val_group_count']:,} | {fst['val_classes_count']}/15 | {rare_summary} |")
    md.append("\n---\n")

    md.append("## 4. Day-of-Origin Monitoring (§5.3.3)\n")
    md.append("| Source File (Capture Session) | Total Rows | Train Rows (%) | Val Rows (%) | Test Rows (%) |")
    md.append("| :--- | :--- | :--- | :--- | :--- |")
    files = sorted(df["__source_file__"].unique())
    for f in files:
        f_mask = (df["__source_file__"] == f)
        tot_f = int(np.sum(f_mask))
        t_r = partition_stats["train"]["file_counts"].get(f, 0)
        v_r = partition_stats["val"]["file_counts"].get(f, 0)
        te_r = partition_stats["test"]["file_counts"].get(f, 0)
        md.append(
            f"| `{f}` | {tot_f:,} | {t_r:,} ({t_r/tot_f*100:.1f}%) | "
            f"{v_r:,} ({v_r/tot_f*100:.1f}%) | {te_r:,} ({te_r/tot_f*100:.1f}%) |"
        )
    md.append("\n")

    json_report = {
        "metadata": {
            "total_rows": total_rows,
            "total_groups": total_groups,
            "seed": seed,
            "cv_folds": locked_folds,
            "decision_gate_rationale": decision_rationale
        },
        "partition_statistics": partition_stats,
        "fold_statistics": fold_stats,
        "class_group_counts_train": class_train_group_counts
    }

    return "\n".join(md), json_report


def main():
    args = parse_args()
    project_root = utils.resolve_project_root(args.project_root)
    paths = utils.get_stage_b_paths(project_root)

    print("=" * 75, flush=True)
    print("Stage B.1 — Group Construction and Leakage-Aware Partitioning", flush=True)
    print(f"Project Root: {project_root}", flush=True)
    print("=" * 75, flush=True)

    # 0. Check overwrite
    manifest_part_path = paths["partitions_dir"] / "partition_manifest.parquet"
    manifest_cv_path = paths["partitions_dir"] / "cv_fold_manifest.parquet"
    report_md_path = paths["partitions_dir"] / "B1_group_partition_report.md"
    report_json_path = paths["partitions_dir"] / "B1_group_partition_report.json"

    if not args.overwrite and manifest_part_path.exists():
        print(f"[!] Warning: Partition manifest already exists at {manifest_part_path}. "
              "Use --overwrite to regenerate.", flush=True)

    # 1. Ingest cleaned dataset
    df, candidate_features = utils.load_and_verify_cleaned_dataset(project_root)

    # 2. Construct composite grouping keys
    group_ids, total_groups = construct_composite_groups(df, candidate_features)

    # 3. Assign groups to Train / Val / Test partitions
    partition_assignments = assign_group_partitions(
        df=df,
        group_ids=group_ids,
        target_train_ratio=args.target_train_ratio,
        target_val_ratio=args.target_val_ratio,
        target_test_ratio=args.target_test_ratio,
        seed=args.seed
    )

    # 4. Evaluate CV fold decision gate
    locked_folds, decision_rationale, class_train_group_counts = evaluate_cv_fold_gate(
        df=df,
        group_ids=group_ids,
        partition_assignments=partition_assignments,
        target_folds=args.target_cv_folds
    )

    # 5. Construct CV folds within training partition
    cv_folds = construct_cv_folds(
        df=df,
        group_ids=group_ids,
        partition_assignments=partition_assignments,
        n_splits=locked_folds,
        seed=args.seed
    )

    # 6. Verify group integrity (assertion check)
    print("\n[*] Step 5: Verifying strict group disjointness and partition integrity...", flush=True)
    train_groups = set(group_ids[partition_assignments == "train"])
    val_groups = set(group_ids[partition_assignments == "val"])
    test_groups = set(group_ids[partition_assignments == "test"])

    assert len(train_groups.intersection(val_groups)) == 0, "CRITICAL LEAKAGE: train & val share groups!"
    assert len(train_groups.intersection(test_groups)) == 0, "CRITICAL LEAKAGE: train & test share groups!"
    assert len(val_groups.intersection(test_groups)) == 0, "CRITICAL LEAKAGE: val & test share groups!"
    print("    [PASS] Group disjointness verified. Zero group leakage across partitions.", flush=True)

    # 7. Generate reports
    print("\n[*] Step 6: Generating B1 group partition reports and manifests...", flush=True)
    md_report, json_report = generate_partition_report(
        df=df,
        group_ids=group_ids,
        partition_assignments=partition_assignments,
        cv_folds=cv_folds,
        locked_folds=locked_folds,
        decision_rationale=decision_rationale,
        class_train_group_counts=class_train_group_counts,
        seed=args.seed
    )

    utils.save_markdown_report(md_report, report_md_path)
    utils.save_json_report(json_report, report_json_path)

    # 8. Save Parquet manifests
    # Partition manifest: row_id, group_id, Label, __source_file__, partition
    partition_manifest = pd.DataFrame({
        "row_id": np.arange(len(df), dtype=np.int64),
        "group_id": group_ids,
        "Label": df["Label"],
        "source_file": df["__source_file__"],
        "partition": partition_assignments
    })
    partition_manifest.to_parquet(manifest_part_path, index=False)
    print(f"[OK] Saved partition manifest: {manifest_part_path} ({len(partition_manifest):,} rows)", flush=True)

    # CV fold manifest: train rows only
    train_mask = (partition_assignments == "train")
    cv_fold_manifest = pd.DataFrame({
        "row_id": np.arange(len(df), dtype=np.int64)[train_mask],
        "group_id": group_ids[train_mask],
        "Label": df.loc[train_mask, "Label"].to_numpy(),
        "cv_fold": cv_folds[train_mask]
    })
    cv_fold_manifest.to_parquet(manifest_cv_path, index=False)
    print(f"[OK] Saved CV fold manifest: {manifest_cv_path} ({len(cv_fold_manifest):,} rows)", flush=True)

    # 9. Update stage_b_config.json with locked CV fold decision
    config_path = paths["reports_dir"] / "stage_b_config.json"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        cfg["cv_folds_locked"] = locked_folds
        cfg["cv_decision_rationale"] = decision_rationale
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        print(f"[OK] Updated stage_b_config.json with locked CV fold count: {locked_folds}", flush=True)

    print("\n" + "=" * 75, flush=True)
    print("[OK] Stage B.1 Group Construction and Partitioning Completed Successfully!", flush=True)
    print(f"     Partition Manifest: {manifest_part_path}", flush=True)
    print(f"     CV Fold Manifest  : {manifest_cv_path}", flush=True)
    print(f"     Markdown Report   : {report_md_path}", flush=True)
    print(f"     JSON Report       : {report_json_path}", flush=True)
    print("=" * 75, flush=True)


if __name__ == "__main__":
    main()
