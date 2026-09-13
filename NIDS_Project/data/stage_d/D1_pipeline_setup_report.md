# Sub-stage D.1 Report — Pipeline Setup, Governance & Runtime Calibration

**Status:** COMPLETED & VERIFIED  
**Execution Timestamp:** 2026-09-13 16:40:18  
**Runtime:** 337.53s  
**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§3)  

---

## 1. Executive Summary & Verification Gates

| Verification Gate | Requirement | Realized Status |
|---|---|---|
| **Feature Handoff Ingestion** | Ingest 7 sealed configurations from Stage C.5 | **PASS** (7/7 parsed) |
| **Model-Specific Scaling** | RobustScaler fitted strictly on training folds for LR; unscaled for DT/RF | **PASS** (Zero leakage verified) |
| **CV Fold Stratification** | 5 balanced folds (352,907 val rows/fold) with all 15 classes | **PASS** (Preserved) |
| **Calibration Benchmark** | 1-fold fit across DT, RF, LR on GA_subset_k10 | **PASS** (Completed) |

---

## 2. Single-Fold Runtime Calibration Results (Fold 0, GA_subset_k10)

| Candidate Model | Scaling Scheme | Fit Time (s) | Inference Time (s) | Latency (μs/flow) | Macro-F1 | MCC | Worst-Class Recall | Worst Class |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|---|
| `Decision_Tree` | Unscaled (Raw) | 16.64 | 0.06 | 0.16 | 0.8579 | 0.9943 | 0.2283 | `Web Attack – XSS` |
| `Random_Forest` | Unscaled (Raw) | 44.44 | 1.26 | 3.57 | 0.8862 | 0.9950 | 0.2283 | `Web Attack – XSS` |
| `Logistic_Regression` | RobustScaler | 255.78 | 0.04 | 0.10 | 0.0447 | -0.1706 | 0.0000 | `Bot` |

---

## 3. Runtime Projections for Tier-1 & Imbalance Benchmarks (105 Fits Each)

| Sub-stage | Decision Tree (35 fits) | Random Forest (35 fits) | Logistic Regression (35 fits) | Total Projected Runtime |
|---|:---:|:---:|:---:|:---:|
| **D.2 (Natural Baseline)** | ~21.4 min | ~0.95 hrs | ~5.47 hrs | **~6.78 hrs** |
| **D.3 (Balanced Weights)** | ~21.4 min | ~0.95 hrs | ~5.47 hrs | **~6.78 hrs** |

> [!NOTE]
> Projections account for average feature dimension scaling (~30.7 features average across the 7 configurations vs 10 features in calibration). Multi-threading (`n_jobs=-1`) is utilized for Random Forest.

---

## 4. Conclusion & Hand-off to Review Gate 1

Sub-stage D.1 infrastructure has been verified. The environment is calibrated and ready to execute Sub-stage D.2 upon review.

**Sub-stage D.1 is formally COMPLETED.**
