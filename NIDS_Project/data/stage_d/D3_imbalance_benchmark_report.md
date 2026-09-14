# Sub-stage D.3 Report — Class-Imbalance Mitigation Benchmark & Top-3 Selection

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-13 23:25:17  
**Total Runtime:** 5.03 hours (18104.8s)  
**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§5)  

---

## 1. Top 3 Configurations Advancing to Tier-2 Targeted Tuning

Ranked across all 42 candidates (21 Natural vs 21 Balanced) via Macro-F1 → MCC → Worst-Class Recall:

| Rank | Model | Feature Configuration | $k$ | Class Weighting | Macro-F1 (Mean ± SD) | MCC (Mean) | Worst-Class Recall |
|:---:|---|---|:---:|:---:|:---:|:---:|:---:|
| **1** | `Decision_Tree` | `Full_69` | 69 | `balanced` | **0.8856 ± 0.0317** | 0.9941 | 0.2967 |
| **2** | `Decision_Tree` | `GA_subset_k23` | 23 | `balanced` | **0.8848 ± 0.0351** | 0.9939 | 0.3157 |
| **3** | `Random_Forest` | `GA_subset_k23` | 23 | `balanced` | **0.8837 ± 0.0254** | 0.9949 | 0.3017 |

---

## 2. Statistical Wilcoxon Paired Comparison (Balanced vs Natural Baseline)

| Model | Feature Config | $k$ | Natural Macro-F1 | Balanced Macro-F1 | $\Delta$ Macro-F1 | Wilcoxon $W$ | Exact $p$-value | Preferred |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `Decision_Tree` | `GA_subset_k10` | 10 | 0.8230 | 0.8650 | **+0.0420** | 1.0 | 0.1250 | `balanced` |
| `Decision_Tree` | `Full_69` | 69 | 0.8540 | 0.8856 | **+0.0316** | 1.0 | 0.1250 | `balanced` |
| `Logistic_Regression` | `IG_subset_k23` | 23 | 0.2782 | 0.3083 | **+0.0302** | 0.0 | 0.0625 | `balanced` |
| `Random_Forest` | `Full_69` | 69 | 0.8485 | 0.8658 | **+0.0173** | 5.0 | 0.6250 | `balanced` |
| `Decision_Tree` | `IG_subset_k23` | 23 | 0.8344 | 0.8509 | **+0.0164** | 6.0 | 0.8125 | `balanced` |
| `Random_Forest` | `GA_subset_k23` | 23 | 0.8676 | 0.8837 | **+0.0161** | 4.0 | 0.4375 | `balanced` |
| `Decision_Tree` | `GA_subset_k23` | 23 | 0.8689 | 0.8848 | **+0.0159** | 5.0 | 0.6250 | `balanced` |
| `Random_Forest` | `GA_subset_k10` | 10 | 0.8498 | 0.8657 | **+0.0159** | 3.0 | 0.3125 | `balanced` |
| `Decision_Tree` | `IG_subset_k40` | 40 | 0.8600 | 0.8719 | **+0.0119** | 5.0 | 0.6250 | `balanced` |
| `Random_Forest` | `IG_subset_k23` | 23 | 0.8517 | 0.8608 | **+0.0092** | 6.0 | 0.8125 | `balanced` |
| `Random_Forest` | `IG_subset_k40` | 40 | 0.8660 | 0.8680 | **+0.0021** | 5.0 | 0.6250 | `balanced` |
| `Logistic_Regression` | `IG_subset_k10` | 10 | 0.1834 | 0.1782 | **-0.0052** | 7.0 | 1.0000 | `natural` |
| `Logistic_Regression` | `IG_subset_k40` | 40 | 0.3700 | 0.3440 | **-0.0261** | 3.0 | 0.3125 | `natural` |
| `Logistic_Regression` | `GA_subset_k10` | 10 | 0.0449 | 0.0137 | **-0.0313** | 0.0 | 0.0625 | `natural` |
| `Logistic_Regression` | `GA_subset_k23` | 23 | 0.0542 | 0.0186 | **-0.0357** | 0.0 | 0.0625 | `natural` |
| `Decision_Tree` | `GA_subset_k40` | 40 | 0.8104 | 0.7716 | **-0.0388** | 0.0 | 0.0625 | `natural` |
| `Logistic_Regression` | `Full_69` | 69 | 0.1234 | 0.0830 | **-0.0404** | 0.0 | 0.0625 | `natural` |
| `Random_Forest` | `GA_subset_k40` | 40 | 0.8373 | 0.7843 | **-0.0529** | 0.0 | 0.0625 | `natural` |
| `Logistic_Regression` | `GA_subset_k40` | 40 | 0.1290 | 0.0604 | **-0.0685** | 0.0 | 0.0625 | `natural` |
| `Random_Forest` | `IG_subset_k10` | 10 | 0.7115 | 0.6225 | **-0.0890** | 0.0 | 0.0625 | `natural` |
| `Decision_Tree` | `IG_subset_k10` | 10 | 0.7172 | 0.6038 | **-0.1134** | 0.0 | 0.0625 | `natural` |

---

## 3. Hand-off to Sub-stage D.4

Top 3 configurations sealed for Tier-2 targeted hyperparameter optimization in Sub-stage D.4.

**Sub-stage D.3 is formally COMPLETED.**
