#!/usr/bin/env python3
"""
stage_e_utils.py — Shared utilities for Stage E: Severity-Aware Assessment
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_E_Implementation_Spec.md
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.8, §6.9)
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 1. Canonical class order (must match Stage D confusion matrix axes)
# ---------------------------------------------------------------------------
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
    "Web Attack \u2013 Brute Force",
    "Web Attack \u2013 Sql Injection",
    "Web Attack \u2013 XSS",
]

# ---------------------------------------------------------------------------
# 2. Primary locked severity taxonomy (Chapter 6 Table 6.3)
#    Tier indices: 0=Reference, 1=Low, 2=Moderate, 3=High, 4=Critical
# ---------------------------------------------------------------------------
TIER_NAMES: Dict[int, str] = {
    0: "Reference",
    1: "Low",
    2: "Moderate",
    3: "High",
    4: "Critical",
}

PRIMARY_CLASS_TO_TIER: Dict[str, int] = {
    # Reference (0)
    "BENIGN":                        0,
    # Low (1)
    "PortScan":                      1,
    # Moderate (2)
    "FTP-Patator":                   2,
    "SSH-Patator":                   2,
    "Web Attack \u2013 Brute Force": 2,
    "Web Attack \u2013 XSS":         2,
    "Web Attack \u2013 Sql Injection": 2,
    # High (3)
    "Bot":                           3,
    "DDoS":                          3,
    "DoS GoldenEye":                 3,
    "DoS Hulk":                      3,
    "DoS Slowhttptest":              3,
    "DoS slowloris":                 3,
    # Critical (4)
    "Heartbleed":                    4,
    "Infiltration":                  4,
}

# Scenario 4 stress-test: SQL Injection promoted to Critical
SCENARIO4_CLASS_TO_TIER: Dict[str, int] = {
    **PRIMARY_CLASS_TO_TIER,
    "Web Attack \u2013 Sql Injection": 4,   # promoted from Moderate → Critical
}


# ---------------------------------------------------------------------------
# 3. Frozen 5×5 cost matrices for all scenarios
#    Rows = True Tier (0–4), Columns = Predicted Tier (0–4)
#    Diagonal = 0; same-tier wrong-class handled separately by two-term formula
# ---------------------------------------------------------------------------
#   Tier order: Ref=0, Low=1, Moderate=2, High=3, Critical=4
W_BASELINE = np.array([
    [ 0,  1,  2,  3,  4],   # True: Reference
    [ 3,  0,  2,  2,  3],   # True: Low
    [ 6,  3,  0,  2,  3],   # True: Moderate
    [12,  8,  4,  0,  3],   # True: High
    [24, 16, 12,  6,  0],   # True: Critical
], dtype=float)

W_SCENARIO1_REDUCED_FN = np.array([
    [ 0,  1,  2,  3,  4],   # True: Reference  (unchanged)
    [ 2,  0,  1,  1,  2],   # True: Low         (FN reduced)
    [ 3,  2,  0,  1,  2],   # True: Moderate    (FN reduced)
    [ 6,  4,  2,  0,  2],   # True: High        (FN reduced)
    [12,  8,  6,  3,  0],   # True: Critical    (FN reduced)
], dtype=float)

W_SCENARIO2_ELEVATED_FN = np.array([
    [ 0,  1,  2,  3,  4],   # True: Reference  (unchanged)
    [ 4,  0,  3,  3,  4],   # True: Low         (FN elevated)
    [12,  6,  0,  3,  4],   # True: Moderate    (FN elevated)
    [24, 16,  8,  0,  4],   # True: High        (FN elevated)
    [48, 32, 24, 12,  0],   # True: Critical    (FN elevated)
], dtype=float)

W_SCENARIO3_HIGH_FP = np.array([
    [ 0,  4,  8, 12, 16],   # True: Reference  (FP × 4)
    [ 3,  0,  2,  2,  3],   # True: Low         (unchanged)
    [ 6,  3,  0,  2,  3],   # True: Moderate    (unchanged)
    [12,  8,  4,  0,  3],   # True: High        (unchanged)
    [24, 16, 12,  6,  0],   # True: Critical    (unchanged)
], dtype=float)

# Scenario 4 uses W_BASELINE but the tier mapping changes (see SCENARIO4_CLASS_TO_TIER)
W_SCENARIO4_ALT_TAXONOMY = W_BASELINE.copy()

SCENARIO_MATRICES: Dict[str, np.ndarray] = {
    "Baseline":               W_BASELINE,
    "Reduced_FN_Penalty":     W_SCENARIO1_REDUCED_FN,
    "Elevated_FN_Penalty":    W_SCENARIO2_ELEVATED_FN,
    "High_FP_Alert_Fatigue":  W_SCENARIO3_HIGH_FP,
    "Alt_Taxonomy_SQLi_Crit": W_SCENARIO4_ALT_TAXONOMY,   # different tau, same W
}

SCENARIO_DESCRIPTIONS: Dict[str, str] = {
    "Baseline":               "Frozen baseline ordinal matrix (primary result).",
    "Reduced_FN_Penalty":     "Secondary controls mitigate missed intrusions; reduced FN penalties.",
    "Elevated_FN_Penalty":    "High-assurance/regulated environment; substantially elevated FN penalties.",
    "High_FP_Alert_Fatigue":  "Resource-constrained SOC; FP penalty ×4 to model analyst alert fatigue.",
    "Alt_Taxonomy_SQLi_Crit": "[STRESS-TEST ONLY] Web Attack – Sql Injection promoted from Moderate to Critical tier. Primary taxonomy unchanged.",
}

SCENARIO_TAU_OVERRIDES: Dict[str, Optional[Dict[str, int]]] = {
    "Baseline":               None,
    "Reduced_FN_Penalty":     None,
    "Elevated_FN_Penalty":    None,
    "High_FP_Alert_Fatigue":  None,
    "Alt_Taxonomy_SQLi_Crit": SCENARIO4_CLASS_TO_TIER,
}


# ---------------------------------------------------------------------------
# 4. Path resolution
# ---------------------------------------------------------------------------
def get_stage_e_paths(project_root: Optional[Path] = None) -> Dict[str, Path]:
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent
    stage_d_dir = project_root / "data" / "stage_d"
    stage_e_dir = project_root / "data" / "stage_e"
    stage_e_dir.mkdir(parents=True, exist_ok=True)
    return {
        "project_root":               project_root,
        "stage_d_dir":                stage_d_dir,
        "stage_e_dir":                stage_e_dir,
        # Stage D inputs
        "test_confusion_matrix":      stage_d_dir / "test_confusion_matrix.parquet",
        "stage_d_decision_record":    stage_d_dir / "stage_d_decision_record.json",
        "frozen_model_spec":          stage_d_dir / "frozen_model_spec.json",
        # Stage E outputs
        "tier_cm_parquet":            stage_e_dir / "tier_level_confusion_matrix.parquet",
        "baseline_cost_parquet":      stage_e_dir / "baseline_cost_matrix.parquet",
        "e1_report_json":             stage_e_dir / "E1_tier_recall_report.json",
        "e1_report_md":               stage_e_dir / "E1_tier_recall_report.md",
        "e2_report_json":             stage_e_dir / "E2_cost_matrix_report.json",
        "e2_report_md":               stage_e_dir / "E2_cost_matrix_report.md",
        "e3_report_json":             stage_e_dir / "E3_dual_stream_report.json",
        "e3_report_md":               stage_e_dir / "E3_dual_stream_report.md",
        "e4_report_json":             stage_e_dir / "E4_sensitivity_report.json",
        "e4_report_md":               stage_e_dir / "E4_sensitivity_report.md",
        "stage_e_decision_record_json": stage_e_dir / "stage_e_decision_record.json",
        "stage_e_decision_record_md":   stage_e_dir / "stage_e_decision_record.md",
    }


# ---------------------------------------------------------------------------
# 5. SHA-256 checksum helper
# ---------------------------------------------------------------------------
def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# 6. Confusion matrix loader with audit checksum verification
# ---------------------------------------------------------------------------
def load_and_verify_confusion_matrix(paths: Dict[str, Path]) -> pd.DataFrame:
    """
    Loads the 15×15 test confusion matrix and verifies that
    (a) the file exists, (b) classes match ALL_15_CLASSES exactly,
    (c) all counts are non-negative integers, and (d) total count = 378,112.
    SHA-256 verification against Stage D Decision Record is performed if
    the record contains a checksum field; absence of the field is logged
    but does not halt execution (Stage D scripts did not record checksums).
    """
    cm_path = paths["test_confusion_matrix"]
    if not cm_path.exists():
        raise FileNotFoundError(f"[FATAL] Confusion matrix not found: {cm_path}")

    df = pd.read_parquet(cm_path)

    # Normalise column / index names (em-dash encoding tolerance)
    def normalise(s: str) -> str:
        return s.replace("\u2013", "\u2013").strip()

    idx = [normalise(c) for c in df.index.tolist()]
    cols = [normalise(c) for c in df.columns.tolist()]
    df.index = idx
    df.columns = cols

    expected = [normalise(c) for c in ALL_15_CLASSES]
    if idx != expected:
        raise ValueError(f"[FATAL] Row labels mismatch.\n  Expected: {expected}\n  Got: {idx}")
    if cols != expected:
        raise ValueError(f"[FATAL] Column labels mismatch.\n  Expected: {expected}\n  Got: {cols}")

    C = df.values.astype(int)
    if (C < 0).any():
        raise ValueError("[FATAL] Confusion matrix contains negative counts.")

    total = int(C.sum())
    if total != 378_112:
        raise ValueError(f"[FATAL] Confusion matrix total = {total:,}, expected 378,112.")

    print(f"  [AUDIT] Confusion matrix loaded: {df.shape}, total flows = {total:,}  [OK]")

    # Optional SHA-256 check against Stage D Decision Record
    sha = compute_sha256(cm_path)
    dr_path = paths["stage_d_decision_record"]
    if dr_path.exists():
        with open(dr_path, "r", encoding="utf-8") as f:
            dr = json.load(f)
        recorded_sha = dr.get("test_confusion_matrix_sha256")
        if recorded_sha:
            if sha != recorded_sha:
                raise ValueError(
                    f"[FATAL] SHA-256 checksum mismatch for confusion matrix!\n"
                    f"  Recorded : {recorded_sha}\n"
                    f"  Computed : {sha}"
                )
            print(f"  [AUDIT] SHA-256 checksum verified  [OK]")
        else:
            print(f"  [AUDIT] No SHA-256 recorded in Stage D Decision Record — skipping checksum comparison.")
            print(f"  [AUDIT] Current SHA-256: {sha}")
    return df


# ---------------------------------------------------------------------------
# 7. Build tier index arrays from class-to-tier mapping
# ---------------------------------------------------------------------------
def build_tier_index_array(class_to_tier: Dict[str, int]) -> np.ndarray:
    """Returns a 1-D array of tier indices in ALL_15_CLASSES order."""
    return np.array([class_to_tier[c] for c in ALL_15_CLASSES], dtype=int)


# ---------------------------------------------------------------------------
# 8. Aggregate 15×15 C into 5×5 tier confusion matrix
# ---------------------------------------------------------------------------
def aggregate_to_tier_matrix(
    C: np.ndarray, tau: np.ndarray
) -> np.ndarray:
    """
    C     : (15, 15) int array
    tau   : (15,) int array mapping class index → tier index
    Returns (5, 5) int array C_tier where C_tier[u, v] = sum of C[i,j]
    for all i with tau[i]=u and all j with tau[j]=v.
    """
    C_tier = np.zeros((5, 5), dtype=int)
    for i in range(15):
        for j in range(15):
            C_tier[tau[i], tau[j]] += C[i, j]
    return C_tier


# ---------------------------------------------------------------------------
# 9. Two-term cost formula (unambiguous; spec §3)
# ---------------------------------------------------------------------------
def compute_total_cost(
    C: np.ndarray,
    W: np.ndarray,
    tau: np.ndarray,
) -> Tuple[float, float, Dict[int, float]]:
    """
    Implements the frozen two-term cost formula from Stage E spec §3:

      C_total = Term1 + Term2

    Term1: sum over all (i,j) of  C[i,j] * W[tau[i], tau[j]]
           (because W diagonal = 0, correct classifications and same-tier
            misclassifications contribute 0 here)

    Term2: sum over all (i≠j, tau[i]==tau[j]) of C[i,j] * 1
           (same-tier but wrong-class cost = 1 each)

    Returns
    -------
    total_cost       : float  (C_total)
    normalised_cost  : float  (C_total / 378_112)
    per_tier_cost    : dict   {tier_u: cost contribution from flows with true tier u}
    """
    N_TEST = 378_112

    term1 = 0.0
    term2 = 0.0
    per_tier: Dict[int, float] = {u: 0.0 for u in range(5)}

    for i in range(15):
        for j in range(15):
            count = float(C[i, j])
            if count == 0:
                continue
            ti, tj = int(tau[i]), int(tau[j])
            # Term 1: cross-tier W lookup (diagonal of W is 0)
            w_val = W[ti, tj]
            cost_ij = count * w_val
            # Term 2: same-tier but different class → add 1 per flow
            if i != j and ti == tj:
                cost_ij += count * 1.0
            term1 += count * w_val
            if i != j and ti == tj:
                term2 += count * 1.0
            per_tier[ti] = per_tier.get(ti, 0.0) + cost_ij

    total_cost = term1 + term2
    normalised = total_cost / N_TEST
    return total_cost, normalised, per_tier


# ---------------------------------------------------------------------------
# 10. Environment metadata
# ---------------------------------------------------------------------------
def get_environment_metadata() -> Dict[str, str]:
    import platform
    import sys
    return {
        "python_version": sys.version,
        "platform":       platform.platform(),
        "numpy_version":  np.__version__,
        "pandas_version": pd.__version__,
        "timestamp":      time.strftime("%Y-%m-%d %H:%M:%S"),
    }
