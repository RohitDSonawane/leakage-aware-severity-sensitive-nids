# Leakage-Aware & Severity-Sensitive Network Intrusion Detection System (NIDS)

An empirical research framework and benchmarking pipeline for Network Intrusion Detection Systems on the **CICIDS2017** benchmark dataset, incorporating structural data-hygiene remediation, leakage-isolated feature selection, and severity-weighted evaluation.

---

## 🔬 Research Overview

Standard machine learning evaluations on network intrusion datasets frequently suffer from:
1. **Pervasive Data Leakage:** Overlapping flows, duplicate records, and synthetic artifacts that inflate reported evaluation metrics (often $>99\%$ F1-scores).
2. **Feature Selection Leakage:** Selecting features using the entire dataset or pooled validation folds rather than strictly isolating feature rankers within training partitions.
3. **Severity Agnosticism:** Treating benign false alarms, minor probes (e.g., PortScan), and catastrophic breaches (e.g., Heartbleed, Infiltration, SQL Injection) with equal error penalty.

This repository provides an end-to-end, reproducible implementation addressing these methodological flaws.

---

## 📁 Repository Structure

```text
├── Documents/                     # Core research literature and methodological foundations
│   ├── 01_Literature_Review.md
│   ├── 02_Research_Landscape.md
│   ├── 03_Papers_Catalog.md
│   ├── 04_Dataset_Characterisation.md
│   ├── 05_Methodology_Overview.md
│   ├── 06_Preprocessing_FeatureSelection.md
│   ├── 07_Evaluation_Protocol.md
│   └── 08_ModelDev_SeverityEvaluation.md
├── Implmentation_Plan/            # Formal specifications for pipeline stages
│   ├── Stage_A_Implementation_Spec.md    # Data hygiene & forensic audit
│   └── Stage_B_Implementation_Spec.md    # Leakage-isolated feature selection
├── NIDS_Project/                  # Production pipeline source code
│   ├── data/
│   │   └── reports/               # Audit, validation, and benchmark reports (.json, .md)
│   ├── scripts/                   # Executable stage scripts
│   │   ├── stage_a1_inspect.py    # Forensic dataset inspection & integrity audit
│   │   ├── stage_a2_clean.py      # Cleans duplicates, inf/nan values, and invalid ports
│   │   └── stage_a3_validate.py   # Formal invariant & post-cleaning assertion validation
│   └── logs/                      # Execution runtime logs
├── .gitignore                     # Data, cache, and artifact exclusions
└── README.md                      # Project documentation
```

---

## 🚀 Pipeline Stages

### Stage A: Forensic Dataset Remediation & Hygiene (Completed)
- **Input:** 8 raw CICIDS2017 CSV files (2,830,743 records).
- **Inspection (`stage_a1_inspect.py`):** Audits schema inconsistencies, column whitespace, zero-duration flows, invalid ports, missing values, and infinity occurrences.
- **Cleaning (`stage_a2_clean.py`):**
  - Trims column name whitespace.
  - Replaces `±inf` with `NaN` and handles missing values.
  - Strips invalid TCP/UDP port numbers ($<0$ or $>65535$) and non-positive flow durations ($Duration \le 0$).
  - Deduplicates identical flow records (purging 429,999 duplicates).
  - Canonicalizes attack labels (e.g., normalizing `Web Attack - *` categories).
  - Serializes verified data into Apache Parquet (`cleaned_dataset.parquet`, 2,520,763 rows).
- **Validation (`stage_a3_validate.py`):** Enforces 10 deterministic invariants guaranteeing zero remaining anomalies.

### Stage B: Leakage-Isolated Feature Selection (Active)
- **Benchmarking Focus:** Information Gain (Filter) vs. Genetic Algorithm (Wrapper with lightweight Random Forest fitness classifier).
- **Evaluation Budgets:** $k \in \{10, 23, 40\}$ features.
- **Methodological Safeguards:**
  - **No Feature Selection Leakage:** IG rankings and GA chromosomes evaluated strictly within training folds; holdout test splits remain completely unseen until Stage D.
  - **Deterministic Proportional Stratified Sampling:** Minimum quota guarantees 100% preservation of rare classes (`Heartbleed`, `Infiltration`, `Web Attack - SQL Injection`).
  - **Reproducibility:** RNG seed locking and full state checkpointing (`random`, `numpy`).

### Stage C: Severity-Sensitive Evaluation Framework (Upcoming)
- Cost-matrix formulation penalizing high-consequence misses (Heartbleed, Botnet, Infiltration) significantly higher than low-consequence false alarms.
- Cost-Sensitive Matthews Correlation Coefficient (CS-MCC) and Cost-Sensitive Macro F1.

### Stage D & E: Model Benchmarking & Statistical Rigor (Upcoming)
- Comparison across Random Forest, XGBoost, LightGBM, 1D-CNN, and Multilayer Perceptron.
- Statistical significance testing via Wilcoxon signed-rank tests and 5×2 cross-validation with Bonferroni correction.

---

## 🛠️ Environment & Setup

### Local Python Environment
```bash
# Clone the repository
git clone <repo-url>
cd NIDS

# Setup virtual environment
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# Install dependencies
pip install numpy pandas pyarrow scikit-learn
```

### Google Colab Integration
Compute-intensive stages (e.g., Stage B GA search and Stage D neural architectures) are integrated with Google Colab:
- Run directly inside the editor using the **Google Colab Extension** (`Select Kernel` $\rightarrow$ `Colab`).
- Datasets can be mounted directly from Google Drive or uploaded to `/content/` via the Colab explorer view.

---

## 📜 License & Acknowledgements
- Dataset: [CICIDS2017](https://www.unb.ca/cic/datasets/ids-2017.html) provided by the Canadian Institute for Cybersecurity (UNB).
- Research framework follows ethical data collection and reproducible scientific computing standards.
