# Sub-stage E.4 Report — Sensitivity & Robustness Stress-Testing

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 16:19:39  
**Runtime:** 0.06s  
**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§4)  

---

## 1. Scenario Cost Summary

Same-tier wrong-class cost = 1 (invariant across all scenarios). Only the cross-tier W matrix and/or tier mapping changes.

| Scenario | Total Cost | Norm. Cost/Flow | Critical Recall | High Recall | Note |
|---|:---:|:---:|:---:|:---:|:---:|
| **Baseline** | 1,344.0 | 0.003555 | 83.3333% | 99.9712% |  |
| **Reduced_FN_Penalty** | 1,235.0 | 0.003266 | 83.3333% | 99.9712% |  |
| **Elevated_FN_Penalty** | 1,556.0 | 0.004115 | 83.3333% | 99.9712% |  |
| **High_FP_Alert_Fatigue** | 4,359.0 | 0.011528 | 83.3333% | 99.9712% |  |
| **Alt_Taxonomy_SQLi_Crit** | 1,344.0 | 0.003555 | 88.8889% | 99.9712% | [STRESS-TEST] |

---

## 2. Total Cost Rank-Ordering (Primary Scenarios Only)

| Rank | Scenario | Total Cost |
|:---:|---|:---:|
| 1 | **Reduced_FN_Penalty** | 1,235.0 |
| 2 | **Baseline** | 1,344.0 |
| 3 | **Elevated_FN_Penalty** | 1,556.0 |
| 4 | **High_FP_Alert_Fatigue** | 4,359.0 |

**Max/Min Total Cost Ratio:** 3.53x  
**Stability Verdict:** **MODERATE SENSITIVITY**  

---

## 3. Critical Tier FNR->BENIGN Across Primary Scenarios

| Scenario | Critical FNR->BENIGN |
|---|:---:|
| **Baseline** | 16.6667% |
| **Reduced_FN_Penalty** | 16.6667% |
| **Elevated_FN_Penalty** | 16.6667% |
| **High_FP_Alert_Fatigue** | 16.6667% |

Critical FNR->BENIGN is **identical across all primary scenarios** (Critical-tier errors are determined by the confusion matrix, not by W).

---

## 4. Scenario 4 — Alternative Taxonomy Stress-Test

> **Note:** This is a stress-test only. The primary taxonomy (SQL Injection = Moderate) is unchanged for all primary results.

| Metric | Baseline (Primary Taxonomy) | Stress-Test (SQL Injection -> Critical) |
|---|:---:|:---:|
| Critical Tier Recall | 83.3333% | 88.8889% |
| Total Cost | 1,344.0 | 1,344.0 |
| Total Cost Delta | — | +0.0 |

**Interpretation:** Promoting Web Attack – Sql Injection (100% recall, 3 test flows) from Moderate to Critical raises Critical-tier recall from 83.3% to 88.9%, confirming the model's detection of this class is robust regardless of tier assignment.

---

**Sub-stage E.4 is formally COMPLETED.**
