# NIDS Dissertation Documentation

Working documentation for an undergraduate dissertation on a Machine Learning-based Network Intrusion Detection System (NIDS) using the CICIDS2017 dataset.

These chapters describe **version 1** (Stages A to E). Version 2 is described in [`NIDS_Project/v2/README.md`](../NIDS_Project/v2/README.md) and its reports.

---

## Recommended Document Reading Order

| # | File | Description | Scope |
|---|---|---|---|
| 01 | [01_Literature_Review.md](./01_Literature_Review.md) | Chapter 2 background & 6 core research gaps | Theoretical Context |
| 02 | [02_Research_Landscape.md](./02_Research_Landscape.md) | Comparative synthesis of feature selection, models & split protocols | Strategic Justification |
| 03 | [03_Papers_Catalog.md](./03_Papers_Catalog.md) | Curated bibliography of 14 primary reference papers | Reference Library |
| 04 | [04_Dataset_Characterisation.md](./04_Dataset_Characterisation.md) | Empirical structural & statistical audit of raw CICIDS2017 dataset | Empirical Data Baseline |
| 05 | [05_Methodology_Overview.md](./05_Methodology_Overview.md) | Chapter 3: High-level architecture & RO1–RO5 objective mapping | Architectural Blueprint |
| 06 | [06_Preprocessing_FeatureSelection.md](./06_Preprocessing_FeatureSelection.md) | Chapter 4: Stage A (Cleaning) & Stage B (GA vs. IG Feature Selection) | Stage A & B Specs |
| 07 | [07_Evaluation_Protocol.md](./07_Evaluation_Protocol.md) | Chapter 5: Stage C (Evaluation protocol & CV governance) | Stage C Governance |
| 08 | [08_ModelDev_SeverityEvaluation.md](./08_ModelDev_SeverityEvaluation.md) | Chapter 6: Stage D (Candidate Models) & Stage E (5×5 CIA Severity Cost) | Stage D & E Specs |

---

## Research Pipeline Summary

- **Stage A (RO1):** Structural dataset remediation & defect resolution (`06_Chapter4`).
- **Stage B (RO2):** Benchmarked feature selection: Information Gain vs. Genetic Algorithm (`06_Chapter4`).
- **Stage C (RO3):** Data partitioning and cross-validation protocol (`07_Chapter5`). The released CSV files have no IP addresses or timestamps, so the implemented split is a stratified random split after deduplication; it does not control conversation-level leakage.
- **Stage D (RO3/RO5):** Candidate model development: Decision Tree, Random Forest, Linear Baseline (`08_Chapter6`).
- **Stage E (RO4):** Severity-aware decision framework: CIA-triad 4-tier taxonomy, tier recall, and $5 \times 5$ cost matrix (`08_Chapter6`).
