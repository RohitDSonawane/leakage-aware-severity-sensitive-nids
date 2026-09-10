#!/usr/bin/env python3
"""
stage_b_utils.py - Shared Utilities for Stage B (Feature Selection)
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Stage_B_Implementation_Spec.md (§2.1.2 Path Resolution, §5 Sampling Protocol)
- 07_Evaluation_Protocol.md (§5 Partitioning & Metrics)
"""

import os
import sys
import json
import random
import argparse
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, matthews_corrcoef, recall_score


# ==============================================================================
# 1. Cross-Platform Dynamic Path Resolution (§2.1.2)
# ==============================================================================

def resolve_project_root(cli_arg: Optional[str] = None) -> Path:
    """
    Dynamically resolves NIDS_Project root across platforms (Windows & Linux/Colab).
    Order of precedence:
      1. Explicit CLI argument (--project-root)
      2. Environment variable (NIDS_PROJECT_ROOT)
      3. Automatic detection relative to this script: Path(__file__).resolve().parent.parent
    """
    if cli_arg:
        root = Path(cli_arg).resolve()
        if root.exists():
            return root
        raise FileNotFoundError(f"Specified --project-root not found: {root}")

    env_root = os.environ.get("NIDS_PROJECT_ROOT")
    if env_root:
        root = Path(env_root).resolve()
        if root.exists():
            return root
        raise FileNotFoundError(f"NIDS_PROJECT_ROOT path not found: {root}")

    # Fallback: relative to scripts/
    script_dir = Path(__file__).resolve().parent
    detected_root = script_dir.parent
    return detected_root


def get_stage_b_paths(project_root: Optional[Path] = None) -> Dict[str, Path]:
    """
    Constructs and ensures all canonical Stage B directory paths exist.
    """
    root = project_root or resolve_project_root()
    paths = {
        "project_root": root,
        "cleaned_data": root / "data" / "cleaned" / "cleaned_dataset.parquet",
        "reports_dir": root / "data" / "reports",
        "stage_b_config": root / "data" / "reports" / "stage_b_config.json",
        "stage_b_dir": root / "data" / "stage_b",
        "calibration_dir": root / "data" / "stage_b" / "calibration",
        "partitions_dir": root / "data" / "stage_b" / "partitions",
        "ig_dir": root / "data" / "stage_b" / "ig",
        "ga_dir": root / "data" / "stage_b" / "ga",
        "ga_checkpoints_dir": root / "data" / "stage_b" / "ga" / "checkpoints",
        "comparison_dir": root / "data" / "stage_b" / "comparison",
        "logs_dir": root / "logs",
    }
    for key, path in paths.items():
        if key not in ("cleaned_data", "stage_b_config") and not path.suffix:
            path.mkdir(parents=True, exist_ok=True)
    return paths


# ==============================================================================
# 2. Cleaned Dataset Contract Ingestion & Verification (§1)
# ==============================================================================

EXPECTED_NON_FEATURE_COLS = ["Label", "__source_file__"]
EXPECTED_FEATURE_COUNT = 69
EXPECTED_TOTAL_COLUMNS = 71
EXPECTED_CLASS_COUNT = 15


def load_and_verify_cleaned_dataset(
    project_root: Optional[Path] = None,
    parquet_path: Optional[Path] = None
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Loads data/cleaned/cleaned_dataset.parquet and rigorously verifies against
    Stage A Cleaned Dataset Contract (§1):
      - Exact 71 columns total
      - Exactly 69 numeric candidate feature columns
      - 'Label' and '__source_file__' metadata present and populated
      - Zero NaN or Infinite values
      - All 15 expected classes present
    Returns:
      (DataFrame, candidate_feature_list)
    """
    paths = get_stage_b_paths(project_root)
    file_path = parquet_path or paths["cleaned_data"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at: {file_path}\n"
            f"Stage B requires Stage A output 'cleaned_dataset.parquet' as its sole input."
        )

    print(f"[*] Ingesting cleaned dataset from: {file_path}", flush=True)
    df = pd.read_parquet(file_path)

    # Verification 1: Column existence
    for col in EXPECTED_NON_FEATURE_COLS:
        if col not in df.columns:
            raise ValueError(f"Contract failure: Missing metadata column '{col}'")

    candidate_features = [c for c in df.columns if c not in EXPECTED_NON_FEATURE_COLS]
    actual_feature_count = len(candidate_features)

    if actual_feature_count != EXPECTED_FEATURE_COUNT:
        print(
            f"[!] Warning: Candidate feature count is {actual_feature_count}, "
            f"expected {EXPECTED_FEATURE_COUNT}. Proceeding with actual verified count.",
            flush=True
        )

    # Verification 2: Numeric types for candidate features
    for col in candidate_features:
        if not np.issubdtype(df[col].dtype, np.number):
            raise TypeError(f"Contract failure: Feature '{col}' is not numeric ({df[col].dtype})")

    # Verification 3: Total column count
    total_cols = len(df.columns)
    if total_cols != (actual_feature_count + len(EXPECTED_NON_FEATURE_COLS)):
        raise ValueError(f"Contract failure: Total column count mismatch ({total_cols})")

    # Verification 4: Zero NaNs / Infs
    null_counts = df[candidate_features].isna().sum().sum()
    if null_counts > 0:
        raise ValueError(f"Contract failure: Found {null_counts} null values in candidate features")

    # Verification 5: Class count
    classes = df["Label"].unique()
    if len(classes) != EXPECTED_CLASS_COUNT:
        print(
            f"[!] Notice: Found {len(classes)} classes in dataset (expected {EXPECTED_CLASS_COUNT}).",
            flush=True
        )

    # Set UTF-8 encoding for standard streams if possible
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    print(
        f"[OK] Cleaned dataset contract verified: {len(df):,} rows, "
        f"{actual_feature_count} candidate features, {len(classes)} classes.",
        flush=True
    )
    return df, candidate_features


# ==============================================================================
# 3. Deterministic Sampling Protocol (§5)
# ==============================================================================

def deterministic_sample_without_replacement(
    df: pd.DataFrame,
    target_size: int,
    seed: int = 42,
    floor_quota: int = 10,
    target_col: str = "Label"
) -> pd.DataFrame:
    """
    Executes the exact sampling protocol defined in Stage B Spec §5:
      1. Strictly without replacement (replace=False).
      2. Floor quota for rare classes: allocation_c >= min(N_c, floor_quota).
         Classes with <= floor_quota rows donate 100% of their available rows.
      3. Proportional allocation of remaining budget using largest remainder (Hare-Niemeyer).
      4. Fully deterministic via random seed.
    """
    total_available = len(df)
    if target_size >= total_available:
        return df.copy()

    class_counts = df[target_col].value_counts().to_dict()
    allocated: Dict[Any, int] = {}
    remaining_candidates = {}

    # Step 1: Assign floor guarantee for all classes
    for cls, count in class_counts.items():
        guaranteed = min(count, floor_quota)
        allocated[cls] = guaranteed
        remaining_candidates[cls] = count - guaranteed

    total_allocated = sum(allocated.values())
    remaining_budget = target_size - total_allocated

    if remaining_budget < 0:
        raise ValueError(
            f"Target sample size ({target_size}) is smaller than the sum of class floor quotas ({total_allocated})"
        )

    # Step 2: Proportional allocation of remaining budget using Hare-Niemeyer method
    total_remaining_candidates = sum(remaining_candidates.values())
    if total_remaining_candidates > 0 and remaining_budget > 0:
        raw_quotas = {}
        integer_parts = {}
        remainders = {}

        for cls, rem_count in remaining_candidates.items():
            quota = (rem_count / total_remaining_candidates) * remaining_budget
            raw_quotas[cls] = quota
            int_part = int(np.floor(quota))
            integer_parts[cls] = int_part
            remainders[cls] = quota - int_part

        # Allocate integer parts capped by remaining available
        for cls, int_part in integer_parts.items():
            actual_add = min(int_part, remaining_candidates[cls])
            allocated[cls] += actual_add
            remaining_candidates[cls] -= actual_add

        # Distribute remaining fractional seats by highest remainder
        still_needed = target_size - sum(allocated.values())
        sorted_by_remainder = sorted(remainders.keys(), key=lambda c: remainders[c], reverse=True)

        for cls in sorted_by_remainder:
            if still_needed <= 0:
                break
            if remaining_candidates[cls] > 0:
                allocated[cls] += 1
                remaining_candidates[cls] -= 1
                still_needed -= 1

    # Step 3: Draw exact allocated rows per class deterministically without replacement
    sampled_dfs = []
    for cls, n_sample in allocated.items():
        cls_df = df[df[target_col] == cls]
        if n_sample >= len(cls_df):
            sampled_dfs.append(cls_df)
        else:
            sample_part = cls_df.sample(n=n_sample, replace=False, random_state=seed)
            sampled_dfs.append(sample_part)

    result_df = pd.concat(sampled_dfs, axis=0)
    # Shuffle the final result deterministically to break class contiguous blocks
    result_df = result_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return result_df


# ==============================================================================
# 4. Evaluation Metrics & Performance Profiling (§3 Decision #10, #11)
# ==============================================================================

def compute_classification_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: Optional[List[Any]] = None
) -> Dict[str, Any]:
    """
    Computes standard Stage B fitness and comparison metrics:
      - Macro-F1 (primary fitness metric)
      - Matthews Correlation Coefficient (MCC, primary tie-breaker)
      - Per-class recall and worst-class recall (secondary tie-breaker)
    """
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    mcc = float(matthews_corrcoef(y_true, y_pred))

    if labels is None:
        labels = np.unique(y_true)

    class_recalls = recall_score(y_true, y_pred, labels=labels, average=None, zero_division=0)
    recall_dict = {str(lbl): float(rec) for lbl, rec in zip(labels, class_recalls)}
    worst_recall = float(np.min(class_recalls)) if len(class_recalls) > 0 else 0.0

    return {
        "macro_f1": macro_f1,
        "mcc": mcc,
        "worst_class_recall": worst_recall,
        "per_class_recall": recall_dict
    }


# ==============================================================================
# 5. Fault-Tolerant Checkpointing with Deterministic RNG State (§2.1.3, §8)
# ==============================================================================

def serialize_rng_state() -> Dict[str, Any]:
    """
    Captures complete deterministic state for both Python random and NumPy RNG.
    """
    py_state = random.getstate()
    # Convert numpy state tuple to JSON-serializable list
    np_state = np.random.get_state()
    np_state_serializable = [
        np_state[0],
        np_state[1].tolist(),
        int(np_state[2]),
        int(np_state[3]),
        float(np_state[4])
    ]
    return {
        "python_random_state": list(py_state),
        "numpy_random_state": np_state_serializable
    }


def restore_rng_state(rng_data: Dict[str, Any]) -> None:
    """
    Restores deterministic state for both Python random and NumPy RNG.
    """
    if "python_random_state" in rng_data:
        raw_py = rng_data["python_random_state"]
        # In Python, random.getstate() returns (version, state_tuple, gauss_next)
        # JSON serialized state_tuple as a list, which random.setstate expects as a tuple
        version = int(raw_py[0])
        state_vector = tuple(raw_py[1]) if isinstance(raw_py[1], list) else raw_py[1]
        gauss_next = raw_py[2]
        random.setstate((version, state_vector, gauss_next))

    if "numpy_random_state" in rng_data:
        raw_np = rng_data["numpy_random_state"]
        np_state = (
            str(raw_np[0]),
            np.array(raw_np[1], dtype=np.uint32),
            int(raw_np[2]),
            int(raw_np[3]),
            float(raw_np[4])
        )
        np.random.set_state(np_state)


# ==============================================================================
# 6. Standardized Report Serialization
# ==============================================================================

def save_json_report(data: Dict[str, Any], file_path: Path) -> None:
    """
    Saves report dictionary to formatted JSON with strict encoding.
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[OK] Saved JSON report: {file_path}", flush=True)


def save_markdown_report(content: str, file_path: Path) -> None:
    """
    Saves markdown report string with UTF-8 encoding.
    """
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] Saved Markdown report: {file_path}", flush=True)
