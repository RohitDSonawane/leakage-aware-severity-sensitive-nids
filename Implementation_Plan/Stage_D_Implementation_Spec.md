# Stage D — Model Development & Comparative Evaluation Implementation Specification

### For direct use by an agentic coding IDE (e.g., Claude Code, Cursor, Copilot Workspace)

**Project:** ML-based Network Intrusion Detection System (NIDS) on CICIDS2017  
**Document scope:** Stage D only — Model Development and Comparative Evaluation (D.1 Pipeline Infrastructure, Model-Specific Scaling & Runtime Calibration, D.2 Tier-1 Full 21-Configuration Cross-Validation Benchmark, D.3 Class-Imbalance Mitigation Benchmark, D.4 Tier-2 Targeted Hyperparameter Tuning & Model Selection, D.5 Quarantined Test Set Evaluation & Stage D Decision Record)  
**Status:** **FROZEN SPECIFICATION — READY FOR EXECUTION**  

---

### Governing Authority & Precondition Chain

| Item | Specification / Decision |
|---|---|
| **Governing Authority** | `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6, primary authority for Stage D / RO3 downstream & RO4 input); `Documents/07_Evaluation_Protocol.md` (Chapter 5, CV fold & partition constraints); `Documents/05_Methodology_Overview.md` (Research pipeline design). |
| **Sealed Preconditions** | Stage A cleaned dataset (`NIDS_Project/data/cleaned/cleaned_dataset.parquet`, 2,520,763 rows); Stage B feature subsets (`GA_k10`, `IG_k10`, `GA_k23`, `IG_k23`, `GA_k40`, `IG_k40`, `Full_69`); Stage C sealed artifacts (`stage_d_handoff_contract.json`, `partition_manifest.parquet`, `cv_fold_manifest.parquet`, `C4_boundary_governance_spec.json`, `sha256_checksums.txt`). |
| **Stage Scope Boundary** | Stage D trains, tunes, and comparatively evaluates the 3 candidate models across the 7 neutral feature subsets using the sealed 5-fold CV. It evaluates class-imbalance mitigation, performs statistical comparisons across folds, selects the single winning frozen pipeline, and executes the quarantined test evaluation **exactly once** to produce the final 15×15 test confusion matrix and frozen predictions. **Severity-weighted metrics, cost matrix weights, and severity scoring belong strictly to Stage E**. |
| **Execution Environment** | **Local Python Virtual Environment** (`<project_root>\NIDS_Project\.venv\Scripts\python.exe`, Python 3.12.10, `scikit-learn` 1.9.0, `pandas` 3.0.5, `numpy` 2.5.2). Multi-core CPU acceleration utilized via `joblib`/`n_jobs=-1`. |

---

## 0. How to Use This Document

Stage D consists of five sequential, strictly separated sub-stages executed strictly one at a time. Each sub-stage produces sealed, machine-readable JSON records and auditable Markdown reports. Do not skip ahead or combine sub-stages.

| Sub-stage | Name | Purpose | Output Artifacts |
|---|---|---|---|
| **D.1** | **Pipeline Infrastructure & Runtime Calibration** | Implement leakage-free fold iterator, model wrappers, model-specific scaling (`RobustScaler` for Logistic Regression; unscaled raw features for Decision Tree and Random Forest), and execute a runtime calibration benchmark to establish per-fold timing before the full run. | `stage_d_utils.py`, `stage_d1_pipeline_setup.py`, `D1_pipeline_setup_report.{md,json}` |
| **D.2** | **Tier-1 Comprehensive Benchmark (21 Configurations)** | Train and evaluate all 3 candidate models across all 7 feature configurations using 5-fold CV under the natural class distribution (`class_weight=None`). Generate fold-level distributions for Macro-F1, MCC, per-class metrics, and confusion matrices (105 fold fits). | `stage_d2_tier1_benchmark.py`, `D2_tier1_benchmark_report.{md,json}`, `tier1_fold_metrics.parquet` |
| **D.3** | **Class-Imbalance Mitigation Benchmark** | Evaluate cost-sensitive balanced class weighting (`class_weight='balanced'`) across all 21 configurations across 5 folds (105 fold fits). Conduct paired Wilcoxon signed-rank tests against the natural baseline (D.2) to evaluate minority vs majority trade-offs. | `stage_d3_imbalance_benchmark.py`, `D3_imbalance_benchmark_report.{md,json}`, `imbalance_comparison_summary.parquet` |
| **D.4** | **Tier-2 Targeted Tuning & Model Selection** | Rank all 42 configurations from D.2 + D.3, select the **top 3 model-feature-imbalance configurations**, and execute targeted hyperparameter tuning across 5 folds. Apply the locked selection hierarchy to freeze the single winning pipeline. | `stage_d4_tuning_selection.py`, `D4_tuning_and_selection_report.{md,json}`, `frozen_model_spec.json` |
| **D.5** | **Quarantined Test Evaluation & Decision Record** | Train the final frozen model pipeline on the entire 1.76M training partition. Evaluate **exactly once** on the quarantined 378,112-row test partition. Generate test predictions once and reuse unchanged for Stage D conventional metrics and Stage E severity analysis. Seal the Stage D Decision Record. | `stage_d5_test_evaluation.py`, `D5_test_evaluation_report.{md,json}`, `test_confusion_matrix.parquet`, `stage_d_decision_record.{md,json}` |

**Universal Failure-Mode Rule:** If any run encounters an unexpected exception, non-finite loss, class collapse in any fold, or a violation of Stage C boundary governance (e.g., test partition leakage), **immediately halt execution and report the exact discrepancy.** Do not attempt automatic repair or silent workaround.

---

## 1. Locked Stage D Requirements & Design Boundaries

### 1.1. 15-Class Multi-Class Evaluation Setup
- **Class Labels ($N_c = 15$):** Exactly the 15 classes verified in Stage C:
  1. `BENIGN` (Reference / Majority class, ~80.3%)
  2. `Bot`
  3. `DDoS`
  4. `DoS GoldenEye`
  5. `DoS Hulk`
  6. `DoS Slowhttptest`
  7. `DoS slowloris`
  8. `FTP-Patator`
  9. `Heartbleed` (Extreme minority, 11 total samples, 8 train / 2 val / 1 test; 1–2 per fold)
  10. `Infiltration` (Extreme minority, 36 total samples, 25 train / 6 val / 5 test; 5 per fold)
  11. `PortScan`
  12. `SSH-Patator`
  13. `Web Attack – Brute Force`
  14. `Web Attack – Sql Injection` (Minority, 21 total samples, 15 train / 3 val / 3 test; 3 per fold)
  15. `Web Attack – XSS`
- **Class Representation Invariant:** Every CV fold (352,907 val rows each) is guaranteed to contain all 15 classes (Sub-stage C.1 audit).

### 1.2. Candidate Models (Chapter 6 Table 6.1)
1. **Decision Tree (`Decision_Tree`):** Interpretable, low-cost baseline (Maseer et al., 2021).
2. **Random Forest (`Random_Forest`):** Primary robustness baseline (Pekar & Jozsa, 2024).
3. **Regularised Linear Classifier (`Logistic_Regression`):** Sanity-check / lower-bound baseline (Chapter 6 §6.3.2).

*Explicit Scope Exclusions:* Deep sequential models (LSTM, GRU, CNN, Transformers) and RL architectures are explicitly excluded per Chapter 3 §3.5.3 and Chapter 6 §6.3.2.

### 1.3. Implementation-Selected Baseline Parameters (Tier 1)
*Note on Governance:* Chapter 6 explicitly states that specific software hyperparameters and search ranges are implementation-level decisions reserved for execution. The following standard, reproducible baselines are selected for Tier 1:
- **Decision Tree:** `criterion='gini'`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `random_state=42`.
- **Random Forest:** `n_estimators=100`, `criterion='gini'`, `max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `max_features='sqrt'`, `n_jobs=-1`, `random_state=42`.
- **Logistic Regression:** `solver='lbfgs'`, `C=1.0`, `max_iter=1000`, `random_state=42`, scaled with `RobustScaler`.

### 1.4. Feature Configurations (Neutral Handoff from Stage C.5)
Stage D evaluates candidate models across all 7 sealed configurations from `stage_d_handoff_contract.json`:
1. `GA_subset_k10` (10 features, Seed 0)
2. `IG_subset_k10` (10 features, Info Gain top-10)
3. `GA_subset_k23` (23 features, Seed 4)
4. `IG_subset_k23` (23 features, Info Gain top-23)
5. `GA_subset_k40` (40 features, Seed 2)
6. `IG_subset_k40` (40 features, Info Gain top-40)
7. `Full_69` (All 69 cleaned candidate features baseline)

### 1.5. Preprocessing & Leakage Controls (Inherited from Stage C)
1. **Directive 1 (Imbalance Isolation):** Any class-weighting or imbalance mitigation must be computed strictly on the training partition/fold.
2. **Directive 2 (Preprocessing Isolation):** Scalers must be fitted strictly inside training folds; validation and test sets must only be transformed using training-fitted parameters.
3. **Directive 3 (Natural Test/Val Distribution):** Validation and test partitions must never be resampled or altered; they preserve the authentic, severe class imbalance.
4. **Directive 4 (Quarantined Test Set):** The test set (378,112 rows) remains untouched until the single final frozen-model evaluation.
5. **Model-Specific Scaling Strategy:**
   - `Logistic_Regression`: Preprocessed using `RobustScaler` (median/IQR scaling) fitted strictly on the training portion to handle extreme heavy-tailed network flow metrics.
   - `Decision_Tree` and `Random_Forest`: Evaluated on unscaled raw features, leveraging their inherent scale-invariance and preserving exact split boundaries.

### 1.6. Evaluation Metric Definitions
- **Macro-F1 (Primary Optimization Metric):** Unweighted arithmetic mean of per-class F1 scores:
  $$\text{Macro-F1} = \frac{1}{15} \sum_{c=1}^{15} \text{F1}_c, \quad \text{where } \text{F1}_c = \frac{2 \cdot P_c \cdot R_c}{P_c + R_c}$$
  Treats all 15 classes equally, directly exposing minority class detection failures.
- **Multiclass Matthews Correlation Coefficient (MCC):** Computed from the full 15×15 confusion matrix $C$ via Gorodkin (2004):
  $$\text{MCC} = \frac{\sum_{k,l,m} C_{kk} C_{lm} - C_{kl} C_{mk}}{\sqrt{\sum_k \left(\sum_l C_{kl}\right) \left(\sum_{k' \ne k} \sum_{l'} C_{k'l'}\right)} \sqrt{\sum_k \left(\sum_l C_{lk}\right) \left(\sum_{k' \ne k} \sum_{l'} C_{l'k'}\right)}}$$
- **Per-Class Metrics:** Precision ($P_c$), Recall ($R_c$), F1 ($F1_c$), and Support ($N_c$) for each of the 15 classes.
- **Worst-Class Recall:** $\min_{c} R_c$ across all 15 classes, protecting minority classes against complete detection failure.
- **Confusion Matrix:** Full 15×15 integer cross-tabulation ($C_{ij} = \text{true } i, \text{predicted } j$).
- **One-vs-Rest ROC-AUC:** Macro-averaged ROC-AUC using predicted class probabilities.
- **Accuracy:** Overall accuracy reported strictly for literature comparability.

### 1.7. Cross-Validation & Statistical Testing Protocol
- **CV Structure:** 5-fold cross-validation on the 1,764,535 training rows using `data/stage_b/partitions/cv_fold_manifest.parquet`. Each fold holds 1,411,628 train rows and 352,907 validation rows.
- **Distributional Reporting:** Mean, standard deviation, minimum, and maximum across the 5 folds.
- **Hypothesis Testing:** Exact paired Wilcoxon signed-rank test ($n=5$ paired fold observations).
  - *Role of Testing:* Statistical testing provides supporting evidence for whether the observed paired difference is distinguishable from zero under the five-fold comparison; it does not by itself mechanically determine the winning model.
  - *Reported Quantities:* Paired fold differences, Wilcoxon test statistic $W$, exact $p$-value, median difference, and fold spread (Cohen's $d$ is omitted).

### 1.8. Imbalance Handling Constraints
- Benchmarked as an explicit dimension: **Natural Unweighted Distribution (`class_weight=None`) vs. Cost-Sensitive Balanced Class Weighting (`class_weight='balanced'`)**.
- `class_weight='balanced'` assigns weights inversely proportional to class frequencies:
  $$w_c = \frac{N_{\text{train}}}{15 \times N_c}$$
- Avoids synthetic sample artifacts on extreme minority classes (Heartbleed has only 6–7 samples per training fold) and avoids excessive memory consumption.

### 1.9. Tier-2 Tuning Strategy (Top-3 Selection)
- **Top-3 Configuration Filter:** From the 42 configurations evaluated in Tier 1 (21 under Natural + 21 under Balanced), select the **top 3 model-feature-imbalance configurations** ranked by 5-fold CV Macro-F1 $\to$ MCC $\to$ worst-class recall.
- **Targeted Grids:** Search focused hyperparameter grids across the 5 folds exclusively for these 3 selected configurations.

### 1.10. Final Stage D Model Selection Hierarchy
The winning frozen model pipeline is selected according to the following strict hierarchy:
1. **Highest mean 5-fold validation Macro-F1** (primary indicator of balanced multi-class detection).
2. **Highest mean 5-fold validation Multiclass MCC** (secondary indicator of confusion matrix discrimination).
3. **Better worst-class recall** ($\min_c R_c$, safeguarding rare attack classes like Heartbleed and Infiltration).
4. **Lower fold-to-fold standard deviation** (preference for stability across folds).
5. **Deterministic tie-breaking:** Lower feature budget $k \to$ lower inference latency $\to$ alphabetical model name.

### 1.11. Quarantined Test Set Evaluation Policy & Stage D $\to$ E Boundary
- The test partition (378,112 rows in `partition_manifest.parquet` where `partition == 'test'`) is quarantined.
- The single winning frozen model pipeline is trained on the full 1.76M training partition and evaluated **exactly once** on the test partition.
- **Airtight D $\to$ E Boundary Directive:** Final frozen-model test predictions ($\hat{y}_{\text{test}}$ and predicted probabilities) are generated **once**; these exact frozen predictions are reused unchanged for all Stage D conventional metrics and Stage E severity analysis. **No second prediction run or test-based tuning is permitted.**

---

## 2. Directory Structure & Deliverables

```text
d:\ENGR\NIDS\
├── Documents\
│   ├── 07_Evaluation_Protocol.md          # Governing Stage C authority
│   └── 08_ModelDev_SeverityEvaluation.md   # Governing Stage D/E authority
├── Implmentation_Plan\
│   ├── Stage_C_Implementation_Spec.md     # Sealed Stage C specification
│   └── Stage_D_Implementation_Spec.md     # This document
└── NIDS_Project\
    ├── data\
    │   ├── cleaned\cleaned_dataset.parquet
    │   ├── stage_b\partitions\*.parquet
    │   ├── stage_c\stage_d_handoff_contract.json
    │   └── stage_d\
    │       ├── D1_pipeline_setup_report.{md,json}
    │       ├── D2_tier1_benchmark_report.{md,json}
    │       ├── tier1_fold_metrics.parquet
    │       ├── D3_imbalance_benchmark_report.{md,json}
    │       ├── imbalance_comparison_summary.parquet
    │       ├── D4_tuning_and_selection_report.{md,json}
    │       ├── frozen_model_spec.json
    │       ├── D5_test_evaluation_report.{md,json}
    │       ├── test_confusion_matrix.parquet
    │       ├── stage_d_decision_record.{md,json}
    │       └── models\
    │           └── final_frozen_pipeline.joblib
    └── scripts\
        ├── stage_d_utils.py               # Shared metrics, scaling, and fold iterator
        ├── stage_d1_pipeline_setup.py     # Sub-stage D.1 setup & calibration
        ├── stage_d2_tier1_benchmark.py    # Sub-stage D.2 21-configuration benchmark
        ├── stage_d3_imbalance_benchmark.py# Sub-stage D.3 class-imbalance comparison
        ├── stage_d4_tuning_selection.py   # Sub-stage D.4 top-3 tuning & selection
        └── stage_d5_test_evaluation.py    # Sub-stage D.5 single frozen test evaluation
```

---

## 3. Sub-stage D.1: Pipeline Infrastructure & Runtime Calibration

### 3.1 Objective
Construct the shared Stage D execution engine: load dataset and fold manifests, enforce model-specific scaling (`RobustScaler` strictly inside training folds for Logistic Regression; pass-through unscaled features for Decision Tree and Random Forest), implement multiclass metric calculators (Macro-F1, Gorodkin MCC, per-class stats, 15×15 confusion matrix), verify compliance with Stage C boundary governance, and execute a runtime calibration check to benchmark per-fold execution latency.

### 3.2 Technical Requirements
1. **Fold Data Provider (`stage_d_utils.py`):**
   - Ingest `cleaned_dataset.parquet` and `cv_fold_manifest.parquet`.
   - Function `get_fold_data(fold_idx, feature_names, scale_features=False)`:
     - Splits into `X_train_fold` (1,411,628 rows), `y_train_fold`, `X_val_fold` (352,907 rows), `y_val_fold`.
     - If `scale_features=True`: fit `RobustScaler` on `X_train_fold` only, transform `X_train_fold` and `X_val_fold`.
     - If `scale_features=False`: return raw numpy/pandas matrices without scaling.
2. **Metric Engine (`stage_d_utils.py`):**
   - `compute_multiclass_metrics(y_true, y_pred, y_prob=None, class_labels=ALL_15_CLASSES)`:
     - Returns Macro-F1, Multiclass MCC, Macro-Precision, Macro-Recall, Worst-Class Recall, Accuracy, per-class breakdowns, and 15×15 integer confusion matrix.
3. **Boundary Verification:**
   - Verify that `RobustScaler` parameters are derived solely from the training portion.
   - Confirm that validation labels maintain identical frequency counts to the manifest (Directive 3).
4. **Runtime Calibration Step (`stage_d1_pipeline_setup.py`):**
   - Fit 1 fold of `Decision_Tree`, `Random_Forest` (100 trees), and `Logistic_Regression` on a 10-feature subset (`GA_subset_k10`).
   - Measure exact fit time, memory footprint, and validation prediction latency.
   - Project total execution runtime for D.2 (105 fold fits) and D.3 (105 fold fits) to establish execution feasibility.

### 3.3 Deliverables
- `NIDS_Project/scripts/stage_d_utils.py`
- `NIDS_Project/scripts/stage_d1_pipeline_setup.py`
- `NIDS_Project/data/stage_d/D1_pipeline_setup_report.json`
- `NIDS_Project/data/stage_d/D1_pipeline_setup_report.md`

---

## 4. Sub-stage D.2: Tier-1 Comprehensive Benchmark (21 Configurations)

### 4.1 Objective
Execute the full factorial benchmark of all 3 candidate models across all 7 feature configurations using 5-fold cross-validation under the natural class distribution (`class_weight=None`).

### 4.2 Experimental Grid (21 Model-Feature Combinations)
| Model | Feature Subsets ($k$) | Total Configurations | Total Fold Fits |
|---|---|:---:|:---:|
| **Decision Tree** | `GA_k10`, `IG_k10`, `GA_k23`, `IG_k23`, `GA_k40`, `IG_k40`, `Full_69` | 7 | 35 |
| **Random Forest** | `GA_k10`, `IG_k10`, `GA_k23`, `IG_k23`, `GA_k40`, `IG_k40`, `Full_69` | 7 | 35 |
| **Logistic Regression** | `GA_k10`, `IG_k10`, `GA_k23`, `IG_k23`, `GA_k40`, `IG_k40`, `Full_69` | 7 | 35 |
| **Total** | | **21** | **105** |

### 4.3 Execution Details
- All models use implementation-selected baseline hyperparameters (Section 1.3).
- For each configuration and fold, record:
  - Training time ($s$) and inference latency ($\mu s / \text{flow}$).
  - Validation Macro-F1, Multiclass MCC, Worst-Class Recall, Accuracy.
  - 15×15 integer confusion matrix.
  - Per-class F1 scores (highlighting `Heartbleed`, `Infiltration`, `SQL Injection`).

### 4.4 Deliverables
- `NIDS_Project/scripts/stage_d2_tier1_benchmark.py`
- `NIDS_Project/data/stage_d/tier1_fold_metrics.parquet`
- `NIDS_Project/data/stage_d/D2_tier1_benchmark_report.json`
- `NIDS_Project/data/stage_d/D2_tier1_benchmark_report.md`

---

## 5. Sub-stage D.3: Class-Imbalance Mitigation Benchmark

### 5.1 Objective
Benchmark cost-sensitive balanced class weighting (`class_weight='balanced'`) across all 21 configurations across the 5 CV folds (105 fold fits). Evaluate the trade-off between minority class recall and majority class false-alarm rates against the unweighted baseline from D.2.

### 5.2 Implementation & Statistical Comparison
- Re-run the 21 configurations across 5 folds with `class_weight='balanced'`.
- For each model and feature subset, pair the 5 fold observations from D.2 (`class_weight=None`) with the 5 fold observations from D.3 (`class_weight='balanced'`).
- Compute paired fold differences $\Delta_f = \text{Macro-F1}_{\text{balanced}, f} - \text{Macro-F1}_{\text{natural}, f}$.
- Compute exact paired Wilcoxon signed-rank test statistic $W$, exact $p$-value, median paired difference, and fold spread.
- Record per-class recall shifts, specifically analyzing whether balanced weighting successfully activates detection of `Heartbleed` and `Infiltration`.

### 5.3 Deliverables
- `NIDS_Project/scripts/stage_d3_imbalance_benchmark.py`
- `NIDS_Project/data/stage_d/imbalance_comparison_summary.parquet`
- `NIDS_Project/data/stage_d/D3_imbalance_benchmark_report.json`
- `NIDS_Project/data/stage_d/D3_imbalance_benchmark_report.md`

---

## 6. Sub-stage D.4: Tier-2 Targeted Tuning & Model Selection

### 6.1 Top-3 Configuration Selection
From the 42 configurations evaluated in D.2 (Natural) and D.3 (Balanced), rank all candidates using the locked primary criteria:
1. Mean 5-fold Macro-F1
2. Mean 5-fold MCC
3. Worst-class recall

Select the **top 3 model-feature-imbalance configurations** to advance to Tier-2 targeted tuning.

### 6.2 Targeted Parameter Grids (Exclusively on Top-3 Candidates)
Targeted grids tailored to candidate model types:
- **Random Forest (if in Top 3):**
  - `n_estimators`: `[100, 200]`
  - `max_depth`: `[20, 30, None]`
  - `min_samples_split`: `[2, 5]`
- **Decision Tree (if in Top 3):**
  - `max_depth`: `[15, 25, None]`
  - `min_samples_split`: `[2, 5, 10]`
- **Logistic Regression (if in Top 3):**
  - `C`: `[0.01, 0.1, 1.0, 10.0]`

### 6.3 Final Model Selection
Apply the locked 5-level selection hierarchy (Section 1.10) to identify and freeze the single winning pipeline. Generate `frozen_model_spec.json` recording the winning model architecture, feature subset, scaling parameter, and optimal hyperparameters.

### 6.4 Deliverables
- `NIDS_Project/scripts/stage_d4_tuning_selection.py`
- `NIDS_Project/data/stage_d/D4_tuning_and_selection_report.json`
- `NIDS_Project/data/stage_d/D4_tuning_and_selection_report.md`
- `NIDS_Project/data/stage_d/frozen_model_spec.json`

---

## 7. Sub-stage D.5: Quarantined Test Evaluation & Decision Record

### 7.1 Objective
Train the single selected frozen model pipeline on the entire 1,764,535-row training partition. Evaluate **exactly once** against the quarantined 378,112-row test partition. Generate test predictions once, reuse them for Stage D conventional reporting and Stage E severity analysis, and seal the Stage D Decision Record.

### 7.2 Execution Protocol
1. **Fit on Full Training Partition:**
   - Ingest all 1,764,535 rows where `partition == 'train'`.
   - Restrict to winning feature subset $k^*$.
   - If model is Logistic Regression: fit `RobustScaler` on the full training partition.
   - Fit winning model using locked optimal hyperparameters.
   - Save serialized pipeline to `models/final_frozen_pipeline.joblib`.
2. **Single Quarantined Test Evaluation:**
   - Ingest 378,112 rows where `partition == 'test'`.
   - Transform features using the training-fitted scaler (if applicable).
   - Generate test predictions $\hat{y}_{\text{test}}$ and predicted probabilities $\hat{P}_{\text{test}}$.
   - Compute final test metrics: Macro-F1, Multiclass MCC, Worst-Class Recall, Accuracy, Macro-Precision, Macro-Recall, per-class metrics, one-vs-rest ROC-AUC.
   - Generate the authoritative 15×15 integer test confusion matrix and export to `test_confusion_matrix.parquet`.
3. **Stage D $\to$ E Handoff & Sealing:**
   - Seal `stage_d_decision_record.{md,json}`.
   - Guarantee that Stage E will directly consume `test_confusion_matrix.parquet` without re-running predictions.

### 7.3 Deliverables
- `NIDS_Project/scripts/stage_d5_test_evaluation.py`
- `NIDS_Project/data/stage_d/models/final_frozen_pipeline.joblib`
- `NIDS_Project/data/stage_d/test_confusion_matrix.parquet`
- `NIDS_Project/data/stage_d/D5_test_evaluation_report.json`
- `NIDS_Project/data/stage_d/D5_test_evaluation_report.md`
- `NIDS_Project/data/stage_d/stage_d_decision_record.json`
- `NIDS_Project/data/stage_d/stage_d_decision_record.md`

---

## 8. Stage D Output Contract & Verification Checklist

| Gate # | Check Description | Verification Command / Target | Pass Condition |
|---|---|---|---|
| **G-D.1** | **Dataset & Split Invariance** | SHA-256 hash check | Cleaned dataset and manifests match Stage C hashes |
| **G-D.2** | **Full 21-Configuration Coverage** | Inspect `tier1_fold_metrics.parquet` | Exactly $21 \times 5 = 105$ completed fold evaluations |
| **G-D.3** | **Imbalance Benchmark Completed** | Inspect `D3_imbalance_benchmark_report.json` | Exact Wilcoxon tests completed for all 21 pairs |
| **G-D.4** | **Top-3 Selection Documented** | Inspect `frozen_model_spec.json` | Top-3 ranked explicitly by Macro-F1 $\to$ MCC $\to$ worst-class recall |
| **G-D.5** | **No Test Set Leakage during Tuning** | Audit script logs & code paths | Zero test partition row accessed prior to Sub-stage D.5 |
| **G-D.6** | **Single Test Prediction Run** | Inspect `test_confusion_matrix.parquet` | Exactly 1 evaluation run on 378,112 test rows; row sum = 378,112 |
| **G-D.7** | **Deterministic Reproducibility** | Verify seed parameters | All models executed with `random_state=42` |

---

**STAGE D IMPLEMENTATION SPECIFICATION FROZEN.**  
**Status: Signed off and authorized for Sub-stage D.1 execution.**
