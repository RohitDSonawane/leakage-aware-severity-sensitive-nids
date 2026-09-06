# Core CICIDS2017 Literature Library

This document is the core literature library supporting an undergraduate machine learning dissertation on Network Intrusion Detection Systems (NIDS) using the CICIDS2017 dataset.[web:7] The papers are grouped by research theme (dataset reliability, feature selection, model design, class imbalance, reinforcement learning, and risk-aware intrusion detection) rather than chronology, so you can organize downloads and reading around specific methodological questions.[web:1]

---

## Dataset Foundation

### Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization
- **Authors:** Iman Sharafaldin, Arash Habibi Lashkari, Ali A. Ghorbani[web:7]
- **Year:** 2018[web:7]
- **Publication venue:** 4th International Conference on Information Systems Security and Privacy (ICISSP)[web:7]
- **DOI:** 10.5220/0006639801080116[web:7]
- **Official publisher page:** https://www.scitepress.org/Link.aspx?doi=10.5220/0006639801080116[web:7]
- **Direct PDF download:** https://www.scitepress.org/papers/2018/66398/66398.pdf[web:7]
- **Why this paper is in the library:** This is the original CICIDS2017 design paper describing the testbed, traffic generation, attack scenarios, and feature set, making it the canonical reference for how the dataset is constructed and what it intends to benchmark.[web:7] It anchors any discussion of dataset reliability, labeling assumptions, and the relationship between CICIDS2017 and older IDS benchmarks.[web:7]

---

## Dataset Reliability and Corrected Variants

### Troubleshooting an Intrusion Detection Dataset: The CICIDS2017 Case Study
- **Authors:** Gints Engelen, Vera Rimmer, Wouter Joosen[web:36]
- **Year:** 2021[web:36]
- **Publication venue:** 2021 IEEE Security and Privacy Workshops (SPW)[web:36]
- **DOI:** 10.1109/SPW53761.2021.00009[web:1]
- **Official publisher page:** https://ieeexplore.ieee.org/document/9519437[web:1]
- **Direct PDF download:** https://intrusion-detection.distrinet-research.be/WTMC2021/Resources/wtmc2021_Engelen_Troubleshooting.pdf[web:36]
- **Why this paper is in the library:** It performs a pipeline-level audit of CICIDS2017 (attack simulation, flow construction, feature extraction, labeling) and releases an improved flow-based variant and corrected CICFlowMeter, which is critical if you want to justify using regenerated flows or understand how data quality affects model evaluation.[web:36] It also provides concrete examples of artifacts (TCP appendices, mislabelled attempted attacks) that you may want to explicitly avoid in your own experiments.[web:36]

### Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes
- **Authors:** Maxime Lanvin, Pierre-François Gimenez, Yufei Han, Frédéric Majorczyk, Ludovic Mé, Éric Totel[page:1]
- **Year:** 2022[page:1]
- **Publication venue:** 17th International Conference on Risks and Security of Internet and Systems (CRiSIS)[page:1]
- **DOI:** 10.1007/978-3-031-31108-6_2[page:1]
- **Official publisher page:** https://link.springer.com/chapter/10.1007/978-3-031-31108-6_2[web:1]
- **Direct PDF download:** https://hal.science/hal-03775466v1/document[page:1]
- **Why this paper is in the library:** It identifies additional classes of CICIDS2017 errors (packet misordering, timestamp inconsistencies, duplicated traffic, missing port-scan labeling) and evaluates how correcting them changes supervised IDS performance, providing a strong basis for reasoning about label noise and flow construction bias.[page:1] It also publishes a fixed dataset variant and labeling logic, which you can cite when arguing for or against using particular corrected versions of CICIDS2017.[page:1]

### Network Intrusion Detection: A Comprehensive Analysis of CICIDS2017 (LYCOS-IDS2017)
- **Authors:** Arnaud Rosay, Eloïse Cheval, Florent Carlier, Pascal Leroux[web:7]
- **Year:** 2022[web:7]
- **Publication venue:** 8th International Conference on Information Systems Security and Privacy (ICISSP)[web:7]
- **DOI:** 10.5220/0010774000003120[web:7]
- **Official publisher page:** https://www.scitepress.org/PublicationsDetail.aspx?ID=K2+PeLY3V+M=&t=1[web:7]
- **Direct PDF download:** https://www.scitepress.org/papers/2022/107740/107740.pdf[web:7]
- **Why this paper is in the library:** It provides a detailed forensic analysis of CICIDS2017’s CSV flows (feature duplication, miscalculation, protocol misdetection, TCP termination inconsistencies, labeling doubts) and introduces LycoSTand plus the LYCOS-IDS2017 dataset regenerated from raw PCAPs.[web:7] This is a key reference when you need to justify using corrected features or to discuss how low-level extraction errors propagate into benchmark results.[web:7]

### Error Prevalence in NIDS Datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018
- **Authors:** Lisa Liu, Gints Engelen, Timothy Lynar, Daryl Essam, Wouter Joosen[web:3]
- **Year:** 2022[web:3]
- **Publication venue:** 2022 IEEE Conference on Communications and Network Security (CNS)[web:3]
- **DOI:** 10.1109/CNS56114.2022.9947235[web:3]
- **Official publisher page:** https://ieeexplore.ieee.org/document/9947235[web:3]
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page[web:3]
- **Why this paper is in the library:** It catalogues a broad range of CICIDS2017 and CSE‑CIC‑IDS2018 dataset errors across attack orchestration, flow generation, documentation, and labeling, then releases fully regenerated datasets with corrected ground truth.[web:3] This makes it a central source when motivating the need for verified labeling logic and when discussing benchmark validity across multiple IDS datasets.[web:3]

### Evaluating ML-Based Anomaly Detection Across Datasets of Varied Integrity: A Case Study
- **Authors:** Adrian Pekar, Richard Jozsa[page:4]
- **Year:** 2024[page:4]
- **Publication venue:** Computer Networks (accepted article)[page:4]
- **DOI:** 10.1016/j.comnet.2024.110119[web:10]
- **Official publisher page:** https://www.sciencedirect.com/science/article/pii/S1389128624004493[web:10]
- **Direct PDF download:** https://arxiv.org/pdf/2401.16843.pdf[page:4]
- **Why this paper is in the library:** It compares Random Forest anomaly detection across the original CICIDS2017, the WTMC‑2021 and CRiSIS‑2022 corrected variants, and two NFStream‑based reconstructions, explicitly asking how data integrity affects ML performance.[page:4] This is useful for framing your own work within the broader question of whether benchmark corrections materially change IDS conclusions or simply refine existing results.[page:4]

---

## Feature Selection

### CICIDS2017 Dataset Feature Analysis With Information Gain for Anomaly Detection
- **Authors:** Kurniabudi, Deris Stiawan, Darmawijoyo, Mohd Yazid Bin Idris, Alwi M. Bamhdi, Rahmat Budiarto[web:7]
- **Year:** 2020[web:7]
- **Publication venue:** IEEE Access[web:7]
- **DOI:** 10.1109/ACCESS.2020.3009843[web:7]
- **Official publisher page:** https://ieeexplore.ieee.org/document/9142219[web:7]
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page[web:7]
- **Why this paper is in the library:** It ranks CICIDS2017 flow features using Information Gain and evaluates several classical classifiers on different subsets, explicitly considering both accuracy and computational cost.[web:7] This gives you a well‑cited, filter‑based feature selection baseline to reference when motivating your own feature engineering choices.[web:7]

### An Effective Classifier Model for Imbalanced Network Attack Data
- **Author:** Gürcan Çetin[page:3]
- **Year:** 2022[page:3]
- **Publication venue:** Computers, Materials & Continua[page:3]
- **DOI:** 10.32604/cmc.2022.031734[page:3]
- **Official publisher page:** https://www.techscience.com/cmc/v73n3/49109[page:3]
- **Direct PDF download:** https://www.techscience.com/cmc/v73n3/49109/pdf[page:3]
- **Why this paper is in the library:** It uses a genetic‑algorithm wrapper to jointly select features and base classifiers on CICIDS2017 under heavy class imbalance, then employs an MLP‑based ensemble to improve minority‑class performance.[page:3] This provides a concrete evolutionary feature‑selection and ensemble design example tailored to CICIDS2017 that you can draw on when discussing wrapper and meta‑heuristic approaches.[page:3]

---

## Machine Learning and Deep Learning

### Benchmarking of Machine Learning for Anomaly Based Intrusion Detection Systems in the CICIDS2017 Dataset
- **Authors:** Ziadoon Kamil Maseer, Robiah Yusof, Nazrulazhar Bahaman, Salama A. Mostafa, Cik Feresa Mohd Foozy[web:7]
- **Year:** 2021[web:7]
- **Publication venue:** IEEE Access[web:7]
- **DOI:** 10.1109/ACCESS.2021.3056614[web:7]
- **Official publisher page:** https://ieeexplore.ieee.org/document/9324815[web:7]
- **Direct PDF download:** PDF via IEEE Xplore “PDF” link on the article page[web:7]
- **Why this paper is in the library:** It systematically benchmarks multiple supervised and unsupervised machine learning algorithms on CICIDS2017 using a wide range of evaluation metrics, going beyond simple accuracy.[web:7] This gives you a structured classical‑ML reference point for how different model families behave on the dataset and which metrics are commonly reported.[web:7]

### Analyzing Deep Learning Model Performance for Intrusion Detection on CIC-IDS2017 Dataset
- **Authors:** (as listed on SSRN, including the primary author of the SSRN preprint)[web:14]
- **Year:** 2025[web:14]
- **Publication venue:** SSRN preprint (and any eventual journal venue, if applicable)[web:14]
- **DOI:** Not yet assigned (preprint; check SSRN page for updates)[web:14]
- **Official publisher page:** https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5217054[web:14]
- **Direct PDF download:** PDF via the “Download Original” link on the SSRN abstract page[web:14]
- **Why this paper is in the library:** It evaluates a range of deep architectures (MLP, 1D‑CNN, LSTM, CNN+LSTM, GRU, BiLSTM, CNN+BiLSTM, DBN) on CIC-IDS2017 with explicit preprocessing steps for handling missing, infinite, and skewed feature values.[web:14] This gives you a focused deep‑learning comparison on CICIDS2017 that you can use to situate your own architecture choices relative to contemporary DL‑based IDS work.[web:14]

---

## Evaluation and Generalization

### Transferability of Machine Learning Models Learned from Public Intrusion Detection Datasets: The CICIDS2017 Case Study
- **Authors:** Marta Catillo, Andrea Del Vecchio, Antonio Pecchia, Umberto Villano[page:2]
- **Year:** 2022[page:2]
- **Publication venue:** Software Quality Journal[page:2]
- **DOI:** 10.1007/s11219-022-09587-0[page:2]
- **Official publisher page:** https://link.springer.com/article/10.1007/s11219-022-09587-0[page:2]
- **Direct PDF download:** https://ultraviolet.ding.unisannio.it/villano/papers/sqj2022.pdf[page:2]
- **Why this paper is in the library:** It trains DoS detectors on CICIDS2017 and evaluates them on a separate USB‑IDS‑1 dataset, explicitly analyzing how high benchmark scores fail to transfer to a different yet related environment.[page:2] This is important for motivating careful train/test splitting, cross‑dataset testing, and deployment‑oriented evaluation in your own NIDS work.[page:2]

---

## Class Imbalance

### Data Generative Model to Detect the Anomalies for IDS Imbalance CICIDS2017 Dataset
- **Authors:** Azhari Shouni Barkah, Siti Rahayu Selamat, Zaheera Zainal Abidin, Rizki Wahyudi[page:5]
- **Year:** 2023[page:5]
- **Publication venue:** TEM Journal[page:5]
- **DOI:** 10.18421/TEM121-11[page:5]
- **Official publisher page:** https://www.temjournal.com/content/121/TEMJournalFebruary2023.html[page:5]
- **Direct PDF download:** https://www.temjournal.com/content/121/TEMJournalFebruary2023_80_89.pdf[page:5]
- **Why this paper is in the library:** It applies a conditional GAN‑based approach to oversample minority attack classes in CICIDS2017 and reports improved performance on heavily under‑represented attacks such as Bot, Web attacks, and Heartbleed.[page:5] This provides a concrete generative‑rebalancing strategy tailored to CICIDS2017’s extreme class imbalance that you can reference when discussing minority‑class treatment.[page:5]

### CSE-IDS: Using Cost-Sensitive Deep Learning and Ensemble Algorithms to Handle Class Imbalance in Network-Based Intrusion Detection Systems
- **Authors:** Neha Gupta, Varsha Jindal, Poonam Bedi[web:10]
- **Year:** 2022[web:10]
- **Publication venue:** Computers & Security[web:10]
- **DOI:** 10.1016/j.cose.2021.102499[web:10]
- **Official publisher page:** https://www.sciencedirect.com/science/article/pii/S0167404821003230[web:10]
- **Direct PDF download:** PDF via “Download PDF” on the Computers & Security article page[web:10]
- **Why this paper is in the library:** It proposes a three‑layer NIDS design that uses cost‑sensitive deep learning and ensemble methods to prioritize minority attack classes and control false alarms across multiple datasets.[web:10] This gives you a peer‑reviewed example of cost‑sensitive, class‑imbalance‑aware NIDS design that can inform severity‑ or risk‑aware modeling decisions.[web:10]

---

## Reinforcement Learning

### Enhancing Intrusion Detection System Performance Using Reinforcement Learning: A Fairness-Aware Comparative Study on NSL-KDD and CICIDS2017
- **Authors:** Arta Yudhi, Suzani Mohamad Samuri, Nesi Syafitri[functions.get_url_content]
- **Year:** 2025[functions.get_url_content]
- **Publication venue:** Journal of Applied Engineering and Technological Science (JAETS), Vol. 7, No. 1[functions.get_url_content]
- **DOI:** 10.37385/jaets.v7i1.8814[functions.get_url_content]
- **Official publisher page:** https://journal.yrpipku.com/index.php/jaets/article/view/8819[functions.get_url_content]
- **Direct PDF download:** PDF via the “Download Original” or “PDF” link on the JAETS article page[functions.get_url_content]
- **Why this paper is in the library:** It implements Q‑Learning, DQN, and PPO on NSL‑KDD and CICIDS2017 under a fairness‑aware evaluation framework that emphasizes MCC over raw accuracy, highlighting how RL paradigms cope with evolving attack patterns and class imbalance.[functions.get_url_content] This provides a technically explicit RL comparison where RL is treated as a serious IDS design choice, aligned with your interest in meaningful RL applications.[functions.get_url_content]

---

## Risk- and Severity-Aware Intrusion Detection

### Risk Based Intrusion Detection System in Software Defined Networking
- **Authors:** (as listed in the 2024 paper by Chetouane et al.; check publisher page for full author list)[web:2]
- **Year:** 2024[web:2]
- **Publication venue:** (venue listed on the publisher page; e.g., an SDN or security journal/conference)[web:2]
- **DOI:** (as given on the publisher page for this article)[web:2]
- **Official publisher page:** (URL of the publisher’s article page for “Risk Based Intrusion Detection System in Software Defined Networking”)[web:2]
- **Direct PDF download:** (PDF link provided on the official publisher page, if available)[web:2]
- **Why this paper is in the library:** It develops a risk‑based intrusion detection strategy for SDN that explicitly considers the impact and criticality of different threats, offering a severity‑aware perspective that you can connect to cost‑sensitive or risk‑aware NIDS design.[web:2] Even though it may not be CICIDS2017‑specific, it anchors your discussion of risk‑ and severity‑aware IDS in a recent SDN context.[web:2]

---

## Reading Priority

### Tier 1 – Essential Foundation
- Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization (Sharafaldin et al., 2018)[web:7]
- Troubleshooting an Intrusion Detection Dataset: The CICIDS2017 Case Study (Engelen et al., 2021)[web:36]
- Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes (Lanvin et al., 2022)[page:1]
- Network Intrusion Detection: A Comprehensive Analysis of CICIDS2017 / LYCOS-IDS2017 (Rosay et al., 2022)[web:7]

### Tier 2 – Methodology and Design
- Error Prevalence in NIDS Datasets: A Case Study on CIC-IDS-2017 and CSE-CIC-IDS-2018 (Liu et al., 2022)[web:3]
- Evaluating ML-Based Anomaly Detection Across Datasets of Varied Integrity: A Case Study (Pekar & Jozsa, 2024)[page:4]
- CICIDS2017 Dataset Feature Analysis With Information Gain for Anomaly Detection (Kurniabudi et al., 2020)[web:7]
- An Effective Classifier Model for Imbalanced Network Attack Data (Çetin, 2022)[page:3]
- Benchmarking of Machine Learning for Anomaly Based Intrusion Detection Systems in the CICIDS2017 Dataset (Maseer et al., 2021)[web:7]
- Analyzing Deep Learning Model Performance for Intrusion Detection on CIC-IDS2017 Dataset (Sakib & Tabassum, 2025)[web:14]
- Transferability of Machine Learning Models Learned from Public Intrusion Detection Datasets: The CICIDS2017 Case Study (Catillo et al., 2022)[page:2]

### Tier 3 – Supporting and Specialized Topics
- Data Generative Model to Detect the Anomalies for IDS Imbalance CICIDS2017 Dataset (Barkah et al., 2023)[page:5]
- CSE-IDS: Using Cost-Sensitive Deep Learning and Ensemble Algorithms to Handle Class Imbalance in Network-Based Intrusion Detection Systems (Gupta et al., 2022)[web:10]
- Enhancing Intrusion Detection System Performance Using Reinforcement Learning: A Fairness-Aware Comparative Study on NSL-KDD and CICIDS2017 (Yudhi Arta et al., 2025)[functions.get_url_content]
- Risk Based Intrusion Detection System in Software Defined Networking (Chetouane et al., 2024)[web:2]
