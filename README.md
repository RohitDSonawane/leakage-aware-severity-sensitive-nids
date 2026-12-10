# Leakage-Aware & Severity-Sensitive NIDS on CICIDS2017

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Dataset: CICIDS2017](https://img.shields.io/badge/Dataset-CICIDS2017-orange.svg)](https://www.unb.ca/cic/datasets/ids-2017.html)
[![Pipeline: Sealed](https://img.shields.io/badge/Pipeline-Sealed%20%26%20Reproducible-brightgreen.svg)](#pipeline)
[![Evaluation: Dual-Stream](https://img.shields.io/badge/Evaluation-Dual--Stream%20Severity-blueviolet.svg)](#stage-e--severity-evaluation)

---

## ✦ The Problem We Are Solving

Here's something worth pausing on: a substantial portion of published machine learning papers on CICIDS2017 report accuracies like **99.8%** or weighted F1 of **0.99**. Sounds great, right?

Look closer and those numbers start to fall apart.

Most of them use naive random splits that accidentally leak network conversation pairs across training and test sets. Many run feature selection on the raw, bug-ridden CSVs before removing duplicates or fixing integer overflow values. And almost all of them report a single headline number without ever asking: *"Sure, but did we catch the Infiltration attack? Did we detect Heartbleed?"*

This project started from that question. We built a **five-stage pipeline from scratch** that addresses all three problems together — not as isolated fixes, but as a single, coherent, audited research system. Every decision is documented. Every number is reproducible. Every stage is sealed.

---

## ✦ What We Found

After running the complete pipeline end-to-end on the CICIDS2017 test partition:

```
────────────────────────────────────────────────────────────────────────
                    DUAL-STREAM EVALUATION RESULTS
────────────────────────────────────────────────────────────────────────

  Conventional Stream              Severity-Aware Stream (CIA Triad)
  ─────────────────────            ────────────────────────────────────
  Accuracy       99.81%            Critical Tier Recall   83.33%  (5/6)
  MCC            0.9934            High Tier Recall       99.97%
  Macro-F1       0.8660            Normalised Cost        0.003555 / flow
  Weighted-F1    0.9981            Sensitivity Ratio      3.53× (MODERATE)

────────────────────────────────────────────────────────────────────────
```

Two things stand out. First: a 99.81% accurate model is also the model that let one Infiltration flow through as Benign — which is 16.67% of all enterprise-critical threats in the test set. Second: our severity framework caught this and quantified exactly how much it costs operationally, while showing the overall risk profile is robust and stable under adversarial stress testing.

That tension between the two streams *is* the contribution.

---

## ✦ Pipeline

Each stage produces sealed, audited artefacts that feed directly into the next. Nothing in later stages modifies or re-examines earlier decisions.

```
Stage A ──► Stage B ──► Stage C ──► Stage D ──► Stage E
  │            │            │            │            │
Forensic    Feature      Leakage     Model       Severity
Cleaning    Selection    Isolation   Benchmark   Cost Matrix
2.52M rows  39 features  0 overlap   RF frozen   CIA 5×5
```

### Stage A — Forensic Data Remediation

The raw CICIDS2017 files have more problems than the literature usually admits. We catalogued and fixed every one:

- Unicode corruption in Web Attack labels (`\ufffd` replacement characters)
- Duplicate column `Fwd Header Length.1` (100% identical to its neighbour)
- 296,558 globally duplicated flow records across daily capture files
- 8 zero-variance columns that carry no signal whatsoever
- Negative values in header/segment length fields caused by 32-bit integer overflow
- Missing and infinite values in two rate-derived columns

The cleaning pipeline produces a **verified Parquet file** (2,522,299 rows × 69 features) with a mandatory arithmetic reconciliation check:

```
N₀ − N₁ − N₂ − N₃ − N₄ = N_clean
2,830,743 − 308,444 = 2,522,299  ✓
```

If this check fails, the script halts and refuses to continue.

### Stage B — Information Gain vs. Genetic Algorithm

We ran both methods properly — on the *cleaned* data, with feature rankings evaluated strictly within training folds.

- **Information Gain** was evaluated at subset sizes k ∈ {10, 23, 40}
- **Genetic Algorithm** was run across three independent seeds (k = 10, 23, 40) to avoid local optima traps
- Pareto comparison across both methods yielded a **39-feature consensus subset**

Worth noting: `Destination Port` was deliberately excluded from the feature space at the outset. It is consistently the top-ranked feature in most IG studies on this dataset, and also the one most likely to cause generalisation failure on any real deployment.

### Stage C — Leakage-Aware Partitioning

The specific confound on CICIDS2017 is that attack types are entangled with capture day (all Heartbleed is on Wednesday afternoon, all Infiltration is on Thursday afternoon). Row-level random splitting destroys this temporal structure and inflates reported results.

We enforced strict group-level isolation:
- Zero duplicate rows across any two partitions (verified)
- All scaling parameters and class weights fit inside training folds only, never touching held-out data
- The final test partition was never consulted during tuning or model selection

### Stage D — Model Benchmarking

We compared three architectures: Decision Tree (interpretable baseline), Linear Classifier (lower bound), and Random Forest (primary candidate). Deep learning architectures were excluded deliberately — recent literature shows their claimed advantages on this dataset largely disappear under leakage-controlled evaluation, and their inference latency is an order of magnitude worse.

Hyperparameter search used **MCC and Macro-F1** as tuning objectives, not accuracy. Using accuracy here would optimise the wrong thing.

Final model: Random Forest with `balanced_subsample` class weighting, frozen as `final_frozen_pipeline.joblib`.

### Stage E — Severity Evaluation

Stage E never retrains or adjusts anything. It reads the single frozen confusion matrix from Stage D and applies the CIA-triad severity framework.

**The four severity tiers:**

| Tier | Attack Classes | Why This Tier |
|---|---|---|
| **Critical** | Heartbleed, Infiltration | Direct compromise — data exfiltration, internal lateral movement |
| **High** | DDoS, DoS Hulk/GoldenEye/slowloris, Bot | Service disruption, host takeover |
| **Moderate** | FTP/SSH Patator, Web Attacks | Credential theft, precursor probes |
| **Low** | PortScan | Reconnaissance — harmful context, harmless in isolation |

**The cost matrix** ($W$) encodes asymmetric penalty for every tier-to-tier misclassification:

| True → Predicted | Ref | Low | Mod | High | Crit |
|---|:---:|:---:|:---:|:---:|:---:|
| **Reference** | 0 | 1 | 3 | 6 | 12 |
| **Low** | 2 | 0 | 1 | 3 | 6 |
| **Moderate** | 6 | 2 | 0 | 1 | 3 |
| **High** | 12 | 6 | 2 | 0 | 1 |
| **Critical** | **24** | 12 | 6 | 2 | 0 |

Four alternative weighting scenarios (compressed, super-linear, asymmetric false-positive burden, SQL Injection promoted to Critical) were stress-tested. The max-to-min cost ratio across all scenarios was **3.53×**, with all verdicts returning **CONSISTENT**. The conclusions do not depend on the specific numbers chosen.

---

## ✦ Repository Layout

```
.
├── Documents/                     ← 8 governing specification chapters, showcase, and manuscript
├── Implementation_Plan/           ← Formal implementation specs for each stage (Stages A–E)
├── Foundation_Papers_14/          ← Earlier cohort: 14 foundation papers, thematic reviews, and PDFs
├── Literature_Papers_33/          ← New cohort: 33 accepted survey papers, syntheses, and PDFs
├── Literature_Database/           ← Master 46-paper database CSV, reference table, and audit records
├── NIDS_Project/
│   ├── scripts/                   ← 28 modular, locked pipeline scripts (Stages A–E)
│   ├── data/
│   │   ├── raw/                   ← 8 raw CICIDS2017 CSVs (not committed, download separately)
│   │   ├── cleaned/               ← cleaned_dataset.parquet (320 MB, gitignored)
│   │   ├── stage_b/               ← GA/IG reports, B-decision record
│   │   ├── stage_c/               ← Partition audit, reproducibility manifest
│   │   ├── stage_d/               ← Benchmark reports + frozen model (67 MB)
│   │   └── stage_e/               ← 12 sealed severity artefacts
│   └── logs/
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
