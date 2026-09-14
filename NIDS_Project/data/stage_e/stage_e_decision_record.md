# Stage E Decision Record — Severity-Aware Assessment & Cost-Matrix Evaluation

**Pipeline:** ML-based NIDS on CICIDS2017  
**Sealed:** 2026-09-14 16:19:53  
**Status:** COMPLETED & SEALED — Ready for Results/Discussion Chapter  
**Governing Authority:** `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6 §6.8–§6.9)  

---

## 1. Sub-stage Execution Summary

| Sub-stage | Status |
|---|---|
| **E1_tier_recall** | COMPLETED & SEALED (0.05s) |
| **E2_cost_matrix** | COMPLETED & SEALED (0.56s) |
| **E3_dual_stream** | COMPLETED & SEALED (0.01s) |
| **E4_sensitivity** | COMPLETED & SEALED (0.06s) |
| **E5_decision_record** | COMPLETED & SEALED |

---

## 2. Winning Frozen Pipeline (Inherited from Stage D)

- **Model Architecture:** Random_Forest  
- **Feature Subset:** GA_subset_k23  
- **Class Weighting:** balanced  
- **Hyperparameters:** n_estimators=100, max_depth=None, min_samples_split=5  

---

## 3. Primary Results

### 3.1 Conventional Stream (from Stage D Decision Record)

| Metric | Value |
|---|:---:|
| Overall Accuracy | 99.8463% |
| Multiclass MCC | 0.9949 |
| Macro-F1 Score | 0.8984 |
| Worst-Class Recall | 0.4082 (`Web Attack – XSS`) |

### 3.2 Severity-Aware Stream (Stage E computation)

| Severity Tier | Tier Recall | FNR->BENIGN |
|---|:---:|:---:|
| **Critical** | 83.3333% | 16.6667% |
| **High** | 99.9712% | 0.0185% |
| **Moderate** | 99.5865% | 0.4135% |
| **Low** | 99.9559% | 0.0074% |
| **Reference (BENIGN)** | 99.8622% | N/A |

### 3.3 Cost Quantification (Baseline W_base, Two-Term Formula)

| Cost Component | Value |
|---|:---:|
| Term 1 — Cross-tier W costs | 1,224.0 |
| Term 2 — Same-tier wrong-class (×1) | 120.0 |
| **Raw Total Misclassification Cost** | **1,344.0** |
| Normalised Cost per Test Flow | 0.003555 |
| Test Set Size | 378,112 |

**Conventional-Severity Consistency Verdict: CONSISTENT**

---

## 4. Sensitivity Analysis Summary

| Scenario | Total Cost | Critical Recall | Note |
|---|:---:|:---:|:---:|
| **Baseline** | 1,344.0 | 83.3333% |  |
| **Reduced_FN_Penalty** | 1,235.0 | 83.3333% |  |
| **Elevated_FN_Penalty** | 1,556.0 | 83.3333% |  |
| **High_FP_Alert_Fatigue** | 4,359.0 | 83.3333% |  |
| **Alt_Taxonomy_SQLi_Crit** | 1,344.0 | 88.8889% | [STRESS-TEST] |

**Stability Verdict:** MODERATE SENSITIVITY (Max/Min cost ratio: 3.53x)  
**Critical FNR->BENIGN Stability:** Stable across primary scenarios  

---

## 5. Research Objective Fulfilment

| Research Objective | Status |
|---|:---:|
| **RO1 Dataset Integrity** | SEALED (Stage A) |
| **RO2 Principled Feature Selection** | SEALED (Stage B) |
| **RO3 Leakage Aware Evaluation** | SEALED (Stage C & D) |
| **RO4 Severity Aware Assessment** | SEALED (Stage E — this record) |
| **RO5 Integrated Validation** | PENDING (Results Chapter — synthesis of all stages) |

---

## 6. Artifact Checksums

| Artifact | SHA-256 (first 32 chars) |
|---|:---:|
| `E.1 JSON` | `dbdf4ae84807a182ad57791dddc895cf...` |
| `E.2 JSON` | `c43ce0de16c0c3e7ee0e0a213d1f7fad...` |
| `E.3 JSON` | `8972bbdf8dc25dd7647fa9f4b19b10c8...` |
| `E.4 JSON` | `8ac0984e17ea22160c6aabbe61c2205e...` |
| `E.1 MD` | `7d623ade3310e5d67598bc1d4fb489bf...` |
| `E.2 MD` | `d387e6824719f11e4ab57ed8310684b5...` |
| `E.3 MD` | `974372d1885f9d6c26567a96c024d2a1...` |
| `E.4 MD` | `d13b86d632889380f9261f616c076a8d...` |
| `test_confusion_matrix` | `7ba80ccad91884e21e30fe2a82b36bdc...` |
| `stage_d_decision_record` | `4a070e262a3e79591e2adbc4c826291c...` |

---

> **Stage E is formally COMPLETED & SEALED.**
> The pipeline is ready for the Results and Discussion chapters (RO4, RO5).
