# Stage B.1 — Group Construction and Leakage-Aware Partition Report

**Status:** Partitioning Verified & Sealed  
**Execution Timestamp:** 2026-09-07 04:23:08  
**Governing Seed:** 42  

---

## 1. Executive Summary & Verification Gates

| Metric | Value | Verification Status |
| :--- | :--- | :--- |
| **Total Raw Cleaned Rows** | 2,520,763 | Exact match with Stage A contract |
| **Distinct Composite Groups** | 2,520,763 | 0 redundant flows grouped |
| **CV Fold Decision Gate (§6.4)** | **5-Fold CV Locked** | All 15 classes have >= 5 distinct groups in the training partition (minimum: 'Heartbleed' with 8 groups). Locking 5-fold CV. |
| **Group Leakage Check** | **ZERO Group Overlap** | Verified disjoint partition manifests |

### Partition Distribution Overview

| Partition | Target Ratio | Realized Rows | Realized % | Distinct Groups | Class Coverage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TRAIN** | 70.0% | 1,764,535 | 70.0% | 1,764,535 | 15/15 classes |
| **VAL** | 15.0% | 378,116 | 15.0% | 378,116 | 15/15 classes |
| **TEST** | 15.0% | 378,112 | 15.0% | 378,112 | 15/15 classes |

---

## 2. Mandatory Group & Row Breakdown Across All 15 Classes (§6.3)

| Class Label | Total Rows | Total Groups | Train Rows (Groups) | Val Rows (Groups) | Test Rows (Groups) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BENIGN` | 2,095,022 | 2,095,022 | 1,466,516 (1,466,516) | 314,253 (314,253) | 314,253 (314,253) |
| `Bot` | 1,948 | 1,948 | 1,364 (1,364) | 292 (292) | 292 (292) |
| `DDoS` | 128,014 | 128,014 | 89,610 (89,610) | 19,202 (19,202) | 19,202 (19,202) |
| `DoS GoldenEye` | 10,286 | 10,286 | 7,200 (7,200) | 1,543 (1,543) | 1,543 (1,543) |
| `DoS Hulk` | 172,846 | 172,846 | 120,992 (120,992) | 25,927 (25,927) | 25,927 (25,927) |
| `DoS Slowhttptest` | 5,228 | 5,228 | 3,660 (3,660) | 784 (784) | 784 (784) |
| `DoS slowloris` | 5,385 | 5,385 | 3,769 (3,769) | 808 (808) | 808 (808) |
| `FTP-Patator` | 5,931 | 5,931 | 4,152 (4,152) | 890 (890) | 889 (889) |
| `Heartbleed` | 11 | 11 | 8 (8) | 2 (2) | 1 (1) |
| `Infiltration` | 36 | 36 | 25 (25) | 6 (6) | 5 (5) |
| `PortScan` | 90,694 | 90,694 | 63,486 (63,486) | 13,604 (13,604) | 13,604 (13,604) |
| `SSH-Patator` | 3,219 | 3,219 | 2,253 (2,253) | 483 (483) | 483 (483) |
| `Web Attack – Brute Force` | 1,470 | 1,470 | 1,029 (1,029) | 221 (221) | 220 (220) |
| `Web Attack – Sql Injection` | 21 | 21 | 15 (15) | 3 (3) | 3 (3) |
| `Web Attack – XSS` | 652 | 652 | 456 (456) | 98 (98) | 98 (98) |

---

## 3. Training Partition Internal CV Folds (§5.4)

Configured with **5-Fold `StratifiedGroupKFold`** (`seed=42`):

| Fold Index | Validation Rows | Validation Groups | Class Coverage | Rare Class Representation |
| :--- | :--- | :--- | :--- | :--- |
| Fold 0 | 352,907 | 352,907 | 15/15 | HB: 2, Inf: 5, SQL: 3 |
| Fold 1 | 352,907 | 352,907 | 15/15 | HB: 2, Inf: 5, SQL: 3 |
| Fold 2 | 352,907 | 352,907 | 15/15 | HB: 1, Inf: 5, SQL: 3 |
| Fold 3 | 352,907 | 352,907 | 15/15 | HB: 1, Inf: 5, SQL: 3 |
| Fold 4 | 352,907 | 352,907 | 15/15 | HB: 2, Inf: 5, SQL: 3 |

---

## 4. Day-of-Origin Monitoring (§5.3.3)

| Source File (Capture Session) | Total Rows | Train Rows (%) | Val Rows (%) | Test Rows (%) |
| :--- | :--- | :--- | :--- | :--- |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 217,741 | 152,308 (69.9%) | 32,604 (15.0%) | 32,829 (15.1%) |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 205,166 | 143,508 (69.9%) | 30,878 (15.1%) | 30,780 (15.0%) |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 172,953 | 120,932 (69.9%) | 25,980 (15.0%) | 26,041 (15.1%) |
| `Monday-WorkingHours.pcap_ISCX.csv` | 502,627 | 351,753 (70.0%) | 75,311 (15.0%) | 75,563 (15.0%) |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 242,285 | 169,460 (69.9%) | 36,461 (15.0%) | 36,364 (15.0%) |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 156,149 | 109,527 (70.1%) | 23,295 (14.9%) | 23,327 (14.9%) |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 421,565 | 295,626 (70.1%) | 63,064 (15.0%) | 62,875 (14.9%) |
| `Wednesday-workingHours.pcap_ISCX.csv` | 602,277 | 421,421 (70.0%) | 90,523 (15.0%) | 90,333 (15.0%) |

