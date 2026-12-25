# Leakage-Aware & Severity-Sensitive NIDS on CICIDS2017

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Dataset: CICIDS2017](https://img.shields.io/badge/Dataset-CICIDS2017-orange.svg)](https://www.unb.ca/cic/datasets/ids-2017.html)
[![Evaluation: Dual-Stream](https://img.shields.io/badge/Evaluation-Dual--Stream%20Severity-blueviolet.svg)](#stage-e--severity-evaluation)

---

## ✦ The Problem We Are Solving

Here's something worth pausing on: a substantial portion of published machine learning papers on CICIDS2017 report accuracies like **99.8%** or weighted F1 of **0.99**. Sounds great, right?

Look closer and those numbers are hard to interpret.

Many studies split the data row by row, or do not say how they split it, so a reader cannot rule out leakage between training and test sets. Most work from the original CSV files, which contain repeated rows and known extraction errors. And a single headline number leaves a question open: *"Sure, but did we catch the Infiltration attack? Did we detect Heartbleed?"*

This project started from that question. We built a **five-stage pipeline** that removes repeated rows, compares feature-selection methods, and reports severity alongside the usual metrics. It is a baseline on the original release of the dataset: it does not repair the release's known extraction and labelling errors, and it does not control conversation-level leakage. See [Limitations](#-limitations).

This page describes that pipeline, version 1. [Version 2](NIDS_Project/v2/README.md) repeats the work on repaired data, with stricter splits and a second network.

---

## ✦ What We Found

After running the complete pipeline end-to-end on the CICIDS2017 test partition:

```
────────────────────────────────────────────────────────────────────────
                    DUAL-STREAM EVALUATION RESULTS
────────────────────────────────────────────────────────────────────────

  Conventional Stream              Severity-Aware Stream (CIA Triad)
  ─────────────────────            ────────────────────────────────────
  Accuracy       99.85%            Critical Tier Recall   83.33%  (5/6)
  MCC            0.9949            High Tier Recall       99.97%
  Macro-F1       0.8984            Normalised Cost        0.003555 / flow
  Weighted-F1    0.9985            Sensitivity Ratio      3.53× (MODERATE)

────────────────────────────────────────────────────────────────────────
```

The model is 99.85% accurate, yet its macro-F1 is 0.898 and it finds only 41% of Web XSS flows. It also let one Infiltration flow through as Benign.

The Critical tier has only six test flows, so 5/6 has an exact 95% interval of about 36% to 99.6%. It should not be read as a reliable detection rate.

Sources: [`D5_test_evaluation_report.md`](NIDS_Project/data/stage_d/D5_test_evaluation_report.md) and [`stage_e_decision_record.md`](NIDS_Project/data/stage_e/stage_e_decision_record.md). Weighted-F1 is computed from the saved confusion matrix.

---

## ✦ Pipeline

Each stage writes its results to disk, and the next stage reads them.

```
Stage A ──► Stage B ──► Stage C ──► Stage D ──► Stage E
  │            │            │            │            │
Data        Feature      Evaluation  Model       Severity
Cleaning    Selection    Protocol    Benchmark   Cost Matrix
2.52M rows  23 features  70/15/15    RF frozen   CIA 5×5
```

### Stage A — Forensic Data Remediation

The cleaning step handles these problems in the released CSV files:

- Unicode corruption in Web Attack labels (`\ufffd` replacement characters)
- Duplicate column `Fwd Header Length.1` (100% identical to its neighbour)
- 307,078 exact duplicate rows, counted after the invalid rows below were removed
- 8 zero-variance columns that carry no signal whatsoever
- 35 rows with extreme negative values in header and segment length fields
- 2,867 rows with missing or infinite values in two rate-derived columns

It does not repair flow construction, duplicated packets, feature formulas or labels. Those need the original packet captures or a corrected release.

The cleaning pipeline produces a **verified Parquet file** (2,520,763 rows × 69 features) with a mandatory arithmetic reconciliation check:

```
2,830,743 − 2,867 − 35 − 307,078 = 2,520,763  ✓
```

If this check fails, the script halts and refuses to continue.

### Stage B — Information Gain vs. Genetic Algorithm

Both methods used the cleaned data and the training partition only.

- **Information Gain** was evaluated at subset sizes k ∈ {10, 23, 40}
- **Genetic Algorithm** was run with five seeds at each of the three sizes (15 runs)
- The final model uses the **23-feature Genetic Algorithm subset** (`GA_subset_k23`)

Two cautions apply:

- The Genetic Algorithm was scored on the same folds it optimised, so its cross-validation advantage over Information Gain is optimistic. Different seeds also chose quite different features.
- `Destination Port` **is included** in the final 23 features. It can act as a shortcut that does not transfer to other networks.

### Stage C — Evaluation Protocol

The data is split 70/15/15 into training, validation and test partitions after exact duplicates are removed:

- Zero exact duplicate rows (features and label) are shared between partitions (verified)
- 121 feature vectors appear in both training and test with *different* labels, because the source files label some identical rows differently
- Scaling parameters and class weights are fitted inside training folds only
- The test partition is not used by the tuning or model-selection scripts

**This is a stratified random split after deduplication, not a conversation-level split.** The released CSV files contain no IP addresses, source ports or timestamps, so flows from one conversation cannot be grouped. After deduplication every group holds a single row. The [Stage C record](NIDS_Project/data/stage_c/C2_leakage_claim_report.md) states this limit.

### Stage D — Model Benchmarking

We compared three models: Decision Tree, Random Forest and Logistic Regression. Deep learning was out of scope.

Hyperparameter search used **MCC and Macro-F1** as tuning objectives, not accuracy.

Final model: Random Forest with `balanced` class weights, 100 trees and `min_samples_split=5`, saved as `final_frozen_pipeline.joblib`. In cross-validation, its lead over the best Decision Tree was within the variation between folds. Logistic Regression scored very poorly on some feature sets, so it should not be treated as a fair linear baseline until that is diagnosed.

### Stage E — Severity Evaluation

Stage E never retrains or adjusts anything. It reads the single frozen confusion matrix from Stage D and applies the CIA-triad severity framework.

**The four severity tiers:**

| Tier | Attack Classes | Why This Tier |
|---|---|---|
| **Critical** | Heartbleed, Infiltration | Direct compromise — data exfiltration, internal lateral movement |
| **High** | DDoS, DoS Hulk/GoldenEye/slowloris/Slowhttptest, Bot | Service disruption, host takeover |
| **Moderate** | FTP/SSH Patator, Web Attacks | Credential theft, precursor probes |
| **Low** | PortScan | Reconnaissance — harmful context, harmless in isolation |

**The cost matrix** ($W$) encodes asymmetric penalty for every tier-to-tier misclassification:

| True → Predicted | Ref | Low | Mod | High | Crit |
|---|:---:|:---:|:---:|:---:|:---:|
| **Reference** | 0 | 1 | 2 | 3 | 4 |
| **Low** | 3 | 0 | 2 | 2 | 3 |
| **Moderate** | 6 | 3 | 0 | 2 | 3 |
| **High** | 12 | 8 | 4 | 0 | 3 |
| **Critical** | **24** | 16 | 12 | 6 | 0 |

Confusing two classes within the same tier costs 1.

Four alternative scenarios were tested: lower missed-attack penalties, higher missed-attack penalties, higher false-alarm penalties, and SQL Injection promoted to Critical. The highest total cost was **3.53×** the lowest, which the pipeline rates as **moderate sensitivity**. The cost figure therefore depends on the weights chosen.

The weights are our own ordinal judgement and have not been validated by practitioners. Only one model was costed, so this stage does not show whether severity would change which model is chosen.

---

## ✦ Limitations

These apply to version 1, the pipeline described above:

- Results are for the **original** CICIDS2017 release, whose known extraction and labelling errors are not repaired.
- The split does not control conversation-level or temporal leakage.
- Several classes are too small for firm conclusions. The test partition has 1 Heartbleed, 3 SQL Injection and 5 Infiltration flows.
- Version 1 was tested on CICIDS2017 only, so its scores do not show how a model would perform on a different network.

Version 2 did test a second network, using repaired releases of CICIDS2017 and CSE-CIC-IDS2018. All four models scored 46 to 73 points of macro-F1 lower when trained on the other network than when trained on the network they were tested on. On 2018 traffic, for example, Gradient Boosting scored 95.9% when trained on 2018 data and 28.3% when trained on 2017 data. See the [cross-dataset report](NIDS_Project/v2/reports/Phase6_Cross_Dataset_Report.md).

---

## ✦ Repository Layout

```
.
├── Documents/                     ← Literature, dataset and methodology chapters (01–08)
├── Implementation_Plan/           ← Version 1 specs (Stages A–E) and the version 2 master plan
├── NIDS_Project/
│   ├── scripts/                   ← 28 pipeline scripts (Stages A–E) and 2 survey scripts
│   ├── data/
│   │   ├── raw/                   ← 8 raw CICIDS2017 CSVs (not committed, download separately)
│   │   ├── cleaned/               ← cleaned_dataset.parquet (320 MB, gitignored)
│   │   ├── paper/                 ← Outputs of the survey's duplicate audit and cost sweep
│   │   ├── reports/               ← Stage A inspection, cleaning and validation reports
│   │   ├── stage_b/               ← GA/IG reports, B-decision record
│   │   ├── stage_c/               ← Partition audit, reproducibility manifest
│   │   ├── stage_d/               ← Benchmark reports + frozen model (71 MB)
│   │   └── stage_e/               ← Severity reports and cost matrices
│   ├── notebooks/                 ← Stage B calibration notebooks
│   ├── logs/                      ← Run logs (not committed)
│   └── v2/                        ← Version 2: repaired data, fair splits, second network (see its README)
├── Presentation/                  ← Slides explaining the whole project, one HTML file
├── requirements.txt
├── LICENSE
└── README.md
```

---

## ✦ Getting Started

```bash
git clone https://github.com/RohitDSonawane/NIDS.git
cd NIDS

python -m venv .venv
.venv\Scripts\activate         # Windows
# source .venv/bin/activate    # Linux / macOS

pip install -r requirements.txt
```

Place the 8 CICIDS2017 CSVs in `NIDS_Project/data/raw/` (available from [UNB CIC](https://www.unb.ca/cic/datasets/ids-2017.html)), then run stages in order:

```bash
python NIDS_Project/scripts/stage_a1_inspect.py
python NIDS_Project/scripts/stage_a2_clean.py
python NIDS_Project/scripts/stage_a3_validate.py
# ... continue through stage_e5_decision_record.py
```

Each script writes its output to `data/stage_*/` and logs to `logs/`. The pipeline will refuse to continue if any preceding stage's artefacts are absent or corrupted.

---

## ✦ Citing This Work

```bibtex
@article{sonawane2026leakage,
  title   = {Toward a Leakage-Aware and Severity-Sensitive Evaluation Framework
             for Network Intrusion Detection on CICIDS2017},
  author  = {Sonawane, Rohit and Bahirshet, Rutuja and Gawade, Om},
  year    = {2026},
  note    = {Department of Computer Engineering, PCCOE, Pune}
}
```

---

## ✦ License & Acknowledgements

Released under the [MIT License](LICENSE).

Dataset: CICIDS2017, Canadian Institute for Cybersecurity, University of New Brunswick.

> Built as part of an undergraduate dissertation at Pimpri Chinchwad College of Engineering (PCCOE), Pune.  
> **Rohit Sonawane · Rutuja Bahirshet · Om Gawade**
