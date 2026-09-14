# Sub-stage D.5 Report — Quarantined Test Evaluation & Final Benchmarks

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 06:10:15  
**Runtime:** 32.3s  
**Governing Specification:** `Implmentation_Plan/Stage_D_Implementation_Spec.md` (§7)  

---

## 1. Final Test Partition Headline Results (378,112 Test Flows)

- **Model Architecture:** `Random_Forest`
- **Feature Subset:** `GA_subset_k23` ($k = 23$)
- **Class Weighting:** `balanced`
- **Test Macro-F1:** **0.89843**
- **Test Multiclass MCC:** **0.99491**
- **Test Worst-Class Recall:** **0.40816** (`Web Attack – XSS`)
- **Test Overall Accuracy:** **0.99846**
- **Inference Latency:** **2.13 μs / flow**

---

## 2. Per-Class Performance Breakdown (All 15 Classes)

| Class Label | Precision | Recall | F1-Score | Support (Test Flows) |
|---|:---:|:---:|:---:|:---:|
| `BENIGN` | 0.9999 | 0.9986 | 0.9993 | 314,253 |
| `Bot` | 0.6761 | 0.9795 | 0.8000 | 292 |
| `DDoS` | 0.9995 | 0.9998 | 0.9997 | 19,202 |
| `DoS GoldenEye` | 0.9968 | 0.9981 | 0.9974 | 1,543 |
| `DoS Hulk` | 0.9952 | 0.9998 | 0.9975 | 25,927 |
| `DoS Slowhttptest` | 0.9848 | 0.9911 | 0.9879 | 784 |
| `DoS slowloris` | 0.9865 | 0.9926 | 0.9895 | 808 |
| `FTP-Patator` | 0.9989 | 1.0000 | 0.9994 | 889 |
| `Heartbleed` | 0.5000 | 1.0000 | 0.6667 | 1 |
| `Infiltration` | 1.0000 | 0.8000 | 0.8889 | 5 |
| `PortScan` | 0.9894 | 0.9996 | 0.9945 | 13,604 |
| `SSH-Patator` | 0.9979 | 1.0000 | 0.9990 | 483 |
| `Web Attack – Brute Force` | 0.7422 | 0.7591 | 0.7506 | 220 |
| `Web Attack – Sql Injection` | 1.0000 | 1.0000 | 1.0000 | 3 |
| `Web Attack – XSS` | 0.4040 | 0.4082 | 0.4061 | 98 |

---

## 3. Quarantined Test Set Evaluation Policy Invariant

> [!IMPORTANT]
> Final frozen-model predictions were generated **exactly once**. These identical predictions are saved and will be directly reused in Stage E for severity-weighted recall and cost matrix evaluations. Zero test-based tuning was performed.

**Sub-stage D.5 is formally COMPLETED.**
