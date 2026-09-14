# Sub-stage D.2 Report — Tier-1 Comprehensive Benchmark (Natural Baseline)

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-13 17:16:27  
**Total Runtime:** 1.81 hours (6506.9s)  
**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§4)  

---

## 1. Executive Summary & Ranked Configuration League Table

All 21 model-feature configurations evaluated across 5 folds under natural class distribution (`class_weight=None`).

| Rank | Candidate Model | Feature Configuration | $k$ | Macro-F1 (Mean ± SD) | MCC (Mean ± SD) | Worst-Class Recall | Accuracy | Avg Fit Time |
|:---:|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **1** | `Decision_Tree` | `GA_subset_k23` | 23 | **0.8689 ± 0.0375** | 0.9936 ± 0.0002 | 0.2601 | 0.9981 | 15.3s |
| **2** | `Random_Forest` | `GA_subset_k23` | 23 | **0.8676 ± 0.0197** | 0.9948 ± 0.0003 | 0.1385 | 0.9984 | 37.8s |
| **3** | `Random_Forest` | `IG_subset_k40` | 40 | **0.8660 ± 0.0212** | 0.9940 ± 0.0004 | 0.2051 | 0.9982 | 95.0s |
| **4** | `Decision_Tree` | `IG_subset_k40` | 40 | **0.8600 ± 0.0369** | 0.9935 ± 0.0003 | 0.2147 | 0.9980 | 53.8s |
| **5** | `Decision_Tree` | `Full_69` | 69 | **0.8540 ± 0.0244** | 0.9937 ± 0.0003 | 0.2000 | 0.9981 | 85.3s |
| **6** | `Random_Forest` | `IG_subset_k23` | 23 | **0.8517 ± 0.0266** | 0.9943 ± 0.0002 | 0.1238 | 0.9983 | 53.5s |
| **7** | `Random_Forest` | `GA_subset_k10` | 10 | **0.8498 ± 0.0305** | 0.9955 ± 0.0003 | 0.0830 | 0.9987 | 23.4s |
| **8** | `Random_Forest` | `Full_69` | 69 | **0.8485 ± 0.0291** | 0.9943 ± 0.0004 | 0.1319 | 0.9983 | 97.5s |
| **9** | `Random_Forest` | `GA_subset_k40` | 40 | **0.8373 ± 0.0118** | 0.9917 ± 0.0003 | 0.1216 | 0.9975 | 63.6s |
| **10** | `Decision_Tree` | `IG_subset_k23` | 23 | **0.8344 ± 0.0282** | 0.9940 ± 0.0003 | 0.2000 | 0.9982 | 23.3s |
| **11** | `Decision_Tree` | `GA_subset_k10` | 10 | **0.8230 ± 0.0308** | 0.9949 ± 0.0004 | 0.0457 | 0.9985 | 6.9s |
| **12** | `Decision_Tree` | `GA_subset_k40` | 40 | **0.8104 ± 0.0270** | 0.9910 ± 0.0005 | 0.0667 | 0.9973 | 35.1s |
| **13** | `Decision_Tree` | `IG_subset_k10` | 10 | **0.7172 ± 0.0164** | 0.9647 ± 0.0011 | 0.0044 | 0.9895 | 9.9s |
| **14** | `Random_Forest` | `IG_subset_k10` | 10 | **0.7115 ± 0.0109** | 0.9650 ± 0.0011 | 0.0000 | 0.9896 | 43.8s |
| **15** | `Logistic_Regression` | `IG_subset_k40` | 40 | **0.3700 ± 0.0379** | 0.8429 ± 0.0049 | 0.0000 | 0.9552 | 628.3s |
| **16** | `Logistic_Regression` | `IG_subset_k23` | 23 | **0.2782 ± 0.0102** | 0.7035 ± 0.0027 | 0.0000 | 0.9197 | 633.6s |
| **17** | `Logistic_Regression` | `IG_subset_k10` | 10 | **0.1834 ± 0.0147** | 0.7172 ± 0.0017 | 0.0000 | 0.9231 | 391.2s |
| **18** | `Logistic_Regression` | `GA_subset_k40` | 40 | **0.1290 ± 0.0173** | 0.2215 ± 0.0139 | 0.0000 | 0.6082 | 520.7s |
| **19** | `Logistic_Regression` | `Full_69` | 69 | **0.1234 ± 0.0155** | 0.2429 ± 0.0035 | 0.0000 | 0.6358 | 555.2s |
| **20** | `Logistic_Regression` | `GA_subset_k23` | 23 | **0.0542 ± 0.0029** | -0.0382 ± 0.0292 | 0.0000 | 0.5168 | 437.0s |
| **21** | `Logistic_Regression` | `GA_subset_k10` | 10 | **0.0449 ± 0.0003** | -0.1658 ± 0.0047 | 0.0000 | 0.5010 | 186.8s |

---

## 2. Key Findings & Observations

1. **Tree vs Ensemble vs Linear Baseline:** Random Forest and Decision Tree demonstrated strong multi-class discrimination across all budgets.
2. **Feature Subset Dimension Scaling:** High-budget subsets evaluated alongside compact GA subsets.
3. **Minority Class Behavior under Natural Distribution:** Baseline performance documented for rare attacks before imbalance mitigation.

---

## 3. Hand-off to Sub-stage D.3

The natural baseline has been sealed in `data/stage_d/tier1_fold_metrics.parquet`. Ready to execute Sub-stage D.3 (Class-Imbalance Benchmark with `class_weight='balanced'`).

**Sub-stage D.2 is formally COMPLETED.**
