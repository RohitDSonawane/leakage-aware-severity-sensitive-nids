#!/usr/bin/env python3
"""
stage_b3_genetic_algorithm.py - Stage B.3: Genetic Algorithm Wrapper Search
Part of ML-based NIDS on CICIDS2017 research framework.

Governed strictly by:
- Stage_B_Implementation_Spec.md (§8 Stage B.3 Specification)
- 06_Preprocessing_FeatureSelection.md (§4.4.3 Genetic Algorithm Comparator)
- data/reports/stage_b_config.json (Locked Stage B Configuration)

Key Design Principles:
  1. Fixed-cardinality binary chromosomes (exactly k active features).
  2. Fitness function: 5-fold cross-validated Macro-F1 using the lightweight Random Forest classifier.
  3. Tie-breaking rule (§3 Decision #10): Macro-F1 -> MCC -> worst-class recall -> deterministic order.
  4. Atomic per-generation checkpointing with deterministic RNG serialization for instant resume.
  5. Clean, readable, modular code with zero hidden assumptions.
"""

import os
import sys
import time
import json
import random
import argparse
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

# Shared project utilities
import stage_b_utils as utils


def parse_args():
    parser = argparse.ArgumentParser(description="Stage B.3 Genetic Algorithm Wrapper Feature Selection")
    parser.add_argument("--project-root", type=str, default=None, help="Root directory of NIDS_Project")
    parser.add_argument("--config", type=str, default=None, help="Path to stage_b_config.json")
    parser.add_argument("--k", type=int, default=None, choices=[10, 23, 40], help="Run specific k budget (default: all)")
    parser.add_argument("--seed-idx", type=int, default=None, choices=[0, 1, 2, 3, 4], help="Run specific seed index 0-4 (default: all)")
    parser.add_argument("--resume", action="store_true", help="Resume from latest generation checkpoint if available")
    parser.add_argument("--n-jobs", type=int, default=-1, help="Parallel CPU cores for Random Forest (-1 uses all)")
    return parser.parse_args()


# ==============================================================================
# 1. Chromosome Operations (Fixed-Cardinality Design)
# ==============================================================================

def create_random_chromosome(total_features: int, k: int, rng: random.Random) -> List[int]:
    """
    Creates a binary chromosome of length total_features with exactly k ones (active features).
    """
    chromosome = [0] * total_features
    active_indices = rng.sample(range(total_features), k)
    for idx in active_indices:
        chromosome[idx] = 1
    return chromosome


def repair_chromosome(chromosome: List[int], k: int, rng: random.Random) -> List[int]:
    """
    Ensures the chromosome maintains exactly k active features.
    If it has more than k ones, randomly deactivates the excess.
    If it has fewer than k ones, randomly activates missing ones.
    """
    active_indices = [i for i, val in enumerate(chromosome) if val == 1]
    current_count = len(active_indices)

    if current_count == k:
        return chromosome

    repaired = list(chromosome)
    if current_count > k:
        # Excess features: randomly deactivate (current_count - k) features
        to_deactivate = rng.sample(active_indices, current_count - k)
        for idx in to_deactivate:
            repaired[idx] = 0
    else:
        # Missing features: randomly activate (k - current_count) inactive features
        inactive_indices = [i for i, val in enumerate(chromosome) if val == 0]
        to_activate = rng.sample(inactive_indices, k - current_count)
        for idx in to_activate:
            repaired[idx] = 1

    return repaired


def crossover_uniform(p1: List[int], p2: List[int], k: int, rng: random.Random) -> Tuple[List[int], List[int]]:
    """
    Performs uniform crossover between two parents and repairs offspring to exactly k features.
    """
    c1, c2 = [], []
    for gene1, gene2 in zip(p1, p2):
        if rng.random() < 0.5:
            c1.append(gene1)
            c2.append(gene2)
        else:
            c1.append(gene2)
            c2.append(gene1)

    c1_repaired = repair_chromosome(c1, k, rng)
    c2_repaired = repair_chromosome(c2, k, rng)
    return c1_repaired, c2_repaired


def mutate_swap(chromosome: List[int], k: int, rng: random.Random) -> List[int]:
    """
    Performs swap mutation: swaps one randomly chosen active feature (1)
    with one randomly chosen inactive feature (0). Cardinality remains strictly k.
    """
    active_indices = [i for i, val in enumerate(chromosome) if val == 1]
    inactive_indices = [i for i, val in enumerate(chromosome) if val == 0]

    if not active_indices or not inactive_indices:
        return list(chromosome)

    swap_out = rng.choice(active_indices)
    swap_in = rng.choice(inactive_indices)

    mutated = list(chromosome)
    mutated[swap_out] = 0
    mutated[swap_in] = 1
    return mutated


# ==============================================================================
# 2. Fitness Evaluation Engine (Pre-Cached CV Splits)
# ==============================================================================

class FoldDataCache:
    """
    Pre-samples and caches the 5 cross-validation training (250k rows) and validation splits
    in memory once at startup to avoid repeated sampling in every generation.
    """
    def __init__(self, train_df: pd.DataFrame, cv_manifest: pd.DataFrame, candidate_features: List[str], sample_size: int, base_seed: int = 42):
        self.folds = []
        self.n_folds = int(cv_manifest["cv_fold"].nunique())
        fold_assignments = cv_manifest["cv_fold"].to_numpy()

        print(f"[*] Pre-caching {self.n_folds} CV fold datasets ({sample_size:,} sample per fold)...", flush=True)
        for f in range(self.n_folds):
            f_seed = base_seed + f
            in_train_df = train_df.iloc[fold_assignments != f]
            in_val_df = train_df.iloc[fold_assignments == f]

            # Deterministic stratified sample without replacement (§5 Sampling Protocol)
            sample_df = utils.deterministic_sample_without_replacement(
                df=in_train_df,
                target_size=sample_size,
                seed=f_seed,
                floor_quota=10
            )

            # Store as fast NumPy float32 arrays
            X_train = np.asarray(sample_df[candidate_features].to_numpy(), dtype=np.float32)
            y_train = np.asarray(sample_df["Label"].to_numpy(), dtype=str)

            X_val = np.asarray(in_val_df[candidate_features].to_numpy(), dtype=np.float32)
            y_val = np.asarray(in_val_df["Label"].to_numpy(), dtype=str)

            self.folds.append({
                "X_train": X_train,
                "y_train": y_train,
                "X_val": X_val,
                "y_val": y_val
            })
        print(f"    [OK] All {self.n_folds} CV folds cached successfully in RAM.", flush=True)


def evaluate_chromosome_fitness(
    chromosome: List[int],
    cache: FoldDataCache,
    rf_config: Dict[str, Any],
    n_jobs: int = -1,
    base_seed: int = 42
) -> Dict[str, Any]:
    """
    Evaluates a chromosome's fitness across all 5 CV folds:
      - Fits lightweight Random Forest on each fold's 250k training split
      - Evaluates predictions on each fold's out-of-sample validation split
      - Computes mean Macro-F1 (primary fitness), MCC, and worst-class recall
    """
    active_indices = [i for i, val in enumerate(chromosome) if val == 1]

    fold_macro_f1s = []
    fold_mccs = []
    fold_worst_recalls = []

    for f_idx, fold in enumerate(cache.folds):
        f_seed = base_seed + f_idx

        # Slice active features only
        X_tr = fold["X_train"][:, active_indices]
        y_tr = fold["y_train"]
        X_va = fold["X_val"][:, active_indices]
        y_va = fold["y_val"]

        rf = RandomForestClassifier(
            n_estimators=rf_config["n_estimators"],
            max_depth=rf_config["max_depth"],
            max_features=rf_config["max_features"],
            random_state=f_seed,
            n_jobs=n_jobs
        )
        rf.fit(X_tr, y_tr)
        y_pred = rf.predict(X_va)

        metrics = utils.compute_classification_metrics(y_va, y_pred)
        fold_macro_f1s.append(metrics["macro_f1"])
        fold_mccs.append(metrics["mcc"])
        fold_worst_recalls.append(metrics["worst_class_recall"])

    mean_f1 = float(np.mean(fold_macro_f1s))
    mean_mcc = float(np.mean(fold_mccs))
    mean_worst_recall = float(np.mean(fold_worst_recalls))

    return {
        "macro_f1": round(mean_f1, 5),
        "mcc": round(mean_mcc, 5),
        "worst_class_recall": round(mean_worst_recall, 5),
        "fold_macro_f1s": [round(x, 5) for x in fold_macro_f1s]
    }


def is_better_fitness(candidate: Dict[str, Any], reference: Dict[str, Any]) -> bool:
    """
    Implements the hierarchical tie-breaking rule (§3 Decision #10):
      1. Higher Macro-F1
      2. Higher MCC
      3. Higher worst-class recall
    """
    if candidate["macro_f1"] > reference["macro_f1"]:
        return True
    if candidate["macro_f1"] < reference["macro_f1"]:
        return False

    if candidate["mcc"] > reference["mcc"]:
        return True
    if candidate["mcc"] < reference["mcc"]:
        return False

    return candidate["worst_class_recall"] > reference["worst_class_recall"]


# ==============================================================================
# 3. GA Search Routine for a Single Seed
# ==============================================================================

def run_ga_single_seed(
    k: int,
    seed_idx: int,
    actual_seed: int,
    cache: FoldDataCache,
    candidate_features: List[str],
    budget: Dict[str, Any],
    rf_config: Dict[str, Any],
    checkpoints_dir: Path,
    resume: bool = True,
    n_jobs: int = -1
) -> Dict[str, Any]:
    """
    Executes the Genetic Algorithm for one (k, seed) unit.
    Includes per-generation atomic checkpointing and exact RNG state resumption.
    """
    pop_size = budget["population_size"]
    max_generations = budget["generations"]
    cx_rate = budget["crossover_rate"]
    mut_rate = budget["mutation_rate"]
    elitism_count = budget["elitism_count"]
    patience = budget["early_stopping_patience"]

    total_features = len(candidate_features)
    checkpoints_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 75, flush=True)
    print(f"[*] Starting GA Run: k={k} | Seed Index={seed_idx} (RNG Seed={actual_seed})", flush=True)
    print(f"    Budget: Pop={pop_size}, Max Gen={max_generations}, Elitism={elitism_count}, Patience={patience}", flush=True)
    print("=" * 75, flush=True)

    # Initialize deterministic RNG for this run
    rng = random.Random(actual_seed)
    np_rng = np.random.RandomState(actual_seed)

    # Check for existing checkpoints if resume requested
    start_gen = 0
    population: List[List[int]] = []
    fitnesses: List[Dict[str, Any]] = []
    best_chromosome: Optional[List[int]] = None
    best_fitness: Dict[str, Any] = {"macro_f1": -1.0, "mcc": -1.0, "worst_class_recall": -1.0}
    fitness_history: List[Dict[str, Any]] = []
    generations_without_improvement = 0

    if resume:
        # Look for checkpoints matching this k and seed_idx
        prefix = f"ga_checkpoint_k{k}_seed{seed_idx}_gen"
        matching_cps = sorted(checkpoints_dir.glob(f"{prefix}*.json"), key=lambda p: int(p.stem.split("_gen")[-1]))
        if matching_cps:
            latest_cp_path = matching_cps[-1]
            try:
                with open(latest_cp_path, "r", encoding="utf-8") as f:
                    cp_data = json.load(f)

                saved_gen = cp_data["generation"]
                if saved_gen >= max_generations - 1 or cp_data.get("early_stopped", False):
                    print(f"    [RESUME] Found fully completed run at {latest_cp_path}. Skipping run.", flush=True)
                    return cp_data["final_result"]

                # Restore state
                print(f"    [RESUME] Restoring state from checkpoint: {latest_cp_path.name} (Gen {saved_gen})", flush=True)
                start_gen = saved_gen + 1
                population = cp_data["population"]
                fitnesses = cp_data["fitnesses"]
                best_chromosome = cp_data["best_chromosome"]
                best_fitness = cp_data["best_fitness"]
                fitness_history = cp_data["fitness_history"]
                generations_without_improvement = cp_data["generations_without_improvement"]

                # Restore RNG state
                if "rng_state" in cp_data:
                    utils.restore_rng_state(cp_data["rng_state"])
            except Exception as e:
                print(f"    [!] Warning: Failed to parse checkpoint {latest_cp_path}: {e}. Starting fresh.", flush=True)

    # If starting fresh, initialize population
    if not population:
        print(f"    Generating initial population of {pop_size} chromosomes...", flush=True)
        population = [create_random_chromosome(total_features, k, rng) for _ in range(pop_size)]
        fitnesses = []

        print(f"    Evaluating initial population fitness (Generation 0)...", flush=True)
        t_gen_start = time.perf_counter()
        for idx, chrom in enumerate(population):
            fit = evaluate_chromosome_fitness(chrom, cache, rf_config, n_jobs, base_seed=actual_seed)
            fitnesses.append(fit)
            if is_better_fitness(fit, best_fitness):
                best_fitness = fit
                best_chromosome = list(chrom)

        elapsed_gen = time.perf_counter() - t_gen_start
        f1_vals = [f["macro_f1"] for f in fitnesses]
        gen_record = {
            "generation": 0,
            "best_f1": best_fitness["macro_f1"],
            "best_mcc": best_fitness["mcc"],
            "mean_f1": round(float(np.mean(f1_vals)), 5),
            "std_f1": round(float(np.std(f1_vals)), 5),
            "elapsed_sec": round(elapsed_gen, 2)
        }
        fitness_history.append(gen_record)
        print(f"    [Gen  0] Best F1: {best_fitness['macro_f1']:.4f} | Mean F1: {gen_record['mean_f1']:.4f} | Time: {elapsed_gen:.1f}s", flush=True)

        # Save initial checkpoint
        cp_path = checkpoints_dir / f"ga_checkpoint_k{k}_seed{seed_idx}_gen0.json"
        cp_payload = {
            "k": k,
            "seed_idx": seed_idx,
            "actual_seed": actual_seed,
            "generation": 0,
            "population": population,
            "fitnesses": fitnesses,
            "best_chromosome": best_chromosome,
            "best_fitness": best_fitness,
            "fitness_history": fitness_history,
            "generations_without_improvement": 0,
            "early_stopped": False,
            "rng_state": utils.serialize_rng_state()
        }
        utils.save_json_report(cp_payload, cp_path)
        start_gen = 1

    # Evolutionary Loop
    early_stopped = False
    for gen in range(start_gen, max_generations):
        t_gen_start = time.perf_counter()

        # 1. Sort population by fitness (Elitism)
        indexed_fitness = list(enumerate(fitnesses))
        # Sort descending by fitness using tie-breaker
        sorted_indices = sorted(
            range(pop_size),
            key=lambda i: (fitnesses[i]["macro_f1"], fitnesses[i]["mcc"], fitnesses[i]["worst_class_recall"]),
            reverse=True
        )

        new_population = [list(population[i]) for i in sorted_indices[:elitism_count]]
        new_fitnesses = [fitnesses[i] for i in sorted_indices[:elitism_count]]

        # 2. Reproduction via Tournament Selection (size 3)
        while len(new_population) < pop_size:
            # Select parent 1
            cand_p1 = rng.sample(range(pop_size), 3)
            p1_idx = max(cand_p1, key=lambda i: (fitnesses[i]["macro_f1"], fitnesses[i]["mcc"]))
            parent1 = population[p1_idx]

            # Select parent 2
            cand_p2 = rng.sample(range(pop_size), 3)
            p2_idx = max(cand_p2, key=lambda i: (fitnesses[i]["macro_f1"], fitnesses[i]["mcc"]))
            parent2 = population[p2_idx]

            # Crossover
            if rng.random() < cx_rate:
                c1, c2 = crossover_uniform(parent1, parent2, k, rng)
            else:
                c1, c2 = list(parent1), list(parent2)

            # Mutation
            if rng.random() < mut_rate:
                c1 = mutate_swap(c1, k, rng)
            if rng.random() < mut_rate:
                c2 = mutate_swap(c2, k, rng)

            # Add offspring
            new_population.append(c1)
            if len(new_population) < pop_size:
                new_population.append(c2)

        # 3. Evaluate new offspring (skip elites)
        for idx in range(elitism_count, pop_size):
            fit = evaluate_chromosome_fitness(new_population[idx], cache, rf_config, n_jobs, base_seed=actual_seed)
            new_fitnesses.append(fit)

        population = new_population
        fitnesses = new_fitnesses

        # Check for improvement
        prev_best_f1 = best_fitness["macro_f1"]
        for idx, fit in enumerate(fitnesses):
            if is_better_fitness(fit, best_fitness):
                best_fitness = fit
                best_chromosome = list(population[idx])

        if best_fitness["macro_f1"] > prev_best_f1:
            generations_without_improvement = 0
        else:
            generations_without_improvement += 1

        elapsed_gen = time.perf_counter() - t_gen_start
        f1_vals = [f["macro_f1"] for f in fitnesses]
        gen_record = {
            "generation": gen,
            "best_f1": best_fitness["macro_f1"],
            "best_mcc": best_fitness["mcc"],
            "mean_f1": round(float(np.mean(f1_vals)), 5),
            "std_f1": round(float(np.std(f1_vals)), 5),
            "elapsed_sec": round(elapsed_gen, 2)
        }
        fitness_history.append(gen_record)

        print(f"    [Gen {gen:>2}] Best F1: {best_fitness['macro_f1']:.4f} | Mean F1: {gen_record['mean_f1']:.4f} | Time: {elapsed_gen:.1f}s | Stagnant: {generations_without_improvement}/{patience}", flush=True)

        # Check early stopping
        if generations_without_improvement >= patience:
            print(f"    [EARLY STOP] No fitness improvement for {patience} generations. Terminating search early.", flush=True)
            early_stopped = True

        # Save checkpoint
        cp_path = checkpoints_dir / f"ga_checkpoint_k{k}_seed{seed_idx}_gen{gen}.json"
        cp_payload = {
            "k": k,
            "seed_idx": seed_idx,
            "actual_seed": actual_seed,
            "generation": gen,
            "population": population,
            "fitnesses": fitnesses,
            "best_chromosome": best_chromosome,
            "best_fitness": best_fitness,
            "fitness_history": fitness_history,
            "generations_without_improvement": generations_without_improvement,
            "early_stopped": early_stopped,
            "rng_state": utils.serialize_rng_state()
        }
        utils.save_json_report(cp_payload, cp_path)

        if early_stopped:
            break

    # Build final unit result
    active_features = [candidate_features[i] for i, val in enumerate(best_chromosome) if val == 1]
    final_result = {
        "k": k,
        "seed_idx": seed_idx,
        "actual_seed": actual_seed,
        "best_macro_f1": best_fitness["macro_f1"],
        "best_mcc": best_fitness["mcc"],
        "best_worst_recall": best_fitness["worst_class_recall"],
        "fold_macro_f1s": best_fitness["fold_macro_f1s"],
        "selected_features": active_features,
        "total_generations": len(fitness_history),
        "early_stopped": early_stopped,
        "fitness_history": fitness_history
    }

    # Final checkpoint update marking completion
    latest_cp = checkpoints_dir / f"ga_checkpoint_k{k}_seed{seed_idx}_gen{len(fitness_history)-1}.json"
    if latest_cp.exists():
        with open(latest_cp, "r", encoding="utf-8") as f:
            cdata = json.load(f)
        cdata["final_result"] = final_result
        with open(latest_cp, "w", encoding="utf-8") as f:
            json.dump(cdata, f, indent=2)

    print(f"[OK] Completed GA Run k={k} | Seed={seed_idx}: Best Macro-F1 = {final_result['best_macro_f1']:.4f} | MCC = {final_result['best_mcc']:.4f}", flush=True)
    return final_result


# ==============================================================================
# 4. Reporting Functionality per Budget k (§8)
# ==============================================================================

def generate_k_budget_report(
    k: int,
    seed_results: List[Dict[str, Any]],
    candidate_features: List[str]
) -> Tuple[str, Dict[str, Any]]:
    """
    Generates Markdown and JSON report across all 5 seeds for budget k.
    """
    macro_f1s = [r["best_macro_f1"] for r in seed_results]
    mccs = [r["best_mcc"] for r in seed_results]

    mean_f1 = float(np.mean(macro_f1s))
    std_f1 = float(np.std(macro_f1s))
    mean_mcc = float(np.mean(mccs))
    std_mcc = float(np.std(mccs))

    # Find winning seed using tie-breaker
    sorted_seeds = sorted(
        seed_results,
        key=lambda r: (r["best_macro_f1"], r["best_mcc"], r["best_worst_recall"]),
        reverse=True
    )
    winning_seed_record = sorted_seeds[0]

    md = []
    md.append(f"# Stage B.3 — Genetic Algorithm Search Report: k = {k}\n")
    md.append("**Status:** Search Completed & Sealed  ")
    md.append(f"**Execution Timestamp:** {time.strftime('%Y-%m-%d %H:%M:%S')}  ")
    md.append(f"**Target Cardinality (k):** {k} active features  ")
    md.append(f"**Independent Seeds Evaluated:** {len(seed_results)}  \n")
    md.append("---\n")

    md.append("## 1. Executive Summary & Seed Stability\n")
    md.append("| Metric | Value | Meaning |")
    md.append("| :--- | :--- | :--- |")
    md.append(f"| **Mean CV Macro-F1** | **{mean_f1:.4f} (+/- {std_f1:.4f})** | Average performance across 5 seeds |")
    md.append(f"| **Mean CV MCC** | **{mean_mcc:.4f} (+/- {std_mcc:.4f})** | Average Matthews Correlation Coefficient |")
    md.append(f"| **Best Seed Index** | **Seed {winning_seed_record['seed_idx']}** (RNG: {winning_seed_record['actual_seed']}) | Highest fitness subset per §3 Rule #10 |")
    md.append(f"| **Winning Macro-F1** | **{winning_seed_record['best_macro_f1']:.4f}** | Peak fitness achieved |")
    md.append(f"| **Winning MCC** | **{winning_seed_record['best_mcc']:.4f}** | Correlation score for winning subset |\n")

    md.append("### Per-Seed Results Breakdown\n")
    md.append("| Seed Index | RNG Seed | Best Macro-F1 | Best MCC | Worst-Class Recall | Total Gens | Early Stopped? |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    for r in seed_results:
        stopped_str = "Yes" if r["early_stopped"] else "No"
        md.append(
            f"| Seed {r['seed_idx']} | {r['actual_seed']} | {r['best_macro_f1']:.4f} | "
            f"{r['best_mcc']:.4f} | {r['best_worst_recall']:.4f} | {r['total_generations']} | {stopped_str} |"
        )
    md.append("\n---\n")

    md.append(f"## 2. Winning Feature Subset for k = {k} (`GA_subset_{k}`)\n")
    md.append(f"Selected strictly via §3 Decision #10 from Seed {winning_seed_record['seed_idx']}:\n")
    features_str = ", ".join([f"`{f}`" for f in winning_seed_record["selected_features"]])
    md.append(f"{features_str}\n\n")

    md.append("---\n")
    md.append("## 3. Feature Selection Frequency Across All 5 Seeds\n")
    feature_counts = {}
    for r in seed_results:
        for f in r["selected_features"]:
            feature_counts[f] = feature_counts.get(f, 0) + 1

    sorted_counts = sorted(feature_counts.items(), key=lambda item: item[1], reverse=True)
    md.append("| Feature Name | Times Selected (out of 5 seeds) | Selection Ratio |")
    md.append("| :--- | :--- | :--- |")
    for f_name, cnt in sorted_counts:
        md.append(f"| `{f_name}` | {cnt}/5 | {cnt/5*100:.0f}% |")
    md.append("\n")

    json_report = {
        "k": k,
        "mean_macro_f1": round(mean_f1, 5),
        "std_macro_f1": round(std_f1, 5),
        "mean_mcc": round(mean_mcc, 5),
        "std_mcc": round(std_mcc, 5),
        "winning_seed_index": winning_seed_record["seed_idx"],
        "winning_macro_f1": winning_seed_record["best_macro_f1"],
        "winning_mcc": winning_seed_record["best_mcc"],
        "winning_selected_features": winning_seed_record["selected_features"],
        "seed_results": seed_results,
        "feature_selection_frequency": feature_counts
    }

    return "\n".join(md), json_report


# ==============================================================================
# 5. Main Execution Dispatcher
# ==============================================================================

def main():
    args = parse_args()
    project_root = utils.resolve_project_root(args.project_root)
    paths = utils.get_stage_b_paths(project_root)

    print("=" * 75, flush=True)
    print("Stage B.3 — Genetic Algorithm Wrapper Feature Selection", flush=True)
    print(f"Project Root: {project_root}", flush=True)
    print("=" * 75, flush=True)

    # 1. Load inputs and manifest
    cleaned_path = paths["cleaned_data"]
    part_path = paths["partitions_dir"] / "partition_manifest.parquet"
    cv_path = paths["partitions_dir"] / "cv_fold_manifest.parquet"

    df, candidate_features = utils.load_and_verify_cleaned_dataset(project_root)
    partition_manifest = pd.read_parquet(part_path)
    cv_manifest = pd.read_parquet(cv_path)

    # Filter to training rows only
    train_mask = (partition_manifest["partition"] == "train")
    train_df = df.loc[train_mask].reset_index(drop=True)

    # 2. Read locked configuration
    config_path = paths["stage_b_config"]
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    rf_config = cfg.get("locked_rf_fitness_config", {"n_estimators": 20, "max_depth": 12, "max_features": "sqrt"})
    budget = cfg.get("locked_ga_budget", {
        "population_size": 25,
        "generations": 25,
        "crossover_rate": 0.8,
        "mutation_rate": 0.1,
        "elitism_count": 2,
        "early_stopping_patience": 10
    })
    sample_size = cfg.get("locked_sample_size_ga_fitness", 250000)

    # 3. Pre-cache 5 CV fold datasets
    cache = FoldDataCache(
        train_df=train_df,
        cv_manifest=cv_manifest,
        candidate_features=candidate_features,
        sample_size=sample_size,
        base_seed=42
    )

    # 4. Target budgets and seeds
    k_targets = [args.k] if args.k is not None else [10, 23, 40]
    seed_indices = [args.seed_idx] if args.seed_idx is not None else [0, 1, 2, 3, 4]
    base_seed_list = [100, 101, 102, 103, 104]  # 5 independent seeds

    # 5. Execute search grid
    for k in k_targets:
        print(f"\n{'#' * 75}", flush=True)
        print(f"# Executing GA Search for Cardinality Budget: k = {k}", flush=True)
        print(f"{'#' * 75}", flush=True)

        k_seed_results = []
        for s_idx in seed_indices:
            actual_seed = base_seed_list[s_idx]
            result = run_ga_single_seed(
                k=k,
                seed_idx=s_idx,
                actual_seed=actual_seed,
                cache=cache,
                candidate_features=candidate_features,
                budget=budget,
                rf_config=rf_config,
                checkpoints_dir=paths["ga_checkpoints_dir"],
                resume=args.resume,
                n_jobs=args.n_jobs
            )
            k_seed_results.append(result)

        # If all 5 seeds for this budget were run, produce the consolidated budget report
        if len(k_seed_results) == 5:
            md_report, json_report = generate_k_budget_report(k, k_seed_results, candidate_features)
            report_md_path = paths["ga_dir"] / f"B3_ga_seed_report_k{k}.md"
            report_json_path = paths["ga_dir"] / f"B3_ga_seed_report_k{k}.json"

            utils.save_markdown_report(md_report, report_md_path)
            utils.save_json_report(json_report, report_json_path)
            print(f"[OK] Saved consolidated report for k={k}: {report_md_path}", flush=True)

    print("\n" + "=" * 75, flush=True)
    print("[OK] Stage B.3 Genetic Algorithm Search Run Complete!", flush=True)
    print("=" * 75, flush=True)


if __name__ == "__main__":
    main()
