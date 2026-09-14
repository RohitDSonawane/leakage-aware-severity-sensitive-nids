#!/usr/bin/env python3
"""
stage_e4_sensitivity.py — Sub-stage E.4: Sensitivity & Robustness Stress-Testing
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Implmentation_Plan/Stage_E_Implementation_Spec.md (§4)
- Documents/08_ModelDev_SeverityEvaluation.md (Chapter 6 §6.8.5)
"""

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage_e_utils import (
    ALL_15_CLASSES,
    TIER_NAMES,
    PRIMARY_CLASS_TO_TIER,
    SCENARIO4_CLASS_TO_TIER,
    SCENARIO_MATRICES,
    SCENARIO_DESCRIPTIONS,
    SCENARIO_TAU_OVERRIDES,
    get_stage_e_paths,
    get_environment_metadata,
    load_and_verify_confusion_matrix,
    build_tier_index_array,
    compute_total_cost,
    aggregate_to_tier_matrix,
)

N_TEST = 378_112


def run_e4_sensitivity(project_root: Path = None) -> dict:
    start_time = time.time()
    paths = get_stage_e_paths(project_root)

    print("=" * 80)
    print("STAGE E.4: SENSITIVITY & ROBUSTNESS STRESS-TESTING")
    print("=" * 80)
    print(f"[INFO] Project Root: {paths['project_root']}")

    # -------------------------------------------------------------------
    # 1. Load confusion matrix
    # -------------------------------------------------------------------
    print("\n[STEP 1/3] Loading authoritative confusion matrix...")
    df_cm = load_and_verify_confusion_matrix(paths)
    C = df_cm.values.astype(int)
    tau_primary = build_tier_index_array(PRIMARY_CLASS_TO_TIER)

    # -------------------------------------------------------------------
    # 2. Run all 5 scenarios
    # -------------------------------------------------------------------
    print("\n[STEP 2/3] Running all 5 sensitivity scenarios...")
    scenario_results = {}

    for scenario_name, W in SCENARIO_MATRICES.items():
        # Resolve tau
        tau_override = SCENARIO_TAU_OVERRIDES[scenario_name]
        if tau_override is not None:
            tau = build_tier_index_array(tau_override)
        else:
            tau = tau_primary

        total_cost, norm_cost, per_tier_cost = compute_total_cost(C, W, tau)

        # Tier-level recall under this scenario's tau
        C_tier = aggregate_to_tier_matrix(C, tau)
        tier_recalls = {}
        tier_fnr_benign = {}
        for u in range(5):
            row_sum = int(C_tier[u, :].sum())
            tp = int(C_tier[u, u])
            tier_recalls[TIER_NAMES[u]] = round(tp / row_sum, 6) if row_sum > 0 else float("nan")
            if u > 0 and row_sum > 0:
                tier_fnr_benign[TIER_NAMES[u]] = round(C_tier[u, 0] / row_sum, 6)
            else:
                tier_fnr_benign[TIER_NAMES[u]] = 0.0

        is_stress_test = (scenario_name == "Alt_Taxonomy_SQLi_Crit")
        print(f"\n  Scenario: {scenario_name}")
        if is_stress_test:
            print(f"  [STRESS-TEST ONLY — see spec §4, Scenario 4]")
        print(f"  Description: {SCENARIO_DESCRIPTIONS[scenario_name]}")
        print(f"    Total Cost          : {total_cost:>12,.1f}")
        print(f"    Normalised Cost     : {norm_cost:>12.6f}")
        print(f"    Critical Tier Recall: {tier_recalls.get('Critical', float('nan')):.4%}")
        print(f"    High Tier Recall    : {tier_recalls.get('High', float('nan')):.4%}")
        print(f"    Moderate Tier Recall: {tier_recalls.get('Moderate', float('nan')):.4%}")

        scenario_results[scenario_name] = {
            "description":       SCENARIO_DESCRIPTIONS[scenario_name],
            "is_stress_test":    is_stress_test,
            "tau_override":      (tau_override is not None),
            "total_cost":        round(total_cost, 3),
            "normalised_cost":   round(norm_cost, 6),
            "per_tier_cost":     {TIER_NAMES[u]: round(per_tier_cost[u], 3) for u in range(5)},
            "tier_recalls":      tier_recalls,
            "tier_fnr_to_benign": tier_fnr_benign,
        }

    # -------------------------------------------------------------------
    # 3. Rank-ordering stability analysis
    # -------------------------------------------------------------------
    print("\n[STEP 3/3] Computing rank-ordering stability across scenarios...")

    # For primary scenarios (Baseline, S1, S2, S3) determine per-tier cost rank
    primary_scenarios = ["Baseline", "Reduced_FN_Penalty", "Elevated_FN_Penalty", "High_FP_Alert_Fatigue"]
    tier_cost_rank_table = {}
    for u in range(5):
        tier_name = TIER_NAMES[u]
        costs = [(sc, scenario_results[sc]["per_tier_cost"][tier_name]) for sc in primary_scenarios]
        costs.sort(key=lambda x: -x[1])
        tier_cost_rank_table[tier_name] = costs

    # Total cost ordering across all primary scenarios
    total_costs_ranked = sorted(
        [(sc, scenario_results[sc]["total_cost"]) for sc in primary_scenarios],
        key=lambda x: x[1]
    )
    print("  Total cost rank (lowest to highest) across primary scenarios:")
    for rank_i, (sc, tc) in enumerate(total_costs_ranked):
        print(f"    #{rank_i+1}: {sc:30s} — {tc:>12,.1f}")

    # Critical tier FNR consistency
    critical_fnrs = {sc: scenario_results[sc]["tier_fnr_to_benign"].get("Critical", 0.0) for sc in primary_scenarios}
    all_critical_fnrs_equal = len(set(critical_fnrs.values())) == 1
    print(f"\n  Critical FNR->BENIGN consistency across primary scenarios: "
          f"{'STABLE (identical)' if all_critical_fnrs_equal else 'VARIES'}")
    for sc, fnr in critical_fnrs.items():
        print(f"    {sc:30s}: {fnr:.4%}")

    # Scenario 4 stress-test delta analysis
    sc4 = scenario_results["Alt_Taxonomy_SQLi_Crit"]
    baseline = scenario_results["Baseline"]
    cost_delta = sc4["total_cost"] - baseline["total_cost"]
    crit_recall_base = baseline["tier_recalls"]["Critical"]
    crit_recall_s4   = sc4["tier_recalls"].get("Critical", float("nan"))
    print(f"\n  Scenario 4 [STRESS-TEST] Alt Taxonomy (SQL Injection -> Critical):")
    print(f"    Baseline Critical Recall : {crit_recall_base:.4%} (Heartbleed + Infiltration only)")
    print(f"    Stress-Test Crit Recall  : {crit_recall_s4:.4%}  (+ SQL Injection promoted to Critical)")
    print(f"    Total Cost Delta         : {cost_delta:+,.1f}")
    print(f"    Interpretation: Promoting SQL Injection (100% recall) to Critical tier "
          f"raises Critical-tier recall from {crit_recall_base:.1%} to {crit_recall_s4:.1%}.")

    # Stability verdict
    cost_ratio_max_min = total_costs_ranked[-1][1] / total_costs_ranked[0][1] if total_costs_ranked[0][1] > 0 else float("nan")
    stability_verdict = (
        "ROBUST" if cost_ratio_max_min <= 3.0
        else "MODERATE SENSITIVITY" if cost_ratio_max_min <= 10.0
        else "HIGH SENSITIVITY"
    )
    print(f"\n  Max/Min Total Cost Ratio across primary scenarios: {cost_ratio_max_min:.2f}x")
    print(f"  Overall Rank-Ordering Stability Verdict: {stability_verdict}")

    # -------------------------------------------------------------------
    # 4. Serialise
    # -------------------------------------------------------------------
    elapsed = time.time() - start_time
    report = {
        "metadata": {
            "stage":               "E.4",
            "execution_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "status":              "COMPLETED & SEALED",
            "elapsed_seconds":     round(elapsed, 3),
            "environment":         get_environment_metadata(),
        },
        "scenario_results":      scenario_results,
        "stability_analysis": {
            "total_cost_ranking":         [(sc, tc) for sc, tc in total_costs_ranked],
            "cost_ratio_max_min":         round(cost_ratio_max_min, 3),
            "stability_verdict":          stability_verdict,
            "critical_fnr_stable":        all_critical_fnrs_equal,
            "scenario4_cost_delta":       round(cost_delta, 3),
            "scenario4_crit_recall_base": round(crit_recall_base, 6),
            "scenario4_crit_recall_alt":  round(crit_recall_s4, 6),
        },
    }

    with open(paths["e4_report_json"], "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\n  [OUTPUT] JSON report saved: {paths['e4_report_json']}")

    # Markdown
    md = [
        "# Sub-stage E.4 Report — Sensitivity & Robustness Stress-Testing",
        "",
        "**Status:** COMPLETED & SEALED  ",
        f"**Execution Timestamp:** {report['metadata']['execution_timestamp']}  ",
        f"**Runtime:** {elapsed:.2f}s  ",
        "**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§4)  ",
        "",
        "---",
        "",
        "## 1. Scenario Cost Summary",
        "",
        "Same-tier wrong-class cost = 1 (invariant across all scenarios). Only the cross-tier W matrix and/or tier mapping changes.",
        "",
        "| Scenario | Total Cost | Norm. Cost/Flow | Critical Recall | High Recall | Note |",
        "|---|:---:|:---:|:---:|:---:|:---:|",
    ]
    for sc_name, sr in scenario_results.items():
        note = "[STRESS-TEST]" if sr["is_stress_test"] else ""
        crit_r = sr["tier_recalls"].get("Critical", float("nan"))
        high_r = sr["tier_recalls"].get("High", float("nan"))
        md.append(
            f"| **{sc_name}** | {sr['total_cost']:,.1f} | {sr['normalised_cost']:.6f} | "
            f"{crit_r:.4%} | {high_r:.4%} | {note} |"
        )

    md += [
        "",
        "---",
        "",
        "## 2. Total Cost Rank-Ordering (Primary Scenarios Only)",
        "",
        "| Rank | Scenario | Total Cost |",
        "|:---:|---|:---:|",
    ]
    for rank_i, (sc, tc) in enumerate(total_costs_ranked):
        md.append(f"| {rank_i+1} | **{sc}** | {tc:,.1f} |")

    md += [
        "",
        f"**Max/Min Total Cost Ratio:** {cost_ratio_max_min:.2f}x  ",
        f"**Stability Verdict:** **{stability_verdict}**  ",
        "",
        "---",
        "",
        "## 3. Critical Tier FNR->BENIGN Across Primary Scenarios",
        "",
        "| Scenario | Critical FNR->BENIGN |",
        "|---|:---:|",
    ]
    for sc in primary_scenarios:
        fnr = scenario_results[sc]["tier_fnr_to_benign"].get("Critical", 0.0)
        md.append(f"| **{sc}** | {fnr:.4%} |")

    stab_text = "identical across all primary scenarios" if all_critical_fnrs_equal else "varies across scenarios"
    md += [
        "",
        f"Critical FNR->BENIGN is **{stab_text}** (Critical-tier errors are determined by the confusion matrix, not by W).",
        "",
        "---",
        "",
        "## 4. Scenario 4 — Alternative Taxonomy Stress-Test",
        "",
        "> **Note:** This is a stress-test only. The primary taxonomy (SQL Injection = Moderate) is unchanged for all primary results.",
        "",
        f"| Metric | Baseline (Primary Taxonomy) | Stress-Test (SQL Injection -> Critical) |",
        "|---|:---:|:---:|",
        f"| Critical Tier Recall | {crit_recall_base:.4%} | {crit_recall_s4:.4%} |",
        f"| Total Cost | {baseline['total_cost']:,.1f} | {sc4['total_cost']:,.1f} |",
        f"| Total Cost Delta | — | {cost_delta:+,.1f} |",
        "",
        "**Interpretation:** Promoting Web Attack – Sql Injection (100% recall, 3 test flows) from Moderate to Critical "
        f"raises Critical-tier recall from {crit_recall_base:.1%} to {crit_recall_s4:.1%}, "
        "confirming the model's detection of this class is robust regardless of tier assignment.",
        "",
        "---",
        "",
        "**Sub-stage E.4 is formally COMPLETED.**",
        "",
    ]

    with open(paths["e4_report_md"], "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"  [OUTPUT] Markdown report saved: {paths['e4_report_md']}")

    print("\n" + "=" * 80)
    print("STAGE E.4 COMPLETE: SENSITIVITY ANALYSIS SEALED")
    print("=" * 80)
    return report


if __name__ == "__main__":
    run_e4_sensitivity()
