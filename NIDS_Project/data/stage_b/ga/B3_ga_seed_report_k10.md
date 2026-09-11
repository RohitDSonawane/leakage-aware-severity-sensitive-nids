# Stage B.3 — Genetic Algorithm Search Report: k = 10

**Status:** Search Completed & Sealed  
**Execution Timestamp:** 2026-09-10 17:05:55  
**Target Cardinality (k):** 10 active features  
**Independent Seeds Evaluated:** 5  

---

## 1. Executive Summary & Seed Stability

| Metric | Value | Meaning |
| :--- | :--- | :--- |
| **Mean CV Macro-F1** | **0.7985 (+/- 0.0092)** | Average performance across 5 seeds |
| **Mean CV MCC** | **0.9897 (+/- 0.0026)** | Average Matthews Correlation Coefficient |
| **Best Seed Index** | **Seed 0** (RNG: 100) | Highest fitness subset per §3 Rule #10 |
| **Winning Macro-F1** | **0.8103** | Peak fitness achieved |
| **Winning MCC** | **0.9928** | Correlation score for winning subset |

### Per-Seed Results Breakdown

| Seed Index | RNG Seed | Best Macro-F1 | Best MCC | Worst-Class Recall | Total Gens | Early Stopped? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Seed 0 | 100 | 0.8103 | 0.9928 | 0.0000 | 22 | Yes |
| Seed 1 | 101 | 0.7856 | 0.9854 | 0.0000 | 23 | Yes |
| Seed 2 | 102 | 0.7985 | 0.9906 | 0.0000 | 25 | Yes |
| Seed 3 | 103 | 0.8067 | 0.9883 | 0.0066 | 25 | No |
| Seed 4 | 104 | 0.7915 | 0.9912 | 0.0000 | 16 | Yes |

---

## 2. Winning Feature Subset for k = 10 (`GA_subset_10`)

Selected strictly via §3 Decision #10 from Seed 0:

`Destination Port`, `Bwd Packet Length Mean`, `Fwd IAT Min`, `Fwd Header Length`, `SYN Flag Count`, `Down/Up Ratio`, `Avg Bwd Segment Size`, `Init_Win_bytes_forward`, `Init_Win_bytes_backward`, `Active Min`


---

## 3. Feature Selection Frequency Across All 5 Seeds

| Feature Name | Times Selected (out of 5 seeds) | Selection Ratio |
| :--- | :--- | :--- |
| `Fwd IAT Min` | 5/5 | 100% |
| `Init_Win_bytes_backward` | 4/5 | 80% |
| `Destination Port` | 3/5 | 60% |
| `Bwd Packet Length Mean` | 3/5 | 60% |
| `Bwd Packet Length Max` | 3/5 | 60% |
| `Bwd Packet Length Std` | 3/5 | 60% |
| `Fwd URG Flags` | 3/5 | 60% |
| `Fwd Header Length` | 2/5 | 40% |
| `SYN Flag Count` | 2/5 | 40% |
| `Init_Win_bytes_forward` | 2/5 | 40% |
| `Active Min` | 2/5 | 40% |
| `RST Flag Count` | 2/5 | 40% |
| `Down/Up Ratio` | 1/5 | 20% |
| `Avg Bwd Segment Size` | 1/5 | 20% |
| `Total Backward Packets` | 1/5 | 20% |
| `Total Length of Fwd Packets` | 1/5 | 20% |
| `Flow IAT Std` | 1/5 | 20% |
| `Bwd Packets/s` | 1/5 | 20% |
| `Packet Length Variance` | 1/5 | 20% |
| `Fwd IAT Max` | 1/5 | 20% |
| `Fwd Packet Length Std` | 1/5 | 20% |
| `Fwd IAT Total` | 1/5 | 20% |
| `Bwd IAT Total` | 1/5 | 20% |
| `ACK Flag Count` | 1/5 | 20% |
| `Flow Duration` | 1/5 | 20% |
| `Subflow Fwd Packets` | 1/5 | 20% |
| `Subflow Fwd Bytes` | 1/5 | 20% |
| `Subflow Bwd Bytes` | 1/5 | 20% |

