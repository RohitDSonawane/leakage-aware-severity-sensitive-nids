# Sub-stage D.4 Report — Tier-2 Targeted Tuning & Model Selection

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 06:09:07  
**Runtime:** 1875.9s  
**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§6)  

---

## 1. Winning Frozen Model Pipeline

- **Model Architecture:** `Random_Forest`
- **Feature Configuration:** `GA_subset_k23` ($k = 23$)
- **Class Weighting:** `balanced`
- **Hyperparameters:** `{"n_estimators": 100, "max_depth": null, "min_samples_split": 5}`
- **5-Fold Macro-F1:** **0.8900 ± 0.0192**
- **5-Fold MCC:** **0.9946**
- **Worst-Class Recall:** **0.3859**

---

## 2. Ranked Tuned Variants League Table

| Rank | Model | Feature Config | $k$ | Hyperparameters | Macro-F1 (Mean ± SD) | MCC | Worst-Class Recall | Latency |
|:---:|---|---|:---:|---|:---:|:---:|:---:|:---:|
| **1 (WINNER)** | `Random_Forest` | `GA_subset_k23` | 23 | `n_estimators=100, max_depth=None, min_samples_split=5` | **0.8900 ± 0.0192** | 0.9946 | 0.3859 | 2.00 μs |
| **2** | `Decision_Tree` | `Full_69` | 69 | `max_depth=25, min_samples_split=2` | **0.8878 ± 0.0364** | 0.9944 | 0.3213 | 0.12 μs |
| **3** | `Decision_Tree` | `Full_69` | 69 | `max_depth=None, min_samples_split=2` | **0.8856 ± 0.0317** | 0.9941 | 0.2967 | 0.12 μs |
| **4** | `Decision_Tree` | `GA_subset_k23` | 23 | `max_depth=None, min_samples_split=5` | **0.8850 ± 0.0346** | 0.9943 | 0.3355 | 0.09 μs |
| **5** | `Decision_Tree` | `GA_subset_k23` | 23 | `max_depth=None, min_samples_split=2` | **0.8848 ± 0.0351** | 0.9939 | 0.3157 | 0.09 μs |
| **6** | `Random_Forest` | `GA_subset_k23` | 23 | `n_estimators=100, max_depth=30, min_samples_split=2` | **0.8846 ± 0.0254** | 0.9948 | 0.3083 | 2.00 μs |
| **7** | `Random_Forest` | `GA_subset_k23` | 23 | `n_estimators=200, max_depth=None, min_samples_split=2` | **0.8842 ± 0.0250** | 0.9948 | 0.3039 | 3.86 μs |
| **8** | `Random_Forest` | `GA_subset_k23` | 23 | `n_estimators=100, max_depth=None, min_samples_split=2` | **0.8837 ± 0.0254** | 0.9949 | 0.3017 | 2.10 μs |
| **9** | `Decision_Tree` | `Full_69` | 69 | `max_depth=None, min_samples_split=5` | **0.8835 ± 0.0239** | 0.9946 | 0.3257 | 0.12 μs |
| **10** | `Decision_Tree` | `GA_subset_k23` | 23 | `max_depth=None, min_samples_split=10` | **0.8834 ± 0.0337** | 0.9942 | 0.3377 | 0.09 μs |
| **11** | `Decision_Tree` | `GA_subset_k23` | 23 | `max_depth=25, min_samples_split=2` | **0.8813 ± 0.0375** | 0.9936 | 0.3223 | 0.09 μs |
| **12** | `Decision_Tree` | `Full_69` | 69 | `max_depth=None, min_samples_split=10` | **0.8811 ± 0.0323** | 0.9947 | 0.3344 | 0.12 μs |

---

## 3. Hand-off to Sub-stage D.5 (Quarantined Test Evaluation)

The winning model configuration has been locked in `frozen_model_spec.json`. Ready to proceed to Sub-stage D.5 to fit the full training set and evaluate the test partition exactly once.

**Sub-stage D.4 is formally COMPLETED.**
