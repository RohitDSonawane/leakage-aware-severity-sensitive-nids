# Chapter 3: Methodology

## 3.1 Introduction

Chapter 2 established that the CICIDS2017 literature suffers from three compounding weaknesses: unresolved structural errors in the dataset itself, evaluation protocols that permit information leakage between training and test partitions, and a near-universal reliance on aggregate accuracy metrics that conceal catastrophic failure on rare but operationally critical attack classes. These weaknesses are not independent; a model trained on erroneously labelled data, validated with a leaking split protocol, and judged solely on weighted accuracy can appear state-of-the-art while being unfit for deployment. The purpose of this chapter is to set out the methodology adopted by this project to address these weaknesses directly, rather than to add a further incremental classifier-accuracy claim to an already saturated literature.

This chapter presents the overall research design at a conceptual level. It explains *what* the project intends to do and *why* each methodological choice follows from the gaps identified in Chapter 2, but it deliberately stops short of specifying algorithms, hyperparameters, software tooling, or step-by-step experimental procedures. Those implementation details are the subject of subsequent chapters, each of which develops one stage of the pipeline introduced here. This separation is intentional: it allows the research design to be evaluated on its own logical merits — does the plan address the identified gaps in principle — before the reader is asked to assess any specific technical execution of that plan.

The chapter proceeds as follows. Section 3.2 states the research objectives, each traceable to a specific gap identified in the literature review. Section 3.3 describes the overall research methodology and the high-level workflow that connects the project's major stages. Section 3.4 presents the system architecture at a conceptual level, showing how data, decisions, and evaluation artefacts flow through the pipeline. Section 3.5 sets out the research design proper, together with a justification for each major design choice with reference to the reviewed literature. Section 3.6 provides a roadmap for the remaining chapters of the dissertation. The chapter closes with a handoff summary intended to brief the next artefact in this series without requiring the reader to re-derive the reasoning presented here.

---

## 3.2 Research Objectives

Section 2.11 of the literature review identified six interconnected research gaps in the CICIDS2017 literature: the absence of any study combining all documented dataset corrections; near-universal train/test leakage from row-level random splitting; feature selection conducted exclusively on uncorrected, bug-affected features; the absence of severity-aware evaluation; an unexamined interaction between class-imbalance correction and dataset-quality correction; and a transferability deficit between lab-trained models and operational deployment. This project does not attempt to close all six gaps simultaneously — several (notably cross-dataset transferability, addressed by Catillo et al., 2022) fall outside the practical scope of an undergraduate dissertation — but it is deliberately designed around the four gaps that are jointly addressable within a single, coherent pipeline: dataset integrity, feature selection, evaluation robustness, and severity-aware decision-making.

The research objectives are stated as follows:

1. **RO1 — Dataset Integrity.** To select and transparently document a CICIDS2017 dataset variant (or combination of corrections) for use in this project, informed by the documented structural, labelling, and flow-construction errors surveyed in Chapter 2, rather than treating the original CICFlowMeter CSV output as an unquestioned ground truth.

2. **RO2 — Principled Feature Selection.** To reduce the dataset's feature space through a benchmarked comparison of at least one filter-based method and one wrapper-based (evolutionary) method, so that any feature subset adopted in later chapters is empirically justified rather than inherited uncritically from prior work conducted on uncorrected features.

3. **RO3 — Leakage-Aware Evaluation.** To design and apply an evaluation protocol that avoids the row-level random-split leakage identified as pervasive in the reviewed literature, so that reported performance reflects generalisation to unseen network activity rather than memorisation of near-duplicate flows or split network conversations.

4. **RO4 — Severity-Aware Decision Framework.** To move beyond flat multi-class accuracy and macro-averaged metrics by incorporating a decision framework that differentiates the operational cost of misclassifying high-severity attacks (e.g., Infiltration, Heartbleed) from lower-severity events (e.g., PortScan), addressing the risk-aware perspective identified as a genuine gap in Section 2.9.

5. **RO5 — Integrated, Reproducible Pipeline.** To combine RO1–RO4 into a single, internally consistent research pipeline whose stages are each independently justified, so that the project's contribution lies in the rigour of the combined methodology rather than in any single component considered in isolation.

These objectives are cumulative rather than parallel: RO1 constrains the data available to RO2 and RO3, RO2 and RO3 jointly determine the inputs available to any classification stage evaluated under RO4, and RO5 is not a separate technical task but a statement of the standard against which the coherence of RO1–RO4 is to be judged.

---

## 3.3 Overall Research Methodology and Workflow

### 3.3.1 Methodological stance

This project adopts a **quantitative, empirical research methodology** grounded in secondary data analysis. It does not involve primary data collection (network traffic is not captured or generated by this project) or human-subjects research; instead, it applies structured data preparation, comparative feature selection, and evaluation-protocol design to an existing, publicly available benchmark dataset. The methodology is best characterised as **design-science-oriented empirical evaluation**: the project designs a pipeline (dataset selection and correction, feature selection, leakage-aware evaluation, severity-aware assessment) and then empirically evaluates the artefacts produced at each stage against the weaknesses documented in Chapter 2. This stance follows directly from the review's central finding that the dominant threat to validity in this literature is *methodological* rather than *algorithmic* — meaning that the appropriate research response is likewise methodological in character, prioritising sound experimental design over the pursuit of a novel classification algorithm.

### 3.3.2 Structure of the workflow

At the highest level, the project workflow comprises five sequential stages, each corresponding to one or more of the research objectives in Section 3.2. Each stage produces artefacts that are consumed by the stage that follows, and each stage is developed and reported as its own unit of work in subsequent chapters. The stages are:

- **Stage A — Dataset Selection and Preparation** (RO1): Selection of a CICIDS2017 variant informed by the documented corrections reviewed in Chapter 2, together with the resolution of the structural data-quality issues catalogued in the project's own dataset characterisation work (missing/infinite values, duplicate rows and features, sentinel values, label-text corruption).
- **Stage B — Feature Selection** (RO2): Benchmarked comparison of filter-based and wrapper-based feature-selection strategies on the prepared dataset, resulting in a justified, reduced feature subset.
- **Stage C — Evaluation Protocol Design** (RO3): Design of a leakage-aware partitioning strategy for training, validation, and testing, informed by the specific confounds present in CICIDS2017 (day-of-capture/attack-label confounding, duplicate and near-duplicate flows, and conversation-level leakage under naive row-based splitting).
- **Stage D — Model Development and Comparative Evaluation**: Application of the prepared data, selected features, and leakage-aware protocol to train and compare candidate classification approaches, reported under both conventional and severity-aware metrics.
- **Stage E — Severity-Aware Assessment** (RO4): Construction and application of a severity-weighted evaluation framework, allowing per-class and cost-weighted interpretation of results produced in Stage D, rather than reliance on aggregate accuracy alone.

The following diagram summarises this workflow at a conceptual level.

```mermaid
flowchart LR
    A["Stage A<br/>Dataset Selection<br/>&amp; Preparation"] --> B["Stage B<br/>Feature Selection"]
    B --> C["Stage C<br/>Evaluation Protocol<br/>Design"]
    C --> D["Stage D<br/>Model Development &amp;<br/>Comparative Evaluation"]
    D --> E["Stage E<br/>Severity-Aware<br/>Assessment"]
    E --> F["Findings &amp;<br/>Recommendations"]

    G["Ch.2 Literature Review:<br/>documented dataset errors,<br/>leakage patterns, severity gap"] -.informs.-> A
    G -.informs.-> B
    G -.informs.-> C
    G -.informs.-> E
```

It is important to note that although the diagram presents these stages sequentially, in practice Stages B and C are interdependent: the choice of evaluation-split strategy in Stage C constrains how feature-selection experiments in Stage B must be validated (to avoid leakage during feature selection itself), and this interdependency is addressed explicitly when each stage is developed in its own chapter.

---

## 3.4 High-Level System Architecture

Independently of the temporal workflow described above, it is useful to characterise the project's intended system architecture — that is, the logical components of the pipeline once implemented, irrespective of the order in which they were developed. The architecture is deliberately presented here at a conceptual, component level; the specific tools, libraries, and algorithms used to realise each component are outside the scope of this chapter and are addressed in the chapters that implement each stage.

```mermaid
flowchart TB
    subgraph DataLayer["Data Layer"]
        D1[("Raw CICIDS2017<br/>archive (8 daily<br/>capture files)")]
        D2[("Corrected /<br/>reconciled dataset<br/>variant")]
    end

    subgraph PrepLayer["Preparation Layer"]
        P1["Structural &amp; quality<br/>remediation<br/>(duplicates, missing/<br/>infinite values, labels)"]
        P2["Feature Selection<br/>Module<br/>(filter + wrapper<br/>comparison)"]
    end

    subgraph EvalLayer["Evaluation Layer"]
        E1["Leakage-Aware<br/>Split Controller"]
        E2["Candidate Model(s)<br/>Training &amp; Inference"]
    end

    subgraph DecisionLayer["Decision Layer"]
        S1["Conventional Metrics<br/>(accuracy, macro-F1,<br/>per-class recall)"]
        S2["Severity-Aware<br/>Scoring Framework"]
        S3["Interpreted Findings<br/>&amp; Recommendations"]
    end

    D1 --> P1 --> D2
    D2 --> P2
    D2 --> E1
    P2 --> E2
    E1 --> E2
    E2 --> S1
    E2 --> S2
    S1 --> S3
    S2 --> S3
```

Four features of this architecture merit explanation, since each corresponds directly to a research objective.

First, the **Data Layer** distinguishes explicitly between the raw archive and a corrected/reconciled variant, reflecting RO1: the project treats dataset provenance as an artefact to be produced and documented, not as a given.

Second, the **Preparation Layer** separates structural remediation from feature selection. This separation matters because, as Section 2.4 of the literature review notes, prior feature-selection studies were conducted on uncorrected features; by placing structural remediation strictly before feature selection in the architecture, this project ensures that any feature-importance ranking produced later reflects corrected, rather than bug-affected, feature values.

Third, the **Evaluation Layer** places the leakage-aware split controller as a component that governs both the feature-selection benchmarking (Stage B) and the eventual model comparison (Stage D), rather than treating splitting as a one-off preprocessing step. This directly operationalises RO3.

Fourth, the **Decision Layer** produces two parallel metric streams — conventional and severity-aware — rather than collapsing evaluation into a single scalar figure of merit. This reflects the Chapter 2 finding that aggregate metrics such as weighted F1 can remain stable (e.g., at 0.99) even as per-class detection of high-severity attacks such as Heartbleed or Infiltration varies dramatically; presenting both streams side by side is intended to make such masking effects visible rather than to resolve them into a single number that could itself become misleading.

---

## 3.5 Research Design and Justification

### 3.5.1 Overall design classification

The research design adopted is best described as a **methodological benchmarking study with a comparative, pipeline-based structure**. It is *not* a purely descriptive study (the project does not merely characterise the dataset, as already undertaken in the preliminary dataset analysis), nor is it a single-model performance study (the project does not aim to propose one novel classifier and demonstrate its superiority in isolation). Instead, each stage of the pipeline in Section 3.3.2 is itself designed as an internal comparison — of dataset variants, of feature-selection strategies, of evaluation-split protocols, and of severity-weighting schemes — so that claims made in later chapters rest on evidence produced within this project's own experiments rather than on citation of prior reported figures alone. This design choice follows directly from the Chapter 2 conclusion that comparative claims transplanted from one study to another are frequently invalid across CICIDS2017 variants, split protocols, and correction states.

### 3.5.2 Design justification by research objective

**Dataset integrity (RO1).** The dataset characterisation work already undertaken for this project identified severe multi-class imbalance, exact and near-exact duplicate features, duplicate rows both within and across daily files, sentinel and anomalous values, and character-encoding corruption in three attack labels. Independently, the literature review identified at least four distinct correction efforts addressing different layers of the CICIDS2017 pipeline (flow construction, physical capture, feature-extraction mathematics, and flow-metering methodology), none of which has achieved consensus status. A research design that ignored this evidence and proceeded directly to modelling on the raw CSV files would reproduce the principal weakness this project sets out to address. The design therefore treats dataset selection and remediation as a first-class, independently justified stage rather than an incidental preprocessing footnote.

**Feature selection (RO2).** Section 2.4 of the literature review shows that filter-based methods (e.g., Information Gain) and wrapper-based evolutionary methods (e.g., Genetic Algorithms) each have documented strengths and limitations, and that neither is unconditionally superior — a conclusion reinforced by the research-landscape survey's finding that hybrid evolutionary optimisers frequently outperform plain Genetic Algorithms, and that permutation-importance filters can match wrapper methods at far lower computational cost. Consequently, the design commits to a *benchmarked comparison* rather than a pre-selected feature-selection method, so that any feature subset used later in the project is defensible on the basis of evidence generated within this project, on this project's corrected feature set, rather than inherited from studies conducted on uncorrected data.

**Evaluation robustness (RO3).** The literature review's comparative summary (Table 2.2) shows that every reviewed classification study used either an unspecified split, a random split, or a stratified-random split — none used a leakage-aware, conversation-grouped split. The research-landscape document further shows that split protocol, rather than model architecture, is capable of shifting macro-F1 by a larger margin than most claimed architectural improvements, and that naive chronological splitting is degenerate on CICIDS2017 specifically because attack types are confounded with capture day. This is one of the most consequential findings informing the present design: any evaluation protocol adopted later in this project must be explicitly justified against this known confound, rather than assumed safe because it resembles common practice in the literature.

**Severity-aware decision-making (RO4).** Section 2.9 identifies that the reviewed literature almost universally reports aggregate accuracy, macro-F1, or weighted F1 without weighting misclassification cost by operational severity, and that this can produce a false sense of security when models fail completely on rare but high-impact classes such as Infiltration or Heartbleed. The research design responds to this by treating severity-aware scoring as a distinct, mandatory output of the pipeline (Stage E / Decision Layer), reported alongside — not instead of — conventional metrics, so that any performance claim made in the dissertation's conclusions can be interrogated from both perspectives simultaneously.

### 3.5.3 Scope boundaries

Consistent with the framing in Section 3.1, this research design explicitly excludes several directions that the literature review identified as valuable but outside the practical scope of this project: cross-dataset transferability testing against an independent traffic capture (as performed by Catillo et al., 2022); real-time or streaming deployment evaluation; and reinforcement-learning-based detection paradigms, which Section 2.8 characterises as immature relative to well-tuned supervised baselines. These exclusions are stated here as boundaries of the research design, not as oversights, and are revisited in the dissertation's concluding chapter as candidate directions for future work.

---

## 3.6 Chapter Roadmap

The remainder of the dissertation develops the pipeline introduced in Section 3.3 one stage at a time. Each subsequent chapter is scoped to correspond to one or more stages of the workflow, and each opens by restating the objective(s) it addresses before presenting implementation-level detail that is intentionally withheld from this chapter. The anticipated structure is:

- **Chapter 4 — Dataset Selection, Preprocessing, and Feature Selection.** Addresses Stage A and Stage B (RO1, RO2): the specific dataset variant or correction strategy adopted, the concrete remediation of the structural issues catalogued in the dataset characterisation, and the benchmarked comparison of feature-selection strategies.
- **Chapter 5 — Evaluation Protocol and Experimental Design.** Addresses Stage C (RO3): the leakage-aware split strategy adopted, together with its justification against the specific confounds documented in Chapter 2.
- **Chapter 6 — Model Development and Results.** Addresses Stage D: the classification approach(es) trained and compared under the protocol established in Chapter 5.
- **Chapter 7 — Severity-Aware Evaluation and Discussion.** Addresses Stage E (RO4): construction of the severity-weighted scoring framework and interpretation of Chapter 6's results through both conventional and severity-aware lenses.
- **Chapter 8 — Conclusions and Future Work.** Synthesises findings against the research objectives stated in Section 3.2 and revisits the scope boundaries stated in Section 3.5.3.

This roadmap is presented here as a plan for the dissertation as a whole; the present artefact is limited to Chapter 3 and does not pre-empt the content or conclusions of the chapters listed above.

---

## Handoff Summary (One Page)

**Purpose.** This summary briefs the next artefact — *Dataset Selection, Preprocessing & Feature Selection* — without requiring re-derivation of the reasoning in this chapter.

**What has been established:**

1. **Five research objectives (RO1–RO5)** govern the project: dataset integrity, principled feature selection, leakage-aware evaluation, severity-aware decision-making, and their integration into a single coherent pipeline. The next artefact is directly responsible for **RO1** and **RO2**.
2. **A five-stage workflow** (A–E) has been defined: Dataset Selection & Preparation → Feature Selection → Evaluation Protocol Design → Model Development & Comparative Evaluation → Severity-Aware Assessment. The next artefact covers **Stage A and Stage B only**; it must not pre-empt Stage C (evaluation-split design), though it should acknowledge that Stage C constrains how feature-selection experiments must themselves be validated to avoid leakage.
3. **A conceptual system architecture** has been defined, distinguishing a Data Layer (raw archive vs. corrected/reconciled variant), a Preparation Layer (structural remediation, performed strictly *before* feature selection), an Evaluation Layer, and a Decision Layer. The next artefact should populate the Data Layer and Preparation Layer components specifically.
4. **The research design is comparative/benchmarking in character**, not a single-method proposal. For dataset selection, this means the next artefact should treat dataset variant/correction choice as an evidenced decision (referencing the corrected variants catalogued in Chapter 2: WTMC-2021, CRiSIS-2022, LYCOS-IDS2017, NFS-2023-TE) rather than defaulting silently to the original CICFlowMeter CSVs. For feature selection, it means the next artefact must benchmark at least one filter-based method against at least one wrapper-based (evolutionary) method, rather than presenting a single method as pre-selected.
5. **Known dataset-quality issues to be resolved** (documented in the project's own dataset characterisation and echoed in Chapter 2) include: severe multi-class imbalance (80.30%/19.70% binary; three classes with <40 samples); missing and infinite values confined to two rate-derived columns; at least one exact duplicate feature (`Fwd Header Length`) and several near-duplicate feature pairs; eight constant/zero-variance columns; ~10.9% exact duplicate rows both within and across daily files; large-magnitude negative values in three header/segment-length fields plausibly attributable to integer overflow; a `-1` sentinel value occupying 35–51% of the two TCP window-size columns; and Unicode replacement-character corruption in three "Web Attack" label values. These are structural facts about the data as supplied, not modelling recommendations, and remediation choices made for each should be explicitly justified in the next artefact.
6. **Explicit scope exclusions** carried forward: cross-dataset transferability testing, real-time/streaming deployment evaluation, and reinforcement-learning detection paradigms are out of scope for this project and should not be introduced in the next artefact.

**Constraint for the next artefact:** it should remain internally consistent with the workflow, architecture, and objective numbering (RO1–RO5) established here, and should not restate or renegotiate the overall research design — only implement Stage A and Stage B within it.
