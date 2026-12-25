# Core CICIDS2017 Literature Library

This document is the core literature library supporting an undergraduate machine learning dissertation on Network Intrusion Detection Systems (NIDS) using the CICIDS2017 dataset. The papers are grouped by research theme (dataset reliability, feature selection, model design, class imbalance, reinforcement learning, and risk-aware intrusion detection) rather than chronology, so you can organize downloads and reading around specific methodological questions.


> **Scope note (2026-12-23).** This catalogue details the project's first 14 core papers. The submitted survey covers 46 studies, listed in its Supplementary Table S1; citation data are in `survey_paper/references.bib`, which also holds background references. Papers found in the December 2026 check are listed at the end.

---

## Dataset Foundation

### Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization
- **Authors:** Iman Sharafaldin, Arash Habibi Lashkari, Ali A. Ghorbani
- **Year:** 2018
- **Publication venue:** 4th International Conference on Information Systems Security and Privacy (ICISSP)
- **DOI:** 10.5220/0006639801080116
- **Official publisher page:** https://www.scitepress.org/Link.aspx?doi=10.5220/0006639801080116
- **Direct PDF download:** https://www.scitepress.org/papers/2018/66398/66398.pdf
- **Why this paper is in the library:** This is the original CICIDS2017 design paper describing the testbed, traffic generation, attack scenarios, and feature set, making it the canonical reference for how the dataset is constructed and what it intends to benchmark. It anchors any discussion of dataset reliability, labeling assumptions, and the relationship between CICIDS2017 and older IDS benchmarks.

---

## Dataset Reliability and Corrected Variants

### Troubleshooting an Intrusion Detection Dataset: The CICIDS2017 Case Study
- **Authors:** Gints Engelen, Vera Rimmer, Wouter Joosen
- **Year:** 2021
- **Publication venue:** 2021 IEEE Security and Privacy Workshops (SPW)
- **DOI:** 10.1109/SPW53761.2021.00009
- **Official publisher page:** https://ieeexplore.ieee.org/document/9519437
- **Direct PDF download:** https://intrusion-detection.distrinet-research.be/WTMC2021/Resources/wtmc2021_Engelen_Troubleshooting.pdf
- **Why this paper is in the library:** It performs a pipeline-level audit of CICIDS2017 (attack simulation, flow construction, feature extraction, labeling) and releases an improved flow-based variant and corrected CICFlowMeter, which is critical if you want to justify using regenerated flows or understand how data quality affects model evaluation. It also provides concrete examples of artifacts (TCP appendices, mislabelled attempted attacks) that you may want to explicitly avoid in your own experiments.

### Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes
- **Authors:** Maxime Lanvin, Pierre-François Gimenez, Yufei Han, Frédéric Majorczyk, Ludovic Mé, Éric Totel
- **Year:** 2022
- **Publication venue:** 17th International Conference on Risks and Security of Internet and Systems (CRiSIS)
- **DOI:** 10.1007/978-3-031-31108-6_2
- **Official publisher page:** https://link.springer.com/chapter/10.1007/978-3-031-31108-6_2
- **Direct PDF download:** https://hal.science/hal-03775466v1/document
- **Why this paper is in the library:** It identifies additional classes of CICIDS2017 errors (packet misordering, timestamp inconsistencies, duplicated traffic, missing port-scan labeling) and evaluates how correcting them changes supervised IDS performance, providing a strong basis for reasoning about label noise and flow construction bias. It also publishes a fixed dataset variant and labeling logic, which you can cite when arguing for or against using particular corrected versions of CICIDS2017.

### Network Intrusion Detection: A Comprehensive Analysis of CICIDS2017 (LYCOS-IDS2017)
- **Authors:** Arnaud Rosay, Eloïse Cheval, Florent Carlier, Pascal Leroux
- **Year:** 2022
- **Publication venue:** 8th International Conference on Information Systems Security and Privacy (ICISSP)
- **DOI:** 10.5220/0010774000003120
- **Official publisher page:** https://www.scitepress.org/PublicationsDetail.aspx?ID=K2+PeLY3V+M=&t=1
- **Direct PDF download:** https://www.scitepress.org/papers/2022/107740/107740.pdf
- **Why this paper is in the library:** It provides a detailed forensic analysis of CICIDS2017’s CSV flows (feature duplication, miscalculation, protocol misdetection, TCP termination inconsistencies, labeling doubts) and introduces LycoSTand plus the LYCOS-IDS2017 dataset regenerated from raw PCAPs. This is a key reference when you need to justify using corrected features or to discuss how low-level extraction errors propagate into benchmark results.

### Error Prevalence in NIDS Datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018
- **Authors:** Lisa Liu, Gints Engelen, Timothy Lynar, Daryl Essam, Wouter Joosen
- **Year:** 2022
- **Publication venue:** 2022 IEEE Conference on Communications and Network Security (CNS)
- **DOI:** 10.1109/CNS56114.2022.9947235
- **Official publisher page:** https://ieeexplore.ieee.org/document/9947235
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page
- **Why this paper is in the library:** It catalogues a broad range of CICIDS2017 and CSE‑CIC‑IDS2018 dataset errors across attack orchestration, flow generation, documentation, and labeling, then releases fully regenerated datasets with corrected ground truth. This makes it a central source when motivating the need for verified labeling logic and when discussing benchmark validity across multiple IDS datasets.

### Evaluating ML-Based Anomaly Detection Across Datasets of Varied Integrity: A Case Study
- **Authors:** Adrian Pekar, Richard Jozsa
- **Year:** 2024
- **Publication venue:** Computer Networks, 251, 110617
- **DOI:** 10.1016/j.comnet.2024.110617
- **Official publisher page:** https://www.sciencedirect.com/science/article/pii/S1389128624004493
- **Direct PDF download:** https://arxiv.org/pdf/2401.16843.pdf
- **Why this paper is in the library:** It compares Random Forest anomaly detection across the original CICIDS2017, the WTMC‑2021 and CRiSIS‑2022 corrected variants, and two NFStream‑based reconstructions, explicitly asking how data integrity affects ML performance. This is useful for framing your own work within the broader question of whether benchmark corrections materially change IDS conclusions or simply refine existing results.

---

## Feature Selection

### CICIDS2017 Dataset Feature Analysis With Information Gain for Anomaly Detection
- **Authors:** Kurniabudi, Deris Stiawan, Darmawijoyo, Mohd Yazid Bin Idris, Alwi M. Bamhdi, Rahmat Budiarto
- **Year:** 2020
- **Publication venue:** IEEE Access
- **DOI:** 10.1109/ACCESS.2020.3009843
- **Official publisher page:** https://ieeexplore.ieee.org/document/9142219
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page
- **Why this paper is in the library:** It ranks CICIDS2017 flow features using Information Gain and evaluates several classical classifiers on different subsets, explicitly considering both accuracy and computational cost. This gives you a well‑cited, filter‑based feature selection baseline to reference when motivating your own feature engineering choices.

### An Effective Classifier Model for Imbalanced Network Attack Data
- **Author:** Gürcan Çetin
- **Year:** 2022
- **Publication venue:** Computers, Materials & Continua
- **DOI:** 10.32604/cmc.2022.031734
- **Official publisher page:** https://www.techscience.com/cmc/v73n3/49109
- **Direct PDF download:** https://www.techscience.com/cmc/v73n3/49109/pdf
- **Why this paper is in the library:** It uses a genetic‑algorithm wrapper to jointly select features and base classifiers on CICIDS2017 under heavy class imbalance, then employs an MLP‑based ensemble to improve minority‑class performance. This provides a concrete evolutionary feature‑selection and ensemble design example tailored to CICIDS2017 that you can draw on when discussing wrapper and meta‑heuristic approaches.

---

## Machine Learning and Deep Learning

### Benchmarking of Machine Learning for Anomaly Based Intrusion Detection Systems in the CICIDS2017 Dataset
- **Authors:** Ziadoon Kamil Maseer, Robiah Yusof, Nazrulazhar Bahaman, Salama A. Mostafa, Cik Feresa Mohd Foozy
- **Year:** 2021
- **Publication venue:** IEEE Access
- **DOI:** 10.1109/ACCESS.2021.3056614
- **Official publisher page:** https://ieeexplore.ieee.org/document/9324815
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page
- **Why this paper is in the library:** It systematically benchmarks multiple supervised and unsupervised machine learning algorithms on CICIDS2017 using a wide range of evaluation metrics, going beyond simple accuracy. This gives you a structured classical‑ML reference point for how different model families behave on the dataset and which metrics are commonly reported.

### Analyzing Deep Learning Model Performance for Intrusion Detection on CIC-IDS2017 Dataset
- **Authors:** M. S. Sakib, N. Tabassum
- **Year:** 2025
- **Publication venue:** SSRN preprint
- **DOI:** 10.2139/ssrn.5217054
- **Official publisher page:** https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5217054
- **Direct PDF download:** PDF via the “Download Original” link on the SSRN abstract page
- **Why this paper is in the library:** It evaluates a range of deep architectures (MLP, 1D‑CNN, LSTM, CNN+LSTM, GRU, BiLSTM, CNN+BiLSTM, DBN) on CIC-IDS2017 with explicit preprocessing steps for handling missing, infinite, and skewed feature values. This gives you a focused deep‑learning comparison on CICIDS2017 that you can use to situate your own architecture choices relative to contemporary DL‑based IDS work.

---

## Evaluation and Generalization

### Transferability of Machine Learning Models Learned from Public Intrusion Detection Datasets: The CICIDS2017 Case Study
- **Authors:** Marta Catillo, Andrea Del Vecchio, Antonio Pecchia, Umberto Villano
- **Year:** 2022
- **Publication venue:** Software Quality Journal
- **DOI:** 10.1007/s11219-022-09587-0
- **Official publisher page:** https://link.springer.com/article/10.1007/s11219-022-09587-0
- **Direct PDF download:** https://ultraviolet.ding.unisannio.it/villano/papers/sqj2022.pdf
- **Why this paper is in the library:** It trains DoS detectors on CICIDS2017 and evaluates them on a separate USB‑IDS‑1 dataset, explicitly analyzing how high benchmark scores fail to transfer to a different yet related environment. This is important for motivating careful train/test splitting, cross‑dataset testing, and deployment‑oriented evaluation in your own NIDS work.

---

## Class Imbalance

### Data Generative Model to Detect the Anomalies for IDS Imbalance CICIDS2017 Dataset
- **Authors:** Azhari Shouni Barkah, Siti Rahayu Selamat, Zaheera Zainal Abidin, Rizki Wahyudi
- **Year:** 2023
- **Publication venue:** TEM Journal
- **DOI:** 10.18421/TEM121-11
- **Official publisher page:** https://www.temjournal.com/content/121/TEMJournalFebruary2023.html
- **Direct PDF download:** https://www.temjournal.com/content/121/TEMJournalFebruary2023_80_89.pdf
- **Why this paper is in the library:** It applies a conditional GAN‑based approach to oversample minority attack classes in CICIDS2017 and reports improved performance on heavily under‑represented attacks such as Bot, Web attacks, and Heartbleed. This provides a concrete generative‑rebalancing strategy tailored to CICIDS2017’s extreme class imbalance that you can reference when discussing minority‑class treatment.

### CSE-IDS: Using Cost-Sensitive Deep Learning and Ensemble Algorithms to Handle Class Imbalance in Network-Based Intrusion Detection Systems
- **Authors:** Neha Gupta, Varsha Jindal, Poonam Bedi
- **Year:** 2022
- **Publication venue:** Computers & Security
- **DOI:** 10.1016/j.cose.2021.102499
- **Official publisher page:** https://www.sciencedirect.com/science/article/pii/S0167404821003230
- **Direct PDF download:** PDF via “Download PDF” on the Computers & Security article page
- **Why this paper is in the library:** It proposes a three‑layer NIDS design that uses cost‑sensitive deep learning and ensemble methods to prioritize minority attack classes and control false alarms across multiple datasets. This gives you a peer‑reviewed example of cost‑sensitive, class‑imbalance‑aware NIDS design that can inform severity‑ or risk‑aware modeling decisions.

---

## Reinforcement Learning

### Enhancing Intrusion Detection System Performance Using Reinforcement Learning: A Fairness-Aware Comparative Study on NSL-KDD and CICIDS2017
- **Authors:** Arta Yudhi, Suzani Mohamad Samuri, Nesi Syafitri
- **Year:** 2025
- **Publication venue:** Journal of Applied Engineering and Technological Science (JAETS), Vol. 7, No. 1
- **DOI:** 10.37385/jaets.v7i1.8819
- **Official publisher page:** https://journal.yrpipku.com/index.php/jaets/article/view/8819
- **Direct PDF download:** PDF via the “Download Original” or “PDF” link on the JAETS article page
- **Why this paper is in the library:** It implements Q‑Learning, DQN, and PPO on NSL‑KDD and CICIDS2017 under a fairness‑aware evaluation framework that emphasizes MCC over raw accuracy, highlighting how RL paradigms cope with evolving attack patterns and class imbalance. This provides a technically explicit RL comparison where RL is treated as a serious IDS design choice, aligned with your interest in meaningful RL applications.

---

## Risk- and Severity-Aware Intrusion Detection

### Risk Based Intrusion Detection System in Software Defined Networking
- **Author:** A. Chetouane (as cited in the literature chapter; not re-checked)
- **Year:** 2024
- **Publication venue:** Concurrency and Computation: Practice and Experience, 36(9), e7988
- **Why this paper is in the library:** It develops a risk‑based intrusion detection strategy for SDN that explicitly considers the impact and criticality of different threats, offering a severity‑aware perspective that you can connect to cost‑sensitive or risk‑aware NIDS design. Even though it may not be CICIDS2017‑specific, it anchors your discussion of risk‑ and severity‑aware IDS in a recent SDN context.

---

## Reading Priority

### Tier 1 – Essential Foundation
- Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization (Sharafaldin et al., 2018)
- Troubleshooting an Intrusion Detection Dataset: The CICIDS2017 Case Study (Engelen et al., 2021)
- Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes (Lanvin et al., 2022)
- Network Intrusion Detection: A Comprehensive Analysis of CICIDS2017 / LYCOS-IDS2017 (Rosay et al., 2022)

### Tier 2 – Methodology and Design
- Error Prevalence in NIDS Datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018 (Liu et al., 2022)
- Evaluating ML-Based Anomaly Detection Across Datasets of Varied Integrity: A Case Study (Pekar & Jozsa, 2024)
- CICIDS2017 Dataset Feature Analysis With Information Gain for Anomaly Detection (Kurniabudi et al., 2020)
- An Effective Classifier Model for Imbalanced Network Attack Data (Çetin, 2022)
- Benchmarking of Machine Learning for Anomaly Based Intrusion Detection Systems in the CICIDS2017 Dataset (Maseer et al., 2021)
- Analyzing Deep Learning Model Performance for Intrusion Detection on CIC-IDS2017 Dataset (Sakib & Tabassum, 2025)
- Transferability of Machine Learning Models Learned from Public Intrusion Detection Datasets: The CICIDS2017 Case Study (Catillo et al., 2022)

### Tier 3 – Supporting and Specialized Topics
- Data Generative Model to Detect the Anomalies for IDS Imbalance CICIDS2017 Dataset (Barkah et al., 2023)
- CSE-IDS: Using Cost-Sensitive Deep Learning and Ensemble Algorithms to Handle Class Imbalance in Network-Based Intrusion Detection Systems (Gupta et al., 2022)
- Enhancing Intrusion Detection System Performance Using Reinforcement Learning: A Fairness-Aware Comparative Study on NSL-KDD and CICIDS2017 (Yudhi Arta et al., 2025)
- Risk Based Intrusion Detection System in Software Defined Networking (Chetouane et al., 2024)

---

## Added in the December 2026 Literature Check

These papers are outside the 46-study corpus. Preprints have not been peer reviewed.

| Paper | Venue | Why it matters |
|---|---|---|
| Cantone, Marrocco & Bria (2024), Machine learning in network intrusion detection: A cross-dataset generalization study | IEEE Access, 10.1109/ACCESS.2024.3472907 | Transfer and mRMR selection on original and LycoS-repaired 2017 and 2018 data |
| Vitorino et al. (2024), Reliable feature selection for adversarially robust cyber-attack detection | Annals of Telecommunications, 10.1007/s12243-024-01047-z | Five selectors on original and corrected CICIDS2017 |
| Flood, Engelen, Aspinall & Desmet (2024), Bad design smells in benchmark NIDS datasets | IEEE EuroS&P 2024 | Design faults in seven benchmark datasets |
| Moczkodan & Ragab (2026), Do transformers actually help intrusion detection? | arXiv 2606.11098 | Random, time and conversation splits on the original release |
| Campos (2026), An empirical evaluation of validation practices for machine learning-based network intrusion detection | arXiv 2611.36399 | Campaign-level splits on original and CNS-2022 data |
| Kotnis (2026), Beyond near-perfect scores (RobustNIDS) | Zenodo preprint, 10.5281/zenodo.25449435 | Four splits on corrected CICIDS2017 |
| Zaro (2026), Adversarial robustness is not zero-day generalization | arXiv 2611.00713 | Unseen attack families on the CNS-2022 releases |
| Pietikäinen (2026), flowlint: Auditing network intrusion detection datasets from the feature table alone | arXiv 2612.12931 | Capture faults that remain in corrected data |
| Aljaloud & Alshammari, Failure modes in machine learning-based intrusion detection | Heliyon, 10.1016/j.heliyon.2026.e45839 | Day and host holdout; abstract read only |
| Berhili, Chaieb & Benabdellah, How evaluation protocol choices inflate intrusion detection accuracy | Computers & Security, 10.1016/j.cose.2026.105218 | Ranks protocol biases; full text not read |
