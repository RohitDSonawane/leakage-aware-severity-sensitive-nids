# Stage B — Consolidated Decision Record

- **Timestamp:** `2026-09-11 22:12:45`
- **Spec Version:** `Stage-B-v2-reconciled`
- **Status:** **STAGE B COMPLETE — READY FOR HUMAN SIGN-OFF BEFORE STAGE D**

---

## 1. Locked Pipeline Configuration Reference

| Parameter | Locked Value | Source / Spec |
|:---|:---:|:---|
| `candidate_feature_count` | `69` | Cleaned Dataset Feature Set |
| `cv_folds_locked` | `5` | Locked 5-Fold StratifiedGroupKFold |
| `sample_seed` | `42` | B.0 Deterministic Calibration Seed |
| `sample_size` | `250000` | B.0 Calibration Report ($N=250,000$) |
| `rf_fitness_config` | `{"n_estimators": 20, "max_depth": 12, "max_features": "sqrt"}` | Lightweight Fitness Classifier |

---

## 2. Partition Summary (B.1)

- **Partition Split:** 70% Train (1,764,535 rows) / 15% Validation (378,116 rows) / 15% Test (378,112 rows)
- **Cross-Validation Scheme:** 5-Fold `StratifiedGroupKFold` on the Training partition, grouped by source file, label and the full feature vector. The released CSV files contain no IP addresses. After Stage A deduplication every group holds one row, so this behaves as a stratified row-level split and does not control conversation-level leakage. *(Corrected 2026-12-23: this line previously named Day, Source IP and Destination IP, which the data does not contain. No result changed.)*
- **Integrity Verification:** Zero group overlap across folds; all 15 classes represented in training folds (Heartbleed 8 groups $\ge 5$).
- **Partition Isolation:** Test and validation partitions remained **100% untouched** throughout Stage B.

---

## 3. Selected Feature Subsets Carried Forward to Stage D

The following feature subsets are finalized and locked for consumption in Stage D:

### Feature Budget $k = 10$

- **Primary Architecture (GA Winner - Seed 0):**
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
- **Control Filter Baseline (IG Top-10):**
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

### Feature Budget $k = 23$

- **Primary Architecture (GA Winner - Seed 4):**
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
- **Control Filter Baseline (IG Top-23):**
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

### Feature Budget $k = 40$

- **Primary Architecture (GA Winner - Seed 2):**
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
- **Control Filter Baseline (IG Top-40):**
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

### Full-Feature Benchmark ($k = 69$)
- Full 69 features from `cleaned_dataset.parquet` as the unreduced upper-bound baseline.

---

## 4. Summary Table of Feature Selection Performance

| Budget ($k$) | IG Mean Macro-F1 | GA Winning Macro-F1 | Difference (GA - IG) | Wilcoxon $p$ | Cohen's $d$ | Selected Primary Subset |
|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **k=10** | 0.6828 | **0.8103** | **+0.1275** | `0.0625` | `5.4196` | `GA_subset_k10` (Seed 0) |
| **k=23** | 0.7073 | **0.7993** | **+0.0921** | `0.0625` | `3.3827` | `GA_subset_k23` (Seed 4) |
| **k=40** | 0.7063 | **0.7832** | **+0.0769** | `0.0625` | `4.0203` | `GA_subset_k40` (Seed 2) |
| **k=69 (Full)** | 0.6961 | N/A | N/A | N/A | N/A | `Full_69` (Baseline) |

---

## 5. Formal Governance & Protocol Compliance Statement

1. **Leakage-Free Execution:** No feature selection or ranking procedure accessed data outside the training partition.
2. **CV Power Limitation Acknowledged:** Internal CV comparisons ($n=5$) reached the structural minimum $p=0.0625$ with Cohen's $d > 3.0$ across all budgets.
3. **Non-Generalization Disclaimer:** The fold-level comparisons reported here reflect internal search convergence and optimization efficacy within the training partition. They do not constitute unbiased out-of-sample generalization claims, which are strictly reserved for evaluation on the untouched outer test partition in Stage D/E.

---

## 6. Sign-Off & Handoff Checklist

- [x] Stage B.0: Calibration sign-off completed ($N=250,000$, RF params locked).
- [x] Stage B.1: 5-fold StratifiedGroupKFold partitioning validated and locked.
- [x] Stage B.2: Information Gain 69-feature ranking and 5-fold CV baselines computed.
- [x] Stage B.3: GA wrapper search (15 runs on GCP c3-standard-8 VM) executed with full RNG checkpoints.
- [x] Stage B.4: Statistical Wilcoxon comparison, Jaccard stability, and Decision #10 selection executed.
- [x] **Human Sign-Off:** Formally approved and signed off. Stage B is locked and closed. Handoff to Stage C / Stage D authorized.

### Formal Sign-Off Record
- **Sign-Off Status:** `APPROVED & LOCKED`
- **Authorized By:** Lead Researcher / Project Team
- **Timestamp:** `2026-09-11 23:42:00`
- **Handoff Target:** Stage C (Severity Metric & Cost Matrix Formulation) and Stage D (Classifier Training & Imbalance Mitigation)


