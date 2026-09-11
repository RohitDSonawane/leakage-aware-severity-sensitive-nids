# Stage B.3 — Genetic Algorithm Search Report: k = 40

**Status:** Search Completed & Sealed  
**Execution Timestamp:** 2026-09-11 13:25:08  
**Target Cardinality (k):** 40 active features  
**Independent Seeds Evaluated:** 5  

---

## 1. Executive Summary & Seed Stability

| Metric | Value | Meaning |
| :--- | :--- | :--- |
| **Mean CV Macro-F1** | **0.7749 (+/- 0.0069)** | Average performance across 5 seeds |
| **Mean CV MCC** | **0.9886 (+/- 0.0004)** | Average Matthews Correlation Coefficient |
| **Best Seed Index** | **Seed 2** (RNG: 102) | Highest fitness subset per §3 Rule #10 |
| **Winning Macro-F1** | **0.7832** | Peak fitness achieved |
| **Winning MCC** | **0.9887** | Correlation score for winning subset |

### Per-Seed Results Breakdown

| Seed Index | RNG Seed | Best Macro-F1 | Best MCC | Worst-Class Recall | Total Gens | Early Stopped? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Seed 0 | 100 | 0.7832 | 0.9889 | 0.0000 | 18 | Yes |
| Seed 1 | 101 | 0.7691 | 0.9883 | 0.0000 | 16 | Yes |
| Seed 2 | 102 | 0.7832 | 0.9887 | 0.0000 | 25 | No |
| Seed 3 | 103 | 0.7708 | 0.9891 | 0.0000 | 15 | Yes |
| Seed 4 | 104 | 0.7681 | 0.9880 | 0.0000 | 13 | Yes |

---

## 2. Winning Feature Subset for k = 40 (`GA_subset_40`)

Selected strictly via §3 Decision #10 from Seed 2:

`Flow Duration`, `Total Fwd Packets`, `Total Length of Bwd Packets`, `Fwd Packet Length Max`, `Fwd Packet Length Std`, `Bwd Packet Length Max`, `Bwd Packet Length Mean`, `Bwd Packet Length Std`, `Flow Packets/s`, `Flow IAT Std`, `Flow IAT Max`, `Flow IAT Min`, `Fwd IAT Total`, `Fwd IAT Mean`, `Fwd IAT Std`, `Fwd IAT Max`, `Fwd IAT Min`, `Bwd IAT Std`, `Fwd PSH Flags`, `Fwd URG Flags`, `Fwd Packets/s`, `Min Packet Length`, `Packet Length Mean`, `Packet Length Std`, `PSH Flag Count`, `ACK Flag Count`, `CWE Flag Count`, `ECE Flag Count`, `Down/Up Ratio`, `Avg Bwd Segment Size`, `Subflow Bwd Packets`, `Subflow Bwd Bytes`, `Init_Win_bytes_backward`, `min_seg_size_forward`, `Active Max`, `Active Min`, `Idle Mean`, `Idle Std`, `Idle Max`, `Idle Min`


---

## 3. Feature Selection Frequency Across All 5 Seeds

| Feature Name | Times Selected (out of 5 seeds) | Selection Ratio |
| :--- | :--- | :--- |
| `Bwd Packet Length Mean` | 5/5 | 100% |
| `Flow IAT Min` | 5/5 | 100% |
| `Fwd IAT Total` | 5/5 | 100% |
| `Fwd IAT Mean` | 5/5 | 100% |
| `Fwd IAT Max` | 5/5 | 100% |
| `Fwd IAT Min` | 5/5 | 100% |
| `PSH Flag Count` | 5/5 | 100% |
| `Avg Bwd Segment Size` | 5/5 | 100% |
| `Subflow Bwd Packets` | 5/5 | 100% |
| `Subflow Bwd Bytes` | 5/5 | 100% |
| `Init_Win_bytes_backward` | 5/5 | 100% |
| `Idle Std` | 5/5 | 100% |
| `Bwd Packet Length Std` | 4/5 | 80% |
| `Flow Packets/s` | 4/5 | 80% |
| `Flow IAT Std` | 4/5 | 80% |
| `Flow IAT Max` | 4/5 | 80% |
| `Bwd IAT Total` | 4/5 | 80% |
| `Bwd IAT Std` | 4/5 | 80% |
| `Fwd Header Length` | 4/5 | 80% |
| `Fwd Packets/s` | 4/5 | 80% |
| `Packet Length Variance` | 4/5 | 80% |
| `CWE Flag Count` | 4/5 | 80% |
| `Fwd PSH Flags` | 4/5 | 80% |
| `Down/Up Ratio` | 4/5 | 80% |
| `Total Length of Fwd Packets` | 3/5 | 60% |
| `Fwd Packet Length Std` | 3/5 | 60% |
| `Bwd Packet Length Min` | 3/5 | 60% |
| `Bwd IAT Mean` | 3/5 | 60% |
| `Bwd IAT Max` | 3/5 | 60% |
| `Bwd IAT Min` | 3/5 | 60% |
| `Bwd Header Length` | 3/5 | 60% |
| `Bwd Packets/s` | 3/5 | 60% |
| `Max Packet Length` | 3/5 | 60% |
| `SYN Flag Count` | 3/5 | 60% |
| `Idle Max` | 3/5 | 60% |
| `Idle Min` | 3/5 | 60% |
| `Fwd IAT Std` | 3/5 | 60% |
| `Fwd URG Flags` | 3/5 | 60% |
| `ACK Flag Count` | 3/5 | 60% |
| `Idle Mean` | 3/5 | 60% |
| `Packet Length Std` | 3/5 | 60% |
| `Total Backward Packets` | 2/5 | 40% |
| `Bwd Packet Length Max` | 2/5 | 40% |
| `Flow IAT Mean` | 2/5 | 40% |
| `Init_Win_bytes_forward` | 2/5 | 40% |
| `act_data_pkt_fwd` | 2/5 | 40% |
| `Total Fwd Packets` | 2/5 | 40% |
| `Min Packet Length` | 2/5 | 40% |
| `ECE Flag Count` | 2/5 | 40% |
| `Average Packet Size` | 2/5 | 40% |
| `Avg Fwd Segment Size` | 2/5 | 40% |
| `Active Min` | 2/5 | 40% |
| `Flow Duration` | 2/5 | 40% |
| `Total Length of Bwd Packets` | 2/5 | 40% |
| `Fwd Packet Length Max` | 2/5 | 40% |
| `Active Mean` | 1/5 | 20% |
| `Packet Length Mean` | 1/5 | 20% |
| `min_seg_size_forward` | 1/5 | 20% |
| `Active Max` | 1/5 | 20% |
| `Fwd Packet Length Min` | 1/5 | 20% |
| `Fwd Packet Length Mean` | 1/5 | 20% |
| `URG Flag Count` | 1/5 | 20% |
| `Subflow Fwd Packets` | 1/5 | 20% |
| `Subflow Fwd Bytes` | 1/5 | 20% |
| `Flow Bytes/s` | 1/5 | 20% |
| `FIN Flag Count` | 1/5 | 20% |
| `RST Flag Count` | 1/5 | 20% |
| `Active Std` | 1/5 | 20% |

