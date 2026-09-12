# Stage C.1 — Partition Manifest Audit & Group Integrity Sealing Report

**Status:** PASSED & SEALED  
**Execution Timestamp:** 2026-09-12 21:42:06  
**Audit Elapsed Time:** 7.11s  
**Governing Protocol Seed:** 42  

---

## 1. Executive Summary & Verification Gates

| Verification Gate | Specification / Target | Realized Metric | Status |
|---|---|---|---|
| **Row-to-Group Mapping** | 1-to-1 continuous alignment [0, N-1] | Continuous, 100% Label & Source match | **PASSED** |
| **Total Row Count** | 2,520,763 | 2,520,763 | **PASSED** |
| **Partition Proportions** | Locked target (~70/15/15) | Train: 70.000%, Val: 15.000%, Test: 15.000% | **PASSED** |
| **Partition Disjointness** | Zero overlap across splits | Train ∩ Val = 0, Train ∩ Test = 0, Val ∩ Test = 0 | **PASSED** |
| **Partition Class Coverage** | 15/15 classes in each split | Train: 15/15, Val: 15/15, Test: 15/15 | **PASSED** |
| **CV Fold Row Balance** | Exactly 352,907 rows/fold | 352,907 rows across all 5 folds | **PASSED** |
| **CV Fold Class Coverage** | 15/15 classes in every fold | 15/15 classes (0 dropouts in any fold) | **PASSED** |
| **Rare Class Representation** | Floor >= 1 in all folds | HB >= 1, Inf >= 5, SQL >= 3 | **PASSED** |

---

## 2. Partition Distribution Overview

| Partition | Target Ratio | Realized Rows | Realized % | Class Coverage | Group Disjointness |
|---|---|---|---|---|---|
| **TRAIN** | ~70.0% | 1,764,535 | 70.000% | 15/15 | Sealed (0 overlap) |
| **VAL** | ~15.0% | 378,116 | 15.000% | 15/15 | Sealed (0 overlap) |
| **TEST** | ~15.0% | 378,112 | 15.000% | 15/15 | Sealed (0 overlap) |
| **TOTAL** | 100.0% | 2,520,763 | 100.000% | 15/15 | Isolated |

---

## 3. Audited 5-Fold Cross-Validation Matrix

Cross-validation configured with 5-fold `StratifiedGroupKFold` (`seed=42`). Exactly 352,907 validation rows per fold.

| Class Label | Total Train | Fold 0 | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Status |
|---|---|---|---|---|---|---|---|
| `BENIGN` | 1,466,516 | 293,303 | 293,302 | 293,304 | 293,303 | 293,304 | PASS |
| `Bot` | 1,364 | 273 | 272 | 273 | 273 | 273 | PASS |
| `DDoS` | 89,610 | 17,922 | 17,922 | 17,922 | 17,922 | 17,922 | PASS |
| `DoS GoldenEye` | 7,200 | 1,440 | 1,440 | 1,440 | 1,440 | 1,440 | PASS |
| `DoS Hulk` | 120,992 | 24,198 | 24,199 | 24,198 | 24,199 | 24,198 | PASS |
| `DoS Slowhttptest` | 3,660 | 732 | 732 | 732 | 732 | 732 | PASS |
| `DoS slowloris` | 3,769 | 754 | 754 | 754 | 754 | 753 | PASS |
| `FTP-Patator` | 4,152 | 831 | 831 | 830 | 830 | 830 | PASS |
| `Heartbleed` | 8 | 2 | 2 | 1 | 1 | 2 | PASS |
| `Infiltration` | 25 | 5 | 5 | 5 | 5 | 5 | PASS |
| `PortScan` | 63,486 | 12,697 | 12,697 | 12,697 | 12,697 | 12,698 | PASS |
| `SSH-Patator` | 2,253 | 450 | 451 | 451 | 451 | 450 | PASS |
| `Web Attack – Brute Force` | 1,029 | 205 | 206 | 206 | 206 | 206 | PASS |
| `Web Attack – Sql Injection` | 15 | 3 | 3 | 3 | 3 | 3 | PASS |
| `Web Attack – XSS` | 456 | 92 | 91 | 91 | 91 | 91 | PASS |

---

## 4. Full 15-Class Partition Breakdown

| Class Label | Total Rows | Train Rows (%) | Val Rows (%) | Test Rows (%) |
|---|---|---|---|---|
| `BENIGN` | 2,095,022 | 1,466,516 (70.0%) | 314,253 (15.0%) | 314,253 (15.0%) |
| `Bot` | 1,948 | 1,364 (70.02%) | 292 (14.99%) | 292 (14.99%) |
| `DDoS` | 128,014 | 89,610 (70.0%) | 19,202 (15.0%) | 19,202 (15.0%) |
| `DoS GoldenEye` | 10,286 | 7,200 (70.0%) | 1,543 (15.0%) | 1,543 (15.0%) |
| `DoS Hulk` | 172,846 | 120,992 (70.0%) | 25,927 (15.0%) | 25,927 (15.0%) |
| `DoS Slowhttptest` | 5,228 | 3,660 (70.01%) | 784 (15.0%) | 784 (15.0%) |
| `DoS slowloris` | 5,385 | 3,769 (69.99%) | 808 (15.0%) | 808 (15.0%) |
| `FTP-Patator` | 5,931 | 4,152 (70.01%) | 890 (15.01%) | 889 (14.99%) |
| `Heartbleed` | 11 | 8 (72.73%) | 2 (18.18%) | 1 (9.09%) |
| `Infiltration` | 36 | 25 (69.44%) | 6 (16.67%) | 5 (13.89%) |
| `PortScan` | 90,694 | 63,486 (70.0%) | 13,604 (15.0%) | 13,604 (15.0%) |
| `SSH-Patator` | 3,219 | 2,253 (69.99%) | 483 (15.0%) | 483 (15.0%) |
| `Web Attack – Brute Force` | 1,470 | 1,029 (70.0%) | 221 (15.03%) | 220 (14.97%) |
| `Web Attack – Sql Injection` | 21 | 15 (71.43%) | 3 (14.29%) | 3 (14.29%) |
| `Web Attack – XSS` | 652 | 456 (69.94%) | 98 (15.03%) | 98 (15.03%) |

---

## 5. Day-of-Origin Monitoring (§5.3.3)

Day-of-origin is audited and monitored to verify that no capture file collapsed into a single partition.

| Capture File (Source Session) | Total Rows | Train Rows (%) | Val Rows (%) | Test Rows (%) |
|---|---|---|---|---|
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 217,741 | 152,308 (69.95%) | 32,604 (14.97%) | 32,829 (15.08%) |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 205,166 | 143,508 (69.95%) | 30,878 (15.05%) | 30,780 (15.0%) |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 172,953 | 120,932 (69.92%) | 25,980 (15.02%) | 26,041 (15.06%) |
| `Monday-WorkingHours.pcap_ISCX.csv` | 502,627 | 351,753 (69.98%) | 75,311 (14.98%) | 75,563 (15.03%) |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 242,285 | 169,460 (69.94%) | 36,461 (15.05%) | 36,364 (15.01%) |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 156,149 | 109,527 (70.14%) | 23,295 (14.92%) | 23,327 (14.94%) |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 421,565 | 295,626 (70.13%) | 63,064 (14.96%) | 62,875 (14.91%) |
| `Wednesday-workingHours.pcap_ISCX.csv` | 602,277 | 421,421 (69.97%) | 90,523 (15.03%) | 90,333 (15.0%) |

---

## 6. Audit Conclusion & Gate Handoff

All verification gates for Sub-stage C.1 have passed unconditionally:
- Row-to-group mapping invariant verified against `cleaned_dataset.parquet`.
- Partition row counts strictly match locked target numbers.
- Zero group overlap confirmed across Train, Val, and Test partitions.
- All 15 classes are present in Train, Val, Test, and across all 5 CV folds.
- Rare classes (`Heartbleed`, `Infiltration`, `Web Attack – Sql Injection`) satisfy the representation floor.

**Sub-stage C.1 is formally SEALED. Ready to proceed to Sub-stage C.2.**
