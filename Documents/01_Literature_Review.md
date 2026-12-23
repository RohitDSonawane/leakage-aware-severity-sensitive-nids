# Chapter 2: Literature Review

> **Scope note (corrected 2026-12-23).** This chapter reviews the project's first 14 studies in detail. The later survey covers 46 studies, and its appraisal replaces any corpus-wide count made here. Chetouane (2024) is discussed below but is not in the 46-study corpus. Statements that no study did something apply to the reviewed corpus only.

## 2.1 Introduction

Network Intrusion Detection Systems (NIDS) serve as a critical line of defence in modern network security architectures, tasked with distinguishing malicious traffic from legitimate network activity. Over the past decade, the research community has increasingly adopted machine learning (ML) and deep learning (DL) techniques to automate this classification task, moving beyond signature-based detection toward anomaly-based and behavioural approaches capable of identifying previously unseen threats (Maseer et al., 2021). Among the publicly available benchmarks that underpin this body of work, the CICIDS2017 dataset—released by the Canadian Institute for Cybersecurity at the University of New Brunswick—has become one of the most widely cited evaluation platforms, offering realistic multi-vector attack traffic captured over a five-day period alongside 80 statistical flow-level features extracted by the CICFlowMeter tool (Sharafaldin, Lashkari & Ghorbani, 2018).

However, a growing body of evidence reveals that the CICIDS2017 literature is afflicted by three systemic weaknesses that undermine the validity of many published results. First, multiple independent audits have uncovered structural errors in the dataset's flow extraction pipeline, labelling logic, and physical capture infrastructure, calling into question the ground-truth labels upon which supervised models are trained (Engelen, Rimmer & Joosen, 2021; Lanvin et al., 2022; Rosay et al., 2022; Pekar & Jozsa, 2024). Second, many evaluations split the data at row level or do not state their split, so conversation-level leakage cannot be ruled out, and models trained on CICIDS2017 can fail when moved to another testbed (Catillo et al., 2022). Third, the extreme class imbalance inherent in the dataset—where benign traffic exceeds the rarest attack class by a factor of over 200,000:1—renders aggregate accuracy a misleading performance indicator, masking complete detection failure on minority attack categories (Çetin, 2022; Gupta, Jindal & Bedi, 2022).

This chapter reviews the existing literature across seven thematic domains: (1) dataset foundation and design, (2) dataset reliability and corrected variants, (3) feature selection and dimensionality reduction, (4) supervised machine learning and deep learning classification, (5) model transferability and evaluation robustness, (6) class imbalance mitigation, and (7) reinforcement learning and risk-aware detection. For each domain, the review synthesises key findings, identifies methodological strengths and weaknesses, and situates the current project within the identified research gaps. A summary comparison table is provided at the conclusion.

---

## 2.2 Dataset Foundation: The CICIDS2017 Benchmark

Sharafaldin, Lashkari, and Ghorbani (2018) designed CICIDS2017 to address the critical absence of a modern, publicly available, fully labelled NIDS benchmark. Prior datasets—including DARPA98, KDD Cup 99, and NSL-KDD—suffered from outdated attack signatures, heavy anonymisation that removed payload metadata, and artificial traffic generation that failed to reflect contemporary network environments. CICIDS2017 was captured over five consecutive days (3–7 July 2017) on a purpose-built enterprise testbed comprising 12 victim machines (spanning Windows, Ubuntu, and macOS operating systems), a Fortinet firewall, and a dedicated attack network running Kali Linux. A Java-based behavioural profiling agent (B-Profile) simulated 25 human users across HTTP, HTTPS, FTP, SSH, and email protocols to generate realistic background noise.

The dataset encompasses seven major attack families: Brute Force (FTP-Patator, SSH-Patator), Denial of Service (Slowloris, Slowhttptest, Hulk, GoldenEye), Heartbleed, Web Attacks (Brute Force, XSS, SQL Injection), Infiltration, Botnet (ARES), DDoS (LOIC), and PortScan (Nmap). Each attack was scheduled on a specific weekday—Monday served as a benign baseline—and raw PCAP captures were processed by CICFlowMeter to produce 80 statistical flow features per record. Using Random Forest Regressor feature importance, the authors identified flow inter-arrival time statistics, TCP initial window sizes, and packet length distributions as the most discriminative features across attack families.

The original benchmarking evaluation reported Random Forest as the top classifier (Pr = 0.98, Rc = 0.97, F1 = 0.97), followed by ID3 Decision Trees (F1 = 0.98, but with higher latency), while Naive Bayes collapsed entirely (Rc = 0.04) due to violated feature independence assumptions (Sharafaldin et al., 2018).

**Critical assessment.** Despite its foundational value, the original paper exhibits significant methodological shortcomings. It reports only macro/weighted-average metrics without per-class breakdowns, obscuring near-zero detection rates on extreme minority classes such as Infiltration (36 samples) and Heartbleed (11 samples). The train/test split protocol is unspecified, and labelling was performed via coarse daily time-window schedules rather than per-flow ground-truth verification, creating systematic label noise. Furthermore, the day-of-week attack scheduling perfectly confounds capture day with attack label, a confound that subsequent literature has largely failed to address.

---

## 2.3 Dataset Reliability and Corrected Variants

The most consequential development in CICIDS2017 research has been the discovery—by at least four independent research groups—that the original dataset contains structural errors at every stage of its creation pipeline: attack simulation, flow construction, packet capture, labelling, and feature extraction.

### 2.3.1 CICFlowMeter Flow Construction Bugs

Engelen, Rimmer, and Joosen (2021) performed the first comprehensive pipeline-level audit of CICIDS2017, revealing that CICFlowMeter violates RFC 793 by terminating TCP flows upon encountering the first FIN packet rather than waiting for the complete two-way FIN exchange. This single coding error generated artificial 2-packet orphan flows—termed "TCP appendices"—that comprise **25.9% of the entire dataset** and exceed 50% in certain attack classes. Additionally, RST packets were completely ignored for flow termination, and coarse IP-address-plus-time-window labelling mislabelled failed TCP handshakes and rejected Botnet C2 connections as active attacks.

When Engelen et al. corrected these errors and introduced a payload filter (requiring forward data transfer for active attack labels), the class distribution shifted dramatically. Web Brute Force dropped from 1,507 to 151 flows (90% were empty TCP handshakes), Web Attack XSS dropped from 652 to 27 flows (96% had zero payload), and a new "ATTEMPTED" category absorbed 447,362 reclassified flows. Critically, Random Forest performance on the corrected dataset *improved* for previously failing minority classes: Heartbleed F1 rose from 0.77 to 0.93, Web Brute Force from 0.77 to 0.95, and Web Attack XSS from 0.18 to 0.79. Yet the global weighted F1-score remained identical at 0.99 across all dataset versions, proving that aggregate metrics completely mask per-class failures.

### 2.3.2 Physical Capture Errors

Lanvin et al. (2022) uncovered a second layer of errors at the physical capture level. Race conditions during PCAP recording caused SYN-ACK packets to be written before SYN packets, inverting CICFlowMeter's 5-tuple direction assignment on approximately 4,000 flows. More significantly, misconfigured switch mirror ports duplicated an average of **4.5% of daily packets (~2.5 million packets weekly)**, with broadcast traffic duplicated up to 13 times. This duplication distorted inter-arrival time (IAT) statistics and packet rate features, confusing trained classifiers.

Most critically, Lanvin et al. discovered that an extensive Nmap port scan executed from a compromised host on Thursday afternoon (14:15–15:50) was **completely unlabelled** in both the original release and Engelen et al.'s relabelling, leaving over 38,000 active attack flows mislabelled as Benign. The authors demonstrated a phenomenon of **mutual error compensation**: the missing attack labels and the duplicated packet artifacts artificially offset each other, allowing prior studies to achieve false >99% accuracy on fundamentally broken data.

### 2.3.3 Feature Extraction Mathematical Bugs

Rosay, Cheval, Carlier, and Leroux (2022) conducted a source-code-level audit of CICFlowMeter and identified 21 to 34 specific mathematical bugs across the 80-feature schema. These included: integer division instead of floating-point division in 11 bulk/subflow rate features; backward bulk statistics being updated on every packet regardless of direction; the first packet length being double-counted in mean, standard deviation, and total length calculations; SYN/PSH and FIN/URG flag counters being swapped; and backward TCP initial window size storing the *final* window value rather than the initial one. Additionally, four features were exact duplicates (Average Packet Size = Packet Length Mean; Fwd Packet Length Mean = Fwd Segment Size Avg; Bwd Packet Length Mean = Bwd Segment Size Avg; Fwd Header Length = Fwd Header Length.1), and protocol detection relied on payload byte pattern matching rather than correct Ethertype/IP header parsing, causing ARP frames to be misclassified as IPv4.

Rosay et al. developed LycoSTand, a C-based flow extractor using Welford's algorithm for numerically stable statistics, and regenerated the entire dataset as LYCOS-IDS2017. The corrected features produced dramatic improvements across every tested algorithm: LDA accuracy rose from 88.10% to 96.59%, Linear SVM from 96.98% to 99.50%, and Random Forest reached 99.96% accuracy with an MCC of 0.9996. The re-extraction also changed flow termination and dropped Thursday afternoon, including all Infiltration flows, so the effect of formula repair alone is not established.

### 2.3.4 Flow Metering Tool Assessment

Pekar and Jozsa (2024) extended the dataset integrity investigation by comparing five CICIDS2017 variants (Original, WTMC-2021, CRiSIS-2022, and two new NFStream-based reconstructions) under identical Random Forest evaluation. Their critical insight was that **patched CICFlowMeter versions still contain a cache leak bug**: flows marked for FIN/RST expiration continue updating statistics in the cache for up to 120 seconds, producing unphysical TCP flag counts exceeding 100 per flow. NFStream, an open-source C/Python framework, eliminated all NaNs, negative values, and unphysical flag counts while aligning with NetFlow/IPFIX commercial hardware standards.

Random Forest scores were high but day-dependent: binary F1 ranged from 0.8709 to 1.0000 across the five variants. On Thursday it was 0.9404 on the original release, 0.9365 on WTMC-2021 and 0.9834 on CRiSIS-2022. Feature importances varied across variants while accuracy stayed high, so a high RF score is weak evidence of dataset correctness. Only simpler models (Naive Bayes, Decision Trees) exhibited the performance fluctuations that reveal data quality problems.

### 2.3.5 Synthesis of Corrected Variants

Table 2.1 summarises the main corrected variants and their respective contributions.

| Variant | Year | Key Corrections | Limitation |
|---|:---:|---|---|
| **WTMC-2021** (Engelen et al.) | 2021 | TCP FIN/RST teardown; payload filtering; ATTEMPTED label | Random train/test split; cache leak persists |
| **CRiSIS-2022** (Lanvin et al.) | 2022 | PCAP reordering; packet deduplication; Thursday PortScan relabelling | Simplified binary/sampled evaluation; no conversation-split |
| **LYCOS-IDS2017** (Rosay et al.) | 2022 | Feature math corrections (21-34 bugs); LycoSTand C extractor | No packet deduplication; dropped Infiltration |
| **CNS-2022** (Liu et al.) | 2022 | Patched CICFlowMeter; every attack relabelled, with an "Attempted" category; also covers CSE-CIC-IDS2018 | Flow and formula repairs not itemised; packet deduplication not reported |
| **NFS-2023-TE** (Pekar & Jozsa) | 2024 | NFStream extraction; NetFlow/IPFIX compliant TCP expiration | No group-by-conversation splitting |

No single variant addresses all error layers simultaneously, and none has achieved de facto standard status. The defensible position for any new study is to explicitly document which correction(s) are applied and to treat dataset provenance as a reportable experimental variable.

---

## 2.4 Feature Selection and Dimensionality Reduction

CICIDS2017's 78-80 flow features contain acknowledged redundancy (including exact duplicated columns), motivating systematic dimensionality reduction to improve computational efficiency, reduce memory overhead, and eliminate noisy or shortcut features.

### 2.4.1 Filter-Based Feature Selection: Information Gain

Kurniabudi et al. (2020) applied Information Gain (IG) entropy ranking to partition 77 CICIDS2017 features into seven discrete threshold groups (from Weight >= 0.6 to full-feature baseline). Their key finding was that **22 features** (Weight >= 0.4) achieved an optimal Random Forest accuracy of **99.86%** with an FPR of 0.003, matching full-feature performance while reducing execution time by over 60%. The top four globally discriminative features were Bwd Packet Length Min, Subflow Fwd Bytes, Total Length of Fwd Packets, and Fwd Packet Length Mean.

However, Information Gain is a univariate filter that evaluates features independently, ignoring multi-feature interactions. Because IG entropy is dominated by majority classes (Benign, DoS Hulk, PortScan), features critical for rare attacks received low weights (Weight < 0.3), causing Random Forest, Random Tree, and J48 to achieve **0% recall on Infiltration** when using 4-35 features. Only probabilistic models (Bayes Net, Naive Bayes) detected Infiltration when using 52+ features. The study was also conducted on uncorrected CICFlowMeter features, meaning that IG rankings may include features with known calculation bugs.

### 2.4.2 Wrapper-Based Feature Selection: Genetic Algorithms

Cetin (2022) addressed the limitations of filter methods by developing a joint Genetic Algorithm-based Feature Selection (GAbFS) and MLP stacking ensemble pipeline. Using an 84-bit binary chromosome—where bits 1-78 encode feature selection and bits 79-84 encode base classifier selection—the GA optimised for macro-averaged F1-score across 50 generations with a population of 30. The optimal solution selected **23 features** and four base classifiers (RF, DT, KNN, SVM), which were then stacked through a 3-hidden-layer MLP meta-classifier (105-55-28 neurons).

The GAbFS+MLP stacking ensemble achieved **Macro-F1 = 0.91** and **G-mean = 0.99**, outperforming Hard Voting (0.85), Soft Voting (0.87), and Weighted Voting (0.89). On minority classes, it achieved F1 = 1.00 on Heartbleed, F1 = 0.88 on Infiltration, and F1 = 0.86 on Bot. Resource savings were substantial: reducing features from 78 to 23 cut peak memory by 62.5% and accelerated Decision Tree inference by 4.4x.

**Critical comparison.** The evidence supports treating GA as a legitimate wrapper-based alternative to IG filters, but not as demonstrably superior in all respects. GA captures feature interactions that IG cannot, enabling superior minority-class detection (0.88 Infiltration recall vs. 0.00 for IG-selected subsets). However, GA requires significantly more computational overhead (50 generations x 30 population), and Cetin's GA selected Destination Port (Feature ID 1), which introduces shortcut learning risk (port 21 = FTP-Patator, port 22 = SSH-Patator). Both studies were conducted on uncorrected datasets with random train/test splits, leaving open the question of whether their feature rankings hold under corrected features and leakage-free evaluation.

---

## 2.5 Machine Learning and Deep Learning Classification

### 2.5.1 Classical Machine Learning Benchmarking

Maseer et al. (2021) established the most comprehensive classical ML benchmark on CICIDS2017, evaluating 10 algorithms across 31 hyperparameter configurations. Their key contributions were: (a) explicitly measuring training time (T1) and inference time (T2) alongside accuracy, and (b) demonstrating that supervised models overwhelmingly outperform unsupervised methods (F1 >= 98.8% vs. 37.36% for K-Means). Decision Trees emerged as the optimal speed-accuracy trade-off (99.49% accuracy, T1 = 1.23s, T2 = 1.12s), followed by Random Forest (99.54%, T1 = 9.38s) and 1-NN (99.49%, T1 = 11.13s). SVM suffered severe computational bottlenecks (T1 = 343.56s) with no accuracy advantage.

A critical finding was that class_weight='balanced' was *required* for RF, DT, and SVM to detect rare SQL Injection attacks, while CNN and SOM failed completely on SQL Injection regardless of configuration. This confirms that class imbalance handling is not optional but mandatory for multi-class NIDS evaluation.

### 2.5.2 Deep Learning Architecture Comparison

Sakib and Tabassum (2025) conducted a systematic comparison of 8 deep learning architectures (MLP, 1D CNN, LSTM, CNN+LSTM, GRU, BiLSTM, CNN+BiLSTM, and DBN) on binary and multi-class CICIDS2017 tasks. The hybrid **CNN+BiLSTM** architecture achieved top performance on complex multi-class tasks: F1 = 0.999941 on the Infiltration file, F1 = 0.992079 on Web Attacks, and F1 = 0.999618 on Brute Force. Standalone BiLSTM excelled on PortScan (F1 = 0.999895), Botnet (F1 = 0.995990), and DoS (F1 = 0.997216), while 1D CNN provided optimal DDoS detection with significantly lower training latency.

Deep Belief Networks (DBN) consistently underperformed (DDoS F1 = 0.6454), demonstrating that unsupervised RBM pre-training is ill-suited for tabular flow classification. The CNN+BiLSTM hybrid, while achieving near-perfect detection, suffered severe training latency (>9,000 seconds for multi-class DoS), making it impractical for environments requiring frequent model retraining.

**Critical assessment.** Maseer et al. used the original release with a row-level split; Sakib & Tabassum name neither the release nor the split. The Infiltration figure above is not evidence of rare-class detection: the paper's recall table repeats its accuracy table entry for entry, so the value reflects overall performance on a file in which only 36 of 288,602 rows are Infiltration. The near-perfect F1 scores reported for deep learning models must be interpreted cautiously: treating tabular CSV rows as 1D pseudo-sequences for CNN/LSTM architectures assumes a spatial locality in feature column ordering that does not exist in flow statistics. Column shuffling would alter CNN feature maps, yet this sensitivity was not tested. Additionally, no inference latency (T2) was reported by Sakib & Tabassum, leaving real-time deployment feasibility unverified.

---

## 2.6 Model Transferability and Evaluation Robustness

Catillo, Del Vecchio, Pecchia, and Villano (2022) provided one of the most important reality checks in NIDS literature by testing whether ML models trained on CICIDS2017 retain their performance when transferred to an independent testbed dataset. Decision Tree, Random Forest, and Deep Neural Network models trained on CICIDS2017's Wednesday DoS file achieved near-perfect recall (0.97-0.99) on held-out test splits—but collapsed catastrophically when evaluated on the independently collected USB-IDS-1 dataset (4.8 million flows).

The failure modes were attack-specific and defence-dependent:

- **Server defence collapse:** Enabling Apache mod_evasive (rate-limiting) reduced Random Forest Hulk attack recall from **0.98 to 0.00**—a complete detection failure. Enabling mod_reqtimeout (connection timeouts) reduced Slowloris recall from 0.80 to 0.13.
- **Slow DoS generalisation failure:** Even *without* server defences, DNN Slowloris recall dropped to 0.00 on the target dataset.
- **Zero-day failure:** All models failed completely on TCP Flood attacks (Recall <= 0.01) absent from the training data.

These results suggest that high benchmark accuracy on CICIDS2017 partly reflects conditions specific to its testbed. Standard server defence modules—which alter packet timing and flow lengths—were enough to make the trained detectors miss most attacks. This has profound implications for any study claiming deployment-ready NIDS performance based solely on CICIDS2017 evaluation.

---

## 2.7 Class Imbalance Mitigation

CICIDS2017 exhibits extreme class imbalance, with reported ratios reaching 206,645:1 (Benign vs. Heartbleed) and 3,600:1 (Normal vs. Infiltration in subsampled sets). Two primary mitigation strategies have been investigated: data-level resampling and algorithm-level cost-sensitive learning.

### 2.7.1 Generative Oversampling: Conditional GANs

Barkah et al. (2023) developed a Conditional Generative Adversarial Network (CGAN) with KL-Divergence regularisation to synthesise realistic flow instances for minority attack classes. The CGAN Generator (4-layer feedforward, trained for 2,000 epochs) generated targeted synthetic quotas: 92 instances for Heartbleed (from 8 real), 85 for SQL Injection (from 15 real), and 75 for Infiltration (from 25 real). Random Forest trained on the CGAN-balanced dataset achieved a weighted F1-score of 99.92%, with per-class results of F1 = 1.00 on Heartbleed, F1 = 0.95 on Infiltration, and F1 = 0.89 on SQL Injection—outperforming Borderline-SMOTE (99.90%), SVMSMOTE (99.90%), and SMOTEENN (99.87%).

However, the study's emphasis on weighted F1-score is methodologically problematic, as this metric is dominated by the 80.3% Benign majority class. Macro-F1 was not reported. Furthermore, no statistical validation (e.g., t-SNE visualisation or Wasserstein distance analysis) was conducted to verify that CGAN synthetic flows resemble real attack distributions rather than noise.

### 2.7.2 Cost-Sensitive Hierarchical Detection

Gupta, Jindal, and Bedi (2022) proposed CSE-IDS, a 3-layer hierarchical architecture combining Cost-Sensitive Deep Neural Networks (CSDNN) at Layer 1 for binary triage, XGBoost at Layer 2 for majority-class boosting, and Random Forest at Layer 3 for minority-class bagging. The cost-sensitive backpropagation incorporates inverse class-count weighting (lambda_t = 1/N_class_t) into gradient updates, preventing deep layers from ignoring minority gradients.

CSE-IDS achieved 92% recall on Web Attacks, 95% on Botnets, and 88% on Infiltration (CIR = 3600:1), while completing training in **274 seconds** compared to 155,836 seconds (43.2 hours) for baseline DNNs. Per-packet testing latency of 0.005 seconds enables line-rate processing. The false alarm rate was maintained below 5% through the dual-filter cascade architecture.

**Critical comparison.** Both approaches are evaluated on the original CICIDS2017 release, raising the concern flagged by Engelen et al. (2021) and Lanvin et al. (2022): oversampling minority classes whose labels are themselves erroneous (e.g., Web Attack XSS, where 96% of flows had zero payload) may amplify label noise rather than genuine attack signatures. The interaction between class-imbalance correction and dataset-quality correction remains an unresolved methodological question in the literature.

---

## 2.8 Reinforcement Learning for Intrusion Detection

Arta, Samuri, and Syafitri (2025) introduced a fairness-aware comparison of three Reinforcement Learning paradigms for NIDS: Tabular Q-Learning, Deep Q-Network (DQN), and Proximal Policy Optimization (PPO). By formulating network flow classification as a Markov Decision Process—where the state S_t is the flow feature vector, the action A_t is the classification decision, and the reward R_t provides positive feedback for correct classification and penalties for misclassification—the authors demonstrated that PPO significantly outperforms value-based methods on CICIDS2017, achieving **96.3% accuracy and 0.913 MCC** compared to DQN (92.7%, 0.864) and Q-Learning (82.4%, 0.695).

Tabular Q-Learning suffered catastrophic state-space explosion on the 80-dimensional feature space, generating 1,900 false positives and 1,550 false negatives. DQN's Experience Replay and Target Network stabilised learning but still produced higher error rates than PPO's clipped surrogate objective. The Matthews Correlation Coefficient proved far more sensitive than accuracy to error distribution shifts: Q-Learning's accuracy dropped 8.8% between NSL-KDD and CICIDS2017, while its MCC plummeted 14.1%.

**Critical assessment.** While RL-NIDS represents an emerging paradigm for adaptive threat detection, the current state of evidence does not yet establish RL as superior to well-tuned supervised ensemble baselines on static benchmarks. The MDP formalisation processes independent tabular rows sequentially, artificially imposing temporal state transitions that do not reflect true network flow dynamics. Furthermore, the exact reward function was omitted from the paper, limiting reproducibility. RL approaches are most compelling for online environments where concept drift requires continuous policy adaptation—a scenario not tested in this study.

---

## 2.9 Risk-Aware and Severity-Aware Intrusion Detection

Most CICIDS2017 literature treats intrusion detection as flat multi-class classification, ignoring that different attack types carry vastly different operational severity. An Infiltration or Heartbleed exploit poses far greater organisational risk than a port scan, yet both are treated equally in aggregate metrics. Chetouane (2024) frames intrusion detection in SDN environments through a risk-based lens, where detection is structured according to impact, danger, and operational criticality rather than purely statistical classification performance.

This risk-aware perspective exposes a gap in the reviewed literature. In the 46-study corpus, six studies weight classes during training, four of them by inverse class frequency, and two alert-triage studies weigh consequences downstream. None evaluates flow-level classifiers by a cost that reflects operational severity. A model scoring 99.5% overall accuracy while missing every Infiltration attempt provides a false sense of security. Severity-aware evaluation—weighting per-class recall by operational impact, incorporating false-alarm costs, and differentiating between high-severity (Heartbleed, Infiltration) and low-severity (PortScan) misclassifications—is largely absent from the surveyed literature and represents a genuine, addressable research gap.

---

## 2.10 Comparative Summary

Table 2.2 provides a consolidated comparison of all reviewed studies across their key dimensions.

| Study | Year | Theme | Dataset Version | Best Model | Key Metric | Split Protocol | Leakage-resistant split? |
|---|:---:|---|---|---|---|---|:---:|
| Sharafaldin et al. | 2018 | Foundation | Original | RF | F1 = 0.97 | Unspecified | Not stated |
| Engelen et al. | 2021 | Reliability | Regenerated (WTMC2021) | RF | F1 = 0.99 (corrected) | 75/25, method not stated | Not stated |
| Lanvin et al. | 2022 | Reliability | Corrected (CRiSIS2022) | RF/DT | Recall restored post-fix | About 65% of each attack for training; selection method not stated | Not stated |
| Rosay et al. | 2022 | Reliability | LYCOS-IDS2017 | RF | MCC = 0.9996 | 50/25/25 Stratified | No |
| Pekar & Jozsa | 2024 | Reliability | NFS-2023-TE | RF | F1 = 0.8709–1.0000 (by day and variant) | Method not stated | Not stated |
| Kurniabudi et al. | 2020 | Feature Sel. | Original | RF (22 features) | Acc = 99.86% | 70/30 + 10-fold CV | No |
| Cetin | 2022 | Feature Sel. | Original | GA+MLP Stacking | Macro-F1 = 0.91 | 70/30 Stratified | No |
| Maseer et al. | 2021 | ML Benchmark | Original | RF/DT/1-NN | F1 = 99.49% | Multiple splits | No |
| Sakib & Tabassum | 2025 | DL Benchmark | Original | CNN+BiLSTM | F1 = 0.9999 (overall, not rare-class) | Unspecified | Not stated |
| Catillo et al. | 2022 | Transferability | Original + USB-IDS-1 | RF (cross-dataset) | Recall: 0.98 -> 0.00 | 70/15/15 Stratified | Yes (cross-dataset test) |
| Barkah et al. | 2023 | Imbalance | Original | CGAN + RF | wF1 = 99.92% | 5-fold CV | No |
| Gupta et al. | 2022 | Imbalance | Original (subset) | CSE-IDS (3-layer) | Recall_Inf = 0.88 | Subsampled | Not stated |
| Arta et al. | 2025 | RL | Original | PPO | MCC = 0.913 | Unspecified | Not stated |
| Chetouane | 2024 | Risk-Aware | SDN-specific | Risk-based IDS | Risk prioritisation | N/A | N/A |

---

## 2.11 Identified Research Gaps

The review reveals six interconnected research gaps that collectively define the opportunity space for this project:

1. **No combined dataset correction.** Each corrected variant (WTMC-2021, CRiSIS-2022, LYCOS-IDS2017, NFS-2023-TE) addresses a different error layer. No reviewed study has applied all corrections simultaneously or empirically evaluated the compounded effect of combining flow construction fixes, packet deduplication, feature math corrections, and relabelling on ML performance.

2. **Conversation-level leakage.** Of the 43 empirical studies in the 46-study corpus, 8 use leakage-resistant splits, 20 use row-level or predefined benchmark splits, and 15 do not state their split. No corpus study compares grouped with row-level splitting. Outside the corpus, one preprint does so for windowed flows on the original release and finds little change for Random Forest (Moczkodan & Ragab, 2026). No study found so far crosses this comparison with data repair.

3. **Feature selection on corrected features.** Both Kurniabudi et al. (2020) and Cetin (2022) conducted feature selection on uncorrected CICFlowMeter features containing known mathematical bugs and duplicate columns. Whether Information Gain or Genetic Algorithm feature rankings change materially on corrected feature sets (e.g., LYCOS-IDS2017 or NFStream) is not measured in the corpus. Outside it, Cantone et al. (2024) select features on both original and LycoS-repaired data; how that affects this gap is still being checked.

4. **Absence of severity-aware evaluation.** No corpus study evaluates flow-level classifiers by a cost that reflects operational severity. Models achieving 99%+ aggregate accuracy while failing completely on Infiltration (F1 < 0.04 in some evaluations) are reported as high-performing, creating a false sense of security.

5. **Class imbalance x dataset quality interaction.** Oversampling techniques (SMOTE, CGAN) are applied to labels that are themselves erroneous (e.g., 96% of Web Attack XSS flows had zero payload). One corpus study oversamples on a repaired release (Arcos-Argudo et al., 2025) but has no paired original for comparison, so the interaction between imbalance correction and ground-truth correction remains untested in the corpus.

6. **Transferability deficit.** Catillo et al. (2022) demonstrate that CICIDS2017-trained models collapse under environment drift and server defences. Yet no corpus study combines robust feature selection (to select transferable features) with leakage-free evaluation and cross-dataset validation.

---

## 2.12 Summary

This chapter has reviewed 14 studies spanning CICIDS2017's design, structural error landscape, feature engineering, supervised and deep learning classification, evaluation robustness, class imbalance mitigation, and reinforcement learning. The overarching finding is that **reported performance on CICIDS2017 depends on data quality, split design and metric choice at least as much as on model architecture**. Structural dataset errors, possible leakage under row-level splits, and aggregate metrics that hide minority-class failure make published accuracy claims hard to interpret.

The literature is saturated with marginal accuracy improvements on the uncorrected, randomly-split dataset, many of which cannot be separated from the effects of evaluation protocol. The most defensible and impactful contribution for this project lies not in "beating the state of the art on accuracy," but in combining: (a) explicit use of a corrected dataset variant, (b) leakage-free, conversation-aware evaluation splits, (c) benchmarked feature selection comparing Genetic Algorithm wrapper search against Information Gain filter baselines on corrected features, and (d) severity-aware metrics that weight per-class recall by operational attack impact rather than treating all classes equally. This positions the current project at the intersection of four underexplored methodological dimensions, each individually documented but not combined in any reviewed study. The implemented Stages A to E are a baseline for this aim: they use the original release and a stratified random split after deduplication, so parts (a) and (b) are not yet done.

---

## References

Arcos-Argudo, M., Bojorque, R., & Torres, A. (2025). A deterministic comparison of classical machine learning and hybrid deep representation models for intrusion detection on NSL-KDD and CICIDS2017. *Algorithms*, 18(12), 749.

Arta, Y., Samuri, S. M., & Syafitri, N. (2025). Enhancing intrusion detection system performance using reinforcement learning: A fairness-aware comparative study on NSL-KDD and CICIDS2017. *Journal of Applied Engineering and Technological Science*, 7(1), 197-210.

Barkah, A. S., Selamat, S. R., Abidin, Z. Z., & Wahyudi, R. (2023). Data generative model to detect the anomalies for IDS imbalance CICIDS2017 dataset. *TEM Journal*, 12(1), 80-89.

Catillo, M., Del Vecchio, A., Pecchia, A., & Villano, U. (2022). Transferability of machine learning models learned from public intrusion detection datasets: The CICIDS2017 case study. *Software Quality Journal*, 30(4), 955-981.

Cantone, M., Marrocco, C., & Bria, A. (2024). Machine learning in network intrusion detection: A cross-dataset generalization study. *IEEE Access*, 12, 144489-144508.

Cetin, G. (2022). An effective classifier model for imbalanced network attack data. *Computers, Materials & Continua*, 73(3), 4519-4539.

Chetouane, A. (2024). Risk based intrusion detection system in software defined networking. *Concurrency and Computation: Practice and Experience*, 36(9), e7988.

Engelen, G., Rimmer, V., & Joosen, W. (2021). Troubleshooting an intrusion detection dataset: The CICIDS2017 case study. In *2021 IEEE Security and Privacy Workshops (SPW)* (pp. 7-12). IEEE.

Gupta, N., Jindal, V., & Bedi, P. (2022). CSE-IDS: Using cost-sensitive deep learning and ensemble algorithms to handle class imbalance in network-based intrusion detection systems. *Computers & Security*, 112, 102499.

Kurniabudi, Stiawan, D., Darmawijoyo, Idris, M. Y. B., Bamhdi, A. M., & Budiarto, R. (2020). CICIDS-2017 dataset feature analysis with Information Gain for anomaly detection. *IEEE Access*, 8, 132911-132921.

Lanvin, M., Gimenez, P. F., Han, Y., Majorczyk, F., Me, L., & Totel, E. (2022). Errors in the CICIDS2017 dataset and the significant differences in detection performances it makes. In *International Conference on Risks and Security of Internet and Systems (CRiSIS 2022)* (pp. 18-33). Springer.

Liu, L., Engelen, G., Lynar, T., Essam, D., & Joosen, W. (2022). Error prevalence in NIDS datasets: A case study on CIC-IDS-2017 and CSE-CIC-IDS-2018. In *2022 IEEE Conference on Communications and Network Security (CNS)* (pp. 254-262). IEEE.

Maseer, Z. K., Yusof, R., Bahaman, N., Mostafa, S. A., & Foozy, C. F. M. (2021). Benchmarking of machine learning for anomaly based intrusion detection systems in the CICIDS2017 dataset. *IEEE Access*, 9, 22351-22370.

Moczkodan, Z., & Ragab, H. (2026). Do transformers actually help intrusion detection? A temporal sequence evaluation on CIC-IDS2017. arXiv preprint arXiv:2606.11098.

Pekar, A., & Jozsa, R. (2024). Evaluating ML-based anomaly detection across datasets of varied integrity: A case study. *Computer Networks*, 251, 110617.

Rosay, A., Cheval, E., Carlier, F., & Leroux, P. (2022). Network intrusion detection: A comprehensive analysis of CIC-IDS2017. In *Proceedings of the 8th International Conference on Information Systems Security and Privacy (ICISSP 2022)* (Vol. 1, pp. 25-36). SCITEPRESS.

Sakib, M. S., & Tabassum, N. (2025). Analyzing deep learning model performance for intrusion detection on CIC-IDS2017 dataset. SSRN preprint. https://doi.org/10.2139/ssrn.5217054

Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward generating a new intrusion detection dataset and intrusion traffic characterization. In *Proceedings of the 4th International Conference on Information Systems Security and Privacy (ICISSP 2018)* (pp. 108-116). SCITEPRESS.
