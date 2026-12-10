# Stage A.2 — Cleaning Audit Report

**Specification Version:** `Stage-A-v3`  
**Project:** Machine Learning-based NIDS on CICIDS2017  
**Execution Type:** Locked Cleaning Pipeline  

---

## 1. Environment and Reproducibility Metadata

| Item | Value |
|---|---|
| **Python Version** | `3.12.10` |
| **pandas Version** | `3.0.5` |
| **NumPy Version** | `2.5.2` |
| **PyArrow Version** | `25.0.1` |
| **Operating System** | `Windows-11-10.0.26220-SP0` |
| **Script Name** | `stage_a2_clean.py` |
| **Specification Version** | `Stage-A-v3` |

---

## 2. Mandatory Cleaning Audit Summary

```text
STAGE A.2 — CLEANING AUDIT

Rows
----
Original combined rows:                         2,830,743
Removed — invalid/missing labels (Rule 2):      0
Removed — missing/infinite values (Rule 3):     2,867
Removed — extreme negative anomalies (Rule 4):   35
Removed — exact duplicate rows global (Rule 6): 307,078
Final cleaned rows:                              2,520,763

Features
--------
Original numeric features:                       78
Removed — constant features (Rule 7):           8
Removed — exact duplicate feature (Rule 8):     1
Final numeric features:                          69 (+ Label, + __source_file__)
```

### Automated Arithmetic Reconciliation Assertion (§4.4a)
- **Row Reconciliation:** `2,830,743 - 0 - 2,867 - 35 - 307,078 == 2,520,763` ➔ **PASS**
- **Feature Reconciliation:** `78 - 8 - 1 == 69` ➔ **PASS**

---

## 3. Per-Column Breakdown for Rule 3 (Missing / Infinite Numeric Values)

| Column Name | `NaN` Count | `+inf` Count | `-inf` Count | Rows Removed |
|---|---:|---:|---:|---:|
| `Flow Bytes/s` | 1,358 | 1,509 | 0 | 2,867 |
| `Flow Packets/s` | 0 | 2,867 | 0 | 2,867 |

Total unique rows removed at Step 6: **2,867**

---

## 4. Per-Column Breakdown for Rule 4 (Group 1 Negative Anomalies)

| Column Name | Negative Rows Removed | Observed Min | Observed Max |
|---|---:|---:|---:|
| `Fwd Header Length` | 35 | -32,212,234,632 | -11 |
| `Fwd Header Length.1` | 35 | -32,212,234,632 | -11 |
| `Bwd Header Length` | 22 | -1,073,741,320 | -83,885,011 |
| `min_seg_size_forward` | 35 | -536,870,661 | -1 |

Total unique rows removed at Step 7: **35**

> [!NOTE]
> Group 2 negative values in timing/rate columns were deliberately preserved untouched per Section 7a of the specification.

---

## 5. Constant Features Removed (Rule 7)

| Column Name | Constant Value | Reason |
|---|---:|:---:|
| `Bwd Avg Bulk Rate` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Bwd Avg Bytes/Bulk` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Bwd Avg Packets/Bulk` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Bwd PSH Flags` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Bwd URG Flags` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Fwd Avg Bulk Rate` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Fwd Avg Bytes/Bulk` | 0.0 | Zero-variance (1 unique value across cleaned rows) |
| `Fwd Avg Packets/Bulk` | 0.0 | Zero-variance (1 unique value across cleaned rows) |

Total constant features removed: **8**

---

## 6. Duplicate Feature Removed (Rule 8)

- **Dropped Feature:** `Fwd Header Length.1`
- **Retained Partner:** `Fwd Header Length` (100% row-wise match across all cleaned rows)

---

## 7. TCP Window Size Sentinels Preserved (Rule 5)

- `Init_Win_bytes_forward`: **910,977** rows with `-1` (36.14% of cleaned dataset), preserved unchanged.
- `Init_Win_bytes_backward`: **1,215,590** rows with `-1` (48.22% of cleaned dataset), preserved unchanged.

---

## 8. Metadata and File Integrity

- **`__source_file__` Status:** Present, appended as the **last column** (index 70), with **0 nulls**.
- **Cleaned Parquet:** `<project_root>\NIDS_Project\data\cleaned\cleaned_dataset.parquet` (320,259,825 bytes)
- **Cleaned CSV:** `<project_root>\NIDS_Project\data\cleaned\cleaned_dataset.csv` (940,007,950 bytes)
- **Raw Files:** Strictly read-only; untouched.

---
*Report generated deterministically by `stage_a2_clean.py`.*