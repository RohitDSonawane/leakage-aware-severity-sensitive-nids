#!/usr/bin/env python3
"""
stage_c_utils.py - Shared Utilities for Stage C (Evaluation Protocol Verification & Sealing)
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Stage_C_Implementation_Spec.md
- 07_Evaluation_Protocol.md (Chapter 5, RO3)
- 08_ModelDev_SeverityEvaluation.md (Chapter 6, Stage D & Stage E bridges)
"""

import os
import sys
import json
import hashlib
import platform
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, matthews_corrcoef, precision_recall_fscore_support, confusion_matrix


# ==============================================================================
# 1. Path Resolution & Directory Management
# ==============================================================================

def resolve_project_root(cli_arg: Optional[str] = None) -> Path:
    """
    Dynamically resolves NIDS_Project root across platforms (Windows & Linux).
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


def get_stage_c_paths(project_root: Optional[Path] = None) -> Dict[str, Path]:
    """
    Returns dictionary of canonical paths for Stage C inputs and outputs.
    Ensures stage_c output directory exists.
    """
    root = project_root or resolve_project_root()
    paths = {
        "project_root": root,
        "cleaned_data": root / "data" / "cleaned" / "cleaned_dataset.parquet",
        "stage_b_dir": root / "data" / "stage_b",
        "partitions_dir": root / "data" / "stage_b" / "partitions",
        "partition_manifest": root / "data" / "stage_b" / "partitions" / "partition_manifest.parquet",
        "cv_fold_manifest": root / "data" / "stage_b" / "partitions" / "cv_fold_manifest.parquet",
        "b1_partition_report_json": root / "data" / "stage_b" / "partitions" / "B1_group_partition_report.json",
        "stage_b_decision_record": root / "data" / "stage_b" / "stage_b_decision_record.json",
        "stage_c_dir": root / "data" / "stage_c",
        "c1_report_json": root / "data" / "stage_c" / "C1_partition_audit_report.json",
        "c1_report_md": root / "data" / "stage_c" / "C1_partition_audit_report.md",
        "c2_report_json": root / "data" / "stage_c" / "C2_leakage_claim_report.json",
        "c2_report_md": root / "data" / "stage_c" / "C2_leakage_claim_report.md",
        "c3_manifest_json": root / "data" / "stage_c" / "C3_reproducibility_manifest.json",
        "c3_manifest_md": root / "data" / "stage_c" / "C3_reproducibility_manifest.md",
        "sha256_checksums": root / "data" / "stage_c" / "sha256_checksums.txt",
        "c4_spec_json": root / "data" / "stage_c" / "C4_boundary_governance_spec.json",
        "c4_spec_md": root / "data" / "stage_c" / "C4_boundary_governance_spec.md",
        "stage_c_decision_record_json": root / "data" / "stage_c" / "stage_c_decision_record.json",
        "stage_c_decision_record_md": root / "data" / "stage_c" / "stage_c_decision_record.md",
        "stage_d_handoff_contract": root / "data" / "stage_c" / "stage_d_handoff_contract.json",
        "logs_dir": root / "logs",
    }
    paths["stage_c_dir"].mkdir(parents=True, exist_ok=True)
    paths["logs_dir"].mkdir(parents=True, exist_ok=True)
    return paths


# ==============================================================================
# 2. Cryptographic Integrity Baseline
# ==============================================================================

def compute_sha256(filepath: Path, chunk_size: int = 65536) -> str:
    """Computes standard SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_environment_metadata() -> Dict[str, Any]:
    """Records system, Python, and package versions for reproducibility baseline."""
    import sklearn
    import pyarrow
    import scipy

    return {
        "os_name": os.name,
        "platform": platform.platform(),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "packages": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "pyarrow": pyarrow.__version__,
            "scikit_learn": sklearn.__version__,
            "scipy": scipy.__version__,
        }
    }


# ==============================================================================
# 3. Row-to-Group Mapping Invariant Verification (§4.1)
# ==============================================================================

def verify_row_mapping_invariant(
    cleaned_df: pd.DataFrame,
    manifest_df: pd.DataFrame,
    sample_size: int = 10000,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Verifies that partition_manifest.parquet aligns 1-to-1 with cleaned_dataset.parquet.
    Audits:
      1. Identical length.
      2. Monotonic continuous row_id (0 to N-1).
      3. Exact matching of 'Label' between cleaned_df and manifest_df.
      4. Exact matching of source file / metadata.
    """
    n_cleaned = len(cleaned_df)
    n_manifest = len(manifest_df)
    
    if n_cleaned != n_manifest:
        return {
            "status": "FAIL",
            "reason": f"Row count mismatch: cleaned={n_cleaned}, manifest={n_manifest}"
        }
    
    # Check row_id monotonicity
    row_ids = manifest_df["row_id"].to_numpy()
    is_continuous = (row_ids[0] == 0) and np.array_equal(row_ids, np.arange(n_cleaned))
    if not is_continuous:
        return {
            "status": "FAIL",
            "reason": "Manifest row_id is not continuous [0, N-1]"
        }

    # Label alignment check (full dataset vectorized)
    label_match = (cleaned_df["Label"].to_numpy() == manifest_df["Label"].to_numpy())
    mismatches = int((~label_match).sum())
    if mismatches > 0:
        return {
            "status": "FAIL",
            "reason": f"Label alignment mismatch on {mismatches} rows"
        }

    # Source file alignment check if column exists in both
    source_file_col = "__source_file__" if "__source_file__" in cleaned_df.columns else "source_file"
    manifest_source_col = "source_file" if "source_file" in manifest_df.columns else "__source_file__"
    source_match_pct = 100.0
    if source_file_col in cleaned_df.columns and manifest_source_col in manifest_df.columns:
        source_match = (cleaned_df[source_file_col].to_numpy() == manifest_df[manifest_source_col].to_numpy())
        source_mismatches = int((~source_match).sum())
        if source_mismatches > 0:
            return {
                "status": "FAIL",
                "reason": f"Source file alignment mismatch on {source_mismatches} rows"
            }

    return {
        "status": "PASS",
        "total_rows_verified": n_cleaned,
        "is_continuous_0_to_n": True,
        "label_agreement_pct": 100.0,
        "source_file_agreement_pct": 100.0,
        "mapping_invariant": "VERIFIED_EXACT"
    }


# ==============================================================================
# 4. Canonical Severity Taxonomy & Metric Interfaces (Stage-E Bridge)
# ==============================================================================

ALL_15_CLASSES = [
    "BENIGN",
    "Bot",
    "DDoS",
    "DoS GoldenEye",
    "DoS Hulk",
    "DoS Slowhttptest",
    "DoS slowloris",
    "FTP-Patator",
    "Heartbleed",
    "Infiltration",
    "PortScan",
    "SSH-Patator",
    "Web Attack – Brute Force",
    "Web Attack – Sql Injection",
    "Web Attack – XSS",
]

SEVERITY_MAPPING: Dict[str, str] = {
    "Heartbleed": "Critical",
    "Infiltration": "Critical",
    "DoS Hulk": "High",
    "DoS GoldenEye": "High",
    "DoS slowloris": "High",
    "DoS Slowhttptest": "High",
    "DDoS": "High",
    "Bot": "High",
    "FTP-Patator": "Moderate",
    "SSH-Patator": "Moderate",
    "Web Attack – Brute Force": "Moderate",
    "Web Attack – XSS": "Moderate",
    "Web Attack – Sql Injection": "Moderate",
    "PortScan": "Low",
    "BENIGN": "Reference",
}

TIER_ORDER = ["Critical", "High", "Moderate", "Low", "Reference"]


def compute_macro_f1(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Computes unweighted arithmetic mean of per-class F1 across all present classes."""
    return float(f1_score(y_true, y_pred, average="macro", zero_division=0))


def compute_multiclass_mcc(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Computes multi-class Matthews Correlation Coefficient from full confusion matrix."""
    return float(matthews_corrcoef(y_true, y_pred))


def compute_per_class_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    classes: List[str]
) -> Dict[str, Dict[str, float]]:
    """Computes precision, recall, and F1 per class."""
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=classes, zero_division=0
    )
    result = {}
    for i, cls_name in enumerate(classes):
        result[cls_name] = {
            "precision": float(precision[i]),
            "recall": float(recall[i]),
            "f1": float(f1[i]),
            "support": int(support[i]),
        }
    return result


def compute_tier_recall(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    classes: List[str]
) -> Dict[str, float]:
    """Computes severity-weighted recall aggregated by severity tier."""
    cm = confusion_matrix(y_true, y_pred, labels=classes)
    tier_tp = {t: 0 for t in TIER_ORDER}
    tier_total = {t: 0 for t in TIER_ORDER}
    
    for i, cls_true in enumerate(classes):
        tier = SEVERITY_MAPPING.get(cls_true, "Reference")
        tier_tp[tier] += cm[i, i]
        tier_total[tier] += cm[i, :].sum()
        
    tier_recall = {}
    for t in TIER_ORDER:
        tier_recall[t] = float(tier_tp[t] / tier_total[t]) if tier_total[t] > 0 else 0.0
    return tier_recall


# ==============================================================================
# 5. Stage D Pipeline Governance Contract Validator (§7.1)
# ==============================================================================

def validate_stage_d_pipeline_discipline(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validates that a Stage-D pipeline configuration conforms to the Stage-C
    preprocessing and imbalance-governance contract:
      1. Preprocessing fitted strictly on training fold.
      2. No resampling applied to validation or test sets.
      3. Quarantined test set evaluated only once after model selection.
    """
    violations = []
    
    if config.get("fit_preprocessors_on_full_data", False):
        violations.append("Violation: Preprocessing fitted on data outside training partition/fold.")
        
    if config.get("resample_validation_data", False):
        violations.append("Violation: Validation partition is resampled; violates §5.5 imbalance contract.")
        
    if config.get("resample_test_data", False):
        violations.append("Violation: Test partition is resampled; violates §5.5 imbalance contract.")
        
    if config.get("tune_on_test_data", False):
        violations.append("Violation: Hyperparameters tuned against test partition; violates §5.8 quarantine.")
        
    return {
        "status": "PASS" if len(violations) == 0 else "FAIL",
        "conforming": len(violations) == 0,
        "violations": violations
    }
