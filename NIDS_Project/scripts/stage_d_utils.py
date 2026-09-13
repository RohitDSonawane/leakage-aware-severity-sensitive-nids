#!/usr/bin/env python3
"""
stage_d_utils.py - Shared Utilities for Stage D (Model Development & Comparative Evaluation)
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_D_Implementation_Spec.md
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6, Stage D & Stage E boundaries)
- Documents/07_Evaluation_Protocol.md (Chapter 5, CV fold & partition constraints)
"""

import os
import sys
import json
import time
import hashlib
import platform
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional

import numpy as np
import pandas as pd
from sklearn.preprocessing import RobustScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    f1_score,
    matthews_corrcoef,
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    roc_auc_score,
)

# Force stdout to UTF-8 for cross-platform safety (Windows cp1252 / Linux utf-8)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ==============================================================================
# 1. Canonical Constants & Taxonomies
# ==============================================================================

ALL_15_CLASSES: List[str] = [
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

TIER_ORDER: List[str] = ["Critical", "High", "Moderate", "Low", "Reference"]

CANDIDATE_MODEL_NAMES: List[str] = [
    "Decision_Tree",
    "Random_Forest",
    "Logistic_Regression",
]


# ==============================================================================
# 2. Path Resolution & Directory Management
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


def get_stage_d_paths(project_root: Optional[Path] = None) -> Dict[str, Path]:
    """
    Returns dictionary of canonical paths for Stage D inputs, intermediates, and outputs.
    Ensures stage_d output and models directories exist.
    """
    root = project_root or resolve_project_root()
    paths = {
        "project_root": root,
        # Inputs inherited from Stage A, B, C
        "cleaned_data": root / "data" / "cleaned" / "cleaned_dataset.parquet",
        "partition_manifest": root / "data" / "stage_b" / "partitions" / "partition_manifest.parquet",
        "cv_fold_manifest": root / "data" / "stage_b" / "partitions" / "cv_fold_manifest.parquet",
        "stage_d_handoff_contract": root / "data" / "stage_c" / "stage_d_handoff_contract.json",
        "sha256_checksums_c": root / "data" / "stage_c" / "sha256_checksums.txt",
        # Stage D Workspace
        "stage_d_dir": root / "data" / "stage_d",
        "models_dir": root / "data" / "stage_d" / "models",
        # Sub-stage D.1 Artifacts
        "d1_report_json": root / "data" / "stage_d" / "D1_pipeline_setup_report.json",
        "d1_report_md": root / "data" / "stage_d" / "D1_pipeline_setup_report.md",
        # Sub-stage D.2 Artifacts
        "tier1_fold_metrics": root / "data" / "stage_d" / "tier1_fold_metrics.parquet",
        "d2_report_json": root / "data" / "stage_d" / "D2_tier1_benchmark_report.json",
        "d2_report_md": root / "data" / "stage_d" / "D2_tier1_benchmark_report.md",
        # Sub-stage D.3 Artifacts
        "imbalance_summary": root / "data" / "stage_d" / "imbalance_comparison_summary.parquet",
        "d3_report_json": root / "data" / "stage_d" / "D3_imbalance_benchmark_report.json",
        "d3_report_md": root / "data" / "stage_d" / "D3_imbalance_benchmark_report.md",
        # Sub-stage D.4 Artifacts
        "frozen_model_spec": root / "data" / "stage_d" / "frozen_model_spec.json",
        "d4_report_json": root / "data" / "stage_d" / "D4_tuning_and_selection_report.json",
        "d4_report_md": root / "data" / "stage_d" / "D4_tuning_and_selection_report.md",
        # Sub-stage D.5 Artifacts
        "final_frozen_pipeline": root / "data" / "stage_d" / "models" / "final_frozen_pipeline.joblib",
        "test_confusion_matrix": root / "data" / "stage_d" / "test_confusion_matrix.parquet",
        "d5_report_json": root / "data" / "stage_d" / "D5_test_evaluation_report.json",
        "d5_report_md": root / "data" / "stage_d" / "D5_test_evaluation_report.md",
        "stage_d_decision_record_json": root / "data" / "stage_d" / "stage_d_decision_record.json",
        "stage_d_decision_record_md": root / "data" / "stage_d" / "stage_d_decision_record.md",
        "logs_dir": root / "logs",
    }
    paths["stage_d_dir"].mkdir(parents=True, exist_ok=True)
    paths["models_dir"].mkdir(parents=True, exist_ok=True)
    paths["logs_dir"].mkdir(parents=True, exist_ok=True)
    return paths


# ==============================================================================
# 3. Environment Metadata & Cryptography
# ==============================================================================

def compute_sha256(filepath: Path, chunk_size: int = 65536) -> str:
    """Computes standard SHA-256 hash of a file."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_environment_metadata() -> Dict[str, Any]:
    """Captures runtime environment, hardware threads, and package versions."""
    import sklearn
    return {
        "os_name": os.name,
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "python_version": sys.version,
        "python_executable": sys.executable,
        "packages": {
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        }
    }


# ==============================================================================
# 4. Feature Configurations Ingestion
# ==============================================================================

def load_handoff_feature_configurations(handoff_path: Path) -> Dict[str, Dict[str, Any]]:
    """
    Ingests and parses the 7 sealed feature configurations from stage_d_handoff_contract.json.
    Returns dictionary keyed by configuration_id with features list, budget k, and method.
    """
    if not handoff_path.exists():
        raise FileNotFoundError(f"Stage D handoff contract missing: {handoff_path}")
    with open(handoff_path, "r", encoding="utf-8") as f:
        contract = json.load(f)
    
    configs = {}
    for cfg in contract["feature_configurations"]:
        cid = cfg["configuration_id"]
        features = cfg.get("feature_names", cfg.get("features", []))
        configs[cid] = {
            "configuration_id": cid,
            "method": cfg["method"],
            "budget_k": cfg["budget_k"],
            "features": features,
            "feature_count": len(features),
            "provenance_stage_b_macro_f1": cfg.get("stage_b_reference_score", cfg.get("provenance_stage_b_macro_f1")),
        }
    return configs


# ==============================================================================
# 5. Data Provider & Model-Specific Preprocessing (Directive 2 Compliant)
# ==============================================================================

def load_fold_manifests(
    partition_manifest_path: Path,
    cv_fold_manifest_path: Path
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Loads partition and CV fold manifests."""
    part_df = pd.read_parquet(partition_manifest_path, columns=["row_id", "group_id", "Label", "partition"])
    cv_df = pd.read_parquet(cv_fold_manifest_path, columns=["row_id", "cv_fold"])
    return part_df, cv_df


def prepare_fold_arrays(
    cleaned_df: pd.DataFrame,
    train_row_ids: np.ndarray,
    val_row_ids: np.ndarray,
    feature_names: List[str],
    scale_features: bool = False
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Optional[RobustScaler]]:
    """
    Extracts fold arrays and applies model-specific preprocessing strictly inside the training fold.
    - Logistic Regression (scale_features=True): RobustScaler fitted ONLY on training portion.
    - Decision Tree / Random Forest (scale_features=False): Raw features passed through unscaled.
    """
    # Filter features and label using row index position
    train_subset = cleaned_df.iloc[train_row_ids]
    val_subset = cleaned_df.iloc[val_row_ids]

    X_train = train_subset[feature_names].to_numpy(dtype=np.float32, copy=True)
    y_train = train_subset["Label"].to_numpy(copy=True)

    X_val = val_subset[feature_names].to_numpy(dtype=np.float32, copy=True)
    y_val = val_subset["Label"].to_numpy(copy=True)

    scaler = None
    if scale_features:
        # Fit strictly on training fold only (Directive 2)
        scaler = RobustScaler(copy=False)
        X_train = scaler.fit_transform(X_train)
        X_val = scaler.transform(X_val)

    return X_train, y_train, X_val, y_val, scaler


# ==============================================================================
# 6. Model Factory & Baseline Parameter Provider
# ==============================================================================

def build_model(
    model_name: str,
    class_weight: Optional[str] = None,
    custom_params: Optional[Dict[str, Any]] = None,
    random_state: int = 42
) -> Any:
    """
    Constructs a candidate model instance using implementation-selected baseline parameters
    or custom tuned parameters.
    """
    params = custom_params.copy() if custom_params else {}

    if model_name == "Decision_Tree":
        base_params = {
            "criterion": "gini",
            "max_depth": None,
            "min_samples_split": 2,
            "min_samples_leaf": 1,
            "random_state": random_state,
            "class_weight": class_weight,
        }
        base_params.update(params)
        return DecisionTreeClassifier(**base_params)

    elif model_name == "Random_Forest":
        base_params = {
            "n_estimators": 100,
            "criterion": "gini",
            "max_depth": None,
            "min_samples_split": 2,
            "min_samples_leaf": 1,
            "max_features": "sqrt",
            "n_jobs": -1,
            "random_state": random_state,
            "class_weight": class_weight,
        }
        base_params.update(params)
        return RandomForestClassifier(**base_params)

    elif model_name == "Logistic_Regression":
        base_params = {
            "solver": "lbfgs",
            "C": 1.0,
            "max_iter": 1000,
            "random_state": random_state,
            "class_weight": class_weight,
        }
        base_params.update(params)
        return LogisticRegression(**base_params)

    else:
        raise ValueError(f"Unknown candidate model: {model_name}. Allowed: {CANDIDATE_MODEL_NAMES}")


# ==============================================================================
# 7. Comprehensive Multiclass Evaluation Metric Engine
# ==============================================================================

def compute_multiclass_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: Optional[np.ndarray] = None,
    class_labels: List[str] = ALL_15_CLASSES
) -> Dict[str, Any]:
    """
    Computes all required Stage D conventional evaluation metrics across the 15 classes:
      - Macro-F1 (unweighted arithmetic mean)
      - Multiclass MCC (Gorodkin formula via full confusion matrix)
      - Worst-class recall (arithmetic minimum across 15 classes)
      - Overall Accuracy (for literature comparability)
      - Macro-Precision & Macro-Recall
      - Per-class breakdown: precision, recall, f1, support
      - 15x15 Integer Confusion Matrix
      - Macro-averaged One-vs-Rest ROC-AUC (if probabilities provided)
    """
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, labels=class_labels, average="macro", zero_division=0))
    mcc = float(matthews_corrcoef(y_true, y_pred))

    # Per-class precision, recall, f1, support
    prec, rec, f1, supp = precision_recall_fscore_support(
        y_true, y_pred, labels=class_labels, zero_division=0
    )

    per_class = {}
    for i, cname in enumerate(class_labels):
        per_class[cname] = {
            "precision": float(prec[i]),
            "recall": float(rec[i]),
            "f1": float(f1[i]),
            "support": int(supp[i]),
        }

    macro_prec = float(np.mean(prec))
    macro_rec = float(np.mean(rec))
    worst_class_rec = float(np.min(rec))
    worst_class_name = class_labels[int(np.argmin(rec))]

    # Full 15x15 Integer Confusion Matrix
    cm = confusion_matrix(y_true, y_pred, labels=class_labels).tolist()

    # Optional One-vs-Rest ROC-AUC
    roc_auc_ovr = None
    if y_prob is not None:
        try:
            roc_auc_ovr = float(
                roc_auc_score(
                    y_true,
                    y_prob,
                    labels=class_labels,
                    multi_class="ovr",
                    average="macro"
                )
            )
        except Exception:
            roc_auc_ovr = None

    return {
        "macro_f1": macro_f1,
        "mcc": mcc,
        "worst_class_recall": worst_class_rec,
        "worst_class_name": worst_class_name,
        "accuracy": acc,
        "macro_precision": macro_prec,
        "macro_recall": macro_rec,
        "roc_auc_ovr": roc_auc_ovr,
        "per_class": per_class,
        "confusion_matrix": cm,
    }
