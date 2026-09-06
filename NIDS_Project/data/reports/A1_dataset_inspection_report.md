# Stage A.1 — Dataset Inspection Report

**Specification Version:** `Stage-A-v3`  
**Project:** Machine Learning-based NIDS on CICIDS2017  
**Scope:** Strictly Read-Only Inspection of Raw Data  

---

## 1. Environment and Reproducibility Metadata

| Item | Value |
|---|---|
| **Python Version** | `3.12.10` |
| **pandas Version** | `3.0.5` |
| **NumPy Version** | `2.5.2` |
| **PyArrow Version** | `25.0.1` |
| **Operating System** | `Windows-11-10.0.26220-SP0` |
| **Script Name** | `stage_a1_inspect.py` |
| **Specification Version** | `Stage-A-v3` |

---

## 2. Raw File Integrity & SHA-256 Checksums

Each raw CSV file in `data/raw/` was hashed directly on disk (read-only binary streaming) prior to any parsing.

| File Name | File Size (Bytes) | Row Count | SHA-256 Checksum |
|---|---:|---:|---|
| `Monday-WorkingHours.pcap_ISCX.csv` | 176,927,918 | 529,918 | `852c4beb34eda186f32561fa79df7a0747e92e1a6535b01270820dd9ffe17f34` |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 135,078,995 | 445,909 | `52b8692ae8c7d2ed04671fe2b98335693c0a92c7ab157d8c8b534d6523080851` |
| `Wednesday-workingHours.pcap_ISCX.csv` | 225,166,395 | 692,703 | `893c27dc968bf7a8adef1689f90be55ca4a4dc3088fb63d6ff247ac56856df2a` |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 52,023,263 | 170,366 | `d67066211fb1689c78406f1506f4c44704ecb92088353d5c96d96d6474eb819d` |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 83,102,436 | 288,602 | `6bcda3857c2504676034e3ea57762d38393cc734cb377a726bd5cb153961b1b5` |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 58,316,725 | 191,033 | `53a41c24d570ea83b7ac55b2e94df94e7a8216aeb80a2af0246b6bc8bb543000` |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 76,906,168 | 286,467 | `ca1824c51bfbb7b3c72290a11be04366ba8815878c6a1cc5c44cb1cee269e99b` |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 77,123,859 | 225,745 | `6ff1580f5f81c0ae28a26f7631721018577f5f7c5e0feac28b795fcfe7b411ee` |

**Total Raw Records:** 2,830,743 rows across 8 files.

---

## 3. Label Analysis & Encoding Corruption

### 3.1 Global Class Distribution

| Class Label | Row Count | Percentage | Expected Class? |
|---|---:|---:|:---:|
| `BENIGN` | 2,273,097 | 80.3004% | YES |
| `DoS Hulk` | 231,073 | 8.1630% | YES |
| `PortScan` | 158,930 | 5.6144% | YES |
| `DDoS` | 128,027 | 4.5227% | YES |
| `DoS GoldenEye` | 10,293 | 0.3636% | YES |
| `FTP-Patator` | 7,938 | 0.2804% | YES |
| `SSH-Patator` | 5,897 | 0.2083% | YES |
| `DoS slowloris` | 5,796 | 0.2048% | YES |
| `DoS Slowhttptest` | 5,499 | 0.1943% | YES |
| `Bot` | 1,966 | 0.0695% | YES |
| `Web Attack � Brute Force` | 1,507 | 0.0532% | YES |
| `Web Attack � XSS` | 652 | 0.0230% | YES |
| `Infiltration` | 36 | 0.0013% | YES |
| `Web Attack � Sql Injection` | 21 | 0.0007% | YES |
| `Heartbleed` | 11 | 0.0004% | YES |

### 3.2 Byte-Level Corruption in Web Attack Labels

The following raw labels were confirmed to contain the Unicode replacement character (`U+FFFD`, UTF-8 byte sequence `0xEF 0xBF 0xBD`):

| Raw Label String | Byte Hex Pattern | Required Normalization (Stage A.2) |
|---|---|---|
| `Web Attack � Brute Force` | `5765622041747461636b20efbfbd20...` | `Web Attack – Brute Force` |
| `Web Attack � XSS` | `5765622041747461636b20efbfbd20...` | `Web Attack – XSS` |
| `Web Attack � Sql Injection` | `5765622041747461636b20efbfbd20...` | `Web Attack – Sql Injection` |

---

## 4. Missing (`NaN`) and Infinite (`±inf`) Numeric Values

Total unique rows containing missing or infinite values: **2,867** (0.1013% of dataset).

### 4.1 Per-Column Breakdown

| Column Name | `NaN` Count | `+inf` Count | `-inf` Count | Total Cells |
|---|---:|---:|---:|---:|
| `Flow Bytes/s` | 1,358 | 1,509 | 0 | 2,867 |
| `Flow Packets/s` | 0 | 2,867 | 0 | 2,867 |

### 4.2 Breakdown by Class Label

| Class Label | Rows with NaN / ±inf | % of Class |
|---|---:|---:|
| `BENIGN` | 1,777 | 0.0782% |
| `DoS Hulk` | 949 | 0.4107% |
| `PortScan` | 126 | 0.0793% |
| `Bot` | 10 | 0.5086% |
| `FTP-Patator` | 3 | 0.0378% |
| `DDoS` | 2 | 0.0016% |

---

## 5. Negative Values in Conceptually Non-Negative Columns

### 5.1 Group 1: Large-Magnitude Overflow Columns (Covered by Rule 4 in Stage A.2)

| Column Name | Negative Rows | Observed Min | Observed Max | Nearest $2^n$ | Rel. Deviation |
|---|---:|---:|---:|:---:|---:|
| `Fwd Header Length` | 35 | -32,212,234,632 | -11 | `$2^35$` | 6.250058% |
| `Bwd Header Length` | 22 | -1,073,741,320 | -83,885,011 | `$2^30$` | 0.000047% |
| `min_seg_size_forward` | 35 | -536,870,661 | -1 | `$2^29$` | 0.000047% |

### 5.2 Group 2: Small-Magnitude Timing/Rate Columns (Deliberately Preserved per Section 7a)

> [!IMPORTANT]
> **Scope Notice:** Group 2 negative values stem from clock-rounding and timestamp jitter. Per Section 7a of the specification, these columns are **not** removed by Rule 4 in Stage A.2 and are left untouched for human evaluation.

| Column Name | Negative Rows | Observed Min | Observed Max | Primary Affected Classes |
|---|---:|---:|---:|---|---|
| `Flow Duration` | 115 | -13.00 | -1.00 | BENIGN (115) |
| `Flow IAT Mean` | 115 | -13.00 | -1.00 | BENIGN (115) |
| `Flow IAT Max` | 115 | -13.00 | -1.00 | BENIGN (115) |
| `Flow IAT Min` | 2,891 | -14.00 | -1.00 | BENIGN (2697), FTP-Patator (4) |
| `Fwd IAT Min` | 17 | -12.00 | -1.00 | DoS Hulk (8), DoS GoldenEye (3) |
| `Flow Bytes/s` | 85 | -261,000,000.00 | -461,538.46 | BENIGN (85) |
| `Flow Packets/s` | 115 | -2,000,000.00 | -153,846.15 | BENIGN (115) |

---

## 6. TCP Window Size Sentinel (`-1`) Values (Rule 5)

| Column Name | Rows with `-1` | % of Entire Dataset | Action in Stage A.2 |
|---|---:|---:|---|---|
| `Init_Win_bytes_forward` | 1,001,189 | 35.37% | **Preserve unchanged** (Rule 5) |
| `Init_Win_bytes_backward` | 1,441,552 | 50.92% | **Preserve unchanged** (Rule 5) |

---

## 7. Duplicate Rows Analysis (Rule 6)

### 7.1 Within-File Duplication

| File Name | Total Rows | Duplicate Rows (Within File) | Duplicate % |
|---|---:|---:|---:|
| `Monday-WorkingHours.pcap_ISCX.csv` | 529,918 | 26,935 | 5.08% |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 445,909 | 24,065 | 5.40% |
| `Wednesday-workingHours.pcap_ISCX.csv` | 692,703 | 81,909 | 11.82% |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 170,366 | 6,066 | 3.56% |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 288,602 | 35,630 | 12.35% |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 191,033 | 6,888 | 3.61% |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 286,467 | 72,353 | 25.26% |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 225,745 | 2,633 | 1.17% |
| **Sum (Within-File)** | **2,830,743** | **256,479** | **9.06%** |

### 7.2 Combined Global Duplication (All 8 Files)

- **Total Unique Rows Across Dataset:** 2,522,362
- **Total Duplicate Rows (Global, Keeping First):** 308,381 (10.89% of dataset)
- **Incremental Cross-File-Only Duplicates:** 51,902 (1.83% of dataset)
- **Hashing Methodology:** 64-bit row hash over all 79 original columns (`Label` included, `__source_file__` excluded). Hash collision probability bounded by $\approx 10^{-7}$.

---

## 8. Constant & Duplicate Features Analysis

### 8.1 Exactly Constant (Zero-Variance) Features (Rule 7): 8 Columns

| Column Name | Constant Value | Rule 7 Action |
|---|---:|:---:|
| `Bwd Avg Bulk Rate` | 0.0 | **Drop Column** |
| `Bwd Avg Bytes/Bulk` | 0.0 | **Drop Column** |
| `Bwd Avg Packets/Bulk` | 0.0 | **Drop Column** |
| `Bwd PSH Flags` | 0.0 | **Drop Column** |
| `Bwd URG Flags` | 0.0 | **Drop Column** |
| `Fwd Avg Bulk Rate` | 0.0 | **Drop Column** |
| `Fwd Avg Bytes/Bulk` | 0.0 | **Drop Column** |
| `Fwd Avg Packets/Bulk` | 0.0 | **Drop Column** |

### 8.2 Duplicate Features (Rule 8)

- **Header Duplicate `Fwd Header Length`:** Detected at raw header positions **[34, 55]**.
- **Row-wise Equality:** 2,830,743 / 2,830,743 valid rows (**100.0000%**).
- **Rule 8 Action:** Drop redundant column `Fwd Header Length.1`, retain first copy.

### 8.3 Candidate Redundant Pairs (Near-Duplicates Kept for Stage B)

| Feature A | Feature B | Equal Rows / Total | Match % | Action |
|---|---|---:|---:|---|---|
| `Total Fwd Packets` | `Subflow Fwd Packets` | 2,830,743 / 2,830,743 | 100.0000% | **Exact Duplicate** |
| `Total Backward Packets` | `Subflow Bwd Packets` | 2,830,743 / 2,830,743 | 100.0000% | **Exact Duplicate** |
| `Fwd Packet Length Mean` | `Avg Fwd Segment Size` | 2,830,742 / 2,830,743 | 100.0000% | Keep for Stage B |
| `Total Length of Fwd Packets` | `Subflow Fwd Bytes` | 2,830,742 / 2,830,743 | 100.0000% | Keep for Stage B |
| `Bwd Packet Length Mean` | `Avg Bwd Segment Size` | 2,830,681 / 2,830,743 | 99.9978% | Keep for Stage B |
| `Total Length of Bwd Packets` | `Subflow Bwd Bytes` | 2,830,597 / 2,830,743 | 99.9948% | Keep for Stage B |

---

## 9. Unclassified Issues

✅ **No unclassified issues found.** All observed data characteristics align with `Stage_A_Implementation_Spec.md`.

---
*Report generated deterministically by `stage_a1_inspect.py` in read-only mode.*