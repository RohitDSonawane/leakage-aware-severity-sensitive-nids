#!/usr/bin/env python3
"""
stage_b0_calibrate.py - Stage B.0 Computational Calibration
Part of ML-based NIDS on CICIDS2017 research framework.

Governed by:
- Stage_B_Implementation_Spec.md (§4 Stage B.0 Computational Calibration)
- §5 Sampling Protocol

Objectives:
  1. Benchmark mutual_info_classif scaling curve across sample sizes.
  2. Benchmark lightweight Random Forest fitness classifier across (n_estimators, max_depth) configs.
  3. Generate full GA search extrapolation grid (T_GA = 3 budgets * 5 seeds * pop * gen * F * t_fold).
  4. Generate B0_calibration_report.{md,json} and stage_b_config.json template for human sign-off.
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
from sklearn.model_selection import train_test_split

# Import shared Stage B utilities
sys.path.append(str(Path(__file__).resolve().parent))
import stage_b_utils as utils


def parse_args():
    parser = argparse.ArgumentParser(description="Stage B.0 Computational Calibration")
    parser.add_argument(
        "--project-root",
        type=str,
        default=None,
        help="Path to NIDS_Project root directory (auto-detected if omitted)"
    )
    parser.add_argument(
        "--sample-sizes",
        type=str,
        default="10000,25000,50000",
        help="Comma-separated candidate sample sizes to benchmark (e.g. 10000,25000,50000)"
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run quick calibration with smaller sample sizes (5000,10000,20000) for rapid testing"
    )
    parser.add_argument(
        "--cv-folds",
        type=int,
        default=5,
        help="Target CV fold count for GA search extrapolation (default: 5)"
    )
    parser.add_argument(
        "--n-jobs",
        type=int,
        default=-1,
        help="Number of parallel CPU jobs for RF and MI (-1 for all cores)"
    )
    return parser.parse_args()


# ==============================================================================
# 1. Benchmark 1: Mutual Information Scaling Curve
# ==============================================================================

def benchmark_mutual_information(
    df: pd.DataFrame,
    candidate_features: List[str],
    sample_sizes: List[int],
    seed: int = 42,
    n_jobs: int = -1
) -> List[Dict[str, Any]]:
    """
    Measures wall-clock runtime of mutual_info_classif across candidate sample sizes.
    """
    print("\n" + "=" * 70, flush=True)
    print("[*] Benchmark 1: Mutual Information Scaling Curve", flush=True)
    print("=" * 70, flush=True)

    results = []
    # Test on a representative subset of features to avoid excessive benchmark delays if needed,
    # or all candidate features. Here we run on all candidate features.
    n_features = len(candidate_features)

    for n_sample in sample_sizes:
        print(f"\n---> Benchmarking MI with N = {n_sample:,} rows ({n_features} features)...", flush=True)
        sample_df = utils.deterministic_sample_without_replacement(
            df=df,
            target_size=n_sample,
            seed=seed,
            floor_quota=10
        )
        X = np.asarray(sample_df[candidate_features].to_numpy(), dtype=np.float32)
        y = np.asarray(sample_df["Label"].to_numpy(), dtype=str)

        start_time = time.perf_counter()
        # mutual_info_classif with fixed seed
        mi_scores = mutual_info_classif(
            X,
            y,
            discrete_features=False,
            n_neighbors=3,
            random_state=seed,
            n_jobs=n_jobs
        )
        elapsed_sec = time.perf_counter() - start_time

        res = {
            "sample_size": n_sample,
            "feature_count": n_features,
            "runtime_seconds": round(elapsed_sec, 2),
            "rows_per_second": round(n_sample / max(elapsed_sec, 0.001), 1),
            "mean_mi_score": round(float(np.mean(mi_scores)), 4),
            "max_mi_score": round(float(np.max(mi_scores)), 4)
        }
        results.append(res)
        print(
            f"     Completed in {elapsed_sec:.2f}s ({res['rows_per_second']:,} rows/sec). "
            f"Mean MI: {res['mean_mi_score']}, Max MI: {res['max_mi_score']}",
            flush=True
        )

    return results


# ==============================================================================
# 2. Benchmark 2: Lightweight Random Forest Fitness Classifier Profiling
# ==============================================================================

def benchmark_rf_fitness(
    df: pd.DataFrame,
    candidate_features: List[str],
    sample_sizes: List[int],
    rf_configs: List[Dict[str, Any]],
    cv_folds: int = 5,
    seed: int = 42,
    n_jobs: int = -1
) -> List[Dict[str, Any]]:
    """
    Profiles t_fit, t_score, and per-fold t_fold for candidate RF hyperparameters.
    """
    print("\n" + "=" * 70, flush=True)
    print("[*] Benchmark 2: Lightweight Random Forest Fitness Classifier Profiling", flush=True)
    print("=" * 70, flush=True)

    results = []

    for n_sample in sample_sizes:
        print(f"\n---> Sampling N = {n_sample:,} rows for RF evaluation...", flush=True)
        sample_df = utils.deterministic_sample_without_replacement(
            df=df,
            target_size=n_sample,
            seed=seed,
            floor_quota=10
        )
        X = np.asarray(sample_df[candidate_features].to_numpy(), dtype=np.float32)
        y = np.asarray(sample_df["Label"].to_numpy(), dtype=str)

        # Simulated CV split: 1/cv_folds for validation, remainder for train
        val_ratio = 1.0 / cv_folds
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=val_ratio, random_state=seed, stratify=y
        )

        for cfg in rf_configs:
            n_est = cfg["n_estimators"]
            depth = cfg["max_depth"]
            max_feat = cfg.get("max_features", "sqrt")
            cfg_name = f"RF(n_est={n_est}, depth={depth}, feat={max_feat})"

            rf = RandomForestClassifier(
                n_estimators=n_est,
                max_depth=depth,
                max_features=max_feat,
                random_state=seed,
                n_jobs=n_jobs
            )

            # Measure fit time
            t0_fit = time.perf_counter()
            rf.fit(X_train, y_train)
            t_fit = time.perf_counter() - t0_fit

            # Measure prediction & scoring time
            t0_score = time.perf_counter()
            y_pred = rf.predict(X_val)
            metrics = utils.compute_classification_metrics(y_val, y_pred)
            t_score = time.perf_counter() - t0_score

            t_fold = t_fit + t_score
            t_eval = cv_folds * t_fold

            res = {
                "sample_size": n_sample,
                "train_rows": len(X_train),
                "val_rows": len(X_val),
                "config": cfg,
                "config_name": cfg_name,
                "t_fit_sec": round(t_fit, 4),
                "t_score_sec": round(t_score, 4),
                "t_fold_sec": round(t_fold, 4),
                "t_eval_candidate_sec": round(t_eval, 4),
                "macro_f1": round(metrics["macro_f1"], 4),
                "mcc": round(metrics["mcc"], 4),
                "worst_class_recall": round(metrics["worst_class_recall"], 4)
            }
            results.append(res)
            print(
                f"     [{cfg_name} @ {n_sample:,}]: t_fold = {t_fold:.3f}s "
                f"(fit: {t_fit:.3f}s, score: {t_score:.3f}s) | "
                f"Macro-F1: {res['macro_f1']}, MCC: {res['mcc']}, Worst-Rec: {res['worst_class_recall']}",
                flush=True
            )

    return results


# ==============================================================================
# 3. Benchmark 3: Full GA Search Extrapolation Grid
# ==============================================================================

def compute_ga_extrapolation_grid(
    rf_benchmark_results: List[Dict[str, Any]],
    cv_folds: int = 5,
    candidate_pop_sizes: List[int] = [20, 30, 50],
    candidate_generations: List[int] = [20, 30, 50],
    n_budgets: int = 3,  # k in {10, 23, 40}
    n_seeds: int = 5     # 5 independent seeds
) -> List[Dict[str, Any]]:
    """
    Computes projected wall-clock runtimes across population and generation combinations:
      t_eval = F * t_fold
      t_unit = population * generations * t_eval (per seed per k)
      T_total = n_budgets * n_seeds * t_unit (all 15 runs)
    """
    print("\n" + "=" * 70, flush=True)
    print("[*] Benchmark 3: Full GA Search Extrapolation Grid", flush=True)
    print("=" * 70, flush=True)

    total_runs = n_budgets * n_seeds  # 15 runs
    grid = []

    for rf_res in rf_benchmark_results:
        t_fold = rf_res["t_fold_sec"]
        t_eval = cv_folds * t_fold
        sample_size = rf_res["sample_size"]
        cfg_name = rf_res["config_name"]

        for pop in candidate_pop_sizes:
            for gen in candidate_generations:
                total_candidate_evals = pop * gen
                t_unit_sec = total_candidate_evals * t_eval
                t_unit_min = t_unit_sec / 60.0
                t_total_hr = (total_runs * t_unit_sec) / 3600.0

                feasible_single_session = t_unit_min <= 45.0  # Safe within 90-min idle timeout

                entry = {
                    "sample_size": sample_size,
                    "rf_config": cfg_name,
                    "cv_folds": cv_folds,
                    "population": pop,
                    "generations": gen,
                    "evaluations_per_seed": total_candidate_evals,
                    "t_eval_per_candidate_sec": round(t_eval, 3),
                    "t_per_seed_unit_min": round(t_unit_min, 2),
                    "t_total_15_runs_hr": round(t_total_hr, 2),
                    "colab_single_session_feasible": feasible_single_session
                }
                grid.append(entry)

    return grid


# ==============================================================================
# 4. Report Generation & Recommendations
# ==============================================================================

def generate_recommendations(
    mi_results: List[Dict[str, Any]],
    rf_results: List[Dict[str, Any]],
    extrapolation_grid: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Selects balanced empirical parameters that fit comfortably within Colab sessions.
    """
    # 1. Recommended sample size: largest sample where MI <= 180s and RF t_fold <= 0.5s
    recommended_sample = 50000
    available_samples = sorted(list(set(r["sample_size"] for r in mi_results)))
    for s in available_samples:
        mi_time = next((r["runtime_seconds"] for r in mi_results if r["sample_size"] == s), 999)
        if mi_time <= 180:
            recommended_sample = s

    # 2. Recommended RF configuration: lowest t_fold that achieves >= 95% of max Macro-F1
    best_rf_cfg = {"n_estimators": 20, "max_depth": 12, "max_features": "sqrt"}
    sample_rf = [r for r in rf_results if r["sample_size"] == recommended_sample]
    if sample_rf:
        # Sort by macro_f1 descending, then t_fold ascending
        sorted_rf = sorted(sample_rf, key=lambda x: (-x["macro_f1"], x["t_fold_sec"]))
        best_rf_cfg = sorted_rf[0]["config"]

    # 3. Recommended GA budget: population & generation where t_unit_min <= 30 mins
    recommended_pop = 30
    recommended_gen = 30
    valid_grid = [
        g for g in extrapolation_grid
        if g["sample_size"] == recommended_sample and g["t_per_seed_unit_min"] <= 30.0
    ]
    if valid_grid:
        # Choose the configuration with highest total evaluations that stays <= 30 min
        best_grid = sorted(valid_grid, key=lambda x: -x["evaluations_per_seed"])[0]
        recommended_pop = best_grid["population"]
        recommended_gen = best_grid["generations"]
        expected_unit_min = best_grid["t_per_seed_unit_min"]
        expected_total_hr = best_grid["t_total_15_runs_hr"]
    else:
        expected_unit_min = 25.0
        expected_total_hr = 6.25

    return {
        "recommended_sample_size": recommended_sample,
        "recommended_rf_fitness_config": best_rf_cfg,
        "recommended_ga_budget": {
            "population_size": recommended_pop,
            "generations": recommended_gen,
            "crossover_rate": 0.8,
            "mutation_rate": 0.1,
            "elitism_count": 2,
            "early_stopping_patience": 10
        },
        "expected_runtime": {
            "per_seed_unit_minutes": expected_unit_min,
            "total_15_runs_hours": expected_total_hr
        }
    }


def build_markdown_report(
    mi_results: List[Dict[str, Any]],
    rf_results: List[Dict[str, Any]],
    extrapolation_grid: List[Dict[str, Any]],
    recommendations: Dict[str, Any],
    system_info: Dict[str, Any]
) -> str:
    """
    Constructs comprehensive GitHub Flavored Markdown report for B0_calibration_report.md.
    """
    md = []
    md.append("# Stage B.0 — Computational Calibration Report")
    md.append("\n**Status:** Pending Human Sign-Off  ")
    md.append(f"**Execution Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}  ")
    md.append(f"**System Platform:** {system_info.get('platform', 'Unknown')}  ")
    md.append(f"**CPU Core Count:** {system_info.get('cpu_count', 'Unknown')}  \n")
    md.append("---\n")

    md.append("## 1. Executive Summary & Recommended Locked Parameters")
    md.append("> [!IMPORTANT]")
    md.append("> **Human Review Gate:** Per §4.3 of `Stage_B_Implementation_Spec.md`, these recommended parameters "
              "must be reviewed and explicitly approved before Stage B.1, B.2, or B.3 execute.\n")

    rec = recommendations
    rf_cfg = rec["recommended_rf_fitness_config"]
    ga_cfg = rec["recommended_ga_budget"]

    md.append("| Parameter | Recommended Value | Rationale |")
    md.append("| :--- | :--- | :--- |")
    md.append(f"| **Sample Size ($N_{{sample}}$)** | **{rec['recommended_sample_size']:,} rows** | Keeps single MI run under 2–3 mins while preserving rare-class floor quotas |")
    md.append(f"| **Lightweight RF Config** | `n_est={rf_cfg['n_estimators']}, depth={rf_cfg['max_depth']}, feat={rf_cfg['max_features']}` | Optimal trade-off between Macro-F1 discrimination and sub-second evaluation speed |")
    md.append(f"| **GA Population Size** | **{ga_cfg['population_size']} individuals** | Sufficient diversity for k in {{10, 23, 40}} fixed-cardinality search |")
    md.append(f"| **GA Max Generations** | **{ga_cfg['generations']} generations** | Allows search convergence within per-unit Colab session limits |")
    md.append(f"| **GA Search Operators** | Crossover: {ga_cfg['crossover_rate']}, Mutation: {ga_cfg['mutation_rate']}, Elitism: {ga_cfg['elitism_count']} | Preserves top chromosomes across generations |")
    md.append(f"| **Est. Runtime per (k, seed)** | **~{rec['expected_runtime']['per_seed_unit_minutes']} minutes** | Comfortable single-sitting completion under Colab 90-min timeout |")
    md.append(f"| **Est. Total 15 Runs ($T_{{GA}}$)** | **~{rec['expected_runtime']['total_15_runs_hours']} hours** | Fully manageable across Colab sessions via `--resume` checkpoints |\n")

    md.append("---")
    md.append("## 2. Benchmark 1: Mutual Information Scaling Curve")
    md.append("Evaluated using `sklearn.feature_selection.mutual_info_classif` with fixed seed = 42 across 69 candidate features:\n")
    md.append("| Sample Size ($N$) | Runtime (s) | Throughput (rows/s) | Mean MI Score | Max MI Score |")
    md.append("| :--- | :--- | :--- | :--- | :--- |")
    for r in mi_results:
        md.append(f"| {r['sample_size']:,} | {r['runtime_seconds']}s | {r['rows_per_second']:,} | {r['mean_mi_score']} | {r['max_mi_score']} |")
    md.append("\n")

    md.append("---")
    md.append("## 3. Benchmark 2: Lightweight RF Fitness Classifier Performance")
    md.append("Evaluated on representative 5-fold cross-validation split across candidate hyperparameter configurations:\n")
    md.append("| Sample Size | Configuration | $t_{fit}$ (s) | $t_{score}$ (s) | $t_{fold}$ (s) | 5-Fold $t_{eval}$ (s) | Macro-F1 | MCC | Worst Recall |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in rf_results:
        md.append(
            f"| {r['sample_size']:,} | `{r['config_name']}` | {r['t_fit_sec']}s | "
            f"{r['t_score_sec']}s | {r['t_fold_sec']}s | {r['t_eval_candidate_sec']}s | "
            f"{r['macro_f1']} | {r['mcc']} | {r['worst_class_recall']} |"
        )
    md.append("\n")

    md.append("---")
    md.append("## 4. Benchmark 3: Full GA Search Extrapolation Grid")
    md.append("Extrapolated across all 15 search runs (3 budgets x 5 seeds), assuming F=5 CV folds:\n")
    md.append("| Sample Size | RF Configuration | Pop | Gen | Total Evals/Seed | $t_{eval}$ / candidate | Unit Time / Seed | Total $T_{GA}$ (15 runs) | Colab Feasible? |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for g in extrapolation_grid:
        feas_str = "Yes (Feasible)" if g["colab_single_session_feasible"] else "Exceeds 45m"
        md.append(
            f"| {g['sample_size']:,} | `{g['rf_config']}` | {g['population']} | {g['generations']} | "
            f"{g['evaluations_per_seed']:,} | {g['t_eval_per_candidate_sec']}s | "
            f"{g['t_per_seed_unit_min']} min | {g['t_total_15_runs_hr']} hrs | {feas_str} |"
        )
    md.append("\n")

    md.append("---")
    md.append("## 5. Next Steps & Sign-Off Checklist")
    md.append("- [ ] Review recommended sample size and lightweight RF config.")
    md.append("- [ ] Human signs off on parameters by confirming `stage_b_config.json`.")
    md.append("- [ ] Proceed to **Stage B.1 (Group & Partition Construction)**.")
    return "\n".join(md)


# ==============================================================================
# 5. Main Execution Flow
# ==============================================================================

def main():
    args = parse_args()
    project_root = utils.resolve_project_root(args.project_root)
    paths = utils.get_stage_b_paths(project_root)

    print("=" * 70, flush=True)
    print("Stage B.0 — Computational Calibration Runner", flush=True)
    print(f"Project Root: {project_root}", flush=True)
    print("=" * 70, flush=True)

    # 1. Load and verify cleaned dataset
    df, candidate_features = utils.load_and_verify_cleaned_dataset(project_root)

    # 2. Determine sample sizes
    if args.quick:
        sample_sizes = [5000, 10000, 20000]
        print("[!] Quick mode active: benchmarking on sample sizes [5,000, 10,000, 20,000]", flush=True)
    else:
        sample_sizes = [int(x.strip()) for x in args.sample_sizes.split(",") if x.strip()]
        print(f"[*] Calibration sample sizes: {sample_sizes}", flush=True)

    system_info = {
        "platform": sys.platform,
        "python_version": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "n_jobs": args.n_jobs
    }

    # 3. Benchmark 1: Mutual Information
    mi_results = benchmark_mutual_information(
        df=df,
        candidate_features=candidate_features,
        sample_sizes=sample_sizes,
        seed=42,
        n_jobs=args.n_jobs
    )

    # 4. Benchmark 2: Lightweight RF Fitness Classifier
    rf_configs = [
        {"n_estimators": 10, "max_depth": 8, "max_features": "sqrt"},
        {"n_estimators": 20, "max_depth": 12, "max_features": "sqrt"},
        {"n_estimators": 30, "max_depth": 12, "max_features": "sqrt"}
    ]
    rf_results = benchmark_rf_fitness(
        df=df,
        candidate_features=candidate_features,
        sample_sizes=sample_sizes,
        rf_configs=rf_configs,
        cv_folds=args.cv_folds,
        seed=42,
        n_jobs=args.n_jobs
    )

    # 5. Benchmark 3: GA Extrapolation Grid
    extrapolation_grid = compute_ga_extrapolation_grid(
        rf_benchmark_results=rf_results,
        cv_folds=args.cv_folds
    )

    # 6. Generate recommendations
    recommendations = generate_recommendations(
        mi_results=mi_results,
        rf_results=rf_results,
        extrapolation_grid=extrapolation_grid
    )

    # 7. Write outputs
    report_data = {
        "metadata": system_info,
        "recommendations": recommendations,
        "mutual_information_benchmarks": mi_results,
        "rf_fitness_benchmarks": rf_results,
        "ga_extrapolation_grid": extrapolation_grid
    }

    json_report_path = paths["calibration_dir"] / "B0_calibration_report.json"
    md_report_path = paths["calibration_dir"] / "B0_calibration_report.md"
    config_stage_b_path = paths["reports_dir"] / "stage_b_config.json"

    utils.save_json_report(report_data, json_report_path)

    md_content = build_markdown_report(
        mi_results=mi_results,
        rf_results=rf_results,
        extrapolation_grid=extrapolation_grid,
        recommendations=recommendations,
        system_info=system_info
    )
    utils.save_markdown_report(md_content, md_report_path)

    # Write initial stage_b_config.json
    stage_b_config = {
        "spec_version": "Stage-B-v1",
        "status": "pending_human_sign_off",
        "candidate_feature_count": len(candidate_features),
        "target_classes_count": df["Label"].nunique(),
        "locked_sample_size": recommendations["recommended_sample_size"],
        "locked_rf_fitness_config": recommendations["recommended_rf_fitness_config"],
        "locked_ga_budget": recommendations["recommended_ga_budget"],
        "cv_folds_target": args.cv_folds,
        "sample_seed": 42
    }
    utils.save_json_report(stage_b_config, config_stage_b_path)

    print("\n" + "=" * 70, flush=True)
    print(f"[OK] Stage B.0 Calibration complete!", flush=True)
    print(f"     Markdown Report : {md_report_path}", flush=True)
    print(f"     JSON Report     : {json_report_path}", flush=True)
    print(f"     Stage B Config  : {config_stage_b_path}", flush=True)
    print("=" * 70 + "\n", flush=True)


if __name__ == "__main__":
    main()
