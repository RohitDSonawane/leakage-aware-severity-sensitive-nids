# Stage C.4 — Preprocessing & Imbalance Boundary Governance Specification

**Status:** COMPLETED & SEALED  
**Execution Timestamp:** 2026-09-12 21:45:06  
**Governing Authority:** `Documents/07_Evaluation_Protocol.md` (§5.5, §5.8)  

---

## 1. Executive Summary & Purpose

Sub-stage C.4 defines the protocol constraints that Stage D implementations must satisfy. Prior literature on CICIDS2017 frequently introduced subtle evaluation leakage by scaling features or synthesizing minority samples (e.g. SMOTE) across the entire dataset prior to cross-validation. This document establishes binding, auditable governance directives ensuring complete leakage isolation during model training and evaluation.

---

## 2. Binding Governance Directives for Stage D

| ID | Directive Title | Binding Rule | Leakage Risk Mitigated |
|---|---|---|---|
| **GOV-PREPROC-01** | Strict Within-Fold Preprocessor Fitting | Any stateful feature transformations (including StandardScaler, MinMaxScaler, RobustScaler, or QuantileTransformer) must be fitted exclusively on the training fold (or training partition). The fitted parameters (mean, standard deviation, scale, min, max) must be frozen and used to transform the validation and test partitions. Re-fitting preprocessors on validation/test data is strictly prohibited. | Information leakage from unseen test/validation feature distributions into training. |
| **GOV-IMBALANCE-02** | Strict Within-Fold Imbalance Mitigation | Class-imbalance mitigation techniques (e.g., SMOTE, Borderline-SMOTE, ADASYN, RandomOverSampler, or balanced class weighting) must be applied strictly within the training portion of each cross-validation fold. Under no circumstances may synthetic minority instances or resampled distributions cross fold or partition boundaries. | Synthetic sample synthesis across partition boundaries, creating near-duplicate leakages. |
| **GOV-EVAL-03** | Natural Distribution Preservation in Validation and Test Partitions | Validation and test partitions must retain the exact natural, unskewed, real-world class distribution. Neither oversampling nor undersampling may be applied to validation or test sets. Performance metrics must reflect operational reality against extreme imbalance. | Artificially inflated test-set metrics that do not represent operational NIDS reality. |
| **GOV-TEST-04** | Quarantined Test Set Single Frozen-Model Evaluation | The quarantined test partition (378,112 rows) is used exactly once to generate predictions from the final frozen models selected at the conclusion of Stage D. These frozen predictions are subsequently consumed for conventional metrics and Stage E severity evaluation. No hyperparameter tuning or model selection may consult the test partition. | Optimistic bias and test-set overfitting caused by iterative threshold or parameter tuning. |

---

## 3. Implementation Verification & Contract Validator

Stage C provides a programmatic contract validator function in `scripts/stage_c_utils.py`:
```python
validate_stage_d_pipeline_discipline(config: Dict[str, Any]) -> Dict[str, Any]
```

### Test Assertions on Mock Pipeline Configurations
- **Compliant Pipeline Test:** Result = `PASS`, 0 violations detected.
- **Leaky Pipeline Test:** Result = `FAIL`, 3 violations detected (preprocessing on full dataset, resampled validation set, tuning on test set).

All Stage D runner scripts are required to import and demonstrate compliance against this contract validator prior to executing fold training.

---

## 4. Conclusion & Handoff

The preprocessing and imbalance boundary governance protocol is formally sealed.

**Sub-stage C.4 is formally SEALED. Ready to proceed to Sub-stage C.5.**
