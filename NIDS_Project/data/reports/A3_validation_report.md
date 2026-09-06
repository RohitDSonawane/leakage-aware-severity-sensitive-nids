# Stage A.3 — Cleaning Validation Report

**Specification Version:** `Stage-A-v3`  
**Project:** Machine Learning-based NIDS on CICIDS2017  
**Execution Type:** Strictly Read-Only Contract Verification  

---

## 1. Environment and Reproducibility Metadata

| Item | Value |
|---|---|
| **Python Version** | `3.12.10` |
| **pandas Version** | `3.0.5` |
| **NumPy Version** | `2.5.2` |
| **PyArrow Version** | `25.0.1` |
| **Operating System** | `Windows-11-10.0.26220-SP0` |
| **Script Name** | `stage_a3_validate.py` |
| **Specification Version** | `Stage-A-v3` |

---

## 2. Final Summary Block (§5.2.5)

```text
STAGE A — DATASET INTEGRITY — FINAL SUMMARY

Raw:
    Rows: 2,830,743
    Features: 78 (+ Label)
    Classes: 15

Cleaning (from A.2 audit):
    Invalid labels removed:           0
    Missing/infinite rows removed:    2,867
    Extreme anomaly rows removed:     35
    Duplicate rows removed:           307,078
    Constant features removed:        8
    Duplicate features removed:       1

Cleaned:
    Rows: 2,520,763
    Features: 69 (+ Label, + __source_file__)
    Classes: 15 (confirming no class was eliminated)

Validation:
    Missing/infinite                      : PASS
    Extreme anomalies (Group 1)           : PASS
    Group 2 negatives preserved in surviving rows: PASS
    Duplicate rows                        : PASS
    Constant features                     : PASS
    Duplicate feature                     : PASS
    Labels valid                          : PASS
    TCP -1 sentinels preserved            : PASS
    __source_file__ present & populated   : PASS
    Row order preserved                   : PASS
    Column order preserved                : PASS
    Raw files untouched (SHA-256)         : PASS
    No class fully eliminated             : PASS
    Arithmetic reconciliation (4.4a)      : PASS
```

> [!NOTE]
> The duplicate-row removal count refers to duplicates removed during A.2 after prior cleaning rules had been applied; therefore, it is not expected to equal the raw duplicate count reported by A.1.

---

## 3. Before-vs-After Per-Class Removal Impact Analysis (§5.2.2)

| Class Label | Raw Count | Cleaned Count | Rows Removed | % Removed |
|---|---:|---:|---:|---:|
| `BENIGN` | 2,273,097 | 2,095,022 | 178,075 | 7.83% |
| `DoS Hulk` | 231,073 | 172,846 | 58,227 | 25.20% |
| `PortScan` | 158,930 | 90,694 | 68,236 | 42.93% |
| `DDoS` | 128,027 | 128,014 | 13 | 0.01% |
| `DoS GoldenEye` | 10,293 | 10,286 | 7 | 0.07% |
| `FTP-Patator` | 7,938 | 5,931 | 2,007 | 25.28% |
| `SSH-Patator` | 5,897 | 3,219 | 2,678 | 45.41% |
| `DoS slowloris` | 5,796 | 5,385 | 411 | 7.09% |
| `DoS Slowhttptest` | 5,499 | 5,228 | 271 | 4.93% |
| `Bot` | 1,966 | 1,948 | 18 | 0.92% |
| `Web Attack – Brute Force` | 1,507 | 1,470 | 37 | 2.46% |
| `Web Attack – XSS` | 652 | 652 | 0 | 0.00% |
| `Infiltration` | 36 | 36 | 0 | 0.00% |
| `Web Attack – Sql Injection` | 21 | 21 | 0 | 0.00% |
| `Heartbleed` | 11 | 11 | 0 | 0.00% |
| **Total** | **2,830,743** | **2,520,763** | **309,980** | **10.95%** |

### 3.1 Minority Class Evaluation

> [!NOTE]
> **Minority Class Preservation:** No rows were removed from the three extreme minority classes (`Heartbleed`, `Web Attack – Sql Injection`, `Infiltration`), and none of these classes were eliminated during cleaning:
>
> - `Heartbleed`: **11** raw ➔ **11** cleaned (0.00% removed)
> - `Web Attack – Sql Injection`: **21** raw ➔ **21** cleaned (0.00% removed)
> - `Infiltration`: **36** raw ➔ **36** cleaned (0.00% removed)

---

## 4. Raw Data Cryptographic Integrity Confirmation (§5.2.4)

Authoritative byte-for-byte SHA-256 verification of all 8 files in `data/raw/*.csv` against the baseline in `A1_dataset_inspection_report.json`:

| File Name | SHA-256 Baseline (A.1) | SHA-256 Re-check (A.3) | Status |
|---|---|---|:---:|
| `Monday-WorkingHours.pcap_ISCX.csv` | `852c4beb34eda186...` | `852c4beb34eda186...` | **PASS** |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | `52b8692ae8c7d2ed...` | `52b8692ae8c7d2ed...` | **PASS** |
| `Wednesday-workingHours.pcap_ISCX.csv` | `893c27dc968bf7a8...` | `893c27dc968bf7a8...` | **PASS** |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | `d67066211fb1689c...` | `d67066211fb1689c...` | **PASS** |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | `6bcda3857c250467...` | `6bcda3857c250467...` | **PASS** |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | `53a41c24d570ea83...` | `53a41c24d570ea83...` | **PASS** |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | `ca1824c51bfbb7b3...` | `ca1824c51bfbb7b3...` | **PASS** |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | `6ff1580f5f81c0ae...` | `6ff1580f5f81c0ae...` | **PASS** |

---

## 5. Feature Schema & Column Integrity

- **Total Numeric Features Retained:** **69**
- **Categorical Target:** `Label` (unencoded string, 15 classes)
- **Metadata Column:** `__source_file__` (index 70, last position, 0 nulls)
- **Total Retained Columns:** **71**
- **Constant Features Removed:** 8 columns (`Bwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd PSH Flags`, `Bwd URG Flags`, `Fwd Avg Bulk Rate`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`)
- **Duplicate Feature Removed:** 1 column (`Fwd Header Length.1`)

---

## 6. Scope Boundary Audit (Group 2 Negatives & Sentinels)

### 6.1 Group 2 Negative Timing/Rate Columns (Preserved per Section 7a)

| Column Name | Negative Rows in Cleaned Dataset |
|---|---:|
| `Flow Duration` | 107 |
| `Flow IAT Mean` | 107 |
| `Flow IAT Max` | 107 |
| `Flow IAT Min` | 2,880 |
| `Fwd IAT Min` | 17 |
| `Flow Bytes/s` | 78 |
| `Flow Packets/s` | 107 |

### 6.2 TCP Window Size Sentinels (Rule 5)

- `Init_Win_bytes_forward`: **910,977** rows with `-1` (36.14% of cleaned dataset), confirmed preserved.
- `Init_Win_bytes_backward`: **1,215,590** rows with `-1` (48.22% of cleaned dataset), confirmed preserved.

---
*Report generated deterministically by `stage_a3_validate.py` in read-only mode.*