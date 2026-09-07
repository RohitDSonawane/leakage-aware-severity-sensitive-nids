# Stage B.2 — Information Gain Baseline Report

**Status:** Complete & Verified  
**Execution Timestamp:** 2026-09-07 04:47:49  
**Governing Sample Size for Folds:** 250,000 rows  

---

## 1. Executive Summary & Baseline Comparison

Out-of-fold performance of the Information Gain filter evaluated across 5 stratified cross-validation folds:

| Feature Budget (`k`) | Mean Macro-F1 (+/- SD) | Mean MCC (+/- SD) | Mean Worst-Class Recall | Mean Eval Time (s) |
| :--- | :--- | :--- | :--- | :--- |
| **k = 10** | 0.6828 (+/- 0.0109) | 0.9633 (+/- 0.0010) | 0.0000 | 1.52s |
| **k = 23** | 0.7073 (+/- 0.0286) | 0.9882 (+/- 0.0007) | 0.0000 | 1.81s |
| **k = 40** | 0.7063 (+/- 0.0112) | 0.9882 (+/- 0.0002) | 0.0000 | 2.71s |
| **k = 69 (Full Baseline)** | 0.6961 (+/- 0.0195) | 0.9875 (+/- 0.0006) | 0.0000 | 2.72s |

---

## 2. Selected Feature Subsets for Stage D Handoff (Scope 7.1)

Top-k feature subsets extracted from the full-training Mutual Information ranking:

### Top 10 Features (`IG_subset_10`)

`Average Packet Size`, `Packet Length Mean`, `Packet Length Std`, `Packet Length Variance`, `Subflow Bwd Bytes`, `Total Length of Bwd Packets`, `Avg Bwd Segment Size`, `Bwd Packet Length Mean`, `Subflow Fwd Bytes`, `Total Length of Fwd Packets`

### Top 23 Features (`IG_subset_23`)

`Average Packet Size`, `Packet Length Mean`, `Packet Length Std`, `Packet Length Variance`, `Subflow Bwd Bytes`, `Total Length of Bwd Packets`, `Avg Bwd Segment Size`, `Bwd Packet Length Mean`, `Subflow Fwd Bytes`, `Total Length of Fwd Packets`, `Bwd Packet Length Max`, `Init_Win_bytes_backward`, `Max Packet Length`, `Init_Win_bytes_forward`, `Fwd Packet Length Max`, `Fwd IAT Max`, `Flow IAT Max`, `Fwd IAT Total`, `Flow Duration`, `Fwd Header Length`, `Avg Fwd Segment Size`, `Fwd Packet Length Mean`, `Fwd IAT Mean`

### Top 40 Features (`IG_subset_40`)

`Average Packet Size`, `Packet Length Mean`, `Packet Length Std`, `Packet Length Variance`, `Subflow Bwd Bytes`, `Total Length of Bwd Packets`, `Avg Bwd Segment Size`, `Bwd Packet Length Mean`, `Subflow Fwd Bytes`, `Total Length of Fwd Packets`, `Bwd Packet Length Max`, `Init_Win_bytes_backward`, `Max Packet Length`, `Init_Win_bytes_forward`, `Fwd Packet Length Max`, `Fwd IAT Max`, `Flow IAT Max`, `Fwd IAT Total`, `Flow Duration`, `Fwd Header Length`, `Avg Fwd Segment Size`, `Fwd Packet Length Mean`, `Fwd IAT Mean`, `Flow Bytes/s`, `Bwd Packet Length Std`, `Destination Port`, `Bwd Header Length`, `Fwd Packets/s`, `Bwd Packets/s`, `Fwd Packet Length Std`, `Flow Packets/s`, `Flow IAT Mean`, `Flow IAT Std`, `Fwd IAT Std`, `Bwd IAT Max`, `Bwd IAT Total`, `min_seg_size_forward`, `Bwd IAT Mean`, `Total Backward Packets`, `Subflow Bwd Packets`

---

## 3. Full 69-Feature Information Gain Rankings (Scope 7.1)

| Rank | Feature Name | Mutual Information Score |
| :--- | :--- | :--- |
|  1 | `Average Packet Size` | 0.566685 |
|  2 | `Packet Length Mean` | 0.538708 |
|  3 | `Packet Length Std` | 0.537949 |
|  4 | `Packet Length Variance` | 0.536592 |
|  5 | `Subflow Bwd Bytes` | 0.489973 |
|  6 | `Total Length of Bwd Packets` | 0.489407 |
|  7 | `Avg Bwd Segment Size` | 0.486612 |
|  8 | `Bwd Packet Length Mean` | 0.486349 |
|  9 | `Subflow Fwd Bytes` | 0.468244 |
| 10 | `Total Length of Fwd Packets` | 0.468027 |
| 11 | `Bwd Packet Length Max` | 0.449700 |
| 12 | `Init_Win_bytes_backward` | 0.447185 |
| 13 | `Max Packet Length` | 0.441606 |
| 14 | `Init_Win_bytes_forward` | 0.438647 |
| 15 | `Fwd Packet Length Max` | 0.433698 |
| 16 | `Fwd IAT Max` | 0.423165 |
| 17 | `Flow IAT Max` | 0.412930 |
| 18 | `Fwd IAT Total` | 0.404488 |
| 19 | `Flow Duration` | 0.396743 |
| 20 | `Fwd Header Length` | 0.394684 |
| 21 | `Avg Fwd Segment Size` | 0.391806 |
| 22 | `Fwd Packet Length Mean` | 0.391512 |
| 23 | `Fwd IAT Mean` | 0.387414 |
| 24 | `Flow Bytes/s` | 0.383529 |
| 25 | `Bwd Packet Length Std` | 0.378475 |
| 26 | `Destination Port` | 0.376290 |
| 27 | `Bwd Header Length` | 0.368866 |
| 28 | `Fwd Packets/s` | 0.363786 |
| 29 | `Bwd Packets/s` | 0.359955 |
| 30 | `Fwd Packet Length Std` | 0.359110 |
| 31 | `Flow Packets/s` | 0.357061 |
| 32 | `Flow IAT Mean` | 0.355781 |
| 33 | `Flow IAT Std` | 0.340628 |
| 34 | `Fwd IAT Std` | 0.340075 |
| 35 | `Bwd IAT Max` | 0.302069 |
| 36 | `Bwd IAT Total` | 0.282888 |
| 37 | `min_seg_size_forward` | 0.282301 |
| 38 | `Bwd IAT Mean` | 0.266358 |
| 39 | `Total Backward Packets` | 0.261877 |
| 40 | `Subflow Bwd Packets` | 0.261692 |
| 41 | `Total Fwd Packets` | 0.247213 |
| 42 | `Subflow Fwd Packets` | 0.247071 |
| 43 | `Idle Max` | 0.240504 |
| 44 | `Idle Min` | 0.236713 |
| 45 | `Idle Mean` | 0.235822 |
| 46 | `Bwd IAT Std` | 0.231755 |
| 47 | `Active Mean` | 0.226926 |
| 48 | `Active Max` | 0.225144 |
| 49 | `Active Min` | 0.224788 |
| 50 | `Bwd IAT Min` | 0.201278 |
| 51 | `Down/Up Ratio` | 0.190198 |
| 52 | `Bwd Packet Length Min` | 0.176482 |
| 53 | `act_data_pkt_fwd` | 0.173038 |
| 54 | `Fwd IAT Min` | 0.168763 |
| 55 | `Min Packet Length` | 0.153682 |
| 56 | `Fwd Packet Length Min` | 0.148166 |
| 57 | `Flow IAT Min` | 0.135262 |
| 58 | `PSH Flag Count` | 0.119006 |
| 59 | `ACK Flag Count` | 0.094087 |
| 60 | `FIN Flag Count` | 0.050882 |
| 61 | `Idle Std` | 0.039276 |
| 62 | `URG Flag Count` | 0.030440 |
| 63 | `Active Std` | 0.020540 |
| 64 | `SYN Flag Count` | 0.015190 |
| 65 | `Fwd PSH Flags` | 0.014933 |
| 66 | `Fwd URG Flags` | 0.000007 |
| 67 | `CWE Flag Count` | 0.000000 |
| 68 | `RST Flag Count` | 0.000000 |
| 69 | `ECE Flag Count` | 0.000000 |

---

## 4. Fold-Isolated Detailed Performance Breakdown (Scope 7.2)

| Fold | Feature Budget (`k`) | Out-of-Fold Macro-F1 | Out-of-Fold MCC | Worst-Class Recall | Fit Time (s) | Eval Time (s) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Fold 0 | k = 10 | 0.6843 | 0.9619 | 0.0000 | 1.35s | 0.2s |
| Fold 1 | k = 10 | 0.6770 | 0.9637 | 0.0000 | 1.28s | 0.2s |
| Fold 2 | k = 10 | 0.6650 | 0.9622 | 0.0000 | 1.31s | 0.2s |
| Fold 3 | k = 10 | 0.6928 | 0.9640 | 0.0000 | 1.33s | 0.2s |
| Fold 4 | k = 10 | 0.6949 | 0.9645 | 0.0000 | 1.34s | 0.2s |
| Fold 0 | k = 23 | 0.7170 | 0.9870 | 0.0000 | 1.58s | 0.23s |
| Fold 1 | k = 23 | 0.6995 | 0.9878 | 0.0000 | 1.62s | 0.21s |
| Fold 2 | k = 23 | 0.7213 | 0.9891 | 0.0000 | 1.64s | 0.22s |
| Fold 3 | k = 23 | 0.6568 | 0.9888 | 0.0000 | 1.56s | 0.21s |
| Fold 4 | k = 23 | 0.7417 | 0.9881 | 0.0000 | 1.57s | 0.21s |
| Fold 0 | k = 40 | 0.7144 | 0.9884 | 0.0000 | 2.44s | 0.27s |
| Fold 1 | k = 40 | 0.7124 | 0.9882 | 0.0000 | 2.45s | 0.25s |
| Fold 2 | k = 40 | 0.7189 | 0.9885 | 0.0000 | 2.52s | 0.21s |
| Fold 3 | k = 40 | 0.6920 | 0.9878 | 0.0000 | 2.52s | 0.23s |
| Fold 4 | k = 40 | 0.6938 | 0.9881 | 0.0000 | 2.41s | 0.24s |
| Fold 0 | k = 69 | 0.7065 | 0.9878 | 0.0000 | 2.48s | 0.3s |
| Fold 1 | k = 69 | 0.6786 | 0.9865 | 0.0000 | 2.4s | 0.29s |
| Fold 2 | k = 69 | 0.7233 | 0.9882 | 0.0000 | 2.43s | 0.27s |
| Fold 3 | k = 69 | 0.6695 | 0.9873 | 0.0000 | 2.48s | 0.29s |
| Fold 4 | k = 69 | 0.7025 | 0.9877 | 0.0000 | 2.38s | 0.29s |

