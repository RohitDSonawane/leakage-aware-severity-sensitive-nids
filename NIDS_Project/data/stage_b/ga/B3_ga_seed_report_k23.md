# Stage B.3 — Genetic Algorithm Search Report: k = 23

**Status:** Search Completed & Sealed  
**Execution Timestamp:** 2026-09-11 01:32:11  
**Target Cardinality (k):** 23 active features  
**Independent Seeds Evaluated:** 5  

---

## 1. Executive Summary & Seed Stability

| Metric | Value | Meaning |
| :--- | :--- | :--- |
| **Mean CV Macro-F1** | **0.7894 (+/- 0.0073)** | Average performance across 5 seeds |
| **Mean CV MCC** | **0.9893 (+/- 0.0017)** | Average Matthews Correlation Coefficient |
| **Best Seed Index** | **Seed 4** (RNG: 104) | Highest fitness subset per §3 Rule #10 |
| **Winning Macro-F1** | **0.7993** | Peak fitness achieved |
| **Winning MCC** | **0.9922** | Correlation score for winning subset |

### Per-Seed Results Breakdown

| Seed Index | RNG Seed | Best Macro-F1 | Best MCC | Worst-Class Recall | Total Gens | Early Stopped? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Seed 0 | 100 | 0.7869 | 0.9895 | 0.0000 | 25 | No |
| Seed 1 | 101 | 0.7875 | 0.9894 | 0.0000 | 25 | No |
| Seed 2 | 102 | 0.7951 | 0.9874 | 0.0000 | 25 | No |
| Seed 3 | 103 | 0.7781 | 0.9878 | 0.0000 | 15 | Yes |
| Seed 4 | 104 | 0.7993 | 0.9922 | 0.0000 | 25 | Yes |

---

## 2. Winning Feature Subset for k = 23 (`GA_subset_23`)

Selected strictly via §3 Decision #10 from Seed 4:

`Destination Port`, `Flow Duration`, `Total Backward Packets`, `Bwd Packet Length Mean`, `Flow IAT Min`, `Fwd IAT Total`, `Fwd IAT Min`, `Fwd URG Flags`, `Bwd Header Length`, `Max Packet Length`, `Packet Length Std`, `Packet Length Variance`, `SYN Flag Count`, `PSH Flag Count`, `URG Flag Count`, `ECE Flag Count`, `Avg Bwd Segment Size`, `Subflow Fwd Bytes`, `Subflow Bwd Packets`, `Subflow Bwd Bytes`, `Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `Active Mean`


---

## 3. Feature Selection Frequency Across All 5 Seeds

| Feature Name | Times Selected (out of 5 seeds) | Selection Ratio |
| :--- | :--- | :--- |
| `Fwd IAT Min` | 5/5 | 100% |
| `PSH Flag Count` | 5/5 | 100% |
| `Avg Bwd Segment Size` | 5/5 | 100% |
| `Flow Duration` | 4/5 | 80% |
| `Total Length of Bwd Packets` | 4/5 | 80% |
| `Fwd IAT Std` | 4/5 | 80% |
| `Subflow Bwd Packets` | 4/5 | 80% |
| `Bwd Packet Length Mean` | 4/5 | 80% |
| `Packet Length Variance` | 4/5 | 80% |
| `Fwd Packet Length Std` | 3/5 | 60% |
| `Bwd Packet Length Max` | 3/5 | 60% |
| `Packet Length Std` | 3/5 | 60% |
| `URG Flag Count` | 3/5 | 60% |
| `Total Backward Packets` | 3/5 | 60% |
| `Fwd IAT Total` | 3/5 | 60% |
| `Init_Win_bytes_forward` | 3/5 | 60% |
| `Destination Port` | 2/5 | 40% |
| `Bwd Packet Length Min` | 2/5 | 40% |
| `Bwd Packet Length Std` | 2/5 | 40% |
| `Flow IAT Mean` | 2/5 | 40% |
| `Down/Up Ratio` | 2/5 | 40% |
| `Subflow Bwd Bytes` | 2/5 | 40% |
| `min_seg_size_forward` | 2/5 | 40% |
| `Active Max` | 2/5 | 40% |
| `Flow IAT Min` | 2/5 | 40% |
| `Fwd Header Length` | 2/5 | 40% |
| `Max Packet Length` | 2/5 | 40% |
| `RST Flag Count` | 2/5 | 40% |
| `Init_Win_bytes_backward` | 2/5 | 40% |
| `Bwd Header Length` | 2/5 | 40% |
| `ECE Flag Count` | 2/5 | 40% |
| `Subflow Fwd Bytes` | 2/5 | 40% |
| `Flow Bytes/s` | 1/5 | 20% |
| `Bwd IAT Max` | 1/5 | 20% |
| `Min Packet Length` | 1/5 | 20% |
| `Idle Max` | 1/5 | 20% |
| `Fwd Packet Length Min` | 1/5 | 20% |
| `Fwd Packet Length Mean` | 1/5 | 20% |
| `Flow IAT Std` | 1/5 | 20% |
| `Flow IAT Max` | 1/5 | 20% |
| `Fwd IAT Mean` | 1/5 | 20% |
| `Bwd IAT Mean` | 1/5 | 20% |
| `Average Packet Size` | 1/5 | 20% |
| `Fwd IAT Max` | 1/5 | 20% |
| `Fwd PSH Flags` | 1/5 | 20% |
| `Fwd Packets/s` | 1/5 | 20% |
| `Bwd Packets/s` | 1/5 | 20% |
| `Idle Mean` | 1/5 | 20% |
| `Idle Min` | 1/5 | 20% |
| `Bwd IAT Min` | 1/5 | 20% |
| `Packet Length Mean` | 1/5 | 20% |
| `Subflow Fwd Packets` | 1/5 | 20% |
| `Fwd URG Flags` | 1/5 | 20% |
| `SYN Flag Count` | 1/5 | 20% |
| `Active Mean` | 1/5 | 20% |

