# Stage C — Evaluation Protocol Verification, Formalisation & Sealing Implementation Specification

### For direct use by an agentic coding IDE (e.g., Claude Code, Cursor, Copilot Workspace)

**Project:** ML-based Network Intrusion Detection System (NIDS) on CICIDS2017  
**Document scope:** Stage C only — Evaluation Protocol Verification, Formalisation & Sealing (C.1 Partition Manifest Audit, C.2 Leakage Claim Boundary Documentation, C.3 Reproducibility & Cryptographic Integrity Baseline, C.4 Preprocessing & Imbalance Boundary Governance, C.5 Stage-D Handoff Package)  
**Status:** **COMPLETED (All Sub-stages C.1 through C.5 COMPLETED, VERIFIED & SIGNED OFF).**

### Execution Status & Artifacts Record (September 2026)

| Sub-stage | Status | Outcome / Locked Decision | Artifacts Produced |
|---|---|---|---|
| **C.1 Partition Manifest Audit** | **COMPLETED** | Verified row-to-group mapping invariant, locked target row counts (1,764,535 train, 378,116 val, 378,112 test), 0 group overlap, 15/15 class coverage, 5 balanced folds (352,907 val rows/fold), rare class floors satisfied. | `C1_partition_audit_report.{md,json}` |
| **C.2 Leakage Boundary** | **COMPLETED** | Audited singleton group distribution ($N_{\text{groups}}=N_{\text{rows}}=2,520,763$). Formally documented lack of IP 5-tuple and sealed claim boundary regarding conversation-level burst leakage. | `C2_leakage_claim_report.{md,json}` |
| **C.3 Reproducibility Baseline** | **COMPLETED** | Computed SHA-256 hashes for 10 critical pipeline artifacts into GNU-style checksum baseline; 100% bitwise identity verified; seed governance locked (42). | `C3_reproducibility_manifest.{md,json}`, `sha256_checksums.txt` |
| **C.4 Boundary Governance** | **COMPLETED** | Formalized 4 binding directives (§5.5) prohibiting data leakage in scaling and imbalance mitigation. Programmatic contract validator verified against compliant and leaky test configs. | `C4_boundary_governance_spec.{md,json}` |
| **C.5 Stage-D Handoff Package** | **COMPLETED** | Packaged all 7 locked feature configurations neutrally with provenance tags; sealed candidate model set and evaluation metrics interfaces; established Stage-E severity bridge; signed off final decision record. | `stage_d_handoff_contract.json`, `stage_c_decision_record.{md,json}` |

---

### Execution & Scope Context Record

| Item | Specification / Decision |
|---|---|
| **Governing Authority** | `Documents/07_Evaluation_Protocol.md` (Chapter 5, primary authority for Stage C / RO3); `Documents/05_Methodology_Overview.md` (RO3 definition); `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6, Stage D & Stage E boundaries). |
| **Stage Scope Boundary** | Stage C produces **no new data, no new partitions, no feature selection, and no model training**. It formally audits, verifies, seals, and documents the evaluation protocol and partitions established in Stage B.1, establishing an immutable governance substrate for Stage D. |
| **Feature Configuration Handoff** | Stage C directly consumes and hands off **all 7 locked feature configurations** from the sealed `stage_b_decision_record.json`: three GA winning subsets ($k \in \{10, 23, 40\}$), three IG control subsets, and the Full 69 baseline. Stage-B scores are included for provenance/traceability only and must not constrain or influence Stage-D model evaluation. |
| **Test Set Quarantine & Evaluation Policy** | The quarantined test partition is used once to generate the final frozen-model predictions after Stage D model selection is complete. Those frozen predictions are then reused for conventional and Stage-E severity-aware reporting; no test-based tuning or model selection is permitted. |
| **Cost Matrix & Severity Boundary** | Stage C defines the metric interfaces, multi-class definitions, and the 5-tier severity mapping ($\tau$). **Numerical cost weights and final severity-cost evaluation are strictly frozen and executed in Stage E**. |
| **Execution Environment** | **100% Local Execution**. Stage C consists of deterministic validation, group auditing, cryptographic hashing, and contract packaging. Runs via the local repository Python environment (`<project_root>\NIDS_Project\.venv\Scripts\python.exe`) using cross-platform path resolution from `stage_b_utils.py`. |
| **Preconditions** | Stage A cleaned dataset (`NIDS_Project/data/cleaned/cleaned_dataset.parquet`) and Stage B artifacts (`partition_manifest.parquet`, `cv_fold_manifest.parquet`, `B1_group_partition_report.{md,json}`, `stage_b_decision_record.{md,json}`) verified and sealed. |

---

## 0. How to Use This Document

Stage C consists of five sequential, strictly separated sub-stages executed strictly one at a time: **execute C.1 $\to$ inspect actual audit results $\to$ then proceed to C.2–C.5**. Do not skip ahead or combine sub-stages.

| Sub-stage | Name | Purpose | Output Artifacts |
|---|---|---|---|
| **C.1** | **Partition Manifest Audit & Group Integrity Sealing** | Establish and verify the row-to-group mapping used by B.1, verify that manifests satisfy locked target proportions with exact locked row counts, verify zero partition overlap, audit and report actual class representation counts per fold, and verify fold row balance. | `C1_partition_audit_report.{md,json}` |
| **C.2** | **Leakage Claim Boundary Documentation** | Formally audit and document the empirical finding ($N_{\text{groups}} = N_{\text{rows}} = 2,520,763$). Formulate the methodological limitation regarding flow 5-tuple absence and conversation-level leakage, and document day-of-origin distribution monitoring. | `C2_leakage_claim_report.{md,json}` |
| **C.3** | **Reproducibility & Cryptographic Integrity Baseline** | Compute SHA-256 hashes of all input data, manifests, and scripts to record the Stage-C cryptographic integrity baseline; record environment metadata; verify artifact identity without data modification. | `C3_reproducibility_manifest.{md,json}`, `sha256_checksums.txt` |
| **C.4** | **Preprocessing & Imbalance Boundary Governance** | Define and validate the protocol constraints (§5.5) that Stage D implementations must satisfy: scaling, encoding, and imbalance mitigation fitted strictly inside training folds and never on validation/test partitions. | `C4_boundary_governance_spec.{md,json}` |
| **C.5** | **Stage-D Handoff Package & Protocol Sealing** | Assemble the complete Stage D handoff contract: sealed partition paths, CV fold indices, all 7 locked feature configurations with provenance metadata, metric interface definitions, and the Stage-E severity bridge. | `stage_c_decision_record.{md,json}`, `stage_d_handoff_contract.json` |

**Universal Failure-Mode Rule:** If any audit check fails (e.g., non-zero group overlap between train and test, missing class in any fold, row-to-group alignment mismatch, hash mismatch on `cleaned_dataset.parquet`), **immediately halt execution and report the exact discrepancy.** Do not attempt automatic repair or silent substitution.

---

## 1. Inputs and Preconditions (Locked)

1. **Cleaned Dataset:** `NIDS_Project/data/cleaned/cleaned_dataset.parquet` (Exact row count: 2,520,763 rows; 69 candidate feature columns + `Label` + `__source_file__`).
2. **Partition Manifest:** `NIDS_Project/data/stage_b/partitions/partition_manifest.parquet` (Columns: `row_id`, `group_id`, `Label`, `source_file`, `partition` $\in \{\text{'train'}, \text{'val'}, \text{'test'}\}$).
3. **CV Fold Manifest:** `NIDS_Project/data/stage_b/partitions/cv_fold_manifest.parquet` (Columns: `row_id`, `group_id`, `Label`, `cv_fold` $\in \{0, 1, 2, 3, 4\}$ for train partition).
4. **Stage B Decision Record:** `NIDS_Project/data/stage_b/stage_b_decision_record.json` (Signed off; authoritative source for locked feature configurations):
   - **k=10:** Primary `GA_subset_k10` (Seed 0, reference CV Macro-F1 = 0.81032), Control `IG_subset_k10` (reference CV Macro-F1 = 0.68280)
   - **k=23:** Primary `GA_subset_k23` (Seed 4, reference CV Macro-F1 = 0.79933), Control `IG_subset_k23` (reference CV Macro-F1 = 0.70726)
   - **k=40:** Primary `GA_subset_k40` (Seed 2, reference CV Macro-F1 = 0.78324), Control `IG_subset_k40` (reference CV Macro-F1 = 0.70630)
   - **Baseline:** `Full_69` (All 69 features, reference CV Macro-F1 = 0.69610, reference CV MCC = 0.98750)
5. **No Mutation Rule:** Under no circumstances may any Stage C script write to or modify `data/cleaned/` or `data/stage_b/`. All Stage C artifacts must be written to `NIDS_Project/data/stage_c/`.

---

## 2. Directory Structure

```text
workspace_root/                               # Local: d:/ENGR/NIDS/
├── Documents/                                # Academic & methodology docs (01–08)
├── Implmentation_Plan/                       # Stage specs (Stage_A, Stage_B, Stage_C)
│   ├── Stage_A_Implementation_Spec.md
│   ├── Stage_B_Implementation_Spec.md
│   └── Stage_C_Implementation_Spec.md        # This specification
│
└── NIDS_Project/
    ├── data/
    │   ├── cleaned/
    │   │   └── cleaned_dataset.parquet       # Read-only input (320 MB)
    │   ├── stage_b/
    │   │   ├── partitions/
    │   │   │   ├── partition_manifest.parquet# Read-only input
    │   │   │   └── cv_fold_manifest.parquet  # Read-only input
    │   │   └── stage_b_decision_record.json  # Read-only input
    │   │
    │   └── stage_c/                          # All Stage C outputs written here
    │       ├── C1_partition_audit_report.json
    │       ├── C1_partition_audit_report.md
    │       ├── C2_leakage_claim_report.json
    │       ├── C2_leakage_claim_report.md
    │       ├── C3_reproducibility_manifest.json
    │       ├── C3_reproducibility_manifest.md
    │       ├── sha256_checksums.txt
    │       ├── C4_boundary_governance_spec.json
    │       ├── C4_boundary_governance_spec.md
    │       ├── stage_c_decision_record.json
    │       ├── stage_c_decision_record.md
    │       └── stage_d_handoff_contract.json
    │
    ├── scripts/
    │   ├── stage_b_utils.py                  # Common utilities & path resolver
    │   ├── stage_c_utils.py                  # Stage C cryptographic & audit utilities
    │   ├── stage_c1_partition_audit.py       # C.1 Audit script
    │   ├── stage_c2_leakage_limitation.py    # C.2 Limitation analysis script
    │   ├── stage_c3_reproducibility.py       # C.3 Hash & verification script
    │   ├── stage_c4_boundary_governance.py   # C.4 Boundary governance script
    │   └── stage_c5_handoff_package.py       # C.5 Stage D contract packaging script
    │
    └── logs/
        └── stage_c_execution.log             # Stage C run log
```

---

## 3. Consolidated Locked Decision Log

| ID | Decision Item | Locked Specification | Justification / Authority |
|---|---|---|---|
| **C-DEC-01** | Stage C Scope | Protocol Verification, Formalisation & Sealing only. | Chapter 5 (`07_Evaluation_Protocol.md`), RO3. Prevents duplicate partitioning. |
| **C-DEC-02** | Sealed Partitions | Locked target proportions (~70/15/15) with exact locked row counts: Train (1,764,535 rows), Val (378,116 rows), Test (378,112 rows), total = 2,520,763 rows. | `B1_group_partition_report.md`, §5.3.3. Integer allocation of indivisible rows. |
| **C-DEC-03** | Sealed CV Scheme | 5-Fold `StratifiedGroupKFold` (`seed=42`, shuffle=True) within training set. Exactly 352,907 validation rows per fold. Per-fold class counts audited and verified. | §5.4, B.1 Decision Gate. Rare-class floor audited in C.1. |
| **C-DEC-04** | Methodological Limitation | Explicitly document that $N_{\text{groups}} = N_{\text{rows}} = 2,520,763$. Lack of 5-tuple in raw CICIDS2017 CSVs means row-level duplicate isolation is guaranteed, but flow/conversation-level burst isolation cannot be strictly proven. | User Alignment; Chapter 5 §5.3.2; Pekar & Jozsa (2024). |
| **C-DEC-05** | Metric Framework | Dual-stream reporting: Conventional (Accuracy, Macro-F1, MCC, per-class P/R/F1, 15×15 Confusion Matrix) + Severity-Aware (Tier-level Recall, Misclassification Cost). | Chapter 6 §6.7, §6.8, Table 6.2; Decision Layer design §3.4. |
| **C-DEC-06** | Macro-F1 Definition | Unweighted arithmetic mean of per-class F1 across all 15 classes: $\text{Macro-F1} = \frac{1}{15} \sum_{c=1}^{15} F1_c$. | Chapter 6 §6.7.2, Table 6.2. Treats rarest classes equally. |
| **C-DEC-07** | Multiclass MCC Definition | Computed from full 15×15 confusion matrix via Gorodkin (2004) formulation. | Chapter 6 §6.7.2; Arta et al. (2025). Robust to extreme skew. |
| **C-DEC-08** | Severity Taxonomy (15 classes $\to$ 5 tiers) | - **Critical:** `Heartbleed`, `Infiltration`<br>- **High:** `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `DDoS`, `Bot`<br>- **Moderate:** `FTP-Patator`, `SSH-Patator`, `Web Attack – Brute Force`, `Web Attack – XSS`, `Web Attack – Sql Injection`<br>- **Low:** `PortScan`<br>- **Reference:** `BENIGN` | Chapter 6 §6.8.3, Table 6.3. Grounded in CIA triad impact. |
| **C-DEC-09** | Cost Matrix Structure & Boundary | Tier-level 5×5 matrix $W(\tau(i), \tau(j))$. Structural constraints locked: (1) FN > FP, (2) scales with true tier $\tau(i)$, (3) within-tier confusion cheapest, (4) diagonal zero ($W(k,k)=0$). Stage C defines interfaces; **numerical weights are deferred to Stage E**. | Chapter 6 §6.8.4; User Review. |
| **C-DEC-10** | Preprocessing Boundary Governance | Feature scaling, imputation, and imbalance mitigation (SMOTE/class weights) must be fitted strictly inside training partition/fold. Never touch validation or test partitions. Stage C defines and validates this governance contract. | Chapter 5 §5.5; §4.3.7. |
| **C-DEC-11** | Test Set Quarantine & Evaluation Policy | The quarantined test partition is used once to generate the final frozen-model predictions after Stage D model selection is complete. Those frozen predictions are then reused for conventional and Stage-E severity-aware reporting; no test-based tuning or model selection is permitted. | Chapter 5 §5.8, §6.6.2; User Review. |
| **C-DEC-12** | Feature Handoff Neutrality | Stage C hands off all 7 locked feature configurations from Stage B without declaring a single winner across budgets. Stage-B scores are reference values only and do not constrain Stage D. Stage D conducts empirical model evaluation across these subsets. | Stage B Decision Hierarchy; Separation of Concerns. |

---

## 4. Sub-stage C.1 — Partition Manifest Audit & Group Integrity Sealing

### 4.1 Purpose & Scope
Formally audit the partition artifacts generated during Stage B.1 (`partition_manifest.parquet` and `cv_fold_manifest.parquet`) against the cleaned dataset (`cleaned_dataset.parquet`). 

**Mandatory Mapping Verification:** The audit must establish and verify the row-to-group mapping used by B.1 before performing row-level partition assertions. It must not assume manifest row order unless B.1 explicitly guarantees and records that invariant. Specifically, verify that `manifest['row_id']` aligns 1-to-1 with `cleaned_dataset` row index, and confirm agreement on key metadata columns (`Label` and `source_file`).

Verify that:
1. Every row in the cleaned dataset is mapped to exactly one partition (`train`, `val`, `test`).
2. Partition row counts match the locked target proportions with exact locked row counts (Train: 1,764,535; Val: 378,116; Test: 378,112; Total: 2,520,763).
3. Zero group overlap exists across partition boundaries ($\text{Train} \cap \text{Val} = \emptyset$, $\text{Train} \cap \text{Test} = \emptyset$, $\text{Val} \cap \text{Test} = \emptyset$).
4. Every class (15/15) is present in all three partitions.
5. In the training partition, the 5-fold CV manifest maps each row to exactly one validation fold index ($0 \le \text{cv\_fold} \le 4$), with exactly 352,907 validation rows per fold.
6. **Audit and report actual class representation counts across each of the 5 folds first.** Specifically verify the rare-class presence (`Heartbleed`, `Infiltration`, `Web Attack – Sql Injection`). If any class is absent in any fold, report the discrepancy and evaluate against predefined protocol gates.
7. Capture session / day-of-origin representation is audited and reported across partitions; deviations from target proportions are documented.

### 4.2 Audit Assertions & Gates
Let $D$ be the cleaned dataset with $N = 2,520,763$ rows.
Let $M_{\text{part}}$ be the partition manifest mapping each row $i \in \{0, \dots, N-1\}$ to partition $P(i) \in \{\text{'train'}, \text{'val'}, \text{'test'}\}$.
Let $M_{\text{cv}}$ be the CV fold manifest mapping each row $j \in \text{train}$ to fold index $F(j) \in \{0, 1, 2, 3, 4\}$.

The audit script must verify and report:
$$\text{Mapping Invariant: } \forall i \in [0, N-1], \quad M_{\text{part}}[\text{'row\_id'}][i] = i \land M_{\text{part}}[\text{'Label'}][i] = D[\text{'Label'}][i]$$
$$\sum_{p \in \{\text{train}, \text{val}, \text{test}\}} |\{i : P(i) = p\}| = N = 2,520,763$$
$$|\{i : P(i) = \text{'train'}\}| = 1,764,535 \quad (\approx 70.000\%)$$
$$|\{i : P(i) = \text{'val'}\}| = 378,116 \quad (\approx 15.000\%)$$
$$|\{i : P(i) = \text{'test'}\}| = 378,112 \quad (\approx 15.000\%)$$
$$\forall c \in \text{Classes}, \quad \min_{p \in \{\text{train}, \text{val}, \text{test}\}} |\{i : \text{Label}(i) = c \land P(i) = p\}| \ge 1$$
$$\forall k \in \{0, 1, 2, 3, 4\}, \quad |\{j \in \text{train} : F(j) = k\}| = 352,907$$
$$\text{Per-fold count matrix: } N_{k, c} = |\{j \in \text{train} : \text{Label}(j) = c \land F(j) = k\}| \quad \text{computed and logged for all } k \in [0, 4], c \in [1, 15]$$

### 4.3 Output Artifacts
- `NIDS_Project/data/stage_c/C1_partition_audit_report.json`
- `NIDS_Project/data/stage_c/C1_partition_audit_report.md`
  - Mapping and alignment verification summary.
  - Summary table of rows/groups per partition.
  - Complete 15-class breakdown across Train/Val/Test.
  - Audited 5-fold CV class distribution matrix (including exact counts for Heartbleed, Infiltration, SQL Injection).
  - Capture file / day-of-origin representation audit table.

---

## 5. Sub-stage C.2 — Leakage Claim Boundary & Methodological Limitation Documentation

### 5.1 Purpose & Rationale
In Stage B.1, the composite grouping key was formed as:
$$\text{group\_key} = \text{hash}(\text{source\_file} \mathbin{\Vert} \text{Label} \mathbin{\Vert} X_{\text{features}})$$
Because exact duplicate rows were already resolved in Stage A under Rule 6 (removing 307,078 duplicate rows, reconciling the 308,381 raw duplicates identified in initial inspection prior to missing/inf and anomaly removal), every remaining row in `cleaned_dataset.parquet` possesses a distinct combination of source file, label, and feature vector. Consequently:
$$N_{\text{distinct\_groups}} = 2,520,763 = N_{\text{total\_rows}}$$
This means each group in the partition manifest consists of exactly **1 row**.

### 5.2 Methodological Limitation Formalisation
Stage C.2 must formally articulate and document the implications of this empirical fact:
1. **Root Cause:** The supplied CSV distribution does not retain source IP, destination IP, source port, timestamps, or an explicit flow identifier. `Destination Port` is present as a flow feature, but the information required to reconstruct the complete network 5-tuple and reliably group flows into conversations is unavailable.
2. **What Is Guaranteed (Sealed Claim):**
   - **Zero Duplicate Leakage:** No identical flow vector crosses partition boundaries.
   - **Deterministic Partition Isolation:** The 70/15/15 split and 5-fold CV partitions are strictly disjoint and reproducible.
   - **Rare-Class Preserving Stratification:** Stratified sampling ensures minority classes are equitably represented across splits.
   - **Day-of-Origin Monitoring:** Capture-file/day representation is audited and reported; deviations are documented. Day-of-origin is monitored and is not used as the sole partitioning axis, preventing chronological class collapse while respecting group integrity.
3. **What Cannot Be Guaranteed (Documented Limitation):**
   - **Conversation-Level / Burst Leakage:** Non-identical flows generated by the same attack tool (e.g., an automated DoS Hulk script or PortScan burst) against the same target within seconds may share subtle temporal or behavioral correlations. Because flow 5-tuples are absent, some of these correlated flows may be distributed across train and test partitions.
   - Per Pekar & Jozsa (2024) and the research landscape survey (§8), this is an inherent property of the CSV-only distribution of CICIDS2017, acknowledged transparently as a methodological boundary rather than concealed.

### 5.3 Output Artifacts
- `NIDS_Project/data/stage_c/C2_leakage_claim_report.json`
- `NIDS_Project/data/stage_c/C2_leakage_claim_report.md`

---

## 6. Sub-stage C.3 — Reproducibility & Cryptographic Integrity Baseline

### 6.1 Purpose & Scope
Instantiate Chapter 5 §5.6 reproducibility requirements. Compute SHA-256 hashes of all input data, manifests, and scripts to record the **Stage-C cryptographic integrity baseline**. Repeated verification against this sealed checksum manifest must confirm bitwise identity across pipeline phases. Cross-check against prior recorded hashes where available.

### 6.2 Implementation Procedure
1. Compute SHA-256 hashes for all 10 critical pipeline artifacts:
   - `data/cleaned/cleaned_dataset.parquet`
   - `data/stage_b/partitions/partition_manifest.parquet`
   - `data/stage_b/partitions/cv_fold_manifest.parquet`
   - `data/stage_b/stage_b_decision_record.json`
   - `scripts/stage_b_utils.py`
   - `scripts/stage_c_utils.py`
   - `scripts/stage_c1_partition_audit.py`
   - `scripts/stage_c2_leakage_limitation.py`
   - `scripts/stage_c4_boundary_governance.py`
   - `scripts/stage_c5_handoff_package.py`
2. Write all hashes to `data/stage_c/sha256_checksums.txt` in standard GNU coreutils format (`<hash>  <relative_path>`).
3. Record system execution environment:
   - OS name and release, Python executable and version (`platform.platform()`, `sys.version`).
   - Core library versions: `numpy`, `pandas`, `pyarrow`, `scikit-learn`, `scipy`.
   - Random seed governance: Seed `42` locked for partition and CV fold generation.
4. Verify cryptographic integrity: verify that re-running hash computations confirms bitwise artifact identity without modifying any underlying data.

### 6.3 Output Artifacts
- `NIDS_Project/data/stage_c/sha256_checksums.txt`
- `NIDS_Project/data/stage_c/C3_reproducibility_manifest.json`
- `NIDS_Project/data/stage_c/C3_reproducibility_manifest.md`

---

## 7. Sub-stage C.4 — Preprocessing & Imbalance Boundary Governance

### 7.1 Purpose & Protocol Constraints (§5.5)
In prior literature, a widespread source of subtle leakage is fitting preprocessing transformers (e.g., `StandardScaler`, `MinMaxScaler`, target encoders) or applying resampling algorithms (e.g., SMOTE, Borderline-SMOTE, ADASYN, RandomOverSampler) on the entire dataset *before* partitioning or cross-validation.

Stage C.4 defines the protocol constraints and provides a contract validator that Stage D implementations must satisfy:
1. **Training-Partition Fitting Only:**
   - Any scaling parameters ($\mu, \sigma$ or $\min, \max$) must be computed strictly on the training partition (or training fold) and applied to validation/test partitions without updating the parameters.
2. **Per-Fold Cross-Validation Discipline:**
   - During 5-fold CV in Stage D, scaling and imbalance mitigation must be refitted within each of the 5 training folds ($K-1$ folds) independently.
   - The validation fold must be transformed using the fold's fitted scaler and evaluated without resampling.
3. **No Resampling of Validation or Test Sets:**
   - Validation and test partitions must retain the exact natural, unskewed, real-world class distribution. Under no circumstances may SMOTE or undersampling be applied to validation or test data.
4. **Governance Specification & Contract Validator:**
   - Provide a programmatic contract validator in `stage_c_utils.py` (`validate_stage_d_pipeline_discipline()`) that validates that a Stage-D pipeline configuration conforms to the Stage-C preprocessing and imbalance-governance contract. Actual Stage D execution must separately demonstrate and log compliance.

### 7.2 Output Artifacts
- `NIDS_Project/data/stage_c/C4_boundary_governance_spec.json`
- `NIDS_Project/data/stage_c/C4_boundary_governance_spec.md`

---

## 8. Sub-stage C.5 — Stage-D Handoff Package & Protocol Sealing

### 8.1 Purpose & Architectural Principle
Sub-stage C.5 synthesises Stages A, B, and C into a single, immutable handoff package for Stage D.

**Architectural Principle:** Stage C hands off **all 7 locked feature configurations** directly from `stage_b_decision_record.json` without reinterpreting Stage B's independent per-$k$ selections or prematurely declaring a single primary architecture. Stage-B scores are reference values for provenance/traceability only and must not constrain or influence Stage-D model evaluation. Stage D conducts empirical model evaluation across these configurations under the locked evaluation protocol.

### 8.2 Structure of Locked Feature Configurations in Handoff Contract
Each feature configuration in `stage_d_handoff_contract.json` is structured as:
```text
configuration_id: string
method: "GA" | "IG" | "Baseline"
k: integer
feature_names: list[string]
stage_b_seed: integer | null       # GA only
stage_b_reference_score: float     # Provenance only, unconstrained for Stage D
```

Specifically:
- `GA_subset_k10`: method="GA", k=10, stage_b_seed=0, stage_b_reference_score=0.81032
- `IG_subset_k10`: method="IG", k=10, stage_b_seed=null, stage_b_reference_score=0.68280
- `GA_subset_k23`: method="GA", k=23, stage_b_seed=4, stage_b_reference_score=0.79933
- `IG_subset_k23`: method="IG", k=23, stage_b_seed=null, stage_b_reference_score=0.70726
- `GA_subset_k40`: method="GA", k=40, stage_b_seed=2, stage_b_reference_score=0.78324
- `IG_subset_k40`: method="IG", k=40, stage_b_seed=null, stage_b_reference_score=0.70630
- `Full_69`: method="Baseline", k=69, stage_b_seed=null, stage_b_reference_score=0.69610

### 8.3 Model Set & Evaluation Metrics Interface
1. **Model Set to be Evaluated in Stage D (§6.3.2):**
   - **Decision Tree:** Interpretable, fast baseline.
   - **Random Forest:** Primary robustness baseline.
   - **Regularised Linear Classifier (Logistic Regression):** Sanity-check / lower-bound baseline.
2. **Evaluation Metrics Formalisation:**
   - **Macro-F1:**
     $$\text{Macro-F1} = \frac{1}{15} \sum_{c=1}^{15} \frac{2 \cdot P_c \cdot R_c}{P_c + R_c}$$
   - **Multiclass Matthews Correlation Coefficient (MCC):**
     $$\text{MCC} = \frac{c \cdot s - \sum_{k=1}^K p_k t_k}{\sqrt{(s^2 - \sum_{k=1}^K p_k^2)(s^2 - \sum_{k=1}^K t_k^2)}}$$
     where $K = 15$, $c = \sum_{k=1}^K C_{kk}$, $s = \sum_{j=1}^K \sum_{k=1}^K C_{jk}$, $p_k = \sum_{j=1}^K C_{jk}$ (predicted sum), $t_k = \sum_{j=1}^K C_{kj}$ (true sum).
   - **Per-Class Metrics:** Precision, Recall, F1 for each of the 15 classes.
   - **Full Confusion Matrix:** Complete $15 \times 15$ integer cross-tabulation $C(i, j)$.
3. **Stage-E Bridge & Severity Interface:**
   - Stage C defines the metric interfaces and severity mapping required downstream:
     $$\tau: \text{Classes} \to \{\text{'Critical'}, \text{'High'}, \text{'Moderate'}, \text{'Low'}, \text{'Reference'}\}$$
   - **Tier-Level Recall Definition:**
     $$\text{Recall}_T = \frac{\sum_{c \in T} \text{TP}_c}{\sum_{c \in T} N_c}$$
   - **Total Misclassification Cost Interface:**
     $$\text{Total Cost} = \sum_{i=1}^{15} \sum_{j=1}^{15} C(i, j) \cdot W(\tau(i), \tau(j))$$
   - **Structural Ordinal Constraints on $W$ (5×5):**
     1. $W(T_i, T_i) = 0 \quad \forall T_i$ (Correct tier classification carries zero cost).
     2. $W(\text{Reference}, \text{Reference}) = 0$ (Correct BENIGN classification carries zero cost).
     3. $W(T_{\text{attack}}, \text{Reference}) > W(\text{Reference}, T_{\text{attack}})$ (False Negatives cost strictly more than False Positives).
     4. $W(\text{Critical}, \text{Reference}) > W(\text{High}, \text{Reference}) > W(\text{Moderate}, \text{Reference}) > W(\text{Low}, \text{Reference})$ (FN cost scales with true attack severity).
     5. Within-tier misclassification cost is strictly lower than cross-tier misclassification cost.
   - **Stage Boundary:** *Numerical cost weights and final severity-cost evaluation are strictly frozen and executed in Stage E.*

### 8.4 Output Artifacts
- `NIDS_Project/data/stage_c/stage_d_handoff_contract.json`
- `NIDS_Project/data/stage_c/stage_c_decision_record.json`
- `NIDS_Project/data/stage_c/stage_c_decision_record.md`

---

## 9. Python Scripts Implementation Specifications

### 9.1 `scripts/stage_c_utils.py`
Shared utility module for Stage C:
- Path resolvers matching `stage_b_utils.py`.
- Cryptographic hashing functions (`compute_sha256(filepath)`).
- Environment metadata extractor (`get_environment_metadata()`).
- Multiclass metric calculators (`compute_macro_f1(y_true, y_pred)`, `compute_multiclass_mcc(y_true, y_pred)`).
- Severity taxonomy constants (`SEVERITY_MAPPING`, `TIER_ORDER`).
- Programmatic governance check (`verify_partition_integrity(manifest_df, dataset_df)`).
- Contract validator (`validate_stage_d_pipeline_discipline(pipeline_config)`).

### 9.2 `scripts/stage_c1_partition_audit.py`
- Loads `cleaned_dataset.parquet`, `partition_manifest.parquet`, `cv_fold_manifest.parquet`.
- Establishes and verifies the row-to-group mapping invariant (`row_id` alignment, `Label`, `source_file` matching).
- Executes all audit assertions from §4.2.
- Audits and tabulates actual class representation counts per fold and across partitions.
- Generates `C1_partition_audit_report.json` and `C1_partition_audit_report.md`.

### 9.3 `scripts/stage_c2_leakage_limitation.py`
- Audits group size distribution ($N_{\text{rows}} / N_{\text{groups}}$).
- Formulates the exact empirical breakdown of unique feature-vectors vs. rows.
- Documents day-of-origin distribution monitoring.
- Generates `C2_leakage_claim_report.json` and `C2_leakage_claim_report.md`.

### 9.4 `scripts/stage_c3_reproducibility.py`
- Computes SHA-256 hashes for all required artifacts and writes `sha256_checksums.txt` as the baseline.
- Records environment metadata and RNG seed governance.
- Generates `C3_reproducibility_manifest.json` and `C3_reproducibility_manifest.md`.

### 9.5 `scripts/stage_c4_boundary_governance.py`
- Formalises the preprocessing and imbalance handling boundary rules (§5.5).
- Generates `C4_boundary_governance_spec.json` and `C4_boundary_governance_spec.md`.

### 9.6 `scripts/stage_c5_handoff_package.py`
- Loads Stage B decision record (`stage_b_decision_record.json`) and Stage C audit results.
- Exports all 7 locked feature configurations with provenance metadata into `stage_d_handoff_contract.json`.
- Generates the comprehensive `stage_c_decision_record.json` and `stage_c_decision_record.md`.

---

## 10. Do-Not-Do List for Stage C

1. **DO NOT re-partition the dataset.** The 70/15/15 partition and 5-fold CV fold assignment performed in B.1 are locked and signed off. Stage C verifies and seals them; it does not regenerate them.
2. **DO NOT invent or arbitrarily assign numerical weights for the 5×5 cost matrix $W$.** Structural constraints are locked in Stage C, but numerical weights are explicitly deferred to Stage E.
3. **DO NOT train any machine learning models.** Decision Tree, Random Forest, and Logistic Regression training belong exclusively to Stage D.
4. **DO NOT perform feature selection or re-rank features.** Stage B feature selection is closed and locked.
5. **DO NOT hard-code divergent seeds or metrics.** All feature configurations and reference scores must be consumed directly from `stage_b_decision_record.json`.
6. **DO NOT write to or modify any files in `data/cleaned/` or `data/stage_b/`.** Stage C artifacts must reside strictly in `data/stage_c/`.
7. **DO NOT touch or inspect the test partition for tuning.** The test partition is quarantined for the final single evaluation in Stage D/E.
8. **DO NOT apply SMOTE, undersampling, or scaling across partition boundaries.**

---

## 11. Deliverables Checklist & Acceptance Criteria

| # | Deliverable File | Acceptance Criteria |
|---|---|---|
| 1 | `NIDS_Project/scripts/stage_c_utils.py` | Imports cleanly under `.venv` python, passes unit tests for hashing, mapping verification, and metric calculation. |
| 2 | `NIDS_Project/scripts/stage_c1_partition_audit.py` | Verifies row-to-group mapping invariant, 2,520,763 rows, locked target proportions (1,764,535 / 378,116 / 378,112), 0 leakage, audits per-fold class representation. |
| 3 | `NIDS_Project/data/stage_c/C1_partition_audit_report.{md,json}` | Complete audit tables with fold and day-of-origin distributions. |
| 4 | `NIDS_Project/scripts/stage_c2_leakage_limitation.py` | Accurately documents $N_{\text{groups}}=2,520,763$, 5-tuple absence limitation, and day-of-origin monitoring. |
| 5 | `NIDS_Project/data/stage_c/C2_leakage_claim_report.{md,json}` | Methodological limitation formally written and auditable. |
| 6 | `NIDS_Project/scripts/stage_c3_reproducibility.py` | Computes valid SHA-256 hashes establishing cryptographic integrity baseline. |
| 7 | `NIDS_Project/data/stage_c/sha256_checksums.txt` | Formatted GNU-style checksum baseline list. |
| 8 | `NIDS_Project/data/stage_c/C3_reproducibility_manifest.{md,json}` | Environment, packages, and seed documentation. |
| 9 | `NIDS_Project/scripts/stage_c4_boundary_governance.py` | Documents §5.5 preprocessing and imbalance boundary rules. |
| 10 | `NIDS_Project/data/stage_c/C4_boundary_governance_spec.{md,json}` | Sealed governance boundary specification. |
| 11 | `NIDS_Project/scripts/stage_c5_handoff_package.py` | Packages Stage D contract with all 7 locked feature subsets (provenance-tagged) and generates final Stage C decision record. |
| 12 | `NIDS_Project/data/stage_c/stage_d_handoff_contract.json` | Fully valid JSON consumable by Stage D runner scripts. |
| 13 | `NIDS_Project/data/stage_c/stage_c_decision_record.{md,json}` | Complete, signed-off Stage C record. |
