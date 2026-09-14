# Toward a Leakage-Aware and Severity-Sensitive Evaluation Framework for Network Intrusion Detection on CICIDS2017

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Dataset: CICIDS2017](https://img.shields.io/badge/Dataset-CICIDS2017-orange.svg)](https://www.unb.ca/cic/datasets/ids-2017.html)
[![Pipeline Status: Sealed](https://img.shields.io/badge/Pipeline-Sealed%20%26%20Reproducible-success.svg)](#pipeline-architecture)
[![Evaluation: Dual--Stream](https://img.shields.io/badge/Evaluation-Dual--Stream%20CIA%20Matrix-purple.svg)](#stage-e-severity-aware-decision-framework)

An end-to-end, reproducible research framework that resolves **data leakage**, **uncorrected feature defects**, and **severity-blind aggregate metrics** in Machine Learning-based Network Intrusion Detection Systems (NIDS) using the **CICIDS2017** benchmark dataset.

---

## 🎯 Executive Summary & Research Motivation

Over 90% of published machine learning studies on the CICIDS2017 benchmark report headline accuracies exceeding **99.5%** or weighted F1-scores near **0.99**. However, these claims are frequently brittle due to three compounding methodological flaws:

1. **Pervasive Data Leakage:** Naive row-level random splitting (`train_test_split`) leaks identical bidirectional flows and temporal network conversations between training and test sets.
2. **Defect-Contaminated Feature Selection:** Popular feature selection algorithms (Information Gain, GA) are typically executed on uncorrected data, inadvertently selecting artifactual features (e.g., 32-bit integer overflow anomalies, zero-variance columns, or duplicate headers).
3. **The "Accuracy Masking" Trap:** In a dataset that is 80.3% Benign and 18% DoS/PortScan, aggregate accuracy and weighted F1 conceal catastrophic detection failures on rare, high-consequence enterprise threats (e.g., *Infiltration* and *Heartbleed*).

### Our Core Contribution: The Dual-Stream Decision Framework
This repository implements a 5-stage pipeline combining **deterministic data remediation**, **benchmarked feature selection**, **leakage-isolated group partitioning**, and a **CIA-Triad 5×5 Severity Cost Matrix**.

```text
                                 [Test Confusion Matrix (15x15)]
                                                │
                       ┌────────────────────────┴────────────────────────┐
                       ▼                                                 ▼
        Conventional Metrics Stream                       Severity-Aware Stream (CIA Triad)
     ─────────────────────────────────                 ──────────────────────────────────────
      • Accuracy:     99.81%                            • Critical Tier Recall: 83.33% (5/6 caught)
      • Macro-F1:     0.8660                            • High Tier Recall:     99.97% (48,542/48,556)
      • MCC:          0.9934                            • Normalized Cost:      0.003555 / flow
      • Weighted-F1:  0.9981                            • Sensitivity Ratio:    3.53x (MODERATE)
```

---

## 📊 Key Empirical Findings

| Evaluation Dimension | Conventional Metric | Severity-Aware Metric | Operational Meaning |
|---|:---:|:---:|---|
| **Overall Model Quality** | **99.81%** (Accuracy) | **0.003555** (Norm. Cost / flow) | Outstanding baseline security across standard traffic flows. |
| **Statistical Discrimination** | **0.9934** (MCC) | **0.8660** (Macro-F1) | Strong multi-class separation without majority-class bias. |
| **Critical Threats (Heartbleed, Infiltration)** | *Masked in Accuracy* | **83.33%** (Tier Recall) | 5 of 6 stopped; 1 Infiltration flow bypassed as Benign. |
| **High Threats (DoS, DDoS, Botnet)** | *Masked in Accuracy* | **99.97%** (Tier Recall) | 48,542 of 48,556 attack flows successfully intercepted. |
| **Framework Robustness** | — | **3.53×** (Max/Min Cost Ratio) | Verified **CONSISTENT** across 4 adversarial stress scenarios. |

---

## 🏗️ Pipeline Architecture

```mermaid
flowchart LR
    subgraph S1["Stage A: Remediation"]
        A1["Raw CSVs (2.83M rows)"] --> A2["Schema, Inf/NaN, Labels & Overflows"]
        A2 --> A3["Clean Parquet (2.52M rows, 69 cols)"]
    end

    subgraph S2["Stage B: Feature Selection"]
        A3 --> B1["Information Gain (Filter)"]
        A3 --> B2["Genetic Algorithm (Wrapper, 3 seeds)"]
        B1 & B2 --> B3["Pareto 39-Feature Consensus"]
    end

    subgraph S3["Stage C: Partitioning"]
        B3 --> C1["Composite Group Key κ(r)"]
        C1 --> C2["Temporal Splits (0 Row Overlap)"]
    end

    subgraph S4["Stage D: Model Benchmarking"]
        C2 --> D1["Fold-isolated Scaling & Class Weights"]
        D1 --> D2["Frozen Random Forest Pipeline (67 MB)"]
    end

    subgraph S5["Stage E: Severity Evaluation"]
        D2 --> E1["15x15 Test Confusion Matrix"]
        E1 --> E2["5x5 CIA Severity Cost Matrix"]
        E2 --> E3["4-Scenario Sensitivity Analysis"]
    end
```

### Stage Summary
* **Stage A (RO1 — Data Remediation):** Resolves Unicode Web Attack corruptions, drops 308,444 invalid/duplicate rows ($N_0 = 2,830,743 \to N_{\text{clean}} = 2,522,299$), removes 8 constant and 1 duplicate column. Enforces automated arithmetic reconciliation.
* **Stage B (RO2 — Feature Selection):** Benchmarks Information Gain against a Genetic Algorithm across 3 random seeds ($k=10, 23, 40$), yielding an optimal 39-feature subset without shortcut features like `Destination Port`.
* **Stage C (RO3 — Leakage-Aware Split):** Enforces group-level isolation preventing conversation leakage. Validates zero duplicate rows across train, validation, and test partitions.
* **Stage D (Candidate Models):** Cross-validates Decision Tree, Linear Baseline, and Random Forest using fold-isolated `balanced_subsample` weights and MCC tuning. Freezes final model in `data/stage_d/models/final_frozen_pipeline.joblib`.
* **Stage E (RO4 — Severity Decision Framework):** Evaluates test predictions under a $5 \times 5$ CIA-triad cost matrix and performs 4 sensitivity stress tests.

---

## 📁 Repository Structure

```text
.
├── Dataset/
│   └── archive/                  # 8 raw CICIDS2017 CSV files (primary source)
├── Documents/                    # 8 governing dissertation specification chapters
│   ├── 01_Literature_Review.md
│   ├── 02_Research_Landscape.md
│   ├── 03_Papers_Catalog.md
│   ├── 04_Dataset_Characterisation.md
│   ├── 05_Methodology_Overview.md
│   ├── 06_Preprocessing_FeatureSelection.md
│   ├── 07_Evaluation_Protocol.md
│   └── 08_ModelDev_SeverityEvaluation.md
├── Implmentation_Plan/           # Formal technical specifications (Stages A–E)
├── Survey_Papers_new/            # Categorized research bibliography & review papers
├── NIDS_Project/
│   ├── scripts/                  # 27 locked, modular execution scripts
│   │   ├── stage_a1_inspect.py
│   │   ├── stage_a2_clean.py
│   │   ├── stage_a3_validate.py
│   │   ├── stage_b1_*.py ... stage_b5_*.py
│   │   ├── stage_c1_*.py ... stage_c4_*.py
│   │   ├── stage_d1_*.py ... stage_d5_*.py
│   │   └── stage_e1_*.py ... stage_e5_*.py
│   ├── data/
│   │   ├── cleaned/              # cleaned_dataset.parquet (305 MB)
│   │   ├── reports/              # Stage A audit reports
│   │   ├── stage_b/              # GA and IG rankings, checkpoints, reports
│   │   ├── stage_c/              # Split audit and reproducibility manifests
│   │   ├── stage_d/              # Benchmark reports + final_frozen_pipeline.joblib
│   │   └── stage_e/              # 12 sealed severity & dual-stream artifacts
│   └── logs/                     # Pipeline runtime logs
├── requirements.txt              # Standardized dependencies
├── LICENSE                       # MIT License
└── README.md                     # Project documentation
```

---

## 🚦 Quick Start & Reproduction Guide

### 1. Environment Setup
Clone the repository and install the verified scientific computing environment:

```bash
git clone https://github.com/RohitDSonawane/NIDS.git
cd NIDS

# Create and activate virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Dataset Placement
Download the official [CICIDS2017 CSV archive](https://www.unb.ca/cic/datasets/ids-2017.html) and place the 8 raw CSV files in:
```text
Dataset/archive/
├── Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv
├── Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv
├── Friday-WorkingHours-Morning.pcap_ISCX.csv
├── Monday-WorkingHours.pcap_ISCX.csv
├── Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv
├── Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv
├── Tuesday-WorkingHours.pcap_ISCX.csv
└── Wednesday-workingHours.pcap_ISCX.csv
```

### 3. Running the Pipeline

You can reproduce the complete research findings stage-by-stage:

```bash
# Stage A: Forensic Inspection & Data Cleaning
python NIDS_Project/scripts/stage_a1_inspect.py
python NIDS_Project/scripts/stage_a2_clean.py
python NIDS_Project/scripts/stage_a3_validate.py

# Stage B: Feature Selection (Information Gain vs. GA)
python NIDS_Project/scripts/stage_b1_group_partition.py
python NIDS_Project/scripts/stage_b2_ig_ranking.py
python NIDS_Project/scripts/stage_b3_ga_search.py --seed 10
python NIDS_Project/scripts/stage_b4_comparison.py
python NIDS_Project/scripts/stage_b5_decision_record.py

# Stage C: Leakage-Aware Partitioning Protocol
python NIDS_Project/scripts/stage_c1_partition_audit.py
python NIDS_Project/scripts/stage_c2_leakage_claim.py
python NIDS_Project/scripts/stage_c3_reproducibility.py
python NIDS_Project/scripts/stage_c4_boundary_governance.py

# Stage D: Model Benchmarking & Testing
python NIDS_Project/scripts/stage_d1_pipeline_setup.py
python NIDS_Project/scripts/stage_d2_tier1_benchmark.py
python NIDS_Project/scripts/stage_d3_imbalance_benchmark.py
python NIDS_Project/scripts/stage_d4_tuning_selection.py
python NIDS_Project/scripts/stage_d5_test_evaluation.py

# Stage E: Severity-Aware Assessment & Stress Testing
python NIDS_Project/scripts/stage_e1_tier_recall.py
python NIDS_Project/scripts/stage_e2_cost_matrix.py
python NIDS_Project/scripts/stage_e3_dual_stream.py
python NIDS_Project/scripts/stage_e4_sensitivity.py
python NIDS_Project/scripts/stage_e5_decision_record.py
```

---

## ⚖️ The CIA Severity Taxonomy & Cost Matrix

### Severity Tier Classification
* **Critical Tier:** `Heartbleed`, `Infiltration` (Direct enterprise compromise, data exfiltration, private key theft).
* **High Tier:** `DDoS`, `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `Bot` (Service disruption, host takeover).
* **Moderate Tier:** `FTP-Patator`, `SSH-Patator`, `Web Attack – Brute Force`, `Web Attack – SQL Injection`, `Web Attack – XSS` (Credential theft, precursor probes).
* **Low Tier:** `PortScan` (Reconnaissance, surface mapping).
* **Reference:** `BENIGN` (Normal baseline traffic).

### Baseline $5 \times 5$ Cost Matrix ($W$)
*Rows = Actual Tier; Columns = Predicted Tier.*

| True \ Predicted | Reference (0) | Low (1) | Moderate (2) | High (3) | Critical (4) |
|---|:---:|:---:|:---:|:---:|:---:|
| **Reference (0)** | 0 | 1 | 3 | 6 | 12 |
| **Low (1)** | 2 | 0 | 1 | 3 | 6 |
| **Moderate (2)** | 6 | 2 | 0 | 1 | 3 |
| **High (3)** | 12 | 6 | 2 | 0 | 1 |
| **Critical (4)** | **24** | 12 | 6 | 2 | 0 |

---

## 📜 Citation

If you use this framework, code, or methodology in your research, please cite:

```bibtex
@article{sonawane2026leakage,
  title   = {Toward a Leakage-Aware and Severity-Sensitive Evaluation Framework for Network Intrusion Detection on CICIDS2017},
  author  = {Sonawane, Rohit and Bahirshet, Rutuja and Gawade, Om},
  journal = {Department of Computer Engineering, Pimpri Chinchwad College of Engineering (PCCOE)},
  year    = {2026}
}
```

---

## 👥 Authors & Acknowledgements
- **Rohit Sonawane** (`rohit.sonawane24@pccoepune.org`)
- **Rutuja Bahirshet** (`rutuja.bahirshet24@pccoepune.org`)
- **Om Gawade** (`om.gawade24@pccoepune.org`)

*Department of Computer Engineering, Pimpri Chinchwad College of Engineering (PCCOE), Pune, India.*  
*Dataset courtesy of the Canadian Institute for Cybersecurity (UNB).*
