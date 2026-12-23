# Chapter 5: Evaluation Protocol and Experimental Design

## 5.1 Introduction

Chapter 3 established a five-stage research pipeline in which dataset integrity (RO1), principled feature selection (RO2), leakage-aware evaluation (RO3), and severity-aware decision-making (RO4) are treated as jointly necessary, mutually reinforcing components of a single methodological contribution. Chapter 4 addressed Stage A and Stage B: it justified a hybrid, transparently documented structural-remediation strategy for the supplied CICIDS2017 archive, and it justified a benchmarked comparison of a filter-based (Information Gain) and a wrapper-based (Genetic Algorithm) feature-selection method on the resulting corrected feature set. Neither stage, by design, specified how the resulting data would be partitioned for evaluation; that question was explicitly deferred to the present chapter.

This chapter addresses **Stage C — Evaluation Protocol Design**, corresponding directly to **RO3** as stated in Section 3.2: to design and apply an evaluation protocol that avoids the row-level random-split leakage identified as pervasive throughout the reviewed literature, so that reported performance reflects generalisation to unseen network activity rather than memorisation of near-duplicate flows or artificially separated network conversations. Consistent with the separation of concerns established in Chapter 3 and maintained in Chapter 4, this chapter is restricted to the *design* and *justification* of the evaluation protocol at a conceptual level. It does not specify software tooling, library-level implementation, model architectures, hyperparameters, or experimental results — these are reserved for Chapter 6 (Model Development and Results) and Chapter 7 (Severity-Aware Evaluation and Discussion). The purpose of this chapter is to establish *how* any model evaluated in later chapters will be trained, validated, and tested, and to justify why that protocol is defensible given the specific confounds documented for CICIDS2017 in Chapter 2 and corroborated by the project's own dataset characterisation.

The chapter proceeds as follows. Section 5.2 establishes the case against conventional random and stratified splitting on CICIDS2017, addressing in turn the effect of duplicate flows, conversation-level leakage, and day-of-capture confounding. Section 5.3 sets out the proposed data-partitioning strategy and the principles underlying it. Section 5.4 describes the cross-validation approach adopted for model selection and feature-selection benchmarking. Section 5.5 addresses how class imbalance is to be handled within — rather than in place of — the leakage-aware protocol. Section 5.6 sets out reproducibility measures. Section 5.7 describes the statistical comparison methodology to be used when interpreting results in later chapters. Section 5.8 explains how this protocol governs the validation of the Stage B feature-selection benchmark established in Chapter 4. The chapter closes with a handoff summary for Chapter 6.

---

## 5.2 Limitations of Conventional Split Strategies on CICIDS2017

### 5.2.1 Random row-level splitting and duplicate-flow leakage

The comparative summary presented in Section 2.10 (Table 2.2) shows that every classification study reviewed in Chapter 2 evaluated its models using either an unspecified split, a random split, or a stratified-random split applied at the level of individual rows. A row-level random split assumes, implicitly, that each row constitutes an independent observation whose assignment to the training or test partition carries no information about any other row. This assumption does not hold for the archive characterised in the project's dataset characterisation work: approximately 9.06% of rows are exact duplicates of another row within the same daily file, and a further 1.83% of rows are exact duplicates of a row appearing in a *different* daily file, for a combined 10.89% of the entire dataset. Under a naive random split, a duplicate pair has a substantial probability of being separated across the training and test partitions, allowing a model to "detect" the test-partition copy simply by having memorised its identical counterpart during training. This inflates apparent generalisation performance without the model having learned anything about unseen network activity, and the effect is not uniform across classes: duplication rates vary by file and, by extension, by the attack label confined to that file (Section 3.2 and Section 5.4 of the dataset characterisation report).

### 5.2.2 Stratified splitting does not resolve the underlying problem

Stratified random splitting — used, for example, by Kurniabudi et al. (2020) and Cetin (2022) — preserves the class-proportion structure of the dataset across partitions but performs the same row-level, independence-assuming allocation as an unstratified random split. Because duplication is a property of the *rows themselves* rather than of the class-proportion structure, stratification neither detects nor prevents a duplicated row from being split across training and test sets; it only ensures that both partitions contain a representative share of each class among whichever rows happen to be allocated to them. Stratified splitting is therefore a necessary but insufficient control: it addresses the sampling-representativeness problem but leaves the duplicate-leakage problem, and the conversation-level and day-of-capture confounds discussed below, entirely unaddressed.

### 5.2.3 Conversation-level leakage beyond exact duplication

A further, distinct source of leakage arises even among rows that are not exact duplicates. CICIDS2017's flow-feature files do not retain source/destination IP address or flow-identifier fields (Section 6.7 and Section 9 of the dataset characterisation report), so individual flows cannot be traced back to a specific network conversation directly from the supplied CSVs. However, the research-landscape survey (Section 8) reports that a rigorous, leakage-free evaluation benchmark constructed on this dataset — using a group-by-five-tuple partitioning strategy to keep all flows belonging to one network conversation on a single side of the split — found that the effect depends on the model. The Random Forest barely changed (macro-F1 0.769 under the random split, 0.778 under the grouped split), three recurrent and convolutional models fell by 0.02 to 0.03, and recall on some rare classes fell sharply. The large drop of the CNN–Transformer was traced mainly to how short sequences were padded, not to conversation leakage (Moczkodan & Ragab, 2026, arXiv:2606.11098). The underlying concern is that flows originating from the same conversation, or from closely related conversations (for example, several flows generated by the same automated attack tool against the same target within a short time window), tend to share statistical regularities — similar packet-length distributions, similar inter-arrival timing, similar TCP window behaviour — that are specific to that conversation rather than representative of the attack *class* as a whole. A model exposed to some flows from a conversation during training and evaluated on other flows from the *same* conversation during testing can therefore achieve inflated performance by exploiting conversation-specific regularities rather than genuinely discriminating attack behaviour from benign behaviour. Exact duplication (Section 5.2.1) is the most extreme instance of this broader phenomenon, but the two are conceptually distinct: duplicate-row removal addresses identical rows, whereas conversation-aware grouping addresses *non-identical but related* rows that a naive deduplication step would not catch.

### 5.2.4 Day-of-capture confounding and the degeneracy of chronological splitting

A third confound, documented independently in the literature review (Section 2.2, Section 8) and the dataset characterisation report (Section 8, Section 11), arises from CICIDS2017's experimental design itself rather than from any downstream processing artefact. Each attack family was executed on a specific weekday, and the dataset characterisation confirms this empirically: all `DoS`-family labels and `Heartbleed` occur only in the Wednesday file, `PortScan` only in the Friday-Afternoon-PortScan file, and so forth (Section 3.1 and Section 8 of the dataset characterisation report). Attack type and capture day are therefore almost perfectly confounded. This has a specific and important consequence for split design: a naive chronological (time-ordered) split — for example, training on the earlier days of the capture week and testing on the later days — would place entire attack classes exclusively in one partition. The research-landscape survey (Section 8) explicitly characterises this approach as "degenerate" on CICIDS2017, since a model trained under such a split would never observe most attack labels during training and would collapse to near-majority-class prediction on the held-out partition. Chronological splitting, despite superficially resembling a more realistic deployment scenario than a random split, is therefore *not* a viable substitute for a leakage-aware protocol on this specific dataset; the day-of-capture confound must instead be treated as a hazard to be actively controlled for, not a splitting axis to be adopted directly.

### 5.2.5 Summary comparison

Table 5.1 summarises the three identified failure modes and the design requirement each imposes on the evaluation protocol developed in Section 5.3.

**Table 5.1 — Sources of evaluation leakage on CICIDS2017 and their design implications**

| Source of leakage | Mechanism | Evidence | Design requirement |
|---|---|---|---|
| Duplicate-row leakage | Identical rows split across train/test | 9.06% within-file, 1.83% cross-file duplicate rows (dataset characterisation, §5.4) | Duplicate rows must be resolved prior to, and independently of, partition assignment |
| Conversation-level leakage | Non-identical but related flows (shared conversation/tool/target) split across train/test | Group-by-five-tuple evaluation shows a model-dependent effect: little change for Random Forest, larger losses on some rare classes (Moczkodan & Ragab, 2026) | Partitioning must group related flows rather than assign rows independently |
| Day-of-capture confounding | Attack label almost perfectly determined by capture day | Attack families each confined to one daily file (dataset characterisation, §3.1, §8) | Naive chronological splitting must be avoided; day-of-origin must remain visible to, and controlled by, the split design |

These three failure modes are related but not interchangeable, and no single conventional splitting strategy — random, stratified-random, or chronological — addresses all three simultaneously. This is the central evidentiary basis for the leakage-aware protocol proposed in the remainder of this chapter.

---

## 5.3 Proposed Data-Partitioning Strategy

### 5.3.1 Guiding principles

The partitioning strategy adopted in this project is governed by three principles, each derived directly from Section 5.2:

1. **Group-level, not row-level, assignment.** The unit of assignment to a partition must be a group of related flows — at minimum, a set of exact duplicates, and, where identifiable, a broader grouping approximating a network conversation — rather than an individual row. This directly addresses Section 5.2.1 and Section 5.2.3.
2. **Preservation of day-of-origin as a controlled, not eliminated, variable.** File-of-origin information, deliberately retained through the preprocessing pipeline described in Chapter 4 (Section 4.3.8) rather than discarded, is used to ensure that the partitioning strategy does not silently reproduce the degenerate chronological-split failure mode identified in Section 5.2.4, while still allowing every attack class to be represented in every partition where its underlying capture supports this.
3. **Stratification within groups, not instead of grouping.** Class-proportion stratification remains a desirable property of the resulting partitions — for the reasons the reviewed literature adopted it — but it is applied *after* group-level assignment, as a secondary balancing objective, rather than as the primary partitioning mechanism (Section 5.2.2).

### 5.3.2 Definition of a partitioning unit

Because the supplied archive does not retain IP addresses, flow identifiers, or timestamps (Section 6.7 of the dataset characterisation report), a literal five-tuple (source IP, destination IP, source port, destination port, protocol) conversation identifier cannot be reconstructed directly from the files as provided. The partitioning strategy therefore defines a **composite grouping key** constructed from the information that *is* available and preserved by the Stage A pipeline: the file-of-origin (day/session), the categorical label, and the full vector of remaining flow-level features (used to detect exact and near-exact duplicate flows, consistent with the duplicate-detection procedure already applied in the dataset characterisation work, Appendix A). Rows sharing this composite key are treated as members of the same group and are assigned to the same partition as a unit. Critically, this grouping key is constructed after the identity-preserving structural remediations described in Sections 4.3.2–4.3.5 (header normalisation, duplicate-column removal, label-text correction, and duplicate-row removal) but *before* any value-altering transformation (imputation of missing or infinite values, sentinel recoding, or feature scaling), so that the key reflects the original recorded flow values and is not influenced by remediation choices that are themselves fitted within partitions as required by Section 4.3.7 and Section 5.5. This is a deliberately conservative approximation of true conversation-level grouping: it is guaranteed to capture the exact-duplication leakage documented in Section 5.2.1, and it substantially reduces — though it cannot be guaranteed to eliminate entirely, given the absence of a true conversation identifier — the broader conversation-level leakage documented in Section 5.2.3. This limitation is stated explicitly here rather than deferred, consistent with the project's general practice of documenting rather than concealing the boundaries of its own methodology (Section 4.2.3).

### 5.3.3 Train, validation, and test allocation

The dataset is partitioned into three disjoint sets — training, validation, and test — at the group level defined in Section 5.3.2, subject to the following constraints:

- No group may be split across more than one partition.
- Allocation targets an approximate proportion of the dataset for each partition (training the largest share, with validation and test sets each sized to provide statistically meaningful per-class evaluation even for the rarest attack categories), while allowing the *realised* proportions to deviate from these targets where necessary to respect the group-integrity constraint above. The precise numerical proportions are an implementation-level parameter reserved for Chapter 6 and are not fixed in this conceptual design.
- Day-of-origin is monitored, but not used as the sole partitioning axis, as a safeguard against the class collapse described in Section 5.2.4: because most attack classes are confined to a single file, a strategy that assigned entire files to a single partition would reproduce the same degeneracy as a chronological split at the file level. The design therefore requires that, wherever a class's underlying flows permit it after group-level deduplication, representative groups from that class are available to more than one partition, rather than allowing file-of-origin to determine partition membership directly.
- Stratification by class label is applied as a secondary objective during group assignment, so that the validation and test partitions remain informative for per-class evaluation (including the severity-aware evaluation reserved for Chapter 7) without reintroducing row-level leakage.

Figure 5.1 summarises this partitioning logic conceptually.

```mermaid
flowchart TB
    A["Structurally remediated<br/>dataset (Stage A output,<br/>Ch.4 §4.3)"] --> B["Construct composite<br/>grouping key<br/>(file-of-origin + label +<br/>feature vector)"]
    B --> C["Identify groups<br/>(exact-duplicate /<br/>near-duplicate flow sets)"]
    C --> D["Assign groups to<br/>partitions as indivisible<br/>units"]
    D --> E["Apply class-stratification<br/>as secondary balancing<br/>objective"]
    D --> F["Monitor day-of-origin<br/>distribution to avoid<br/>class collapse (§5.2.4)"]
    E --> G["Training partition"]
    E --> H["Validation partition"]
    E --> I["Test partition"]
```

*Figure 5.1 — Conceptual group-level partitioning workflow. No specific proportions, algorithms, or software components are implied; the diagram represents the logical sequence of constraints described in Section 5.3.*

### 5.3.4 Relationship to duplicate-row resolution in Chapter 4

Section 4.3.4 of Chapter 4 treated duplicate-row resolution as a structural remediation step logically prior to, and separable from, the split-design work reserved for this chapter, on the grounds that duplicate-row removal reduces redundancy within the dataset as a whole, while split design additionally guards against leakage from *non-identical* but related flows. This chapter operationalises that distinction directly: the composite grouping key defined in Section 5.3.2 subsumes the exact-duplicate case already addressed structurally in Chapter 4, and extends the same group-integrity logic to the broader, non-identical conversation-level case that duplicate-row removal alone does not address. The two stages are therefore complementary rather than redundant — Chapter 4 removes exact duplication from the dataset as a whole; this chapter ensures that any residual near-duplicate or conversation-related structure among the remaining rows cannot cross a partition boundary.

---

## 5.4 Cross-Validation Approach

Model and feature-subset selection within the training partition require a validation procedure that supports repeated, stable comparison without reintroducing the leakage patterns identified in Section 5.2. Two considerations follow directly from this constraint.

First, any cross-validation procedure applied within the training partition must respect the same group-level assignment principle established in Section 5.3: folds must be constructed by assigning whole groups (as defined in Section 5.3.2) to a fold, rather than assigning individual rows independently, for exactly the same reasons that motivate group-level train/validation/test partitioning. A conventional k-fold procedure that shuffles rows independently across folds would reintroduce duplicate- and conversation-level leakage *within* the training partition, undermining any feature-selection or model-selection decision made on the basis of it, even if the outer train/validation/test boundary itself remained leakage-free.

Second, given the severe class imbalance documented in Section 3.3 of the dataset characterisation report — three classes with fewer than 40 total samples in the entire 2.83-million-row dataset — a cross-validation scheme must be chosen so that each fold retains at least some representation of every class wherever the number of available groups for that class permits it; a fold that happened to exclude the only available groups for a rare class such as Heartbleed or Web Attack – SQL Injection would render any performance estimate for that class from that fold uninformative. The cross-validation design therefore combines group-level fold assignment (to prevent leakage) with class-aware fold construction (to preserve rare-class representation across folds), consistent with the stratification-as-secondary-objective principle stated in Section 5.3.1. The specific number of folds, and the precise algorithmic mechanism used to reconcile group-level assignment with class-aware balancing, are implementation-level parameters properly reserved for Chapter 6; what is established here is the requirement that both properties — leakage-avoidance and rare-class visibility — must hold simultaneously, rather than treating them as competing objectives to be resolved ad hoc during implementation.

Cross-validation, so constrained, serves two distinct purposes in the pipeline established across Chapters 3–5: it supports the Stage B feature-selection benchmark (governed formally in Section 5.8 below), and it supports model selection and, where applicable, hyperparameter tuning during Stage D — the latter being a matter for Chapter 6 to develop, not this chapter to specify.

---

## 5.5 Class Imbalance Handling Within the Evaluation Protocol

Class-imbalance mitigation was identified in Section 2.7 of the literature review and Section 6 of the research-landscape survey as an established methodological concern in the CICIDS2017 literature, with resampling techniques such as SMOTE and Borderline-SMOTE reported to produce substantial macro-F1 gains when correctly confined to the training partition. This chapter does not select or specify a particular resampling technique — that choice is a Stage D, implementation-level decision reserved for Chapter 6 — but it does establish two protocol-level constraints that any such technique must satisfy in order to remain consistent with the leakage-aware design developed above.

First, any class-imbalance mitigation applied to the training data — whether resampling, class-weighting, or a cost-sensitive learning objective — must be fitted or applied strictly within the training partition produced by the procedure in Section 5.3, and, where cross-validation is used for model or feature selection (Section 5.4), strictly within the training fold of each cross-validation iteration. This mirrors the requirement already established in Chapter 4 (Section 4.3.7) for feature-scaling parameters, and follows from the same underlying principle: any statistic, synthetic sample, or weighting scheme derived from data that will subsequently be used for validation or testing constitutes a leakage pathway distinct from, but analogous to, the duplicate- and conversation-level leakage addressed in Section 5.2. Applying oversampling before partitioning, for example, would risk generating synthetic minority-class instances from real instances that are subsequently split across training and test partitions — reintroducing, via a different mechanism, precisely the problem the group-level partitioning strategy in Section 5.3 is designed to prevent.

Second, validation and test partitions are deliberately **not** rebalanced. Consistent with standard practice and with the evaluation philosophy underlying Stage E of the pipeline (severity-aware assessment, Chapter 7), the validation and test partitions must retain a class distribution that is representative of the dataset's genuine, severe imbalance, since the purpose of evaluation under this protocol is to measure how a model trained under a chosen imbalance-mitigation strategy performs against realistic — that is, imbalanced — operational conditions, rather than against an artificially rebalanced distribution that would misrepresent deployment reality. Any class-imbalance mitigation is therefore properly understood as a training-time intervention evaluated against an unmodified, imbalance-preserving validation and test regime, not as a transformation applied uniformly across the whole dataset.

---

## 5.6 Reproducibility Measures

Consistent with RO5 (integrated, reproducible pipeline), the evaluation protocol incorporates the following reproducibility measures, stated here at the level of principle rather than implementation:

- **Deterministic partitioning.** Group construction and partition assignment (Section 5.3) must be governed by a fixed, documented, and reported random seed or equivalent deterministic procedure, so that the same training, validation, and test partitions can be regenerated independently from the structurally remediated dataset produced in Chapter 4.
- **Partition manifest.** The specific groups (and their constituent rows) assigned to each partition must be recorded as an explicit artefact of Stage C, separate from any downstream modelling code, so that later chapters can verify — rather than merely assume — that no group crosses a partition boundary.
- **Documented deviation from target proportions.** Because the group-integrity constraint in Section 5.3.3 may cause realised partition proportions to deviate from target proportions, any such deviation must be reported quantitatively in the chapter that executes this design (Chapter 6), rather than silently accepted or corrected in a way that would violate the group-integrity principle.
- **Versioned dependency on Stage A and Stage B outputs.** Because the partitioning strategy operates on the structurally remediated dataset produced by Stage A, and because the cross-validation procedure described in Section 5.4 is used to validate the Stage B feature-selection benchmark, any change to the Stage A remediation procedure or the Stage B feature-selection design in a later revision of this project requires the partitioning and cross-validation procedures described here to be re-applied, not assumed to remain valid.
- **Separation of protocol design from protocol execution.** As with Chapters 3 and 4, this chapter records only the design and its justification; the specific software mechanisms used to enforce determinism (seed values, library versions, execution environment) are recorded at the point of execution in Chapter 6, so that this design document remains stable and auditable independently of implementation churn.

---

## 5.7 Statistical Comparison Methodology

The research design established in Chapter 3 (Section 3.5.1) characterises this project as a methodological benchmarking study in which each stage constitutes an internal comparison — of dataset remediation choices, of feature-selection strategies, and, in later chapters, of candidate models and severity-weighting schemes. This comparative character imposes a requirement, established here as part of the evaluation protocol, that differences observed between candidates at each comparison point be assessed for their statistical robustness rather than reported as single-point performance figures.

Three principles govern this requirement, to be applied without exception in the chapters that follow:

1. **Repeated evaluation, not single-split evaluation.** Because a single train/validation/test split — however carefully constructed under Section 5.3 — remains one realisation among many possible group-level partitions, comparative claims (for example, "Genetic Algorithm feature selection outperforms Information Gain on this corrected dataset") must be supported by performance estimates obtained across the multiple cross-validation folds defined in Section 5.4, rather than a single held-out evaluation, wherever the comparison in question concerns model- or feature-selection decisions made on the training partition.
2. **Variability, not only central tendency, must be reported.** Any comparison between candidate feature-selection strategies, and, in Chapter 6, between candidate models, must report a measure of variability (for example, the spread of the relevant metric across cross-validation folds) alongside the central estimate, so that an apparent difference in mean performance can be assessed against the magnitude of fold-to-fold variation before being interpreted as a genuine effect.
3. **Formal significance assessment for headline comparisons.** For the comparisons that this project treats as primary evidentiary claims — specifically, the Stage B filter-versus-wrapper feature-selection benchmark (Section 5.8) and, in Chapter 6, any claim that one candidate model outperforms another — an appropriate statistical test for comparing paired or matched performance estimates across folds must be applied, and the outcome (including whether the observed difference reaches conventional significance thresholds) must be reported alongside the raw metric values, rather than the raw values being presented as self-evidently conclusive. The specific test procedure appropriate to the data produced (for example, a non-parametric test suited to a small number of paired fold-level observations) is an implementation-level decision reserved for the chapter in which the comparison is actually conducted, but the *requirement* that such a test be applied, rather than omitted, is established here as part of the evaluation protocol.

This statistical-comparison requirement is a direct response to the Chapter 2 finding (Section 2.10, Section 2.12) that much of the CICIDS2017 literature reports point-estimate performance figures — often to four decimal places — without any accompanying measure of variability or significance, lending an unwarranted appearance of precision to results that, per the research-landscape survey (Section 8), can shift substantially under protocol choices alone. Requiring repeated, variability-aware, and where appropriate formally tested comparison is therefore treated as a necessary component of a leakage-aware evaluation protocol, not merely a statistical nicety appended to it.

---

## 5.8 Governance of the Stage B Feature-Selection Benchmark

Chapter 4 (Section 4.4.5) explicitly deferred the question of how the Information Gain versus Genetic Algorithm feature-selection benchmark would itself be validated without leakage, noting that this question was constrained by, but not answered within, Chapter 4. This section discharges that deferral.

The feature-selection benchmark established in Chapter 4 is governed by the protocol defined in this chapter as follows:

- **Partition boundary.** Feature-importance rankings (Information Gain) and feature-subset fitness evaluations (Genetic Algorithm) must be computed using only the training partition defined in Section 5.3, together with the group-level cross-validation folds defined in Section 5.4 drawn from within that training partition. Neither method may access the validation or test partitions at any point during the feature-selection process itself; doing so would allow information about held-out data to influence the feature subset ultimately carried forward into Stage D, constituting a leakage pathway analogous to, though distinct from, those described in Section 5.2.
- **Fold-consistent comparison.** Because Section 5.4 requires that cross-validation folds be constructed at the group level and with class-aware balancing, both feature-selection methods must be evaluated across the *same* set of folds, so that any observed difference in downstream performance between the Information-Gain-selected subset and the Genetic-Algorithm-selected subset can be attributed to the feature-selection method itself rather than to incidental differences in the data each method happened to see.
- **Statistical treatment.** Consistent with Section 5.7, the outcome of the Stage B benchmark is not to be reported as a single accuracy or F1 figure per method, but as a distribution of relevant metrics across folds, accompanied by an appropriate statistical comparison of the two methods' fold-level performance, so that any claim of one method's superiority made in Chapter 6 is evidenced rather than asserted.
- **No leakage of the outer test partition into method selection.** The final choice between (or combination of) the two feature-selection outputs — to the extent that Chapter 6 must make such a choice before proceeding to model development — must be made using only the training-partition cross-validation evidence described above. The test partition defined in Section 5.3 is reserved exclusively for the final, single evaluation of the fully specified pipeline (selected dataset remediation, selected or combined feature subset, selected model) in Chapter 6, and must not be consulted, even informally, at any earlier decision point, including the feature-selection benchmark itself.

This governance relationship is summarised conceptually in Figure 5.2.

```mermaid
flowchart TB
    T["Training partition<br/>(Section 5.3)"] --> CV["Group-level, class-aware<br/>cross-validation folds<br/>(Section 5.4)"]
    CV --> IG["Information Gain<br/>ranking (Ch.4 §4.4.2)"]
    CV --> GA["Genetic Algorithm<br/>search (Ch.4 §4.4.3)"]
    IG --> CMP["Fold-level comparison &amp;<br/>statistical test<br/>(Section 5.7)"]
    GA --> CMP
    CMP --> SEL["Selected / combined<br/>feature subset<br/>(carried into Stage D)"]
    V["Validation partition"] -.not accessed during<br/>feature selection.-> CV
    TE["Test partition"] -.reserved for final<br/>pipeline evaluation only.-> SEL
```

*Figure 5.2 — Governance of the Stage B feature-selection benchmark by the Stage C protocol. Validation and test partitions are explicitly excluded from the feature-selection process itself and are shown here only to make that exclusion visible.*

In this way, the present chapter does not revisit or renegotiate the rationale for benchmarking Information Gain against a Genetic Algorithm — that rationale remains as established in Chapter 4 (Section 4.4.1–4.4.4) — but it supplies the previously missing procedural constraint under which that benchmark must be executed, closing the dependency explicitly flagged at the end of Chapter 4.

---

## 5.9 Chapter Summary

This chapter has addressed Stage C of the research pipeline defined in Chapter 3, corresponding to RO3. It has established, with reference to the dataset characterisation report and the literature reviewed in Chapter 2, that conventional random and stratified-random splitting on CICIDS2017 are vulnerable to three related but distinct sources of leakage: exact duplicate-row leakage (affecting approximately 10.9% of the dataset), broader conversation-level leakage among non-identical but related flows, and a near-total confound between capture day and attack label that renders naive chronological splitting degenerate rather than more realistic. In response, it has proposed a group-level, day-aware, secondarily-stratified partitioning strategy; a group-level, class-aware cross-validation procedure for use within the training partition; a set of constraints ensuring that class-imbalance mitigation is applied only within the training partition while validation and test partitions retain the dataset's genuine imbalance; a set of reproducibility measures governing deterministic partitioning and partition documentation; and a statistical comparison methodology requiring repeated, variability-aware, and where appropriate formally tested evaluation for all comparative claims made in subsequent chapters. Finally, it has formally specified how this protocol governs the validation of the Stage B feature-selection benchmark established in Chapter 4, closing the dependency that chapter explicitly deferred. Consistent with the scope established in Chapter 3, no partition proportions, cross-validation fold counts, resampling techniques, statistical test selections, or experimental results have been fixed as implementation values in this chapter; these remain reserved for Chapter 6.

---

## Handoff Summary (One Page)

**Purpose.** This summary briefs the next artefact — *Model Development and Comparative Evaluation (Stage D)* and its accompanying results — without requiring re-derivation of the reasoning presented in this chapter.

**What has been established:**

1. **Three governing leakage risks (RO3).** Conventional random and stratified splitting on CICIDS2017 are compromised by (a) exact duplicate-row leakage (~10.9% of the dataset), (b) broader conversation-level leakage among related but non-identical flows, and (c) a near-total confound between capture day and attack label that makes naive chronological splitting degenerate. Any modelling work in the next artefact must be evaluated under a protocol that addresses all three, not merely one.

2. **Group-level partitioning is mandatory.** Training, validation, and test partitions must be assigned at the level of groups defined by a composite key (file-of-origin + label + feature vector), never at the level of individual rows. No group may be split across partitions. Class stratification is applied only as a secondary balancing objective after group assignment. The next artefact is responsible for instantiating this design with concrete partition proportions and reporting any deviation from target proportions caused by the group-integrity constraint.

3. **Group-level, class-aware cross-validation governs both Stage B and Stage D.** Cross-validation folds within the training partition must respect group integrity and must preserve visibility of rare classes across folds. The same fold structure used to validate the Stage B (Information Gain vs. Genetic Algorithm) benchmark should be used, or explicitly justified if changed, for any model-selection or hyperparameter-tuning activity in the next artefact.

4. **Class-imbalance mitigation is a training-time-only intervention.** Any resampling, weighting, or cost-sensitive technique selected in the next artefact must be fitted strictly within the training partition/fold; validation and test partitions must retain the dataset's genuine, severe class imbalance. The specific technique is not yet chosen and is the next artefact's responsibility.

5. **Reproducibility requirements carried forward.** Deterministic, seeded partition generation; an explicit, auditable partition manifest; and documentation of any deviation between target and realised partition proportions are required outputs of the next artefact's implementation of this design.

6. **Statistical comparison is mandatory, not optional.** All comparative claims in the next artefact — including the final resolution of the Stage B feature-selection benchmark and any claim that one candidate model outperforms another — must be supported by fold-level performance distributions and an appropriate statistical test, not single point-estimate metrics. This applies equally to conventional metrics and to the severity-aware metrics reserved for Chapter 7.

7. **Stage B governance is now fully specified.** The Information Gain versus Genetic Algorithm benchmark from Chapter 4 must be executed exclusively on the training partition and its internal cross-validation folds; the validation and test partitions must not be consulted at any point during feature selection, including for informal inspection. The test partition is reserved exclusively for a single, final evaluation of the fully specified pipeline.

8. **Explicit non-scope carried forward.** This chapter has not specified partition proportions, fold counts, resampling algorithms, statistical test selection, model architectures, hyperparameters, or any experimental result. These belong to Chapter 6 and must not be retroactively attributed to this chapter's design.

**Constraint for the next artefact:** Chapter 6 must implement the partitioning, cross-validation, class-imbalance handling, reproducibility, and statistical-comparison design specified here without renegotiating it, must report the concrete parameter choices and any deviations arising from the group-integrity constraint, and must resolve the Stage B feature-selection benchmark under the governance rules of Section 5.8 before proceeding to model comparison proper.
