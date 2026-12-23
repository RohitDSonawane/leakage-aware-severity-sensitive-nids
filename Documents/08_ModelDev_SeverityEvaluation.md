# Chapter 6: Model Development, Training Strategy, and Severity-Aware Evaluation

## 6.1 Introduction

Chapter 3 established a five-stage research pipeline in which dataset integrity (RO1), principled feature selection (RO2), leakage-aware evaluation (RO3), and severity-aware decision-making (RO4) are treated as jointly necessary components of a single methodological contribution (RO5). Chapter 4 completed Stage A and Stage B, producing a structurally remediated dataset and justifying a benchmarked comparison of a filter-based and a wrapper-based feature-selection method. Chapter 5 completed Stage C, establishing a group-level, day-aware, class-stratified partitioning strategy; a group-level, class-aware cross-validation procedure; a set of constraints governing where class-imbalance mitigation may legitimately be applied; and a statistical comparison methodology requiring repeated, variability-aware evaluation for every comparative claim made in this project.

This chapter addresses **Stage D — Model Development and Comparative Evaluation** and **Stage E — Severity-Aware Assessment**, corresponding to the conventional-evaluation component of RO3's downstream consumption and directly to **RO4** as stated in Section 3.2. Consistent with the separation of concerns maintained throughout Chapters 3–5, this chapter is restricted to the *design* and *justification* of the model-development and evaluation methodology at a conceptual level. It does not specify software tooling, library versions, concrete hyperparameter values or search ranges, the number of estimators or layers in any model, resampling ratios, or any experimental result. These are reserved for the results chapter that executes the design specified here. The purpose of this chapter is to establish *which* candidate models are justified for inclusion, *how* they will be trained, tuned, and selected under the protocol fixed in Chapter 5, *how* their performance will be measured using conventional classification metrics, and *how* a severity-aware evaluation framework will be constructed and applied alongside those conventional metrics, so that any performance claim made in the results chapter can be interpreted from both a statistical and an operational perspective simultaneously.

The chapter proceeds as follows. Section 6.2 restates the research objectives addressed. Section 6.3 justifies the candidate model(s) selected for Stage D. Section 6.4 describes the conceptual training strategy. Section 6.5 sets out the hyperparameter-tuning approach. Section 6.6 addresses early stopping and model-selection principles. Section 6.7 defines the conventional evaluation framework. Section 6.8 introduces and justifies the severity-aware evaluation framework constituting Stage E. Section 6.9 explains how Stage D and Stage E outputs interact. The chapter closes with a handoff summary for the results chapter.

---

## 6.2 Research Objectives Addressed

This chapter operationalises the following elements of the pipeline defined in Chapter 3:

- **RO3 (continued).** The leakage-aware partitioning and cross-validation protocol fixed in Chapter 5 is the non-negotiable substrate on which every training, tuning, and model-selection decision described below must occur; this chapter does not revisit or relax that protocol.
- **RO4.** A severity-aware decision framework is developed here as a first-class, mandatory output of the pipeline, reported alongside — not instead of — conventional metrics, directly addressing the gap identified in Section 2.9 of the literature review and Section 7 of the research-landscape survey.
- **RO5 (partial).** This chapter demonstrates how Stage D and Stage E integrate the outputs of Stages A–C (a remediated dataset, a justified feature subset, and a leakage-aware partition) into a coherent evaluation methodology, without yet presenting the integrated pipeline's results.

---

## 6.3 Stage D: Candidate Model Selection

### 6.3.1 Selection principle

Consistent with the benchmarking character of the overall research design (Section 3.5.1), model selection in this project is not conducted by adopting a single architecture presumed superior from the outset. Instead, candidate models are chosen because each occupies a distinct, literature-justified position on the trade-off between predictive robustness, interpretability, computational cost, and — critically — demonstrated resilience under a leakage-aware evaluation protocol of the kind established in Chapter 5. This last criterion is decisive: Section 8 of the research-landscape survey reports that, under a genuine group-by-conversation split, Random Forest was the most robust classifier evaluated, improving marginally in macro-F1 relative to a conventional random split, whereas a CNN-Transformer hybrid lost over a fifth of its macro-F1, an effect attributable almost entirely to a padding artefact exploited under leaky evaluation rather than to any genuine advantage in temporal modelling. Because this project's central methodological commitment is precisely the leakage-aware protocol whose absence undermined that prior literature (Section 5.2), model selection is deliberately weighted toward architectures with demonstrated or plausible robustness under such a protocol, rather than toward architectures whose reported superiority in the wider literature was obtained under the row-level random splits shown in Chapter 5 to be unsound for this dataset.

### 6.3.2 Justification of candidate models

Three candidate models are justified for inclusion in the Stage D comparison, summarised in Table 6.1.

**Table 6.1 — Candidate models for Stage D and their justification**

| Candidate | Role in the comparison | Justification | Documented risk |
|---|---|---|---|
| Decision Tree | Interpretable, low-cost baseline | Reported by Maseer et al. (2021) as achieving the strongest accuracy–latency trade-off among ten benchmarked classical algorithms on CICIDS2017; its single-tree structure allows direct inspection of learned decision boundaries, valuable for a project already committed to transparency of methodology | Sensitive to noise and prone to overfitting on a single training partition; motivates inclusion of an ensemble comparator |
| Random Forest | Primary robustness baseline | Consistently reported as the most robust classifier across dataset-integrity variants (Pekar & Jozsa, 2024) and under leakage-free, conversation-level evaluation specifically (research-landscape survey, §4, §8); ensemble averaging over bootstrap samples provides a natural mitigation against the residual overfitting risk of a single Decision Tree | Ensemble averaging has been shown to mask underlying data-quality defects so effectively that near-identical accuracy is reported across dataset variants of substantially different quality (Pekar & Jozsa, 2024); this motivates the continued use of per-class and severity-aware metrics (Section 6.7, Section 6.8) rather than aggregate accuracy alone when interpreting this model's results |
| Regularised linear classifier (e.g., logistic regression) | Sanity-check / lower-bound baseline | Provides a computationally trivial reference point against which the added complexity of a Decision Tree or Random Forest can be justified; a tree-based ensemble that fails to outperform a linear baseline by a statistically meaningful margin (Section 5.7) would undermine the case for its additional complexity | Naive Bayes-style independence-violating linear boundaries are known to fail catastrophically on this dataset's correlated flow features (Sharafaldin et al., 2018); included deliberately as a lower bound rather than a competitive candidate |

Deep sequential architectures (LSTM, GRU, CNN-based, or Transformer models) and reinforcement-learning-based detectors are deliberately excluded from the Stage D candidate set, consistent with the scope boundaries fixed in Section 3.5.3. This exclusion is justified on three grounds established in Chapters 2 and 3 rather than asserted here for the first time: first, the research-landscape survey (Section 8) demonstrates that reported deep-sequence superiority on CICIDS2017 is substantially attributable to split-protocol and padding artefacts that a genuine leakage-aware evaluation, of the kind this project applies, is designed to eliminate; second, reinforcement-learning approaches were characterised in Section 2.8 as immature relative to well-tuned supervised baselines and are explicitly out of scope per Section 3.5.3; and third, the latency and computational-cost evidence summarised in Section 9 of the research-landscape survey shows tree-based ensembles operating an order of magnitude faster than deep architectures with negligible accuracy trade-off once leakage is controlled for, weakening the practical case for their inclusion within the scope of an undergraduate dissertation.

### 6.3.3 Relationship to the Stage B feature-selection outcome

Each candidate model in Table 6.1 is trained, tuned, and evaluated using the feature subset (or subsets) resolved by the Stage B benchmark under the governance rules fixed in Section 5.8. Where that benchmark yields two distinct, non-dominated feature subsets — one favoured by the Information Gain ranking and one favoured by the Genetic Algorithm search — the Stage D comparison is designed to accommodate evaluating candidate models under both subsets, so that any performance difference among models can be interpreted separately from any performance difference attributable to the feature-selection method itself. This design choice follows directly from Section 5.8's requirement that the outcome of the Stage B benchmark be evidenced rather than asserted, and ensures that the Stage D comparison does not implicitly presuppose an answer to the Stage B question.

---

## 6.4 Stage D: Conceptual Training Strategy

### 6.4.1 Governing constraints

Every training procedure described in this section operates strictly within the training partition defined in Chapter 5 (Section 5.3), using the group-level, class-aware cross-validation folds defined in Section 5.4. No candidate model, at any stage of training or tuning, is permitted access to the validation or test partitions, consistent with the partition-boundary rule established in Section 5.8. Any class-imbalance mitigation technique applied during training is fitted exclusively within the training fold in use at that point, per the constraint established in Section 5.5; validation and test folds retain the dataset's genuine, severe class imbalance throughout.

### 6.4.2 Training workflow

The conceptual training workflow proceeds through the following logical stages for each candidate model and each feature subset under consideration:

```mermaid
flowchart TB
    A["Training partition<br/>(Ch.5 §5.3)"] --> B["Group-level, class-aware<br/>CV folds (Ch.5 §5.4)"]
    B --> C["Within each fold:<br/>fit class-imbalance<br/>mitigation on training<br/>portion only"]
    C --> D["Within each fold:<br/>fit scaling parameters<br/>on training portion only<br/>(Ch.4 §4.3.7)"]
    D --> E["Train candidate model<br/>on prepared training<br/>portion of the fold"]
    E --> F["Evaluate on held-out<br/>portion of the fold using<br/>conventional metrics<br/>(§6.7)"]
    F --> G["Aggregate fold-level<br/>metric distributions<br/>(Ch.5 §5.7)"]
    G --> H["Model-selection decision<br/>(§6.6)"]
```

*Figure 6.1 — Conceptual per-fold training and evaluation workflow. No specific fold count, resampling ratio, or software mechanism is implied; the diagram represents the logical ordering of operations required to remain consistent with the leakage-aware protocol fixed in Chapter 5.*

Two properties of this workflow merit explicit emphasis, since each corresponds to a leakage risk documented earlier in the dissertation. First, class-imbalance mitigation and feature scaling are refitted independently within each cross-validation fold, rather than fitted once on the full training partition and reused across folds; this prevents information from any fold's held-out portion from influencing the mitigation or scaling parameters applied to that same fold, a subtler instance of the leakage principle established in Section 5.5. Second, the aggregation step (Figure 6.1, node G) produces a *distribution* of metric values across folds for each candidate model, not a single point estimate, directly implementing the statistical-comparison requirement fixed in Section 5.7.

### 6.4.3 Treatment of class imbalance during training

Consistent with Section 5.5, this chapter does not select a specific resampling technique (for example, a particular SMOTE variant) or a specific class-weighting scheme; that choice is reserved as an implementation-level decision for the results chapter. What is established here is the requirement that whichever technique is selected be evaluated as one of the dimensions of the Stage D comparison — analogous to the treatment of feature-selection method as a comparison dimension in Section 6.3.3 — rather than fixed a priori. This follows from the literature review's observation (Section 2.7) that the interaction between class-imbalance correction and dataset-quality correction is itself an open methodological question; treating the imbalance-mitigation choice as a benchmarked dimension, rather than an assumed default, extends the project's general benchmarking philosophy (Section 3.5.1) to this decision as well.

---

## 6.5 Stage D: Hyperparameter Tuning Approach

### 6.5.1 Search strategy at the conceptual level

Hyperparameter tuning for each candidate model is conducted exclusively within the group-level, class-aware cross-validation structure defined in Section 5.4, using the training partition only. This chapter does not fix the specific search strategy (for example, exhaustive grid search versus randomised search over a defined distribution) or the specific hyperparameters and their candidate ranges for any model; these are implementation-level decisions reserved for the results chapter, consistent with the scope boundary maintained throughout Chapters 4 and 5. What is fixed here, as a design requirement rather than an implementation choice, is the tuning *objective*.

### 6.5.2 Tuning objective

Hyperparameter selection is guided by a validation-fold metric chosen specifically to remain informative under severe class imbalance, rather than by accuracy. Section 2.5.1 of the literature review documents that accuracy on CICIDS2017 can remain above 99% while a model fails completely on individual minority classes, and Section 2.3.1 documents that weighted F1-scores of 0.99 were observed to remain unchanged across dataset variants whose per-class Heartbleed and Web-Attack detection differed dramatically. Selecting hyperparameters by maximising accuracy would therefore risk favouring configurations that optimise majority-class performance at the expense of the minority classes this project's severity-aware framework (Section 6.8) is specifically designed to surface. Consequently, hyperparameter tuning in this project is guided by macro-averaged and imbalance-robust metrics — specifically macro-F1 and the Matthews Correlation Coefficient (MCC), both introduced formally in Section 6.7 — evaluated as distributions across the cross-validation folds, rather than by accuracy or by a single held-out figure.

### 6.5.3 Avoiding validation-set overfitting

Because hyperparameter tuning necessarily involves repeated evaluation against the same validation folds, a risk exists that hyperparameter configurations become implicitly overfit to the idiosyncrasies of those specific folds, particularly given the very small number of examples available for the rarest classes (Section 3.3 of the dataset characterisation report). Two safeguards are adopted at the design level to mitigate this risk. First, the final model-selection decision (Section 6.6) is based on cross-validated metric *distributions* rather than the single best-performing fold, consistent with Section 5.7's requirement that variability, not only central tendency, inform comparative claims. Second, the test partition defined in Chapter 5 remains entirely unconsulted throughout the tuning process, per the partition-boundary rule of Section 5.8, so that any residual overfitting to the training-partition folds is exposed, rather than concealed, by the single final evaluation against the untouched test partition reserved for the results chapter.

---

## 6.6 Early Stopping and Model-Selection Principles

### 6.6.1 Early stopping

For the tree-based ensemble candidate (Random Forest), the primary regularisation mechanism is structural — bootstrap aggregation and feature subsampling across trees — rather than iterative early stopping in the sense applicable to gradient-based or boosted models. Nonetheless, where a candidate model's training procedure is iterative in a way that admits monitoring against a held-out validation fold (for example, if a boosted-tree variant is introduced during implementation as an additional point of comparison, or if the regularised linear baseline in Section 6.3.2 is fitted via an iterative solver), the same principle applies: training is halted with reference to performance on the validation fold rather than the training fold, using the same imbalance-robust metric established in Section 6.5.2, so that the stopping criterion is not itself vulnerable to the accuracy-masking effect documented in Section 6.5.2. This chapter establishes the *principle* that any iterative training procedure adopted during implementation must incorporate validation-fold monitoring rather than a fixed iteration count chosen independently of validation performance; the specific stopping criterion and patience parameter, where applicable, are implementation-level details reserved for the results chapter.

### 6.6.2 Model-selection principles

Consistent with Section 5.7, the final selection among candidate models (and, where applicable, among candidate feature subsets and imbalance-mitigation techniques) is governed by the following principles, applied without exception:

1. **Distributional comparison.** Candidate models are compared using the distribution of the imbalance-robust tuning metric (Section 6.5.2) across cross-validation folds, not a single point estimate.
2. **Reported variability.** The spread of fold-level performance is reported alongside the central estimate for every candidate, so that an apparent difference in mean performance can be assessed against fold-to-fold variation.
3. **Formal significance testing for headline claims.** Any claim that one candidate model outperforms another is supported by an appropriate statistical test for paired, fold-level performance estimates, per the requirement fixed in Section 5.7.
4. **Multi-metric agreement.** Because no single metric is treated as sufficient in this project (Section 6.7), model selection additionally requires that a candidate's advantage, where claimed, be consistent across more than one of the conventional metrics defined below — and, ultimately, be interpreted jointly with the severity-aware framework of Section 6.8 — rather than resting on a single favourable statistic.
5. **Single, final test-partition evaluation.** Once a model (and its associated feature subset and imbalance-mitigation technique) is selected on the basis of principles 1–4, it is evaluated exactly once against the test partition reserved under Section 5.8, and that evaluation is not used to revisit or revise the selection.

---

## 6.7 Stage D: Conventional Evaluation Framework

### 6.7.1 Rationale for a multi-metric framework

Section 2.10 and Section 2.12 of the literature review document that the reviewed CICIDS2017 literature relies overwhelmingly on aggregate accuracy or weighted F1, both of which are dominated by the 80.30% benign majority class (Section 3.3 of the dataset characterisation report) and both of which have been shown, empirically, to remain stable even as detection of high-severity minority classes such as Heartbleed and Infiltration varies dramatically across dataset corrections (Section 2.3.1). Consistent with the Decision Layer design fixed in Section 3.4 — which explicitly separates conventional and severity-aware metric streams rather than collapsing evaluation into a single scalar — this project adopts a multi-metric conventional evaluation framework as a precondition for the severity-aware framework introduced in Section 6.8, rather than treating either as a substitute for the other.

### 6.7.2 Metrics adopted

Table 6.2 defines each conventional metric adopted, together with its role and its documented limitation on this dataset specifically.

**Table 6.2 — Conventional evaluation metrics and their role in this project**

| Metric | Definition (conceptual) | Role in this project | Documented limitation on CICIDS2017 |
|---|---|---|---|
| Accuracy | Proportion of correctly classified instances across all classes | Reported for comparability with the reviewed literature only | Dominated by the benign majority class; can exceed 99% while individual minority classes are undetected entirely (Section 2.5.1) |
| Precision (per class and macro-averaged) | Proportion of instances predicted as a given class that are correctly so | Quantifies false-alarm behaviour, relevant to operational deployment cost | Macro-averaging is required to avoid the same majority-class dominance as accuracy; per-class values remain essential given extreme imbalance |
| Recall (per class and macro-averaged) | Proportion of actual instances of a given class correctly identified | Primary indicator of detection capability, particularly for rare, high-severity classes | A single aggregate recall figure conceals complete detection failure on individual classes, as documented throughout Section 2.3 |
| Macro-F1 | Unweighted mean of per-class F1-scores | Treats every class, including the rarest, with equal weight in the aggregate figure, directly counteracting the majority-class dominance of accuracy and weighted F1 | Still an aggregate figure; must be reported alongside, not instead of, per-class breakdowns |
| Matthews Correlation Coefficient (MCC) | A single correlation-based summary statistic computed from the full confusion matrix, incorporating true and false positives and negatives across all classes | Adopted specifically because prior work on this dataset (Arta et al., 2025, discussed in Section 2.8) shows MCC to be substantially more sensitive to error-distribution shifts than accuracy, making it a more discriminating tuning and comparison metric under severe imbalance | Less immediately interpretable than accuracy or F1 to a non-specialist reader; reported alongside more familiar metrics for this reason |
| ROC-AUC (one-vs-rest, per class) | Area under the receiver operating characteristic curve, summarising the trade-off between true- and false-positive rates across classification thresholds | Provides a threshold-independent view of separability for each class, complementing the fixed-threshold metrics above | For extreme minority classes (e.g., Heartbleed, Infiltration), a small absolute number of positive instances means the ROC-AUC estimate itself carries wide uncertainty and must be interpreted with this sample-size caveat in mind |
| Confusion matrix (full multi-class) | Complete cross-tabulation of predicted versus actual class | The most granular conventional artefact produced by this project's evaluation; the basis from which several other metrics above are derived, and the direct input to the severity-aware framework in Section 6.8 | Not itself a scalar summary; must be interpreted alongside the aggregate metrics above rather than in isolation |
| Per-class performance breakdown | Precision, recall, and F1 reported individually for each of the fourteen attack classes and the benign class | The primary safeguard, established in direct response to the accuracy-masking effect documented throughout Chapter 2, against reporting an aggregate figure that conceals minority-class failure | Statistical reliability of per-class estimates is inherently limited for the rarest classes (as few as 11–36 samples in the full dataset; correspondingly fewer in any single test partition), a limitation that is stated explicitly rather than concealed |

### 6.7.3 Reporting convention

Consistent with the statistical-comparison methodology fixed in Section 5.7, every metric in Table 6.2 is reported, in the results chapter, as a distribution across cross-validation folds during the model-selection phase, and as a single, confusion-matrix-derived figure — accompanied by the full confusion matrix itself — for the one final evaluation against the test partition. No metric in this framework is reported as a standalone headline figure without its corresponding per-class breakdown and, for the primary comparative claims, its corresponding measure of variability, per the requirement established in Section 5.7.

---

## 6.8 Stage E: Severity-Aware Evaluation Framework

### 6.8.1 Motivation

Section 2.9 of the literature review and Section 7 of the research-landscape survey identify a gap common to essentially the entire reviewed CICIDS2017 literature: aggregate metrics — including macro-F1, which this project adopts specifically to counteract majority-class dominance (Section 6.7.2) — nonetheless treat every misclassification as equally costly, regardless of the operational consequence of the underlying attack type. A model that scores well on macro-F1 while systematically failing to detect Infiltration or Heartbleed — both attacks associated with severe, high-impact compromise (unauthorised internal access and cryptographic key exposure, respectively) — provides a materially misleading impression of operational readiness relative to a model that instead fails predominantly on PortScan, a comparatively low-impact reconnaissance activity. RO4, established in Section 3.2, commits this project to addressing this gap directly, and Stage E — developed in this section — is the pipeline component through which that commitment is discharged.

### 6.8.2 Design principle: a second, parallel metric stream

Consistent with the Decision Layer architecture fixed in Section 3.4, the severity-aware framework is designed as a second, parallel interpretation of the same underlying confusion matrix produced by Stage D (Section 6.7.2), rather than as a replacement for the conventional metrics defined there. This design choice is deliberate: collapsing severity-weighting directly into a single revised accuracy or F1 figure would risk reproducing, in a new form, exactly the masking effect this project set out to expose in Section 2.3.1 — namely, a single scalar figure that can remain stable while the underlying error distribution shifts in operationally important ways. By retaining both streams side by side, any apparent tension between a model's conventional and severity-weighted performance is made visible to the reader, rather than resolved silently into one number.

```mermaid
flowchart LR
    CM["Confusion matrix<br/>(Stage D output, §6.7.2)"] --> S1["Conventional metrics<br/>stream (§6.7)<br/>Accuracy, Precision,<br/>Recall, Macro-F1, MCC,<br/>ROC-AUC, per-class"]
    CM --> S2["Severity-aware<br/>stream (§6.8)<br/>Severity-weighted recall,<br/>misclassification cost"]
    S1 --> INT["Joint interpretation<br/>(results &amp; discussion<br/>chapter)"]
    S2 --> INT
```

*Figure 6.2 — Dual-stream interpretation of a single confusion matrix, operationalising the Decision Layer design fixed in Chapter 3 (Section 3.4).*

### 6.8.3 Severity classification of attack types

The severity-aware framework requires that each of the fourteen attack classes catalogued in the dataset characterisation report (Section 3.2 and Section 8 of that document) be assigned a severity tier reflecting its operational impact if undetected, independent of its statistical prevalence in the dataset. This assignment is made on conceptual, literature-grounded grounds — drawing on the attack-family descriptions in Sharafaldin et al. (2018) and standard network-security impact reasoning — rather than derived empirically from the dataset itself, since severity is a property of the attack's real-world consequence and must not be allowed to depend on how frequently, or how well, that attack happens to be represented or detected in this particular benchmark.

The organising principle underlying the tier assignments is the degree of direct impact on the confidentiality, integrity, or availability of the target organisation's assets if the attack succeeds and goes undetected — a framing consistent with the widely adopted CIA triad that underpins standard risk-assessment practice (e.g., ISO/IEC 27005). Under this principle, attacks that directly compromise confidentiality or integrity — enabling data exfiltration or cryptographic key exposure — are assigned the highest severity, because an undetected success entails immediate, potentially irreversible organisational harm. Attacks whose primary impact is sustained loss of availability, or loss of host control to an external actor, are assigned high severity. Attacks that compromise a single authentication boundary or exploit an application-layer vulnerability are assigned moderate severity, on the grounds that they represent a necessary precursor to further compromise rather than the end objective itself, and their operational impact is typically bounded to a single service or credential scope. Reconnaissance activity, which gathers information but does not itself alter or access protected assets, is assigned low severity. This mapping from the CIA dimensions to the four severity tiers is summarised in Table 6.3.

**Table 6.3 — Conceptual severity taxonomy for CICIDS2017 attack classes**

| Severity tier | Rationale | Attack classes |
|---|---|---|
| Critical | Direct exploitation of a system vulnerability or unauthorised internal access, with potential for data exfiltration or full compromise | Heartbleed, Infiltration |
| High | Sustained denial of legitimate service, or compromise of an internal host into an attacker-controlled botnet | DoS Hulk, DoS GoldenEye, DoS slowloris, DoS Slowhttptest, DDoS, Bot |
| Moderate | Compromise of authentication credentials or application-layer web vulnerabilities, typically a precursor to further compromise rather than the end objective itself | FTP-Patator, SSH-Patator, Web Attack – Brute Force, Web Attack – XSS, Web Attack – Sql Injection |
| Low | Reconnaissance activity that, in isolation, does not itself constitute a successful compromise | PortScan |
| Reference | Legitimate traffic; not an attack class, but the class against which all others are contrasted | BENIGN |

This taxonomy is presented here as the conceptual basis for the severity-weighting scheme described below; it is treated, consistent with the project's general practice of documenting rather than concealing methodological boundaries (Section 4.2.3), as a defensible but contestable analytical choice rather than an objective ground truth. The results chapter is required to state this taxonomy explicitly wherever severity-weighted figures are reported, and any sensitivity of the project's conclusions to plausible alternative tier assignments is a matter properly addressed through discussion in that later chapter, not resolved definitively here.

### 6.8.4 Severity-weighted metric construction

Two complementary constructs are adopted to operationalise the taxonomy in Table 6.3, without fixing their precise numerical parameterisation, which is reserved for the results chapter.

**Severity-weighted recall.** For each severity tier, recall is computed across the constituent classes in that tier, in addition to the per-class recall figures already required under Section 6.7.2. This directly exposes whether detection failures are concentrated in the Critical or High tiers — the outcome of greatest operational concern — independently of how those failures affect an aggregate, prevalence-weighted statistic. Because the Critical tier in Table 6.3 comprises the two rarest classes in the dataset (Heartbleed and Infiltration, with 11 and 36 total samples respectively; Section 3.3 of the dataset characterisation report), this project treats tier-level recall as a more statistically stable — and arguably more decision-relevant — quantity than the corresponding single-class recall figures, while still reporting the latter for full transparency.

**Misclassification cost matrix.** The second severity-aware construct is a cost matrix that assigns a relative cost to each possible confusion-matrix outcome, producing a single scalar figure — total misclassification cost — that can be compared across candidate models alongside the conventional metrics defined in Section 6.7.

**Choice of matrix granularity.** A design choice arises as to whether the cost matrix should be defined at the level of individual classes (a 15×15 matrix, one cell per class pair) or at the level of the severity tiers established in Table 6.3 (a 5×5 matrix, one cell per tier pair). This project adopts the **tier-level (5×5) structure** for three reasons. First, the severity taxonomy itself is defined at the tier level: individual classes are grouped into tiers precisely because they share the same CIA-impact profile (Section 6.8.3), so there is no conceptual basis within this framework for assigning a different cost to, say, misclassifying Heartbleed as Benign versus misclassifying Infiltration as Benign — both represent a missed Critical-tier attack and carry the same operational consequence. Second, a 15×15 matrix would require the specification and justification of up to 210 distinct off-diagonal cost values, which would be disproportionate to the interpretive — rather than prescriptive — purpose of this framework (Section 6.8.5) and would introduce a degree of apparent precision that the underlying severity taxonomy, acknowledged as a contestable analytical choice rather than objective ground truth (Section 6.8.3), cannot support. Third, the tier-level granularity is consistent with the severity-weighted recall construct defined above, which already aggregates detection performance at the tier level rather than treating individual classes within a tier as distinct severity categories.

**Class-to-tier mapping and cost derivation.** Although the cost matrix is defined at the tier level (5×5), the underlying confusion matrix from which costs are derived remains the full 15×15 class-level confusion matrix produced by Stage D (Section 6.7.2, Table 6.2). The two structures are connected through the class-to-tier mapping established in Table 6.3, which assigns each of the fifteen class labels (fourteen attack classes plus Benign) to exactly one of the five severity tiers (Critical, High, Moderate, Low, Reference). Each cell (*i*, *j*) in the 15×15 confusion matrix — representing the count of instances whose true class is *i* and whose predicted class is *j* — inherits its cost from the corresponding cell (*τ*(*i*), *τ*(*j*)) in the 5×5 tier-level cost matrix, where *τ* denotes the class-to-tier mapping function defined by Table 6.3. The total misclassification cost is then the sum, across all cells of the 15×15 confusion matrix, of the product of each cell's count and its inherited tier-pair cost. Formally, if *C* denotes the 15×15 confusion matrix and *W* denotes the 5×5 tier-level cost matrix, the total misclassification cost is:

*Total Cost = Σᵢ Σⱼ C(i, j) × W(τ(i), τ(j))*

where the summation runs over all fifteen classes in both dimensions. This formulation preserves the full class-level resolution of the confusion matrix for conventional reporting (Section 6.7) while deriving the severity-weighted cost figure exclusively from the five tier-level distinctions that the taxonomy is designed to capture. The 15×15 confusion matrix is neither collapsed nor replaced; it remains a mandatory reporting artefact under Section 6.7.2, and the cost figure is an additional, severity-aware interpretation layered on top of it.

**Structural principles governing cost assignments.** Three principles govern the relative ordering of cost values within the 5×5 tier-level matrix, establishing its qualitative structure without fixing specific numerical weights:

1. **False negatives are costlier than false positives.** Misclassifying any attack as Benign (Reference) — a false negative in which the attack goes entirely unaddressed — is assigned a higher cost than misclassifying Benign traffic as any attack tier — a false positive whose operational consequence is an avoidable investigative burden rather than an undetected compromise.
2. **Cost scales mainly with the severity tier of the true class.** The operational consequence of a missed attack is determined by what was *missed*, not by what was falsely triggered. Misclassifying an Infiltration flow (Critical tier) as Benign carries the highest cost, because no alert is raised at all. Misclassifying it as PortScan (Low tier) carries a lower but still high cost (16 against 24 in the implemented matrix), because an alert exists but its priority is wrong. Conversely, misclassifying a PortScan flow (Low tier) as Benign carries a lower cost than missing a Critical-tier attack, regardless of how each is predicted.
3. **Confusion within a tier is the lowest-cost error among misclassifications.** When a flow is misclassified but the predicted class falls within the *same* severity tier as the true class — for example, DoS Hulk (High) predicted as DoS GoldenEye (High) — the operational response (investigate a High-tier denial-of-service event) is materially similar regardless of the specific sub-type, so the cost is lower than that of a cross-tier misclassification.

Correct classifications (the diagonal of the confusion matrix) carry zero cost, since *W*(*τ*(*i*), *τ*(*i*)) = 0 for same-tier correct predictions, and by construction the diagonal represents correct rather than erroneous classification.

This asymmetric cost structure follows directly from standard risk-based reasoning in network-security operations (echoed conceptually by Chetouane, 2024, in the SDN-specific risk-based IDS design reviewed in Section 2.9) and produces a single, severity-weighted cost figure that can be compared across candidate models as a complement to, not a replacement for, the macro-F1 and MCC figures already established in Section 6.7. Consistent with the scope of this chapter, the precise numerical weights populating the 5×5 tier-level cost matrix *W* are an implementation-level parameter to be fixed, justified, and reported explicitly in the results chapter, together with a discussion of the sensitivity of any conclusions to reasonable variation in those weights.

### 6.8.5 Boundary conditions

Two boundary conditions are established here to prevent the severity-aware framework from being misapplied in later chapters. First, the severity-weighted cost figure is computed *only* from the single, final test-partition confusion matrix (Section 6.6.2, principle 5), consistent with the same partition-boundary discipline applied to conventional metrics throughout this project; it is not used as a tuning or model-selection objective during the cross-validated hyperparameter search described in Section 6.5, since doing so would risk implicitly optimising the reported severity outcome against the same data used to construct it, reintroducing a leakage-adjacent concern analogous to those addressed in Chapter 5. Second, the severity-aware framework is explicitly not designed to produce a single replacement classification threshold or decision rule for operational deployment; consistent with the scope boundaries fixed in Section 3.5.3 (which exclude real-time or streaming deployment evaluation), the framework's purpose in this project is *interpretive* — to make severity-differentiated performance visible to the reader — rather than *prescriptive* of an operational decision policy.

---

## 6.9 Interaction Between Stage D and Stage E

Stage D and Stage E are designed as sequential but tightly coupled components of the Decision Layer (Section 3.4): Stage D produces the single, final confusion matrix and its associated conventional metrics for the selected model, evaluated once against the untouched test partition (Section 6.6.2); Stage E consumes that same confusion matrix to produce the severity-weighted recall and cost figures described in Section 6.8.4. No additional model training, tuning, or feature-selection activity occurs between these two stages — Stage E is strictly an alternative *interpretation* of an evaluation artefact already produced by Stage D, not an independent modelling exercise. This coupling is intentional: it guarantees that the conventional and severity-aware conclusions reported in the next chapter describe the same underlying model behaviour viewed through two complementary lenses, rather than results obtained from two different evaluation runs that could, in principle, diverge for reasons unrelated to genuine model behaviour.

---

## 6.10 Chapter Summary

This chapter has addressed Stage D and Stage E of the research pipeline defined in Chapter 3. For Stage D, it has justified a candidate model set comprising a Decision Tree (interpretable baseline), a Random Forest (primary robustness baseline, selected specifically for its documented resilience under leakage-aware evaluation), and a regularised linear classifier (lower-bound sanity check), while explicitly excluding deep sequential and reinforcement-learning architectures on grounds already established in Chapters 2 and 3. It has described a conceptual training workflow that refits scaling and imbalance-mitigation parameters within each cross-validation fold; a hyperparameter-tuning approach guided by imbalance-robust metrics (macro-F1, MCC) rather than accuracy; principles governing early stopping and final model selection, grounded in distributional, variability-aware, and formally tested comparison; and a conventional evaluation framework comprising accuracy, precision, recall, macro-F1, MCC, ROC-AUC, full confusion matrices, and mandatory per-class breakdowns, each justified against a specific, documented limitation of aggregate metrics on this dataset. For Stage E, it has introduced a severity taxonomy classifying each attack class into Critical, High, Moderate, or Low operational-impact tiers on conceptual, literature-grounded rather than dataset-derived grounds, and has defined two complementary severity-weighted constructs — tier-level recall and a misclassification cost matrix — designed to run as a second, parallel interpretation of the same confusion matrix produced by Stage D, rather than as a replacement for conventional metrics. Consistent with the scope established across Chapters 3–5, no software tooling, hyperparameter values, cost-matrix weights, or experimental results have been fixed in this chapter; these are reserved for the chapter that executes the design specified here.

---

## Handoff Summary (One Page)

**Purpose.** This summary briefs the next artefact — *Results, Discussion, and Conclusions* — without requiring re-derivation of the reasoning presented in this chapter.

**What has been established:**

1. **Candidate model set (Stage D).** Three models are justified for comparison: a Decision Tree (interpretable baseline), a Random Forest (primary robustness baseline, selected for documented resilience under leakage-aware evaluation), and a regularised linear classifier (lower-bound baseline). Deep sequential and reinforcement-learning models are explicitly excluded per the scope boundaries fixed in Chapter 3. The next artefact must train, tune, and compare exactly these candidates (or explicitly justify any deviation) under the protocol fixed in Chapter 5.

2. **Feature-subset and imbalance-technique treatment.** Model comparison must be conducted, at minimum, across the feature subset(s) resolved by the Stage B benchmark (Chapter 4/5) and must treat the choice of class-imbalance mitigation technique as a benchmarked dimension rather than a fixed default, consistent with Section 6.4.3.

3. **Training and tuning must remain leakage-aware.** All scaling and imbalance-mitigation fitting must occur within, and be refit for, each cross-validation fold individually (Section 6.4.2, Figure 6.1). Hyperparameter tuning must be guided by macro-F1 and/or MCC rather than accuracy (Section 6.5.2), and must never consult the test partition (Section 6.5.3).

4. **Model-selection principles are fixed, not negotiable.** Final model choice must rest on cross-validated metric distributions, reported variability, formal statistical testing for headline claims, and multi-metric agreement (Section 6.6.2). Exactly one final evaluation against the untouched test partition is permitted per selected configuration.

5. **Conventional evaluation framework is fully specified.** Accuracy, precision, recall, macro-F1, MCC, one-vs-rest ROC-AUC, the full confusion matrix, and mandatory per-class breakdowns (Table 6.2) constitute the required conventional reporting set for the next artefact. No single metric may be reported as a standalone headline figure without accompanying per-class detail and, for primary comparative claims, a variability/significance statement.

6. **Severity-aware framework is fully specified (Stage E).** A four-tier severity taxonomy (Critical: Heartbleed, Infiltration; High: DoS-family and Bot; Moderate: Patator and Web Attack classes; Low: PortScan) has been defined conceptually (Table 6.3) and must be stated explicitly wherever severity-weighted results are reported. Tier-level recall and a misclassification cost matrix (Section 6.8.4) must be computed exclusively from the single, final test-partition confusion matrix produced under point 4 above — never used as a tuning objective. The next artefact must select, justify, and report the specific numerical weights of the cost matrix, and must discuss the sensitivity of its conclusions to reasonable variation in those weights and in the tier assignments themselves.

7. **Stage D and Stage E are sequentially coupled, not independent.** Severity-aware figures must be derived from the same confusion matrix as the conventional Stage D results for the selected model; no separate evaluation run may be used to produce Stage E figures (Section 6.9).

8. **Explicit non-scope carried forward.** This chapter has not specified software tooling, specific hyperparameter values or search ranges, resampling ratios, cost-matrix weights, early-stopping patience values, or any experimental result. These belong to the next artefact and must not be retroactively attributed to this chapter's design.

**Constraint for the next artefact:** The results chapter must implement the model-development, tuning, model-selection, conventional-evaluation, and severity-aware evaluation design specified here without renegotiating it; must report concrete parameter choices, the resolved Stage B feature-selection outcome as governed by Chapter 5, and all required metrics with their variability and significance statements; and must present the interpreted findings against the six research objectives (RO1–RO5, restated in Chapter 3) as the basis for the dissertation's concluding discussion.
