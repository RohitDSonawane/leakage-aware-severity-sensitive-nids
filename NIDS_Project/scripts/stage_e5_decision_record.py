#!/usr/bin/env python3
"""
stage_e5_decision_record.py — Sub-stage E.5: Stage E Decision Record & Dissertation Handoff
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_E_Implementation_Spec.md (§6)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.9)
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage_e_utils import (
    ALL_15_CLASSES,
    TIER_NAMES,
    PRIMARY_CLASS_TO_TIER,
    W_BASELINE,
    get_stage_e_paths,
    get_environment_metadata,
    compute_sha256,
)

N_TEST = 378_112


def run_e5_decision_record(project_root: Path = None) -> dict:
    start_time = time.time()
    paths = get_stage_e_paths(project_root)

    print("=" * 80)
    print("STAGE E.5: STAGE E DECISION RECORD & DISSERTATION HANDOFF")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # -------------------------------------------------------------------
    # 1. Verify all upstream E reports exist
    # -------------------------------------------------------------------
    print("\n[STEP 1/4] Verifying upstream Stage E report artifacts...")
    required_reports = {
        "E.1 JSON":  paths["e1_report_json"],
        "E.2 JSON":  paths["e2_report_json"],
        "E.3 JSON":  paths["e3_report_json"],
        "E.4 JSON":  paths["e4_report_json"],
        "E.1 MD":    paths["e1_report_md"],
        "E.2 MD":    paths["e2_report_md"],
        "E.3 MD":    paths["e3_report_md"],
        "E.4 MD":    paths["e4_report_md"],
    }
    for label, p in required_reports.items():
        if not p.exists():
            raise FileNotFoundError(f"[FATAL] Required upstream report missing: {label} -> {p}")
        print(f"  [OK] {label:12s}: {p}")

    # -------------------------------------------------------------------
    # 2. Compute and record SHA-256 checksums of all artifacts
    # -------------------------------------------------------------------
    print("\n[STEP 2/4] Computing SHA-256 checksums of all sealed artifacts...")
    artifact_checksums = {}
    for label, p in required_reports.items():
        sha = compute_sha256(p)
        artifact_checksums[label] = sha
        print(f"  {label:12s}: {sha[:16]}...")

    # Also checksum the confusion matrix and Stage D Decision Record
    cm_sha = compute_sha256(paths["test_confusion_matrix"])
    d_dr_sha = compute_sha256(paths["stage_d_decision_record"])
    artifact_checksums["test_confusion_matrix"]   = cm_sha
    artifact_checksums["stage_d_decision_record"] = d_dr_sha
    print(f"  {'CM parquet':12s}: {cm_sha[:16]}...")
    print(f"  {'D5 D.Record':12s}: {d_dr_sha[:16]}...")

    # -------------------------------------------------------------------
    # 3. Load all sub-stage outputs to compile the decision record
    # -------------------------------------------------------------------
    print("\n[STEP 3/4] Compiling decision record from all sub-stage outputs...")
    with open(paths["e1_report_json"], "r", encoding="utf-8") as f:
        e1 = json.load(f)
    with open(paths["e2_report_json"], "r", encoding="utf-8") as f:
        e2 = json.load(f)
    with open(paths["e3_report_json"], "r", encoding="utf-8") as f:
        e3 = json.load(f)
    with open(paths["e4_report_json"], "r", encoding="utf-8") as f:
        e4 = json.load(f)

    # Key summary numbers
    crit_recall  = e1["tier_level_metrics"]["Critical"]["recall"]
    high_recall  = e1["tier_level_metrics"]["High"]["recall"]
    mod_recall   = e1["tier_level_metrics"]["Moderate"]["recall"]
    low_recall   = e1["tier_level_metrics"]["Low"]["recall"]
    ref_recall   = e1["tier_level_metrics"]["Reference"]["recall"]
    crit_fnr     = e1["tier_level_metrics"]["Critical"]["fnr_to_benign"]
    high_fnr     = e1["tier_level_metrics"]["High"]["fnr_to_benign"]
    mod_fnr      = e1["tier_level_metrics"]["Moderate"]["fnr_to_benign"]

    total_cost   = e2["total_misclassification_cost"]
    norm_cost    = e2["normalised_cost_per_flow"]
    term1        = e2["cost_formula"]["term1_cross_tier"]
    term2        = e2["cost_formula"]["term2_same_tier_wrong_class"]

    macro_f1     = e3["conventional_stream"]["macro_f1"]
    mcc          = e3["conventional_stream"]["mcc"]
    accuracy     = e3["conventional_stream"]["accuracy"]
    worst_cls    = e3["conventional_stream"]["worst_class_name"]
    worst_cls_r  = e3["conventional_stream"]["worst_class_recall"]
    model_arch   = e3["conventional_stream"]["model_name"]
    feat_config  = e3["conventional_stream"]["feature_config"]
    consistency  = e3["consistency_verdict"]

    stability    = e4["stability_analysis"]["stability_verdict"]
    cost_ratio   = e4["stability_analysis"]["cost_ratio_max_min"]
    sc4_crit_r   = e4["stability_analysis"]["scenario4_crit_recall_alt"]
    sc4_delta    = e4["stability_analysis"]["scenario4_cost_delta"]

    print(f"  Critical Tier Recall : {crit_recall:.4%}")
    print(f"  High     Tier Recall : {high_recall:.4%}")
    print(f"  Moderate Tier Recall : {mod_recall:.4%}")
    print(f"  Low      Tier Recall : {low_recall:.4%}")
    print(f"  Total Misclass. Cost : {total_cost:,.1f}")
    print(f"  Normalised Cost/Flow : {norm_cost:.6f}")
    print(f"  Sensitivity Verdict  : {stability} (max/min ratio: {cost_ratio:.2f}x)")

    # -------------------------------------------------------------------
    # 4. Serialise Stage E Decision Record
    # -------------------------------------------------------------------
    elapsed = time.time() - start_time
    record = {
        "metadata": {
            "stage":               "Stage E — Severity-Aware Assessment & Cost-Matrix Evaluation",
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "status":              "COMPLETED & SEALED",
            "total_elapsed_seconds": round(elapsed, 3),
            "governing_authority": "Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.8-6.9)",
            "environment":         get_environment_metadata(),
        },
        "sub_stages_summary": {
            "E1_tier_recall":       f"COMPLETED & SEALED ({e1['metadata']['elapsed_seconds']:.2f}s)",
            "E2_cost_matrix":       f"COMPLETED & SEALED ({e2['metadata']['elapsed_seconds']:.2f}s)",
            "E3_dual_stream":       f"COMPLETED & SEALED ({e3['metadata']['elapsed_seconds']:.2f}s)",
            "E4_sensitivity":       f"COMPLETED & SEALED ({e4['metadata']['elapsed_seconds']:.2f}s)",
            "E5_decision_record":   "COMPLETED & SEALED",
        },
        "winning_frozen_pipeline": {
            "model_name":      model_arch,
            "feature_config":  feat_config,
            "source":          "Inherited from Stage D Decision Record (unchanged)",
        },
        "taxonomy": {
            "primary_taxonomy": {
                TIER_NAMES[u]: [
                    cls for cls in ALL_15_CLASSES if PRIMARY_CLASS_TO_TIER[cls] == u
                ]
                for u in range(5)
            },
            "note": "Primary taxonomy is the sole basis for E.1/E.2/E.3 results. Scenario 4 (stress-test) is advisory only.",
        },
        "primary_results": {
            "tier_level_recall": {
                "Critical":  round(crit_recall, 6),
                "High":      round(high_recall, 6),
                "Moderate":  round(mod_recall, 6),
                "Low":       round(low_recall, 6),
                "Reference": round(ref_recall, 6),
            },
            "tier_fnr_to_benign": {
                "Critical":  round(crit_fnr, 6),
                "High":      round(high_fnr, 6),
                "Moderate":  round(mod_fnr, 6),
                "Low":       round(e1["tier_level_metrics"]["Low"]["fnr_to_benign"], 6),
            },
            "cost_quantification": {
                "total_misclassification_cost": round(total_cost, 3),
                "normalised_cost_per_flow":     round(norm_cost, 6),
                "term1_cross_tier":             round(term1, 3),
                "term2_same_tier_wrong_class":  round(term2, 3),
                "n_test":                       N_TEST,
            },
        },
        "conventional_stream_summary": {
            "accuracy":             round(accuracy, 6),
            "mcc":                  round(mcc, 6),
            "macro_f1":             round(macro_f1, 6),
            "worst_class":          worst_cls,
            "worst_class_recall":   round(worst_cls_r, 6),
        },
        "consistency_verdict":    consistency,
        "sensitivity_summary": {
            "stability_verdict":          stability,
            "cost_ratio_max_min":         round(cost_ratio, 3),
            "critical_fnr_stable":        e4["stability_analysis"]["critical_fnr_stable"],
            "scenario4_stress_test": {
                "label":                     "SQL Injection promoted from Moderate to Critical",
                "primary_critical_recall":   round(crit_recall, 6),
                "stress_critical_recall":    round(sc4_crit_r, 6),
                "total_cost_delta":          round(sc4_delta, 3),
            },
        },
        "artifact_checksums": artifact_checksums,
        "research_objective_fulfilment": {
            "RO1_Dataset_Integrity":          "SEALED (Stage A)",
            "RO2_Principled_Feature_Selection": "SEALED (Stage B)",
            "RO3_Leakage_Aware_Evaluation":   "SEALED (Stage C & D)",
            "RO4_Severity_Aware_Assessment":  "SEALED (Stage E — this record)",
            "RO5_Integrated_Validation":      "PENDING (Results Chapter — synthesis of all stages)",
        },
        "human_sign_off": {
            "status":              "PENDING HUMAN REVIEW",
            "ready_for_results_chapter": True,
        },
    }

    with open(paths["stage_e_decision_record_json"], "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    print(f"\n  [OUTPUT] Decision Record JSON saved: {paths['stage_e_decision_record_json']}")

    # -------------------------------------------------------------------
    # 5. Markdown decision record
    # -------------------------------------------------------------------
    md = [
        "# Stage E Decision Record — Severity-Aware Assessment & Cost-Matrix Evaluation",
        "",
        "**Pipeline:** ML-based NIDS on CICIDS2017  ",
        f"**Sealed:** {record['metadata']['execution_timestamp']}  ",
        "**Status:** COMPLETED & SEALED — Ready for Results/Discussion Chapter  ",
        "**Governing Authority:** `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6 §6.8–§6.9)  ",
        "",
        "---",
        "",
        "## 1. Sub-stage Execution Summary",
        "",
        "| Sub-stage | Status |",
        "|---|---|",
    ]
    for k, v in record["sub_stages_summary"].items():
        md.append(f"| **{k}** | {v} |")

    md += [
        "",
        "---",
        "",
        "## 2. Winning Frozen Pipeline (Inherited from Stage D)",
        "",
        f"- **Model Architecture:** {model_arch}  ",
        f"- **Feature Subset:** {feat_config}  ",
        "- **Class Weighting:** balanced  ",
        "- **Hyperparameters:** n_estimators=100, max_depth=None, min_samples_split=5  ",
        "",
        "---",
        "",
        "## 3. Primary Results",
        "",
        "### 3.1 Conventional Stream (from Stage D Decision Record)",
        "",
        "| Metric | Value |",
        "|---|:---:|",
        f"| Overall Accuracy | {accuracy:.4%} |",
        f"| Multiclass MCC | {mcc:.4f} |",
        f"| Macro-F1 Score | {macro_f1:.4f} |",
        f"| Worst-Class Recall | {worst_cls_r:.4f} (`{worst_cls}`) |",
        "",
        "### 3.2 Severity-Aware Stream (Stage E computation)",
        "",
        "| Severity Tier | Tier Recall | FNR->BENIGN |",
        "|---|:---:|:---:|",
        f"| **Critical** | {crit_recall:.4%} | {crit_fnr:.4%} |",
        f"| **High** | {high_recall:.4%} | {high_fnr:.4%} |",
        f"| **Moderate** | {mod_recall:.4%} | {mod_fnr:.4%} |",
        f"| **Low** | {low_recall:.4%} | {e1['tier_level_metrics']['Low']['fnr_to_benign']:.4%} |",
        f"| **Reference (BENIGN)** | {ref_recall:.4%} | N/A |",
        "",
        "### 3.3 Cost Quantification (Baseline W_base, Two-Term Formula)",
        "",
        f"| Cost Component | Value |",
        "|---|:---:|",
        f"| Term 1 — Cross-tier W costs | {term1:,.1f} |",
        f"| Term 2 — Same-tier wrong-class (×1) | {term2:,.1f} |",
        f"| **Raw Total Misclassification Cost** | **{total_cost:,.1f}** |",
        f"| Normalised Cost per Test Flow | {norm_cost:.6f} |",
        f"| Test Set Size | {N_TEST:,} |",
        "",
        f"**Conventional-Severity Consistency Verdict: {consistency}**",
        "",
        "---",
        "",
        "## 4. Sensitivity Analysis Summary",
        "",
        "| Scenario | Total Cost | Critical Recall | Note |",
        "|---|:---:|:---:|:---:|",
    ]
    for sc_name, sr in e4["scenario_results"].items():
        note = "[STRESS-TEST]" if sr["is_stress_test"] else ""
        crit_r = sr["tier_recalls"].get("Critical", float("nan"))
        md.append(
            f"| **{sc_name}** | {sr['total_cost']:,.1f} | {crit_r:.4%} | {note} |"
        )
    md += [
        "",
        f"**Stability Verdict:** {stability} (Max/Min cost ratio: {cost_ratio:.2f}x)  ",
        f"**Critical FNR->BENIGN Stability:** {'Stable across primary scenarios' if e4['stability_analysis']['critical_fnr_stable'] else 'Varies'}  ",
        "",
        "---",
        "",
        "## 5. Research Objective Fulfilment",
        "",
        "| Research Objective | Status |",
        "|---|:---:|",
    ]
    for ro, status in record["research_objective_fulfilment"].items():
        md.append(f"| **{ro.replace('_', ' ')}** | {status} |")

    md += [
        "",
        "---",
        "",
        "## 6. Artifact Checksums",
        "",
        "| Artifact | SHA-256 (first 32 chars) |",
        "|---|:---:|",
    ]
    for label, sha in artifact_checksums.items():
        md.append(f"| `{label}` | `{sha[:32]}...` |")

    md += [
        "",
        "---",
        "",
        "> **Stage E is formally COMPLETED & SEALED.**",
        "> The pipeline is ready for the Results and Discussion chapters (RO4, RO5).",
        "",
    ]

    with open(paths["stage_e_decision_record_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"  [OUTPUT] Decision Record MD saved: {paths['stage_e_decision_record_md']}")

    print("\n" + "=" * 80)
    print("STAGE E.5 COMPLETE: STAGE E DECISION RECORD SEALED")
    print("=" * 80)
    print("\n>>> STAGE E IS FULLY COMPLETE AND SEALED <<<")
    print(f"    Critical Tier Recall  : {crit_recall:.4%}")
    print(f"    High Tier Recall      : {high_recall:.4%}")
    print(f"    Moderate Tier Recall  : {mod_recall:.4%}")
    print(f"    Total Misclass. Cost  : {total_cost:,.1f}")
    print(f"    Normalised Cost/Flow  : {norm_cost:.6f}")
    print(f"    Sensitivity           : {stability}")
    print(f"    Consistency Verdict   : {consistency}")
    return record


if __name__ == "__main__":
    run_e5_decision_record()
