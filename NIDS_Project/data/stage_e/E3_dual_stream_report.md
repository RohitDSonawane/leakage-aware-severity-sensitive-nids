# Sub-stage E.3 Report — Dual-Stream Decision Layer Synthesis

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-14 16:19:26  
**Runtime:** 0.01s  
**Governing Specification:** `Implmentation_Plan/Stage_E_Implementation_Spec.md` (§5)  

---

## 1. Joint Operational Decision Table

Both streams derive from the **single frozen 15x15 test confusion matrix** produced by Stage D.5.

| Evaluation Stream | Metric | Value | Operational Interpretation |
|---|---|:---:|---|
| **Conventional (Stage D)** | Overall Accuracy | 99.8463% | Gross volume correctness; dominated by BENIGN majority (83.1% of test set). |
| | Multiclass MCC | 0.9949 | Near-perfect correlation across all 15 classes under extreme imbalance. |
| | Macro-F1 Score | 0.8984 | Unweighted per-class average; treats all 15 classes equally. |
| | Macro-Recall | 0.9284 | Average per-class detection rate across all 15 classes. |
| | Worst-Class Recall | 0.4082 | `Web Attack – XSS` (lowest individual class recall). |
| | OvR ROC-AUC | 0.9998 | Threshold-independent separability across all 15 classes. |
| | Inference Latency | 2.13 us/flow | Real-time capable (~469,484 flows/s). |
| **Severity-Aware (Stage E)** | Critical Tier Recall | 83.3333% | Heartbleed & Infiltration detection rate — direct survival metric. |
| | High Tier Recall | 99.9712% | DoS/DDoS/Bot detection — infrastructure protection. |
| | Moderate Tier Recall | 99.5865% | Web attacks & Patator — application-layer defense. |
| | Low Tier Recall | 99.9559% | PortScan — perimeter reconnaissance awareness. |
| | Reference (BENIGN) Recall | 99.8622% | False-alarm suppression on legitimate operations. |
| | Critical FNR->BENIGN | 16.6667% | Fraction of Critical-tier attacks silently missed as BENIGN. |
| | High FNR->BENIGN | 0.0185% | Fraction of High-tier attacks silently missed as BENIGN. |
| | Raw Total Cost | 1,344.0 | Aggregate operational risk penalty under baseline W_base. |
| | Normalised Cost/Flow | 0.003555 | Expected risk penalty per incoming test flow. |

**Conventional-Severity Consistency Verdict: CONSISTENT**

---

## 2. Operational Narrative

The model achieves 83.3% recall on the Critical severity tier (Heartbleed & Infiltration), indicating that the vast majority of the most dangerous, potentially irreversible attacks are detected. However, 1 Critical-tier flow(s) were silently missed as BENIGN (16.6667% FNR-to-BENIGN), a residual risk that warrants explicit mention given the catastrophic potential of undetected infiltration.

High-tier recall (99.97%) is excellent, confirming that DoS/DDoS and Bot attacks — the predominant infrastructure threats — are reliably detected with minimal silent misses (9 flows at 0.0185% FNR-to-BENIGN).

Moderate tier recall (99.59%) covers web application attacks and credential brute-forcing. The primary weakness at Moderate tier is Web Attack – XSS (40.8% recall), which drives 0.4135% of Moderate-tier flows being missed as BENIGN. This class has very low support (98 test flows) and exhibits high intra-class variance.

The conventional Macro-F1 of 0.8984 and the severity-aware tier recalls are broadly consistent: the model's aggregate strength (0.9949 MCC) is confirmed by high recall across the Critical, High, and Low tiers. The gap between macro-F1 and operational readiness is isolated to Web Attack – XSS within the Moderate tier, which, while operationally concerning, does not undermine the model's overall reliability.

The normalised severity cost of 0.003555 per test flow represents the average operational risk penalty per incoming network packet under the baseline cost matrix. The raw total cost of 1,344.0 is dominated by BENIGN false-positive costs (74.8%) rather than missed attacks, reflecting the model's conservative detection posture.

---

**Sub-stage E.3 is formally COMPLETED.**
