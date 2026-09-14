# Sub-stage E.1 Report — Severity Taxonomy & Tier-Level Recall

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 16:14:50  
**Runtime:** 0.05s  
**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§1)  

---

## 1. Primary Locked Severity Taxonomy (Chapter 6 Table 6.3)

| Tier | Index | Constituent Classes | Test Support |
|---|:---:|---|:---:|
| **Critical** | 4 | `Heartbleed`, `Infiltration` | 6 |
| **High** | 3 | `Bot`, `DDoS`, `DoS GoldenEye`, `DoS Hulk`, `DoS Slowhttptest`, `DoS slowloris` | 48,556 |
| **Moderate** | 2 | `FTP-Patator`, `SSH-Patator`, `Web Attack – Brute Force`, `Web Attack – Sql Injection`, `Web Attack – XSS` | 1,693 |
| **Low** | 1 | `PortScan` | 13,604 |
| **Reference** | 0 | `BENIGN` | 314,253 |

---

## 2. Tier-Level Confusion Matrix (5×5)

Rows = True Tier, Columns = Predicted Tier.

| True \ Predicted | Reference(0) | Low(1) | Moderate(2) | High(3) | Critical(4) |
|---|:---:|:---:|:---:|:---:|:---:|
| **Reference(0)** | 313,820 | 142 | 11 | 279 | 1 |
| **Low(1)** | 1 | 13,598 | 2 | 3 | 0 |
| **Moderate(2)** | 7 | 0 | 1,686 | 0 | 0 |
| **High(3)** | 9 | 3 | 2 | 48,542 | 0 |
| **Critical(4)** | 1 | 0 | 0 | 0 | 5 |

---

## 3. Tier-Level Performance Metrics

| Tier | Recall | Precision | FNR→BENIGN | True Flows | Missed as BENIGN |
|---|:---:|:---:|:---:|:---:|:---:|
| **Critical** | 83.3333% | 83.3333% | 16.6667% | 6 | 1 |
| **High** | 99.9712% | 99.4224% | 0.0185% | 48,556 | 9 |
| **Moderate** | 99.5865% | 99.1182% | 0.4135% | 1,693 | 7 |
| **Low** | 99.9559% | 98.9449% | 0.0074% | 13,604 | 1 |
| **Reference** | 99.8622% | 99.9943% | N/A | 314,253 | N/A |

---

## 4. Per-Class Recall Breakdown (All 15 Classes)

| Severity Tier | Class | Recall | Support (Test Flows) |
|---|---|:---:|:---:|
| **Critical** | `Heartbleed` | 100.0000% | 1 |
| **Critical** | `Infiltration` | 80.0000% | 5 |
| **High** | `Bot` | 97.9452% | 292 |
| **High** | `DDoS` | 99.9792% | 19,202 |
| **High** | `DoS GoldenEye` | 99.8056% | 1,543 |
| **High** | `DoS Hulk` | 99.9846% | 25,927 |
| **High** | `DoS Slowhttptest` | 99.1071% | 784 |
| **High** | `DoS slowloris` | 99.2574% | 808 |
| **Moderate** | `FTP-Patator` | 100.0000% | 889 |
| **Moderate** | `SSH-Patator` | 100.0000% | 483 |
| **Moderate** | `Web Attack – Brute Force` | 75.9091% | 220 |
| **Moderate** | `Web Attack – Sql Injection` | 100.0000% | 3 |
| **Moderate** | `Web Attack – XSS` | 40.8163% | 98 |
| **Low** | `PortScan` | 99.9559% | 13,604 |
| **Reference** | `BENIGN` | 99.8622% | 314,253 |

---

**Sub-stage E.1 is formally COMPLETED.**
