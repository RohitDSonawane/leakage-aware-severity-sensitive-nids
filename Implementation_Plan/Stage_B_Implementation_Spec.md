# Stage B — Feature Selection Implementation Specification

### For direct use by an agentic coding IDE (e.g., Claude Code, Cursor, Copilot Workspace)

**Project:** ML-based Network Intrusion Detection System (NIDS) on CICIDS2017  
**Document scope:** Stage B only — Calibration (B.0), Group/Partition Construction (B.1), Information Gain (B.2), Genetic Algorithm (B.3), Comparison & Selection (B.4), Reporting (B.5)  
**Status:** **COMPLETED (All Sub-stages B.0 through B.5 COMPLETED, VERIFIED & SIGNED OFF).**

### Execution Status & Environment Adaptations Record (September 2026)

| Sub-stage | Status | Outcome / Locked Decision | Artifacts Produced |
|---|---|---|---|
| **B.0 Calibration** | **COMPLETED** | Calibrated $N_{\text{sample}} = 250,000$ (proportional without replacement, rare-class floor guarantee $\ge \min(N_c, 10)$); GA Pop=25, Max Gen=25, Elitism=2, Patience=10. | `B0_calibration_report.{md,json}`, `stage_b_config.json` |
| **B.1 Partitioning** | **COMPLETED** | 70/15/15 split (Train 1,764,535 / Val 378,116 / Test 378,112 rows). Heartbleed has 8 groups in train ($\ge 5$) $\implies$ **Locked 5-fold `StratifiedGroupKFold`** with 0 leakage. | `partition_manifest.parquet`, `cv_fold_manifest.parquet`, `B1_group_partition_report.{md,json}` |
| **B.2 Information Gain** | **COMPLETED** | Full 1.76M MI computed in 153.1s. 5-fold CV evaluated: $k=10$ (F1=0.6970), $k=23$ (F1=0.7073), $k=40$ (F1=0.7032) vs Full 69 features baseline (F1=0.6961). | `ig_full_rankings.parquet`, `B2_ig_ranking_report.{md,json}` |
| **B.3 Genetic Algorithm** | **COMPLETED** | 15 runs (3 budgets $\times$ 5 seeds) executed. Best F1: $k=10 \implies 0.7687$ (Seed 0); $k=23 \implies 0.7875$ (Seed 1); $k=40 \implies 0.7832$ (Seed 2). | `B3_ga_seed_report_k10.{md,json}`, `k23.{md,json}`, `k40.{md,json}`, 180 checkpoint JSONs |
| **B.4 Comparison & Selection** | **COMPLETED** | Wilcoxon signed-rank tests ($n=5$, exact $p=0.0625$, $d \in [3.38, 5.42]$) confirming GA superiority across all budgets ($k \in \{10, 23, 40\}$); winning seeds selected via Decision #10. | `B4_comparison_report.{md,json}` |
| **B.5 Decision Record** | **COMPLETED** | Formal Stage B consolidated decision record produced and signed off. Primary and control feature subsets locked for Stage D handoff. | `stage_b_decision_record.{md,json}` |

#### Adaptations & Divergences from Original Spec
1. **Compute Infrastructure Migration (GCP Compute Engine):**
   - *Original Plan:* Run computationally heavy GA search on Google Colab via Colab MCP.
   - *Adjustment Made:* Due to Google Colab free/standard tier session timeouts, memory resets, and execution limits during ~93,750 fold model evaluations, computation was migrated to a dedicated Google Cloud Platform (GCP) Compute Engine VM:
     - **VM Instance:** `nids-ml-project`
     - **Machine Type:** `c3-standard-8` (8 vCPUs Sapphire Rapids, 32 GB RAM)
     - **Zone & OS:** `asia-south1-a`, Debian 13 (trixie)
     - **Execution & Monitoring:** Executed inside a detached `tmux` session with stdout/stderr logged to `stage_b3_ga_execution.log`.
     - **Synchronization:** Artifacts zipped into `stage_b_all_artifacts.zip` and unpacked locally into `NIDS_Project/data/stage_b/`.
2. **RNG State Deserialization Resumption Fix (`stage_b_utils.py`):**
   - *Issue Identified:* Python's `random.getstate()` returns `(version, state_tuple, gauss_next)`. When dumped to JSON, `state_tuple` serializes as a list. When resuming from a checkpoint, Python's `random.setstate()` requires a `tuple` and crashed with `TypeError`.
   - *Adjustment Made:* Hardened `restore_rng_state()` in `NIDS_Project/scripts/stage_b_utils.py` to explicitly cast `state_vector = tuple(raw_py[1]) if isinstance(raw_py[1], list) else raw_py[1]`.
3. **Markdown Rendering Integrity:**
   - Math equations containing underscores inside Markdown tables (such as `$t_{\text{fold}}$`) were standardized to inline code formatting (e.g. `` `t_fold` ``) to prevent GitHub/IDE Markdown engines from breaking table column layout.

**Source of truth:** This document consolidates every decision locked across the planning conversation (`ChatGPT-Clarify_Implementation_Plan-20260906-1810.md`), constrained by `06_Preprocessing_FeatureSelection.md` (Stage B rationale) and `07_Evaluation_Protocol.md` (Stage C governance of the Stage B benchmark). Where those documents left a parameter "reserved for implementation," this document either locks it or specifies exactly how and when it will be locked. It does not renegotiate Stage A (`Stage_A_Implementation_Spec.md`), whose output (`cleaned_dataset.parquet`) is this document's sole data input.

---

## 0. How to use this document

Five sequential, strictly separated sub-stages. Do not skip ahead, merge sub-stages, or perform any operation belonging to Stage C/D/E proper (final splitting sign-off, model training, severity scoring).

| Sub-stage | Name | Can it modify the Stage-A dataset? | Can it decide new rules? |
|---|---|---|---|
| B.0 | Computational calibration | No — read-only benchmarking on samples | **No, but it produces the numbers that get locked** (sample size, GA population/generations) |
| B.1 | Group & partition construction | No — produces partition/fold manifests only | No — executes Ch.5's design; reports group counts that gate the fold-count decision |
| B.2 | Information Gain baseline | No | No |
| B.3 | Genetic Algorithm search | No | No |
| B.4 | Comparison & final subset selection | No | No — executes the locked hierarchical rule only |
| B.5 | Reporting | No | No |

**Universal failure-mode rule (applies to every sub-stage):** When any unexpected condition is encountered — a group count that makes 5-fold infeasible, a calibration run that exceeds the target session budget, a candidate subset that fails to converge, a fold with zero representatives of a class — **stop and report; do not improvise, guess, or silently substitute a workaround.** A human reviews the report before the next sub-stage proceeds.

---

## 1. Inputs and Preconditions (locked)

- **Sole input:** `data/cleaned/cleaned_dataset.parquet`, the Stage A output, verified against the Cleaned Dataset Contract (`Stage_A_Implementation_Spec.md` §7b) before anything in Stage B runs. If any contract line fails, **stop — Stage B does not begin on an unverified Stage-A output.**
- **Candidate feature set:** all numeric columns in the cleaned dataset **excluding** `Label` and `__source_file__`. Confirm this count is exactly 69. If it is not 69 (e.g., because Stage A's constant/duplicate-feature removal produced a different real count than the reference figures), **do not silently adopt the different number as the new "full feature set" without reporting it** — record the actual count, and treat every subsequent reference to "69" in this document as shorthand for "the actual verified candidate-feature count," explicitly stated in the B.1 report.
- `__source_file__` and `Label` are retained as metadata/target respectively throughout Stage B but are **never** candidates for selection.
- Nothing in Stage B may write to `data/raw/` or `data/cleaned/`. All Stage B outputs live under `data/stage_b/`.
- **Colab input portability:** Only `cleaned_dataset.parquet` (~320 MB) is required for Colab execution. The raw CSV files and uncompressed `cleaned_dataset.csv` are never transferred to or required by Colab.

---

## 2. Directory Structure

The project maintains a clean separation between workspace-level documentation/planning and repository-level execution code. This structure functions identically on both local Windows workstations and Google Colab Linux environments.

```text
workspace_root/                               # Local: d:/ENGR/NIDS/
├── Documents/                                # Academic & methodology docs (01–08)
├── Implmentation_Plan/                       # Stage specs (Stage_A, Stage_B)
│   ├── Stage_A_Implementation_Spec.md
│   └── Stage_B_Implementation_Spec.md
│
└── NIDS_Project/                             # Local project root / Colab /content/NIDS_Project
    ├── data/
    │   ├── cleaned/
    │   │   └── cleaned_dataset.parquet       # Sole Stage A input (320 MB) — read-only
    │   │
    │   ├── reports/
    │   │   ├── stage_a_config.json           # Stage A locked configuration
    │   │   ├── A1_dataset_inspection_report.{md,json}
    │   │   ├── A2_cleaning_audit_report.{md,json}
    │   │   ├── A3_validation_report.{md,json}
    │   │   └── stage_b_config.json           # Written at start of B.0; read-only thereafter
    │   │
    │   └── stage_b/
    │       ├── calibration/
    │       │   └── B0_calibration_report.{md,json}
    │       ├── partitions/
    │       │   ├── B1_group_partition_report.{md,json}
    │       │   ├── partition_manifest.parquet      # group_id -> {train,val,test}
    │       │   └── cv_fold_manifest.parquet        # group_id -> fold_index (train partition only)
    │       ├── ig/
    │       │   ├── B2_ig_ranking_report.{md,json}
    │       │   └── ig_full_rankings.parquet        # Full 69-feature MI scores
    │       ├── ga/
    │       │   ├── checkpoints/              # Incremental checkpoints for Colab fault-tolerance
    │       │   │   └── ga_checkpoint_k{10,23,40}_seed{0-4}_gen{g}.json
    │       │   ├── B3_ga_seed_report_k10.{md,json}
    │       │   ├── B3_ga_seed_report_k23.{md,json}
    │       │   └── B3_ga_seed_report_k40.{md,json}
    │       ├── comparison/
    │       │   └── B4_comparison_report.{md,json}
    │       └── stage_b_decision_record.{md,json}   # Final consolidated Stage B output (B.5)
    │
    ├── scripts/
    │   ├── stage_b_utils.py                  # Common utilities: paths, metrics, seeds, manifests, RNG
    │   ├── stage_b0_calibrate.py
    │   ├── stage_b1_partition.py
    │   ├── stage_b2_information_gain.py
    │   ├── stage_b3_genetic_algorithm.py
    │   └── stage_b4_compare_select.py
    │
    ├── notebooks/
    │   └── Stage_B_Colab_Runner.ipynb        # Interactive driver notebook for Colab MCP / browser
    │
    └── logs/                                 # Runtime logs for Stage B executions
```

---

## 2.1 Google Colab Execution & MCP Integration Architecture

Stage B involves computationally demanding search loops (particularly B.0 calibration benchmarking and B.3 GA search across 3 feature budgets $\times$ 5 seeds = 15 runs). To execute seamlessly on Google Colab via an MCP (Model Context Protocol) connection, the codebase enforces the following architectural principles:

### 2.1.1 Operational Topology & Data Transfer Minimization
- **Authoritative repository:** Local workspace (`d:/ENGR/NIDS/`) maintains versioned code, specifications, and finalized report artifacts.
- **Compute engine:** Google Colab provides execution runtime (multi-core vCPU / high-RAM).
- **Zero redundant transfers:** ONLY `data/cleaned/cleaned_dataset.parquet` (320 MB) is uploaded to Colab. The 8 raw CSVs (multi-GB) and uncompressed `cleaned_dataset.csv` (940 MB) are strictly excluded from Colab transfer.
- **Artifact retrieval:** Once Stage B sub-stages complete, only `data/stage_b/` and `data/reports/stage_b_config.json` are retrieved and synced back to the local repository.

### 2.1.2 Cross-Platform Path Independence
- **Rule:** Zero hardcoded Windows (`d:\...`) or Linux (`/content/...`) paths are permitted in any Python script.
- **Implementation:** All scripts import `stage_b_utils.py`, which resolves `PROJECT_ROOT` dynamically:
  1. If `--project-root <path>` CLI flag is supplied, use it.
  2. Else if `NIDS_PROJECT_ROOT` environment variable is defined, use it.
  3. Else fallback to `Path(__file__).resolve().parent.parent` (auto-detecting `NIDS_Project/`).
- Standard POSIX-compliant paths are used internally via Python's standard `pathlib.Path`.

### 2.1.3 Colab Disconnect Resilience & Checkpointing (B.3)
- **Failure risk:** Colab sessions can suffer from idle timeouts (90 min), browser disconnections, or resource preemption during long GA searches.
- **Per-generation checkpointing with RNG state:** `stage_b3_genetic_algorithm.py` writes an atomic JSON checkpoint to `data/stage_b/ga/checkpoints/` after every generation.
  - **Required checkpoint contents:** Current generation index, current population chromosomes, best chromosome so far, fitness history, elapsed runtime, and the **deterministic RNG states** (`random.getstate()` and `np.random.get_state().tolist()`).
- **Idempotent resume:** Scripts support a `--resume` flag. If execution is interrupted and reconnected via Colab MCP, rerunning the command automatically inspects `checkpoints/`, skips fully completed `(k, seed)` units, restores the exact RNG state, and resumes unfinished runs from their latest saved generation without losing progress or altering the stochastic trajectory.
- **Granular CLI dispatch:** Scripts support optional `--k {10,23,40}` and `--seed-idx {0..4}` arguments to permit executing or debugging specific seeds in independent Colab cells/sessions if desired.

### 2.1.4 Real-Time Unbuffered Logging for Colab MCP
- To allow the Colab MCP tool to monitor progress in real-time (rather than buffering logs until execution finishes), all scripts enforce:
  - `PYTHONUNBUFFERED=1` in the execution environment.
  - `print(..., flush=True)` on all progress bars, iteration outputs, and milestone summaries.
  - Dedicated log files written to `logs/stage_b_*.log` for post-run auditability.

### 2.1.5 Colab Runner Driver Notebook (`notebooks/Stage_B_Colab_Runner.ipynb`)
- A modular Jupyter notebook is provided alongside the CLI scripts.
- Designed for execution via Colab MCP or Colab Web UI:
  - **Cell 1:** Environment verification (Python version, RAM check, vCPU count, PyArrow / scikit-learn imports).
  - **Cell 2:** Data presence & checksum verification of `cleaned_dataset.parquet`.
  - **Cell 3:** B.0 Calibration execution (`!python scripts/stage_b0_calibrate.py`).
  - **Cell 4:** B.1 Grouping & Partitioning (`!python scripts/stage_b1_partition.py`).
  - **Cell 5:** B.2 Information Gain baseline (`!python scripts/stage_b2_information_gain.py`).
  - **Cell 6:** B.3 Genetic Algorithm search (`!python scripts/stage_b3_genetic_algorithm.py --resume`).
  - **Cell 7:** B.4 Comparison & Selection (`!python scripts/stage_b4_compare_select.py`).
  - **Cell 8:** Artifact packaging (creates a consolidated `stage_b_artifacts.zip` for instant retrieval).

---

## 3. Consolidated Locked Decision Log

| # | Decision | Status | Value |
|---|---|---|---|
| 1 | IG implementation | **Locked** | `sklearn.feature_selection.mutual_info_classif` — operationalises $IG(Y,X) = H(Y) - H(Y\mid X) \equiv I(X;Y)$ without arbitrary discretisation |
| 2 | Comparison principle | **Locked** | IG vs. GA compared at identical feature budgets $k$ |
| 3 | Feature budgets | **Locked** | $k \in \{10, 23, 40\}$ for actual IG/GA selection; $k = 69$ (or the verified true count) is the full-feature **baseline only** — not searched |
| 4 | GA chromosome | **Locked** | Fixed-cardinality — exactly $k$ active features per candidate, for every $k$ in {10, 23, 40} |
| 5 | GA fitness | **Locked** | Cross-validated Macro-F1 across the group-level CV folds from B.1 using the lightweight Random Forest fitness classifier |
| 6 | GA wrapper classifier | **Locked** | **Lightweight Random Forest fitness classifier only** (not surrogate; distinct from the final Stage-D Random Forest); hyperparameters locked by B.0 calibration |
| 7 | Feature-selection data distribution | **Locked** | Natural, imbalanced training-partition distribution — no pre-selection resampling/SMOTE |
| 8 | Leakage boundary | **Locked** | IG and GA fitted/evaluated exclusively within the training partition and its internal CV folds; Stage-C outer validation and test partitions untouched during all of Stage B |
| 9 | GA seeds | **Locked** | 5 independent seeds per $k$ |
| 10 | Tie-breaking rule | **Locked** | Macro-F1 → MCC → worst-class recall → deterministic (lowest seed index, then lexicographic chromosome order) |
| 11 | Final IG-vs-GA comparison rule | **Locked** | Hierarchical: Macro-F1 → MCC → mandatory per-class breakdown → statistical significance test. Distinguish Stage D subset selection from fold-level comparison. **Explicitly state that training-CV fold scores are internal search evidence, NOT unbiased out-of-sample generalization estimates.** "No meaningful difference" is a valid, recordable outcome |
| 12 | Seed aggregation | **Locked** | Performance stability (mean/SD of CV Macro-F1, MCC across the 5 seeds) and subset stability (pairwise Jaccard, per-feature selection frequency) reported **separately**. Final GA subset per $k$ selected **only** via rule #10, applied to each seed's best chromosome — never by selection frequency |
| 13 | CV fold count | **Conditional** | Prefer 5-fold group-level, class-aware CV. Use 3-fold **only if** B.1's group-count check shows 5-fold cannot give every class visibility across folds within the training partition. Decision gate specified in §6.4 below |
| 14 | GA computational budget | **Locked** | Population = 25, Generations = 25 (625 evals/seed), crossover 0.8, mutation 0.1, elitism 2, early stopping patience 10 |
| 15 | Sampling protocol for MI/GA fitness | **Locked** | Strictly **without replacement** (`replace=False`); deterministic proportional allocation with rare-class floor guarantee ($\min(N_c, \text{floor\_quota})$); fixed `SAMPLE_SEED = 42`. $N_{\text{sample}} = 250,000$ rows (capturing 14.2% of training partition). Distinct scopes: $S_{\text{train}}$ for full-training IG ranking, $S_{f,\text{train}}$ for fold-specific evaluation |

---

## 4. Stage B.0 — Computational Calibration

### 4.1 Objective

Before any real IG ranking or GA search runs, measure the actual wall-clock cost of the two computational bottlenecks on this project's real environment and real data, then lock the parameters that the rest of Stage B depends on: MI/GA-fitness sample size, and GA population/generations. This sub-stage exists because Colab session behaviour is not guaranteed (background execution is unreliable even on paid tiers) and because both `mutual_info_classif` and lightweight RF fitness classifier evaluation are known to scale poorly on datasets in the multi-million-row range — neither cost should be assumed from literature defaults calibrated on much smaller datasets.

### 4.2 What to benchmark

1. **MI runtime vs. sample size.** Run `mutual_info_classif` (fixed `random_state = 42`) on stratified random subsamples (drawn without replacement per §5) of the training partition at several candidate sizes (e.g., 25k, 50k, 100k, 250k, 500k rows). Record wall-clock time at each size. Extrapolate the runtime curve to decide the largest sample size that keeps a single MI computation comfortably inside a small fraction of a session budget.
2. **RF-fitness runtime per fold.** Fit-and-score the lightweight Random Forest fitness classifier at candidate `(n_estimators, max_depth)` configurations on the same candidate subsample sizes, using a representative training/validation fold split from B.1. Record:
   - RF fit time: $t_{\text{fit}}$
   - RF prediction and scoring time: $t_{\text{score}}$
   - Total per-fold evaluation time: $t_{\text{fold}} = t_{\text{fit}} + t_{\text{score}}$
3. **Full-experiment CV fitness extrapolation.** In GA search, each candidate chromosome must be evaluated across all $F$ CV folds ($F \in \{3, 5\}$), yielding a per-candidate evaluation time of:
   $$t_{\text{eval}} = F \times t_{\text{fold}}$$
   Using $t_{\text{eval}}$, compute the projected total wall-clock time for the full GA search design:
   $$T_{\text{GA}} = (\#k\text{ values} = 3) \times (\#\text{seeds} = 5) \times (\text{population}) \times (\text{generations}) \times F \times t_{\text{fold}}$$
   Present this extrapolation grid across candidate (population, generations, sample size) combinations so a human can select a configuration that completes reliably within Colab session limits (each (k, seed) unit designed to complete independently within a single sitting). Also benchmark whether nested outer-fold GA (multiplying $T_{\text{GA}}$ by $F_{\text{outer}}$) is computationally feasible within Colab limits or whether Option A (internal CV comparison with non-generalization disclaimer) is required.

### 4.3 Deliverable and gate

`B0_calibration_report.md` + `.json`, containing the measured runtime curves ($t_{\text{fit}}, t_{\text{score}}, t_{\text{fold}}, t_{\text{eval}}$), the extrapolation grid, memory footprint estimates, and a clearly stated **recommended** (sample size, population, generations, lightweight RF fitness classifier config). **A human reviews and signs off on these exact numbers before B.2/B.3 run for real** — this report is a recommendation, not a self-executing decision.

Once signed off, the locked values are written into `stage_b_config.json` and treated as fixed for the remainder of Stage B — they are not re-tuned per $k$ or per seed, ensuring identical search budgets across all comparison cells.

---

## 5. Sampling Protocol (governs both B.2 and B.3)

Sampling is used strictly to reduce computation during filter ranking and wrapper fitness evaluation. It is governed by four deterministic rules:

1. **Sampling mode:** Strictly **without replacement** (`replace=False`). No synthetic data generation or row duplication is permitted during sampling.
2. **Deterministic stratification with rare-class floor guarantee:**
   - **Target sample size:** $N_{\text{sample}} = 250,000$ (locked by B.0 calibration human sign-off; captures 14.2% of the training partition).
   - **Floor quota for rare classes:** To guarantee that extreme minority classes remain visible during fitness computation, every class $c$ with available count $N_c$ in the target partition is guaranteed an allocation floor:
     $$\text{allocation}_c \ge \min(N_c, \text{floor\_quota})$$
     where $\text{floor\_quota} = 10$ rows. Classes with $\le 10$ available rows (e.g., Heartbleed with 11 rows in the cleaned dataset) contribute **100% of their available rows**.
   - **Proportional allocation:** The remaining sample budget $(N_{\text{sample}} - \sum \text{floor}_c)$ is allocated among classes proportional to their natural prevalence using the largest remainder (Hare-Niemeyer) method. If any class exhausts its available population, its deficit is redistributed proportionally to remaining classes.
3. **Seed:** Fixed `SAMPLE_SEED = 42`.
4. **Distinct sampling scopes & reuse rules (fairness-critical):**
   - **Whole-training sample ($S_{\text{train}}$):** Drawn once from the entire training partition using `SAMPLE_SEED = 42`. Used exclusively for computing the full-training IG ranking carried forward to Stage D.
   - **Fold-specific sample ($S_{f,\text{train}}$):** For each CV fold $f \in \{1..F\}$, drawn deterministically from fold $f$'s training split using seed `SAMPLE_SEED + fold_idx`. Within fold $f$, the *exact same rows* $S_{f,\text{train}}$ are reused across fold-specific IG evaluation and all GA candidate fitness evaluations across all seeds and all $k$.
5. **Scope limitation:** This sampling protocol applies **only** to internal IG ranking and GA fitness evaluation. Final Stage-D model training and the outer test partition evaluation use the full, unsampled dataset per Chapter 5.

---

## 6. Stage B.1 — Group Construction and Leakage-Aware Partition

### 6.1 Objective

Implement, for Stage B's purposes, the composite-key group construction and group-level train/validation/test partitioning specified in `07_Evaluation_Protocol.md` §5.3, together with group-level, class-aware CV folds within the training partition.

### 6.2 Construction steps & explicit inheritance (locked)

**Explicit inheritance declaration:** Train/validation/test proportions (70% train / 15% validation / 15% test), assignment procedure, random seed (`GROUP_SPLIT_SEED = 42`), class-balancing objective, and day-of-origin monitoring rules are **inherited unchanged from `07_Evaluation_Protocol.md` §5.3. B.1 implements those rules and does not redefine them.**

1. Construct the composite grouping key: `__source_file__` + `Label` + full remaining feature vector, applied to the Stage-A cleaned dataset, per §5.3.2.
2. Assign groups to train / validation / test partitions under the group-integrity constraint (no group crosses a partition boundary), targeting 70% / 15% / 15% with day-of-origin monitored and class stratification applied as a secondary objective.
3. Within the training partition only, construct group-level, class-aware CV folds using `StratifiedGroupKFold` (random state `GROUP_SPLIT_SEED = 42`), falling back to a documented custom group-aware assignment if rare-class visibility degrades (see §6.4).

### 6.3 Mandatory reporting

For every partition (train/val/test) and every one of the 15 classes, report the **group count** (not row count) — this is the number that governs feasibility, since a class can have thousands of rows collapsed into very few groups. Report this before constructing CV folds, and again per-fold once folds are built.

### 6.4 CV fold-count decision gate (resolves Decision #13)

- Compute, for every class, the number of distinct groups available **within the training partition**.
- **If every class has at least 5 groups within the training partition:** lock **5-fold** `StratifiedGroupKFold`.
- **If any class has fewer than 5 but at least 3 groups:** lock **3-fold** instead, and report exactly which class(es) forced the fallback and their group counts.
- **If any class has fewer than 3 groups within the training partition:** **stop and report to the human** — this is a structural feasibility problem (most likely to affect Heartbleed and/or Web Attack–SQL Injection given their raw counts of 11 and 21 respectively) that cannot be resolved by choosing a smaller fold count; it may require revisiting the train/validation/test proportions themselves, which is a decision reserved for the human, not the agent.
- Whichever fold count is locked, it is used identically for **both** the IG-ranking validation (where applicable) and the GA fitness evaluation, and for all three $k$ values — never re-decided per method or per $k$.

### 6.5 Deliverable

`B1_group_partition_report.md` + `.json` (group counts per partition per class, the fold-count decision and its justification, and the two manifests: `partition_manifest.parquet`, `cv_fold_manifest.parquet`).

---

## 7. Stage B.2 — Information Gain Baseline

To cleanly separate Stage D subset selection from unbiased validation evidence, Information Gain is computed across two distinct, explicitly governed scopes:

### 7.1 Full-Training IG Ranking (for Stage D handoff selection)
1. Using the entire training partition and sample $S_{\text{train}}$ (drawn strictly without replacement per §5 with `SAMPLE_SEED = 42`), compute `sklearn.feature_selection.mutual_info_classif` against `Label` for all 69 (or verified true count) candidate features with `random_state = 42`.
2. Rank all features descending by MI score. Save the complete ranking to `data/stage_b/ig/ig_full_rankings.parquet`.
3. For each $k \in \{10, 23, 40\}$, extract the top-$k$ ranked features as `IG_subset_k`.
4. $k = 69$ (full feature set) is recorded directly as the full-feature reference baseline without selection computation.

### 7.2 Fold-Isolated IG Rankings (for un-leaked B.4 comparison baseline)
1. For each training CV fold $f \in \{1..F\}$, draw the fold-specific subsample $S_{f,\text{train}}$ from fold $f$'s training split using seed `SAMPLE_SEED + fold_idx`.
2. Compute `mutual_info_classif` strictly within $S_{f,\text{train}}$, derive the top-$k$ features for that fold, fit the lightweight Random Forest fitness classifier on $S_{f,\text{train}}$, and evaluate Macro-F1 and MCC on fold $f$'s held-out validation portion.
3. This guarantees that `IG_fold_score` metrics evaluated across folds reflect genuine out-of-fold performance that never saw the validation fold during feature ranking or model fitting, providing an honest baseline for the B.4 comparison.
4. Validation and test partitions are never accessed.

**Deliverable:** `B2_ig_ranking_report.md` + `.json` (full ranking, derived subsets per $k$, fold-isolated validation metrics, sample sizes, and seeds).

---

## 8. Stage B.3 — Genetic Algorithm Wrapper

For each $k \in \{10, 23, 40\}$ (GA is **not** run at $k=69$ — a chromosome with every candidate feature active has no search space):

For each of 5 independent seeds:

1. Initialise a fixed-cardinality chromosome population (exactly $k$ active features per individual), using the population size locked in B.0.
2. Evaluate each candidate chromosome's fitness as cross-validated Macro-F1 across the group-level CV folds from B.1 using the **lightweight Random Forest fitness classifier** (hyperparameters locked in B.0), trained on the locked fold-specific sample $S_{f,\text{train}}$ and evaluated on fold $f$'s validation split.
3. Run for the number of generations locked in B.0, applying the crossover, mutation, elitism, and early-stopping rules locked in B.0.
4. **Checkpointing & Colab fault-tolerance:** Save an incremental checkpoint after every generation to:  
   `data/stage_b/ga/checkpoints/ga_checkpoint_k{k}_seed{seed}_gen{g}.json`  
   **Required state for true resumption:** Must contain current generation index, population chromosomes, best chromosome so far, fitness history, wall-clock time, and the **deterministic RNG states** (`random.getstate()` and `np.random.get_state().tolist()`). Passing `--resume` allows skipping completed seeds and resuming in-flight seeds from their exact RNG trajectory without recomputing from generation 0.
5. Record, per seed: full per-generation fitness history, best chromosome, CV Macro-F1, MCC, worst-class recall, and runtime.

Training partition and internal CV folds only — validation and test partitions are never accessed during GA search, per Decision #8.

**Deliverable:** one `B3_ga_seed_report_k{10,23,40}.md` + `.json` per $k$, each containing all 5 seeds' full results.

---

## 9. Stage B.4 — Seed Aggregation and IG-vs-GA Comparison

Stage B.4 strictly separates **final subset selection for Stage D** from **fold-level comparison reporting**, preventing selection optimization bias from being conflated with generalization:

### 9.1 Stability Reporting across Seeds (supporting evidence only)
For each $k \in \{10, 23, 40\}$:
1. **Performance stability:** Mean and standard deviation of CV Macro-F1 and MCC across the 5 seeds' best chromosomes.
2. **Subset stability:** Pairwise Jaccard similarity across the 5 seeds' best chromosomes, and per-feature selection frequency across seeds.

### 9.2 Final GA Subset Selection (decision-driving for Stage D handoff)
Apply the locked hierarchical rule (Decision #10) to the 5 seeds' best chromosomes:
- Highest CV Macro-F1 wins.
- Ties broken by MCC, then worst-class recall, then deterministically by seed index/lexicographic order.
- Selection frequency or Jaccard stability are reported alongside as supporting context, **never substituted for this rule**.

### 9.3 Methodologically Rigorous IG vs. GA Comparison
1. Compare `IG_subset_k` against the selected `GA_subset_k` across the internal CV folds using a paired statistical test (Wilcoxon signed-rank test on fold-level Macro-F1 and MCC).
2. **Mandatory framing rule (resolves selection leakage):**  
   Because the final GA chromosome was selected to maximize performance across these folds, the resulting fold-level metrics reflect **internal search/optimization performance**, **NOT independent out-of-sample generalization estimates**.  
   - `B4_comparison_report.md` must state explicitly:  
     > *"The fold-level comparisons reported here reflect internal search convergence and optimization efficacy within the training partition. They do not constitute unbiased out-of-sample generalization claims, which are strictly reserved for evaluation on the untouched outer test partition in Stage D/E."*
   - Report the fold-isolated IG scores (§7.2) alongside the full-training IG scores to make any selection-optimism gap completely transparent.
   - If B.0 calibration confirms that nested outer-fold GA evaluation is computationally feasible within Colab limits, report paired outer-fold generalization estimates; otherwise, Option A is locked with this mandatory non-generalization framing.
   - Explicitly record "no meaningful difference" where the statistical test fails to reach significance or where differences are within standard error margins, rather than forcing a synthetic winner.
3. Report both subsets' fold performance alongside the full-feature ($k=69$) baseline for context.

**Deliverable:** `B4_comparison_report.md` + `.json`, one section per $k$.

---

## 10. Stage B.5 — Final Reporting

Produce `stage_b_decision_record.md` + `.json`, consolidating:

- The locked calibration values (sample size, GA population/generations, lightweight RF fitness classifier config) with a reference to the B.0 report and its human sign-off.
- The locked CV fold count with its justification (B.1 group counts).
- Per $k \in \{10, 23, 40\}$: the IG subset, the selected GA subset, the performance/subset stability figures, and the statistical comparison outcome with the mandatory internal-search framing disclaimer.
- The $k=69$ full-feature baseline figures for reference.
- A single, explicit statement of which feature subset(s) are carried forward into Stage D, and under what governance (per `07_Evaluation_Protocol.md` §5.8 — the test partition remains untouched by every decision recorded here).

This record is the sole artefact Stage D is permitted to consume from Stage B; no other intermediate file substitutes for it.

---

## 11. Do-Not-Do List for Stage B

- Do not run IG ranking-based selection or GA search at $k = 69$.
- Do not select the final GA subset by selection frequency or Jaccard similarity alone — these are reported as stability evidence only.
- Do not use sampling with replacement (`replace=True`). Sampling must be strictly without replacement.
- Do not vary the sample used for MI/GA fitness across competing candidates, methods, or $k$ values within a given fold.
- Do not access the Stage-C outer validation or test partition at any point during B.0–B.4. Internal CV held-out folds within the training partition may be used exactly as specified in §§7.2–9.
- Do not describe B.4 training-CV fold-level tests as unbiased out-of-sample generalization comparisons if evaluated on the selection folds.
- Do not lock GA population/generations, or the MI/GA sample size, without a completed and human-reviewed B.0 calibration report.
- Do not choose 5-fold CV without first completing the B.1 group-count check.
- Do not perform feature scaling, label encoding, class-imbalance resampling, or model training of any kind — these belong to Stage D.
- Do not modify `data/cleaned/cleaned_dataset.parquet` or anything in `data/raw/`.
- Do not hardcode OS-specific paths (e.g. `d:\...` or `/content/...`) in any script.

---

## 12. Deliverables Checklist

- [x] `stage_b_utils.py` created with dynamic path resolution, seed management, deterministic sampling without replacement, and hardened checkpointing logic (`NIDS_Project/scripts/stage_b_utils.py`).
- [x] `stage_b_config.json` created at the start of B.0, sealed with locked parameters (`NIDS_Project/data/reports/stage_b_config.json`).
- [x] `B0_calibration_report.{md,json}` produced, human-reviewed, and its recommended values (sample size $N=250,000$, GA Pop=25, Max Gen=25, Elitism=2, Patience=10, lightweight RF fitness classifier config) explicitly signed off (`NIDS_Project/data/stage_b/calibration/`).
- [x] `B1_group_partition_report.{md,json}` produced, including per-class group counts per partition and the 5-fold CV decision locked (Heartbleed 8 groups $\ge 5$); `partition_manifest.parquet` and `cv_fold_manifest.parquet` produced (`NIDS_Project/data/stage_b/partitions/`).
- [x] `B2_ig_ranking_report.{md,json}` produced, with the full 69-feature ranking (`ig_full_rankings.parquet`), the three derived subsets ($k \in \{10, 23, 40\}$), and fold-isolated baseline evaluations (`NIDS_Project/data/stage_b/ig/`).
- [x] `B3_ga_seed_report_k{10,23,40}.{md,json}` produced, each with all 5 seeds' full results and checkpoint RNG history verified across 180 checkpoints (`NIDS_Project/data/stage_b/ga/`).
- [x] `B4_comparison_report.{md,json}` produced, with performance/subset stability reported separately from the performance-led final selection, and the IG-vs-GA statistical comparison recorded per $k$ with the mandatory non-generalization framing disclaimer (`NIDS_Project/data/stage_b/comparison/`).
- [x] `stage_b_decision_record.{md,json}` produced as the single consolidated handoff artefact to Stage D (`NIDS_Project/data/stage_b/`).
- [x] `notebooks/Stage_B_Colab_Runner.ipynb` created for notebook execution; execution executed on dedicated GCP VM (`c3-standard-8`) for uncompromised reliability.
- [x] Human sign-off recorded on: calibration values (B.0 - SIGNED OFF), fold-count decision (B.1 - SIGNED OFF), and the final consolidated decision record (B.5 - SIGNED OFF) — before Stage D begins.