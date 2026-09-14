# Sub-stage E.2 Report — Transparent Ordinal Cost Matrix & Cost Quantification

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 16:19:09  
**Runtime:** 0.56s  
**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§2, §3)  

---

## 1. Frozen Baseline 5x5 Cost Matrix (W_base)

Rows = True Tier, Columns = Predicted Tier. Diagonal = 0 (cross-tier only; same-tier wrong-class cost = 1 applied via Term 2).

| True \ Predicted | Reference(0) | Low(1) | Moderate(2) | High(3) | Critical(4) |
|---|:---:|:---:|:---:|:---:|:---:|
| **Reference(0)** | 0 | 1 | 2 | 3 | 4 |
| **Low(1)** | 3 | 0 | 2 | 2 | 3 |
| **Moderate(2)** | 6 | 3 | 0 | 2 | 3 |
| **High(3)** | 12 | 8 | 4 | 0 | 3 |
| **Critical(4)** | 24 | 16 | 12 | 6 | 0 |

**Additional same-tier wrong-class cost:** 1 per flow (handled by Term 2).

---

## 2. Two-Term Cost Formula

```
C_total = Term1 + Term2
        = 1,224.0 (cross-tier W costs)
        + 120.0 (same-tier wrong-class x1)
        = 1,344.0
```

**Raw Total Misclassification Cost:** **1,344.0**  
**Normalised Cost per Test Flow:** **0.003555**  
**Test Set Size:** 378,112 flows  

---

## 3. Per-Tier Cost Contribution

| Severity Tier | Cost | % of Total | True Flows |
|---|:---:|:---:|:---:|
| **Critical** | 24.0 | 1.8% | 6 |
| **High** | 156.0 | 11.6% | 48,556 |
| **Moderate** | 146.0 | 10.9% | 1,693 |
| **Low** | 13.0 | 1.0% | 13,604 |
| **Reference** | 1,005.0 | 74.8% | 314,253 |

---

## 4. Top 10 Error Cells by Cost Contribution

| True Class | Predicted Class | True Tier | Predicted Tier | Count | W | Cell Cost | % Total |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| `BENIGN` | `Bot` | Reference | High | 137 | 3 | 411.0 | 30.6% |
| `BENIGN` | `DoS Hulk` | Reference | High | 114 | 3 | 342.0 | 25.4% |
| `BENIGN` | `PortScan` | Reference | Low | 142 | 1 | 142.0 | 10.6% |
| `Bot` | `BENIGN` | High | Reference | 6 | 12 | 72.0 | 5.4% |
| `Web Attack – XSS` | `Web Attack – Brute Force` | Moderate | Moderate | 54 | 0 | 54.0 | 4.0% |
| `Web Attack – Brute Force` | `Web Attack – XSS` | Moderate | Moderate | 50 | 0 | 50.0 | 3.7% |
| `BENIGN` | `DDoS` | Reference | High | 9 | 3 | 27.0 | 2.0% |
| `BENIGN` | `DoS Slowhttptest` | Reference | High | 8 | 3 | 24.0 | 1.8% |
| `BENIGN` | `DoS slowloris` | Reference | High | 8 | 3 | 24.0 | 1.8% |
| `DoS Hulk` | `PortScan` | High | Low | 3 | 8 | 24.0 | 1.8% |

---

**Sub-stage E.2 is formally COMPLETED.**
