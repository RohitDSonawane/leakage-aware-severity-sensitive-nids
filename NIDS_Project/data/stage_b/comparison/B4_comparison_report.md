# Stage B.4 — Feature Selection Comparison & Statistical Report

- **Execution Timestamp:** `2026-09-11 22:12:45`
- **Spec Version:** `Stage-B-v2-reconciled`
- **Evaluation Setup:** 5-Fold StratifiedGroupKFold on Training Partition (N=250,000 calibration sample)
- **Statistical Test:** Wilcoxon Signed-Rank Test (`scipy.stats.wilcoxon`, `method='exact'`, `alternative='two-sided'`)

---

## 0. Mandatory Framing & Power Disclaimers

> [!IMPORTANT]
> **Non-Generalization Framing (§9.3):** The fold-level comparisons reported here reflect internal search convergence and optimization efficacy within the training partition. They do not constitute unbiased out-of-sample generalization claims, which are strictly reserved for evaluation on the untouched outer test partition in Stage D/E.

> [!NOTE]
> **CV Power Limitation Note:** With n=5 paired fold observations, the exact Wilcoxon signed-rank test has a minimum achievable two-sided p-value of 0.0625 (2 * (1/2)^5). This is a structural power limitation of the 5-fold internal CV design, not empirical evidence of no difference. All reported statistics are exact Wilcoxon W and p; effect size (Cohen's d on fold differences) is reported as supplementary evidence.

---

## 1. Executive Summary (Across Feature Budgets)

| Feature Budget ($k$) | IG Mean Macro-F1 | GA Best-Seed Macro-F1 | Fold $\Delta$ (GA - IG) | Wilcoxon $W$ | Wilcoxon $p$ | Cohen's $d$ | Verdict |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **k=10** | 0.6828 $\pm$ 0.0122 | **0.8103 $\pm$ 0.0139** | **+0.1275** | 0.0 | `0.0625` | **5.4196** | **GA Superior** |
| **k=23** | 0.7073 $\pm$ 0.0320 | **0.7993 $\pm$ 0.0072** | **+0.0921** | 0.0 | `0.0625` | **3.3827** | **GA Superior** |
| **k=40** | 0.7063 $\pm$ 0.0125 | **0.7832 $\pm$ 0.0164** | **+0.0769** | 0.0 | `0.0625` | **4.0203** | **GA Superior** |

---

## 2. Per-Budget Detailed Analysis

### 2.10 Budget $k = 10$

- **Winning GA Seed:** Seed `0` (Actual seed `100`)
- **Decision #10 Selection Rationale:** Highest CV Macro-F1 (0.8103) with MCC=0.9928.

#### Fold-by-Fold Performance Breakdown

| Fold | GA Seed Macro-F1 | IG Top-k Macro-F1 | Fold Difference (GA - IG) |
|:---:|:---:|:---:|:---:|
| Fold 0 | 0.82397 | 0.68430 | **+0.13967** |
| Fold 1 | 0.81016 | 0.67700 | **+0.13316** |
| Fold 2 | 0.82115 | 0.66500 | **+0.15615** |
| Fold 3 | 0.78878 | 0.69280 | **+0.09598** |
| Fold 4 | 0.80756 | 0.69490 | **+0.11266** |
| **Mean $\pm$ Std** | **0.8103 $\pm$ 0.0139** | 0.6828 $\pm$ 0.0122 | **+0.1275** |

#### Exact Wilcoxon Signed-Rank Test & Effect Size

- **Wilcoxon Statistic ($W$):** `0.0`
- **Exact p-value ($p$):** `0.0625` (Achieved minimum possible value for $n=5$)
- **Effect Size (Cohen's $d$ on fold differences):** `5.4196` (Extremely large positive effect size)

#### Descriptive MCC Comparison

- **GA Seed-Level MCC (5 seeds):** 0.9897 $\pm$ 0.0026 (Winning Seed MCC: `0.9928`)
- **IG Fold-Level MCC (5 folds):** 0.9633 $\pm$ 0.0010

#### GA Seed Stability Analysis (§9.1)

- **Performance Stability (Macro-F1 across 5 seeds):** `0.7985 ± 0.0092`
- **Subset Stability (Pairwise Jaccard across 10 seed pairs):** `0.2264 ± 0.0989`

##### Top Feature Selection Frequencies (across 5 GA seeds)

| Feature Name | Times Selected (out of 5) | Selection Ratio |
|:---|:---:|:---:|
| `Fwd IAT Min` | 5/5 | 100.0% |
| `Init_Win_bytes_backward` | 4/5 | 80.0% |
| `Fwd URG Flags` | 3/5 | 60.0% |
| `Destination Port` | 3/5 | 60.0% |
| `Bwd Packet Length Std` | 3/5 | 60.0% |
| `Bwd Packet Length Mean` | 3/5 | 60.0% |
| `Bwd Packet Length Max` | 3/5 | 60.0% |
| `SYN Flag Count` | 2/5 | 40.0% |
| `RST Flag Count` | 2/5 | 40.0% |
| `Init_Win_bytes_forward` | 2/5 | 40.0% |

#### Winning GA Feature Subset ($k=10$)

```json
[
  "Destination Port",
  "Bwd Packet Length Mean",
  "Fwd IAT Min",
  "Fwd Header Length",
  "SYN Flag Count",
  "Down/Up Ratio",
  "Avg Bwd Segment Size",
  "Init_Win_bytes_forward",
  "Init_Win_bytes_backward",
  "Active Min"
]
```

#### IG Feature Subset ($k=10$)

```json
[
  "Average Packet Size",
  "Packet Length Mean",
  "Packet Length Std",
  "Packet Length Variance",
  "Subflow Bwd Bytes",
  "Total Length of Bwd Packets",
  "Avg Bwd Segment Size",
  "Bwd Packet Length Mean",
  "Subflow Fwd Bytes",
  "Total Length of Fwd Packets"
]
```

---

### 2.23 Budget $k = 23$

- **Winning GA Seed:** Seed `4` (Actual seed `104`)
- **Decision #10 Selection Rationale:** Highest CV Macro-F1 (0.7993) with MCC=0.9922.

#### Fold-by-Fold Performance Breakdown

| Fold | GA Seed Macro-F1 | IG Top-k Macro-F1 | Fold Difference (GA - IG) |
|:---:|:---:|:---:|:---:|
| Fold 0 | 0.80000 | 0.71700 | **+0.08300** |
| Fold 1 | 0.80099 | 0.69950 | **+0.10149** |
| Fold 2 | 0.80844 | 0.72130 | **+0.08714** |
| Fold 3 | 0.78828 | 0.65680 | **+0.13148** |
| Fold 4 | 0.79892 | 0.74170 | **+0.05722** |
| **Mean $\pm$ Std** | **0.7993 $\pm$ 0.0072** | 0.7073 $\pm$ 0.0320 | **+0.0921** |

#### Exact Wilcoxon Signed-Rank Test & Effect Size

- **Wilcoxon Statistic ($W$):** `0.0`
- **Exact p-value ($p$):** `0.0625` (Achieved minimum possible value for $n=5$)
- **Effect Size (Cohen's $d$ on fold differences):** `3.3827` (Extremely large positive effect size)

#### Descriptive MCC Comparison

- **GA Seed-Level MCC (5 seeds):** 0.9893 $\pm$ 0.0017 (Winning Seed MCC: `0.9922`)
- **IG Fold-Level MCC (5 folds):** 0.9882 $\pm$ 0.0007

#### GA Seed Stability Analysis (§9.1)

- **Performance Stability (Macro-F1 across 5 seeds):** `0.7894 ± 0.0073`
- **Subset Stability (Pairwise Jaccard across 10 seed pairs):** `0.2915 ± 0.0657`

##### Top Feature Selection Frequencies (across 5 GA seeds)

| Feature Name | Times Selected (out of 5) | Selection Ratio |
|:---|:---:|:---:|
| `PSH Flag Count` | 5/5 | 100.0% |
| `Fwd IAT Min` | 5/5 | 100.0% |
| `Avg Bwd Segment Size` | 5/5 | 100.0% |
| `Total Length of Bwd Packets` | 4/5 | 80.0% |
| `Subflow Bwd Packets` | 4/5 | 80.0% |
| `Packet Length Variance` | 4/5 | 80.0% |
| `Fwd IAT Std` | 4/5 | 80.0% |
| `Flow Duration` | 4/5 | 80.0% |
| `Bwd Packet Length Mean` | 4/5 | 80.0% |
| `URG Flag Count` | 3/5 | 60.0% |

#### Winning GA Feature Subset ($k=23$)

```json
[
  "Destination Port",
  "Flow Duration",
  "Total Backward Packets",
  "Bwd Packet Length Mean",
  "Flow IAT Min",
  "Fwd IAT Total",
  "Fwd IAT Min",
  "Fwd URG Flags",
  "Bwd Header Length",
  "Max Packet Length",
  "Packet Length Std",
  "Packet Length Variance",
  "SYN Flag Count",
  "PSH Flag Count",
  "URG Flag Count",
  "ECE Flag Count",
  "Avg Bwd Segment Size",
  "Subflow Fwd Bytes",
  "Subflow Bwd Packets",
  "Subflow Bwd Bytes",
  "Init_Win_bytes_forward",
  "Init_Win_bytes_backward",
  "Active Mean"
]
```

#### IG Feature Subset ($k=23$)

```json
[
  "Average Packet Size",
  "Packet Length Mean",
  "Packet Length Std",
  "Packet Length Variance",
  "Subflow Bwd Bytes",
  "Total Length of Bwd Packets",
  "Avg Bwd Segment Size",
  "Bwd Packet Length Mean",
  "Subflow Fwd Bytes",
  "Total Length of Fwd Packets",
  "Bwd Packet Length Max",
  "Init_Win_bytes_backward",
  "Max Packet Length",
  "Init_Win_bytes_forward",
  "Fwd Packet Length Max",
  "Fwd IAT Max",
  "Flow IAT Max",
  "Fwd IAT Total",
  "Flow Duration",
  "Fwd Header Length",
  "Avg Fwd Segment Size",
  "Fwd Packet Length Mean",
  "Fwd IAT Mean"
]
```

---

### 2.40 Budget $k = 40$

- **Winning GA Seed:** Seed `2` (Actual seed `102`)
- **Decision #10 Selection Rationale:** Highest CV Macro-F1 (0.7832) with MCC=0.9887.

#### Fold-by-Fold Performance Breakdown

| Fold | GA Seed Macro-F1 | IG Top-k Macro-F1 | Fold Difference (GA - IG) |
|:---:|:---:|:---:|:---:|
| Fold 0 | 0.79914 | 0.71440 | **+0.08474** |
| Fold 1 | 0.76903 | 0.71240 | **+0.05663** |
| Fold 2 | 0.78396 | 0.71890 | **+0.06506** |
| Fold 3 | 0.76449 | 0.69200 | **+0.07249** |
| Fold 4 | 0.79956 | 0.69380 | **+0.10576** |
| **Mean $\pm$ Std** | **0.7832 $\pm$ 0.0164** | 0.7063 $\pm$ 0.0125 | **+0.0769** |

#### Exact Wilcoxon Signed-Rank Test & Effect Size

- **Wilcoxon Statistic ($W$):** `0.0`
- **Exact p-value ($p$):** `0.0625` (Achieved minimum possible value for $n=5$)
- **Effect Size (Cohen's $d$ on fold differences):** `4.0203` (Extremely large positive effect size)

#### Descriptive MCC Comparison

- **GA Seed-Level MCC (5 seeds):** 0.9886 $\pm$ 0.0004 (Winning Seed MCC: `0.9887`)
- **IG Fold-Level MCC (5 folds):** 0.9882 $\pm$ 0.0002

#### GA Seed Stability Analysis (§9.1)

- **Performance Stability (Macro-F1 across 5 seeds):** `0.7749 ± 0.0069`
- **Subset Stability (Pairwise Jaccard across 10 seed pairs):** `0.4772 ± 0.0804`

##### Top Feature Selection Frequencies (across 5 GA seeds)

| Feature Name | Times Selected (out of 5) | Selection Ratio |
|:---|:---:|:---:|
| `Subflow Bwd Packets` | 5/5 | 100.0% |
| `Subflow Bwd Bytes` | 5/5 | 100.0% |
| `PSH Flag Count` | 5/5 | 100.0% |
| `Init_Win_bytes_backward` | 5/5 | 100.0% |
| `Idle Std` | 5/5 | 100.0% |
| `Fwd IAT Total` | 5/5 | 100.0% |
| `Fwd IAT Min` | 5/5 | 100.0% |
| `Fwd IAT Mean` | 5/5 | 100.0% |
| `Fwd IAT Max` | 5/5 | 100.0% |
| `Flow IAT Min` | 5/5 | 100.0% |

#### Winning GA Feature Subset ($k=40$)

```json
[
  "Flow Duration",
  "Total Fwd Packets",
  "Total Length of Bwd Packets",
  "Fwd Packet Length Max",
  "Fwd Packet Length Std",
  "Bwd Packet Length Max",
  "Bwd Packet Length Mean",
  "Bwd Packet Length Std",
  "Flow Packets/s",
  "Flow IAT Std",
  "Flow IAT Max",
  "Flow IAT Min",
  "Fwd IAT Total",
  "Fwd IAT Mean",
  "Fwd IAT Std",
  "Fwd IAT Max",
  "Fwd IAT Min",
  "Bwd IAT Std",
  "Fwd PSH Flags",
  "Fwd URG Flags",
  "Fwd Packets/s",
  "Min Packet Length",
  "Packet Length Mean",
  "Packet Length Std",
  "PSH Flag Count",
  "ACK Flag Count",
  "CWE Flag Count",
  "ECE Flag Count",
  "Down/Up Ratio",
  "Avg Bwd Segment Size",
  "Subflow Bwd Packets",
  "Subflow Bwd Bytes",
  "Init_Win_bytes_backward",
  "min_seg_size_forward",
  "Active Max",
  "Active Min",
  "Idle Mean",
  "Idle Std",
  "Idle Max",
  "Idle Min"
]
```

#### IG Feature Subset ($k=40$)

```json
[
  "Average Packet Size",
  "Packet Length Mean",
  "Packet Length Std",
  "Packet Length Variance",
  "Subflow Bwd Bytes",
  "Total Length of Bwd Packets",
  "Avg Bwd Segment Size",
  "Bwd Packet Length Mean",
  "Subflow Fwd Bytes",
  "Total Length of Fwd Packets",
  "Bwd Packet Length Max",
  "Init_Win_bytes_backward",
  "Max Packet Length",
  "Init_Win_bytes_forward",
  "Fwd Packet Length Max",
  "Fwd IAT Max",
  "Flow IAT Max",
  "Fwd IAT Total",
  "Flow Duration",
  "Fwd Header Length",
  "Avg Fwd Segment Size",
  "Fwd Packet Length Mean",
  "Fwd IAT Mean",
  "Flow Bytes/s",
  "Bwd Packet Length Std",
  "Destination Port",
  "Bwd Header Length",
  "Fwd Packets/s",
  "Bwd Packets/s",
  "Fwd Packet Length Std",
  "Flow Packets/s",
  "Flow IAT Mean",
  "Flow IAT Std",
  "Fwd IAT Std",
  "Bwd IAT Max",
  "Bwd IAT Total",
  "min_seg_size_forward",
  "Bwd IAT Mean",
  "Total Backward Packets",
  "Subflow Bwd Packets"
]
```

---

## 3. Full-Feature Baseline (k=69)

For comparative benchmarking, the full 69-feature baseline evaluated under identical 5-fold CV in Stage B.2 achieved:
- **Macro-F1:** `0.6961 ± 0.0195`
- **MCC:** `0.9875 ± 0.0006`

**Observation:** GA wrapper search at all budgets ($k=10$, $k=23$, $k=40$) strictly outperformed the full 69-feature baseline in Macro-F1 while eliminating up to 85.5% of input dimensions.

---

## 4. Final Selection per Feature Budget (Decision #10)

- **Primary Recommendation:** All three GA-derived subsets (`GA_subset_k10`, `GA_subset_k23`, `GA_subset_k40`) are selected as primary candidate feature representations for downstream classifier training in Stage D.
- **Comparative Baselines:** Corresponding filter subsets (`IG_subset_k10`, `IG_subset_k23`, `IG_subset_k40`) and the `Full_k69` baseline are preserved as formal control benchmarks.

