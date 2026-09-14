# Stage D Decision Record — Model Development & Comparative Evaluation

**Status:** COMPLETED, VERIFIED & SEALED  
**Execution Timestamp:** 2026-09-14 06:10:15  
**Governing Authority:** `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6)  

---

## 1. Executive Summary & Sub-stage Outcomes

| Sub-stage | Focus | Outcome / Sealed Status | Primary Artifacts |
|---|---|---|---|
| **D.1 Pipeline Infrastructure** | Preprocessing, governance & calibration | **PASSED & SEALED**<br>• Model-specific scaling isolated<br>• 1-fold calibration benchmark logged | `D1_pipeline_setup_report.{md,json}` |
| **D.2 Tier-1 Benchmark** | 21 configurations × 5 folds (Natural) | **PASSED & SEALED**<br>• 105 fold evaluations completed<br>• League table compiled | `tier1_fold_metrics.parquet`<br>`D2_tier1_benchmark_report.{md,json}` |
| **D.3 Imbalance Benchmark** | 21 configurations × 5 folds (Balanced) | **PASSED & SEALED**<br>• 105 balanced fits completed<br>• Exact Wilcoxon tests completed<br>• Top 3 configurations selected | `imbalance_comparison_summary.parquet`<br>`D3_imbalance_benchmark_report.{md,json}` |
| **D.4 Targeted Tuning** | Grid search on Top 3 configurations | **PASSED & SEALED**<br>• Targeted optimization across 5 folds<br>• 5-tier selection hierarchy applied<br>• Single winning pipeline frozen | `frozen_model_spec.json`<br>`D4_tuning_and_selection_report.{md,json}` |
| **D.5 Quarantined Test Eval** | Full train fit & single test evaluation | **PASSED & SEALED**<br>• Trained on 1,764,535 rows<br>• Evaluated once on 378,112 test rows<br>• Authoritative 15×15 confusion matrix generated | `test_confusion_matrix.parquet`<br>`D5_test_evaluation_report.{md,json}`<br>`stage_d_decision_record.{md,json}` |

---

## 2. Winning Frozen Model Configuration

- **Model Architecture:** `Random_Forest`
- **Feature Configuration:** `GA_subset_k23` ($k = 23$)
- **Class Weighting:** `balanced`
- **Hyperparameters:** `{"n_estimators": 100, "max_depth": null, "min_samples_split": 5}`
- **Final Test Macro-F1:** **0.89843**
- **Final Test MCC:** **0.99491**
- **Final Test Accuracy:** **0.99846**

---

## 3. Formal Sign-off & Stage E Authorization

Stage D is complete. All conventional model development, tuning, and testing objectives are satisfied.

**STAGE D IS FULLY SEALED. STAGE E (SEVERITY-AWARE ASSESSMENT) IS AUTHORIZED TO PROCEED.**
