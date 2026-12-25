# Leakage-Aware & Severity-Sensitive NIDS

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Data: CICIDS2017](https://img.shields.io/badge/Data-CICIDS2017-orange.svg)](https://www.unb.ca/cic/datasets/ids-2017.html)
[![Data: CSE-CIC-IDS2018](https://img.shields.io/badge/Data-CSE--CIC--IDS2018-orange.svg)](https://www.unb.ca/cic/datasets/ids-2018.html)

A network intrusion detection system (NIDS) watches network traffic and raises an alarm when something looks like an attack. Ours uses machine learning. Such detectors often score close to 100% in tests, and so did our first one. This project asks what such a score is worth:

1. Is the test fair, or has the model already seen something very similar?
2. Does the score hold on a different network?
3. Are all mistakes equally bad?

**The short answer: our detector is almost perfect on the network it was trained on, and it fails on another one. A few labelled examples from the new network repair much of the loss.**

New here? Start with [Documents](Documents/README.md). It explains the whole project in plain words.

---

## Main results

Gradient Boosting, one of our four models. The score is macro-F1 over seven groups: normal traffic and six attack families. Each group counts the same, however rare it is. All five test rounds are counted together.

| Tested on | Trained on | Score |
|---|---|---|
| 2017 network | The same network | 98.8% |
| 2018 network | The 2017 network only | **28.3%** |
| 2018 network | 2017, plus 200 labelled flows from 2018 | 78.7% |
| 2018 network | The 2018 network itself | 95.9% |

- **Every model we tried lost 46 to 73 points** when it was trained on the other network.
- The row with 200 labels is *exploratory*: we tried this after seeing the 28.3%. A *flow* is the summary of one conversation between two computers.
- The website and the demo replay only the first test round, where the score on the new network is 14.8% instead of 28.3%.

Sources: [phase6/analysis.json](NIDS_Project/v2/results/phase6/analysis.json), [phase6b/analysis.json](NIDS_Project/v2/results/phase6b/analysis.json). Of our 12 research questions, three were supported and nine ended "inconclusive": see [Results and answers](Documents/05_Results_and_Answers.md).

**Version 1**, our first detector, reached 99.85% accuracy and 89.8% macro-F1 over 15 kinds of traffic. These scores cannot be compared with the table above, because the data and the groups are different.

## What we do not claim

- The detector reports attacks. It does not stop them.
- It has only seen recordings of two test networks, never a real company network.
- It is not shown to catch unknown attacks.
- It missed our delay limit: in the busiest 10 seconds, one flow waited 1.31 seconds. The limit was 1 second.
- Reading live packets was planned, but not built or tested.

More in [Limits and open work](Documents/06_Limits_and_Open_Work.md).

## How to read on

| You want | Go to |
|---|---|
| The project on one page | [Overview](Documents/01_Overview.md) |
| The answer to each research question | [Results and answers](Documents/05_Results_and_Answers.md) |
| What went wrong, and how it was handled | [Problems and fixes](Documents/04_Problems_and_Fixes.md) |
| To run it yourself | [How to run](Documents/07_How_to_Run.md) |
| The code and reports of version 2 | [NIDS_Project/v2](NIDS_Project/v2/README.md) |
| The website | [Showcase](Showcase/README.md) |

---

## Version 1: the first detector

Version 1 is finished and frozen. It is a baseline on the **original** CICIDS2017 files, in five stages:

| Stage | What it does | Result |
|---|---|---|
| [A](Documents/Version_1/Stage_A.md) Cleaning | Removes broken and repeated rows | 2,830,743 − 2,867 − 35 − 307,078 = 2,520,763 rows |
| [B](Documents/Version_1/Stage_B.md) Feature selection | Compares a ranking (Information Gain) with a genetic algorithm | 23 of 69 features |
| [C](Documents/Version_1/Stage_C.md) Test rules | Splits the data 70/15/15 | A random split without exact copies |
| [D](Documents/Version_1/Stage_D.md) Models | Compares three models and tests the winner once | Random Forest |
| [E](Documents/Version_1/Stage_E.md) Severity | Gives each kind of mistake a price | 0.003555 per flow, with our own prices |

**The final test, 378,112 flows**

| Measure | Result |
|---|---|
| Accuracy | 99.85% |
| MCC (an overall score; 1 is perfect) | 0.9949 |
| Macro-F1, 15 classes | 0.8984 |
| Weighted-F1 | 0.9985 |
| Critical attacks found (Infiltration, Heartbleed) | 5 of 6 |

- **Web XSS:** it gave only 40 of 98 flows the right name (41%). It called 54 of them "Web Brute Force", so the alarm was right and the name was wrong. Four passed as normal.
- **Critical attacks:** with only six flows, the true rate could be anywhere between about 36% and 99.6%.

Sources: [D5 report](NIDS_Project/data/stage_d/D5_test_evaluation_report.md), [E2 report](NIDS_Project/data/stage_e/E2_cost_matrix_report.md) and [Stage E record](NIDS_Project/data/stage_e/stage_e_decision_record.md). Weighted-F1 is computed from the saved confusion matrix.

**Limits of version 1**

- It uses the original files. Their known faults in flows and labels are not repaired.
- **The split is a random split after repeated rows were removed.** It does not keep conversations together, because the files contain no IP addresses, source ports or times.
- 121 feature vectors appear in both training and test with *different* labels, because the source files label some identical rows differently.
- The genetic algorithm was scored on the same data it had searched, so its lead was too optimistic. Version 2 could not confirm it.
- The destination port is one of the 23 features. It can act as a shortcut that does not hold on another network.
- Logistic Regression scored very poorly here. Version 2 prepared the inputs better, and the same kind of model then reached 90.5% macro-F1 over seven families on the original data and 97.2% on repaired data ([source](NIDS_Project/v2/results/phase5/analysis.json)).
- The prices of mistakes are our own judgement, and only one model was priced. Version 2 priced four models. Whether prices change the ranking stayed [inconclusive](NIDS_Project/v2/reports/Phase7_Severity_Report.md).

These points are the reason for version 2: [Why version 2](Documents/03_Why_Version_2.md).

---

## What is in this repository

```
.
├── Documents/            ← Start here: the whole project explained
├── NIDS_Project/
│   ├── scripts/          ← Version 1: 28 pipeline scripts (Stages A to E) and 2 survey scripts
│   ├── data/             ← Version 1: reports and saved results
│   │   ├── raw/          ← 8 CICIDS2017 CSV files (not included, download separately)
│   │   ├── cleaned/      ← Cleaned data, 320 MB (not included)
│   │   ├── paper/        ← Files that reproduce the dataset numbers of our survey
│   │   ├── reports/      ← Stage A
│   │   └── stage_b/ to stage_e/
│   ├── notebooks/        ← Version 1: calibration of Stage B
│   └── v2/               ← Version 2: repaired data, stricter tests, second network, working detector
├── Presentation/         ← Slides, one HTML file
├── Showcase/             ← Website that runs the trained detector in the browser (not published yet)
├── .github/              ← Workflow that publishes the website, started by hand
├── requirements.txt
├── LICENSE
└── README.md
```

## Getting started

```bash
git clone https://github.com/RohitDSonawane/leakage-aware-severity-sensitive-nids.git
cd leakage-aware-severity-sensitive-nids

python -m venv NIDS_Project/.venv
NIDS_Project\.venv\Scripts\activate         # Windows
# source NIDS_Project/.venv/bin/activate    # Linux / macOS

pip install -r requirements.txt
```

**See the detector** (no dataset needed):

```bash
python -m http.server 8017 --bind 127.0.0.1 --directory Showcase/site
```

Then open `http://127.0.0.1:8017`. Stop it with Ctrl+C.

**Repeat version 1:** put the 8 CICIDS2017 CSV files ([download](https://www.unb.ca/cic/datasets/ids-2017.html)) in `NIDS_Project/data/raw/` and run the scripts in `NIDS_Project/scripts/` in the order of their names, from `stage_a1_inspect.py` to `stage_e5_decision_record.py`.

**Before you run anything else,** read [How to run](Documents/07_How_to_Run.md). It gives the order for version 2 and lists the scripts that open test data and must not be run again on the saved results.

---

## Citing this work

```bibtex
@misc{sonawane2026nids,
  title        = {leakage-aware-severity-sensitive-nids},
  author       = {Sonawane, Rohit and Bahirshet, Rutuja and Gawade, Om},
  year         = {2026},
  howpublished = {\url{https://github.com/RohitDSonawane/leakage-aware-severity-sensitive-nids}}
}
```

If you use the data, please cite its authors too. The [data guide](Documents/02_Data_Guide.md#where-the-data-comes-from) lists them.

## License and thanks

The code is released under the [MIT License](LICENSE). The datasets are not ours and are not covered by it.

- CICIDS2017 and CSE-CIC-IDS2018: Canadian Institute for Cybersecurity, University of New Brunswick. The 2018 data is also on [AWS](https://registry.opendata.aws/cse-cic-ids2018/).
- Repaired releases: [WTMC 2021](https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html) and [CNS 2022](https://intrusion-detection.distrinet-research.be/CNS2022/Dataset_Download.html), KU Leuven.

> Built as part of an undergraduate dissertation at Pimpri Chinchwad College of Engineering (PCCOE), Pune.  
> **Rohit Sonawane · Rutuja Bahirshet · Om Gawade**
