#!/usr/bin/env python3
"""
stage_c4_boundary_governance.py - Sub-stage C.4: Preprocessing & Imbalance Boundary Governance
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Stage_C_Implementation_Spec.md (§7 Sub-stage C.4)
- 07_Evaluation_Protocol.md (§5.5 Class Imbalance Handling Within Evaluation Protocol)
"""

import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List

# Force UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Add scripts directory to path
script_dir = Path(__file__).resolve().parent
if str(script_dir) not in sys.path:
    sys.path.insert(0, str(script_dir))

from stage_c_utils import (
    resolve_project_root,
    get_stage_c_paths,
    validate_stage_d_pipeline_discipline,
)


def run_c4_boundary_governance() -> Dict[str, Any]:
    print("=" * 80)
    print("STAGE C.4: PREPROCESSING & IMBALANCE BOUNDARY GOVERNANCE")
    print("=" * 80)
    start_time = time.time()

    paths = get_stage_c_paths()
    print(f"[INFO] Project Root: {paths['project_root']}")

    # --------------------------------------------------------------------------
    # 1. Formalize Binding Rules & Governance Directives
    # --------------------------------------------------------------------------
    print("\n[STEP 1/3] Formalizing Stage-D pipeline governance contracts (§5.5)...")

    governance_directives = [
        {
            "directive_id": "GOV-PREPROC-01",
            "title": "Strict Within-Fold Preprocessor Fitting",
            "rule": (
                "Any stateful feature transformations (including StandardScaler, MinMaxScaler, RobustScaler, "
                "or QuantileTransformer) must be fitted exclusively on the training fold (or training partition). "
                "The fitted parameters (mean, standard deviation, scale, min, max) must be frozen and used to transform "
                "the validation and test partitions. Re-fitting preprocessors on validation/test data is strictly prohibited."
            ),
            "leakage_risk_mitigated": "Information leakage from unseen test/validation feature distributions into training."
        },
        {
            "directive_id": "GOV-IMBALANCE-02",
            "title": "Strict Within-Fold Imbalance Mitigation",
            "rule": (
                "Class-imbalance mitigation techniques (e.g., SMOTE, Borderline-SMOTE, ADASYN, RandomOverSampler, "
                "or balanced class weighting) must be applied strictly within the training portion of each cross-validation fold. "
                "Under no circumstances may synthetic minority instances or resampled distributions cross fold or partition boundaries."
            ),
            "leakage_risk_mitigated": "Synthetic sample synthesis across partition boundaries, creating near-duplicate leakages."
        },
        {
            "directive_id": "GOV-EVAL-03",
            "title": "Natural Distribution Preservation in Validation and Test Partitions",
            "rule": (
                "Validation and test partitions must retain the exact natural, unskewed, real-world class distribution. "
                "Neither oversampling nor undersampling may be applied to validation or test sets. Performance metrics "
                "must reflect operational reality against extreme imbalance."
            ),
            "leakage_risk_mitigated": "Artificially inflated test-set metrics that do not represent operational NIDS reality."
        },
        {
            "directive_id": "GOV-TEST-04",
            "title": "Quarantined Test Set Single Frozen-Model Evaluation",
            "rule": (
                "The quarantined test partition (378,112 rows) is used exactly once to generate predictions from the final "
                "frozen models selected at the conclusion of Stage D. These frozen predictions are subsequently consumed for "
                "conventional metrics and Stage E severity evaluation. No hyperparameter tuning or model selection may consult the test partition."
            ),
            "leakage_risk_mitigated": "Optimistic bias and test-set overfitting caused by iterative threshold or parameter tuning."
        }
    ]

    for d in governance_directives:
        print(f"  - [{d['directive_id']}] {d['title']}")

    # --------------------------------------------------------------------------
    # 2. Programmatic Contract Validator Test
    # --------------------------------------------------------------------------
    print("\n[STEP 2/3] Verifying Stage D contract validator against compliant and violating configs...")

    compliant_config = {
        "pipeline_name": "Stage_D_Compliant_Pipeline",
        "fit_preprocessors_on_full_data": False,
        "resample_validation_data": False,
        "resample_test_data": False,
        "tune_on_test_data": False
    }

    violating_config = {
        "pipeline_name": "Stage_D_Leaky_Mock_Pipeline",
        "fit_preprocessors_on_full_data": True,
        "resample_validation_data": True,
        "resample_test_data": False,
        "tune_on_test_data": True
    }

    test_pass = validate_stage_d_pipeline_discipline(compliant_config)
    test_fail = validate_stage_d_pipeline_discipline(violating_config)

    print(f"  - Compliant configuration audit result : {test_pass['status']} (Violations: {len(test_pass['violations'])})")
    print(f"  - Violating configuration audit result : {test_fail['status']} (Violations caught: {len(test_fail['violations'])})")

    validator_works = (test_pass["status"] == "PASS" and test_fail["status"] == "FAIL" and len(test_fail["violations"]) == 3)
    if not validator_works:
        print("[CRITICAL FAILURE] Pipeline contract validator did not catch violations properly!")
        sys.exit(1)
    print("  [PASS] Contract validator logic verified and operational.")

    # --------------------------------------------------------------------------
    # 3. Save JSON and Markdown Reports
    # --------------------------------------------------------------------------
    print("\n[STEP 3/3] Generating Sub-stage C.4 governance specification artifacts...")
    elapsed = time.time() - start_time

    c4_result = {
        "metadata": {
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stage": "C.4",
            "status": "COMPLETED & SEALED",
            "elapsed_seconds": round(elapsed, 2),
            "governing_authority": "07_Evaluation_Protocol.md §5.5"
        },
        "governance_directives": governance_directives,
        "validator_verification": {
            "compliant_config_test": test_pass,
            "violating_config_test": test_fail,
            "validator_operational": True
        }
    }

    with open(paths["c4_spec_json"], "w", encoding="utf-8") as f:
        json.dump(c4_result, f, indent=2)
    print(f"  [OUTPUT] JSON spec saved: {paths['c4_spec_json']}")

    # Markdown Report
    md_lines = [
        "# Stage C.4 — Preprocessing & Imbalance Boundary Governance Specification",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {c4_result['metadata']['execution_timestamp']}  ",
        "**Governing Authority:** `Documents/07_Evaluation_Protocol.md` (§5.5, §5.8)  ",
        "",
        "---",
        "",
        "## 1. Executive Summary & Purpose",
        "",
        "Sub-stage C.4 defines the protocol constraints that Stage D implementations must satisfy. Prior literature on CICIDS2017 frequently introduced subtle evaluation leakage by scaling features or synthesizing minority samples (e.g. SMOTE) across the entire dataset prior to cross-validation. This document establishes binding, auditable governance directives ensuring complete leakage isolation during model training and evaluation.",
        "",
        "---",
        "",
        "## 2. Binding Governance Directives for Stage D",
        "",
        "| ID | Directive Title | Binding Rule | Leakage Risk Mitigated |",
        "|---|---|---|---|",
    ]

    for d in governance_directives:
        md_lines.append(
            f"| **{d['directive_id']}** | {d['title']} | {d['rule']} | {d['leakage_risk_mitigated']} |"
        )

    md_lines.extend([
        "",
        "---",
        "",
        "## 3. Implementation Verification & Contract Validator",
        "",
        "Stage C provides a programmatic contract validator function in `scripts/stage_c_utils.py`:",
        "```python",
        "validate_stage_d_pipeline_discipline(config: Dict[str, Any]) -> Dict[str, Any]",
        "```",
        "",
        "### Test Assertions on Mock Pipeline Configurations",
        "- **Compliant Pipeline Test:** Result = `PASS`, 0 violations detected.",
        "- **Leaky Pipeline Test:** Result = `FAIL`, 3 violations detected (preprocessing on full dataset, resampled validation set, tuning on test set).",
        "",
        "All Stage D runner scripts are required to import and demonstrate compliance against this contract validator prior to executing fold training.",
        "",
        "---",
        "",
        "## 4. Conclusion & Handoff",
        "",
        "The preprocessing and imbalance boundary governance protocol is formally sealed.",
        "",
        "**Sub-stage C.4 is formally SEALED. Ready to proceed to Sub-stage C.5.**",
        ""
    ])

    with open(paths["c4_spec_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    print(f"  [OUTPUT] Markdown spec saved: {paths['c4_spec_md']}")

    print("\n" + "=" * 80)
    print("STAGE C.4 COMPLETE: BOUNDARY GOVERNANCE SPECIFICATION SEALED")
    print("=" * 80)
    return c4_result


if __name__ == "__main__":
    run_c4_boundary_governance()
