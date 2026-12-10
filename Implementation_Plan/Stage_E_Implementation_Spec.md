# Stage E — Severity-Aware Assessment & Cost-Matrix Evaluation Implementation Specification

### For direct use by an agentic coding IDE (e.g., Claude Code, Cursor, Copilot Workspace)

**Project:** ML-based Network Intrusion Detection System (NIDS) on CICIDS2017  
**Document scope:** Stage E only — Severity-Aware Assessment (E.1 Severity Taxonomy & Tier-Level Recall, E.2 Transparent Ordinal 5×5 Cost Matrix & Total Cost Quantification, E.3 Dual-Stream Decision Layer Joint Interpretation, E.4 Sensitivity Analysis across Cost Weights and Taxonomy Variations, E.5 Stage E Decision Record & Final Dissertation Handoff)  
**Status:** **FROZEN SPECIFICATION — READY FOR IMPLEMENTATION**

---

### Governing Authority & Precondition Chain

| Item | Specification / Decision |
|---|---|
| **Governing Authority** | `Documents/08_ModelDev_SeverityEvaluation.md` (Chapter 6 §6.8, §6.9, primary authority for Stage E / RO4); `Documents/07_Evaluation_Protocol.md` (Chapter 5 §5.3, §5.8, test partition governance); `Documents/05_Methodology_Overview.md` (Decision Layer architecture §3.4). |
| **Sealed Preconditions** | (1) Authoritative 15×15 test confusion matrix (`data/stage_d/test_confusion_matrix.parquet`, 378,112 quarantined test flows — generated exactly once by Sub-stage D.5, not re-derived here); (2) Winning frozen pipeline specification (`data/stage_d/frozen_model_spec.json`); (3) Stage D Decision Record (`data/stage_d/stage_d_decision_record.{md,json}`). Conventional metrics (Accuracy, Macro-F1, MCC, per-class results) are populated programmatically from the Stage D Decision Record at runtime — **they are not hard-coded into this specification**. |
| **Stage Scope Boundary** | **Zero model training. Zero hyperparameter tuning. Zero new predictions. Zero model selection.** Stage E operates strictly and exclusively on the authoritative 15×15 test confusion matrix produced by Stage D.5. No cross-model CV cost benchmarking using D.2/D.3 cross-validation folds is performed, preserving the strict Chapter 6 §6.8.5 rule that severity-weighted cost is an interpretive lens over the final test outcome — not an optimisation objective. |
| **Execution Environment** | Local Python Virtual Environment (`<project_root>\NIDS_Project\.venv\Scripts\python.exe`, Python 3.12, `pandas`, `numpy`). Stage E performs matrix multiplications and tier aggregations over 15×15 and 5×5 matrices. **Expected execution: seconds; actual runtime recorded in E1/E5 reports.** |

---

## 0. Executive Architecture & Sub-stage Workflow

Stage E operationalises the **Decision Layer** (Chapter 6 Figure 6.2) as a second, parallel severity-aware interpretation stream applied to the identical confusion matrix consumed by the conventional metric stream in Stage D:

```text
              Stage D (Conventional Stream — already complete)
                             │
                             ▼
         One Frozen 15×15 Test Confusion Matrix
          (data/stage_d/test_confusion_matrix.parquet)
                             │
 ┌───────────────────────────┴───────────────────────────┐
 │                                                       │
 ▼                                                       ▼
Conventional Metrics Stream (Stage D)      Severity-Aware Stream (Stage E)
[Populated from Stage D Decision Record]    - Tier-Level Recall (E.1)
- Overall Accuracy                          - Transparent Ordinal Cost Matrix (E.2)
- Multiclass MCC                            - Raw & Normalised Total Cost (E.2)
- Macro-F1 Score                            - Dual-Stream Joint Interpretation (E.3)
- Per-class breakdowns                      - Sensitivity & Stress Testing (E.4)
                                                       │
 └───────────────────────────┬───────────────────────────┘
                             │
                             ▼
              Joint Operational Interpretation
                  (Stage E Decision Record)
```

### Sub-stage Breakdown

| Sub-stage | Name | Purpose | Output Artifacts |
|---|---|---|---|
| **E.1** | **Severity Taxonomy & Tier-Level Recall** | Map the 15 classes to the 5 conceptual severity tiers (§1). Aggregate the 15×15 confusion matrix into a 5×5 tier-level matrix. Compute tier-level recall, tier-level precision, and tier-level false-negative rates to BENIGN. | `stage_e_utils.py`, `stage_e1_tier_recall.py`, `E1_tier_recall_report.{md,json}`, `tier_level_confusion_matrix.parquet` |
| **E.2** | **Transparent Ordinal Cost Matrix & Cost Quantification** | Apply the frozen baseline 5×5 ordinal cost matrix $W_{\text{base}}$ (§2) using the two-term cost formula (§3). Derive raw total misclassification cost and normalised cost per test flow. | `stage_e2_cost_matrix.py`, `E2_cost_matrix_report.{md,json}`, `baseline_cost_matrix.parquet` |
| **E.3** | **Dual-Stream Decision Layer Synthesis** | Synthesize conventional metrics (read from Stage D Decision Record) alongside severity-aware metrics in a single, unified Chapter 6 operational decision table. Analyse the extent to which conventional and severity-aware conclusions are consistent. | `stage_e3_dual_stream.py`, `E3_dual_stream_report.{md,json}` |
| **E.4** | **Sensitivity & Robustness Stress-Testing** | Stress-test operational findings against exactly 4 systematic scenarios, each defined by a complete, exact 5×5 cost matrix (§4). Produce a tabular summary of cost rank-ordering stability across all scenarios. | `stage_e4_sensitivity.py`, `E4_sensitivity_report.{md,json}` |
| **E.5** | **Stage E Decision Record & Dissertation Handoff** | Compile the final Stage E Decision Record. Audit all precondition SHA-256 checksums. Generate the definitive concluding handoff for the Results and Discussion chapters (RO4 & RO5). | `stage_e5_decision_record.py`, `stage_e_decision_record.{md,json}` |

---

## 1. Sub-stage E.1: Conceptual Severity Taxonomy & Tier-Level Recall

### 1.1 Locked 5-Tier Conceptual Severity Taxonomy (Chapter 6 Table 6.3)

Severity is assigned on **conceptual, CIA-impact grounds** (confidentiality, integrity, availability), independent of empirical dataset prevalence. This taxonomy is the **primary, locked taxonomy** throughout all of Stage E. Alternative assignments are stress-tested in E.4 only; they do not replace this taxonomy for primary results.

| Severity Tier | Tier Index ($u$) | Operational Rationale | Constituent Classes | Test Support |
|---|:---:|---|---|:---:|
| **Critical** | 4 | Direct system compromise, unauthorised internal access, cryptographic key exposure, or data exfiltration. Undetected success entails immediate, potentially irreversible harm. | `Heartbleed`, `Infiltration` | 6 flows |
| **High** | 3 | Sustained denial of legitimate service, or host takeover into an external botnet. Severe infrastructure and availability disruption. | `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `DDoS`, `Bot` | 49,056 flows |
| **Moderate** | 2 | Compromise of authentication credentials or application-layer web vulnerabilities. Typically a precursor to further compromise rather than the end objective itself. | `FTP-Patator`, `SSH-Patator`, `Web Attack – Brute Force`, `Web Attack – XSS`, `Web Attack – Sql Injection` | 1,693 flows |
| **Low** | 1 | Reconnaissance probing. Gathers information but does not itself alter, disrupt, or access protected assets. | `PortScan` | 13,604 flows |
| **Reference** | 0 | Legitimate network traffic; the class against which all attack categories are contrasted. | `BENIGN` | 314,253 flows |
| **Total Test** | — | — | All 15 classes | 378,112 flows |

### 1.2 Tier-Level Matrix Aggregation

Let $C \in \mathbb{Z}^{15 \times 15}$ be the authoritative test confusion matrix from `test_confusion_matrix.parquet`, where $C_{ij}$ is the count of flows whose true class is $i$ predicted as class $j$.

**Class-to-tier mapping $\tau : \{0,\ldots,14\} \to \{0,1,2,3,4\}$** is defined by Table 1.1 above and implemented as a fixed dictionary in `stage_e_utils.py`.

**5×5 Tier-Level Confusion Matrix** $C^{\tau} \in \mathbb{Z}^{5 \times 5}$:
$$C^{\tau}_{uv} = \sum_{\substack{i:\,\tau(i)=u}} \sum_{\substack{j:\,\tau(j)=v}} C_{ij}$$

**Tier-Level Recall** (true detection rate for all flows in tier $u$):
$$\text{Recall}_u = \frac{C^{\tau}_{uu}}{\displaystyle\sum_{v=0}^{4} C^{\tau}_{uv}}$$

**Tier-Level False-Negative-to-BENIGN Rate** (fraction of tier-$u$ attack flows that are predicted as BENIGN — i.e., silently missed):
$$\text{FNR}^{\to\text{BENIGN}}_{u} = \frac{C^{\tau}_{u0}}{\displaystyle\sum_{v=0}^{4} C^{\tau}_{uv}}, \quad u \in \{1,2,3,4\}$$

**Tier-Level Precision** (purity of alerts raised for tier $v$):
$$\text{Precision}_v = \frac{C^{\tau}_{vv}}{\displaystyle\sum_{u=0}^{4} C^{\tau}_{uv}}$$

---

## 2. Sub-stage E.2: Transparent Ordinal Cost Matrix & Cost Quantification

### 2.1 Locked Qualitative Structural Principles (Chapter 6 §6.8.4)

The 5×5 tier-level cost matrix $W_{\text{base}} \in \mathbb{R}^{5 \times 5}$ (rows = true tier $u$, columns = predicted tier $v$) is strictly governed by four non-negotiable principles from the governing chapter:

1. **Zero diagonal:** Correct tier-level classifications carry zero cross-tier cost: $W_{uu} = 0 \;\forall u$.
2. **Same-tier but wrong-class errors are minimal:** A flow misclassified as a different class within the same severity tier (e.g., `DoS Hulk` predicted as `DoS GoldenEye`) incurs a fixed cost of **1** regardless of tier. This cannot be captured in the 5×5 matrix — see §3 for exact two-term formula.
3. **False negatives dominate false positives:** Missing an attack ($v=0$, predicted BENIGN) is strictly more costly than falsely flagging benign traffic ($u=0$, predicted as attack).
4. **FN cost scales monotonically with true severity tier:** The operational consequence is determined by what was *missed*: $W_{40} > W_{30} > W_{20} > W_{10}$.

### 2.2 Frozen Baseline 5×5 Cost Matrix ($W_{\text{base}}$)

The following matrix is **frozen as the primary baseline** for all Stage E primary results. Rows = true tier, columns = predicted tier. The diagonal entries are 0 (cross-tier cost only; same-tier wrong-class cost is handled separately in §3).

```
True \ Predicted  | Reference(0) | Low(1) | Moderate(2) | High(3) | Critical(4)
------------------|:------------:|:------:|:-----------:|:-------:|:-----------:
Reference     (0) |       0      |    1   |      2      |    3    |      4
Low           (1) |       3      |    0   |      2      |    2    |      3
Moderate      (2) |       6      |    3   |      0      |    2    |      3
High          (3) |      12      |    8   |      4      |    0    |      3
Critical      (4) |      24      |   16   |     12      |    6    |      0
```

**Structural justification:**
- **BENIGN false positives ($u=0$, column 1–4):** Linear scale (1→4) reflecting escalating SOC investigative burden as alert severity increases.
- **Attack false negatives ($u=1$–$4$, column 0):** Doubly-escalating (3→6→12→24). A missed Critical attack is 8× costlier than a missed Low-tier port scan, reflecting the direct, potentially irreversible operational consequence.
- **Cross-tier triage demotions ($v < u$, e.g., Critical predicted as Low):** Incur near-miss costs (16) because automated SOC triage will deprioritise the alert, allowing the attack to proceed.
- **Cross-tier triage promotions ($v > u$, e.g., Low predicted as Critical):** Incur investigative cost but are less dangerous than missed attacks; costs are modest (2–4).
- **Correct same-tier classifications and diagonal:** Cost 0 via $W$ (correct class); same-tier wrong-class misclassifications handled by the fixed cost of 1 per §3.

---

## 3. Two-Term Cost Formula (Unambiguous Mathematical Specification)

A single 5×5 tier-level cost matrix **cannot** represent both (a) cross-tier errors and (b) same-tier but wrong-class errors simultaneously, because the tier-level aggregation collapses individual class distinctions. These two terms are computed separately and summed:

$$\boxed{
\mathcal{C}_{\text{total}}
=
\underbrace{\sum_{i=0}^{14} \sum_{j=0}^{14} C_{ij} \cdot W_{\text{base}}\!\left(\tau(i),\,\tau(j)\right)}_{\text{Term 1: Cross-tier and benign/attack costs}}
+
\underbrace{\sum_{\substack{i \neq j \\ \tau(i) = \tau(j)}} C_{ij} \cdot 1}_{\text{Term 2: Same-tier, wrong-class cost}}
}$$

**Term 1** uses the 15×15 confusion matrix $C$ with the 5×5 cost matrix $W_{\text{base}}$, accessed via the tier mapping $\tau$. Because $W_{\text{base}}$ has zeros on its diagonal, correct classifications ($i=j$) contribute zero to Term 1, and same-tier misclassifications ($\tau(i)=\tau(j)$ but $i \neq j$) also contribute zero to Term 1 (they are handled by Term 2).

**Term 2** counts all flows predicted as a different class within the same severity tier (e.g., `DoS Hulk` → `DoS GoldenEye`) and assigns each a fixed cost of 1, reflecting a minimal but non-zero operational error.

**Normalised cost per test flow:**
$$\bar{\mathcal{C}} = \frac{\mathcal{C}_{\text{total}}}{N_{\text{test}}}, \quad N_{\text{test}} = 378{,}112$$

**Per-tier cost contribution:**
$$\mathcal{C}_{u} = \sum_{\tau(i)=u} \sum_{j=0}^{14} C_{ij} \cdot \text{cost}(i,j), \quad \text{Contribution\%} = \frac{\mathcal{C}_u}{\mathcal{C}_{\text{total}}} \times 100\%$$

---

## 4. Sub-stage E.4: Sensitivity & Robustness Stress-Testing

All 4 sensitivity scenarios use the identical **two-term formula** from §3. Only the cross-tier $W$ matrix changes per scenario; the same-tier wrong-class cost of **1** is invariant across all scenarios.

### Scenario 0 (Baseline) — Frozen reference

Already defined in §2.2 above. Repeated here for completeness:

```
True \ Predicted  | Ref(0) | Low(1) | Mod(2) | High(3) | Crit(4)
Ref  (0)          |    0   |    1   |    2   |    3    |    4
Low  (1)          |    3   |    0   |    2   |    2    |    3
Mod  (2)          |    6   |    3   |    0   |    2    |    3
High (3)          |   12   |    8   |    4   |    0    |    3
Crit (4)          |   24   |   16   |   12   |    6    |    0
```

---

### Scenario 1 — Reduced FN Penalty

**Concept:** Models an environment where secondary controls (e.g., host-based EDR, SIEM correlation rules) provide partial mitigation of missed network intrusions, reducing the relative operational cost of false negatives. FN costs ($v=0$) are uniformly lower than the baseline; FP costs ($u=0$) and cross-tier demotion costs are reduced proportionally. The **exact matrix below is authoritative**; the matrix is not derived from a claimed closed-form scaling rule.

```
True \ Predicted  | Ref(0) | Low(1) | Mod(2) | High(3) | Crit(4)
Ref  (0)          |    0   |    1   |    2   |    3    |    4
Low  (1)          |    2   |    0   |    1   |    1    |    2
Mod  (2)          |    3   |    2   |    0   |    1    |    2
High (3)          |    6   |    4   |    2   |    0    |    2
Crit (4)          |   12   |    8   |    6   |    3    |    0
```

---

### Scenario 2 — Elevated FN Penalty (High-Assurance Environment)

**Concept:** Models a high-assurance, zero-trust, or regulated environment (e.g., critical national infrastructure, financial sector) where missed critical attacks incur severe regulatory penalties and cascading operational failure. FN costs ($v=0$) are substantially higher than baseline, with the gap widening steeply at higher severity tiers. FP costs ($u=0$) are unchanged from baseline. The **exact matrix below is authoritative**; the matrix is not derived from a claimed closed-form scaling rule.

```
True \ Predicted  | Ref(0) | Low(1) | Mod(2) | High(3) | Crit(4)
Ref  (0)          |    0   |    1   |    2   |    3    |    4
Low  (1)          |    4   |    0   |    3   |    3    |    4
Mod  (2)          |   12   |    6   |    0   |    3    |    4
High (3)          |   24   |   16   |    8   |    0    |    4
Crit (4)          |   48   |   32   |   24   |   12    |    0
```

---

### Scenario 3 — High FP Penalty (SOC Alert-Fatigue)

**Concept:** Models a resource-constrained SOC environment in which false alarms on high-severity tiers cause analyst fatigue, leading to missed true attacks and increased operational cost. False positive costs ($u=0$) are elevated 4× relative to baseline. FN costs unchanged from baseline.

**Change:** Row 0 (BENIGN false positives) costs are multiplied by 4. All other rows identical to baseline.

```
True \ Predicted  | Ref(0) | Low(1) | Mod(2) | High(3) | Crit(4)
Ref  (0)          |    0   |    4   |    8   |   12    |   16
Low  (1)          |    3   |    0   |    2   |    2    |    3
Mod  (2)          |    6   |    3   |    0   |    2    |    3
High (3)          |   12   |    8   |    4   |    0    |    3
Crit (4)          |   24   |   16   |   12   |    6    |    0
```

---

### Scenario 4 — Alternative Taxonomy Stress-Test (SQL Injection → Critical)

> [!IMPORTANT]
> **This is a sensitivity stress-test only. It does not replace or modify the primary locked taxonomy (Table 6.3).** The primary taxonomy assigns `Web Attack – Sql Injection` to the **Moderate** tier. This scenario temporarily reassigns it to **Critical** to test the sensitivity of cost totals and tier-recall figures. All primary results are reported under the locked taxonomy. This scenario is labelled explicitly as a stress-test wherever reported.

**Concept:** In many enterprise environments, successful SQL Injection directly targets confidential database backends, enabling bulk data exfiltration — an outcome closer in operational consequence to Heartbleed than to generic credential brute-forcing. This reassignment tests whether the primary taxonomy's classification of SQL Injection as Moderate meaningfully changes the model's apparent operational risk profile.

**Change:** `Web Attack – Sql Injection` is moved from tier 2 (Moderate) to tier 4 (Critical) for the purposes of the $\tau$ mapping only in this scenario. All other tier assignments remain identical to §1.1. The **cost matrix remains identical to the Baseline** ($W_{\text{base}}$, §2.2). Only the tier mapping $\tau$ changes.

**Stress-test tier mapping change:**
```
Class                          Primary Tier   Stress-Test Tier
Web Attack – Sql Injection     Moderate (2)   Critical (4)
All other classes              unchanged      unchanged
```

**Expected analytical question:** Given the model achieved **100% recall on `Web Attack – Sql Injection`** in the D.5 test evaluation, how does promoting this class to Critical affect the computed Critical-tier recall and total cost?

---

## 5. Sub-stage E.3: Dual-Stream Decision Layer Synthesis

Stage E.3 reads conventional performance metrics **programmatically from `data/stage_d/stage_d_decision_record.json`** (not hard-coded). The joint operational decision table has the following structure, populated at runtime:

| Evaluation Stream | Metric | Value (at runtime) | Operational Interpretation |
|---|---|:---:|---|
| **Conventional (Stage D)** | Overall Accuracy | *from Decision Record* | Gross volume correctness; dominated by BENIGN majority. |
| | Multiclass MCC | *from Decision Record* | Sensitivity to error distribution across all 15 classes. |
| | Macro-F1 Score | *from Decision Record* | Unweighted per-class average; treats all classes equally. |
| | Worst-Class Recall | *from Decision Record* | Identifies the single hardest-to-detect class. |
| **Severity-Aware (Stage E)** | Critical Tier Recall | *computed* | Direct survival metric: Heartbleed & Infiltration detection rate. |
| | High Tier Recall | *computed* | Infrastructure protection: DoS/DDoS/Bot detection rate. |
| | Moderate Tier Recall | *computed* | Application-layer defense: Web attacks & Patator detection rate. |
| | Low Tier Recall | *computed* | Reconnaissance awareness: PortScan detection rate. |
| | Reference (BENIGN) Recall | *computed* | False-alarm suppression on legitimate operations. |
| | Raw Total Cost $\mathcal{C}_{\text{total}}$ | *computed* | Aggregate operational risk penalty under baseline $W_{\text{base}}$. |
| | Normalised Cost $\bar{\mathcal{C}}$ | *computed* | Expected risk penalty per incoming network flow. |

---

## 6. Sub-stage E.5: Stage E Decision Record & Dissertation Handoff

### 6.1 Artifact Inventory

All Stage E artifacts are authored into `NIDS_Project/data/stage_e/`:

```text
data/stage_e/
├── E1_tier_recall_report.json
├── E1_tier_recall_report.md
├── E2_cost_matrix_report.json
├── E2_cost_matrix_report.md
├── E3_dual_stream_report.json
├── E3_dual_stream_report.md
├── E4_sensitivity_report.json
├── E4_sensitivity_report.md
├── baseline_cost_matrix.parquet
├── tier_level_confusion_matrix.parquet
├── stage_e_decision_record.json
└── stage_e_decision_record.md
```

### 6.2 Precondition Verification (Before Any Computation)

Sub-stage E.1 must verify the SHA-256 checksum of `test_confusion_matrix.parquet` against the value recorded in Stage D's `stage_d_decision_record.json` before proceeding. If checksums do not match, execution must halt with a clear audit error.

### 6.3 Research Objective Fulfilment

Stage E formally concludes the experimental execution of the 5-stage pipeline:

| Research Objective | Stage Addressing | Handoff Status |
|---|---|:---:|
| RO1 — Dataset Integrity | Stage A | Sealed |
| RO2 — Principled Feature Selection | Stage B | Sealed |
| RO3 — Leakage-Aware Evaluation | Stage C & D | Sealed |
| RO4 — Severity-Aware Assessment & Cost Matrix | **Stage E** | Pending E.5 |
| RO5 — Integrated Pipeline Validation | All Stages (synthesis) | Pending Results Chapter |

### 6.4 Failure-Mode Rule

If `test_confusion_matrix.parquet` is missing, checksum-mismatched, or if any tier recall denominator is zero (structurally impossible given Stage C audit guarantees, but must be handled), execution must halt immediately. No silent workaround or imputation is permitted.
