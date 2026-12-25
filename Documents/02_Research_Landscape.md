<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Research Landscape and Methodology Justification: CICIDS2017-Based Network Intrusion Detection

## Abstract

Network Intrusion Detection Systems (NIDS) research built on CICIDS2017 has matured into a large but fragmented literature, driven more by chasing marginal accuracy gains than by resolving structural weaknesses in the benchmark itself. This document surveys the research landscape problem-first rather than algorithm-first, examining dataset reliability and corrected variants, feature redundancy, learning-model choices, optimization strategies (including Genetic Algorithms), class imbalance, severity-aware decision making, evaluation robustness, temporal leakage, and deployment realism. Evidence shows that evaluation methodology—not model architecture—is now the dominant source of reported performance variance on CICIDS2017, and that documented labeling and flow-construction errors undermine claims made on the uncorrected dataset. Genetic Algorithms are found to be a credible but non-exclusive feature-selection tool, competitive with information-gain and permutation-importance methods but not uniquely superior. The review concludes that the most defensible contribution for this project lies at the intersection of a corrected/relabeled dataset variant, robust and leakage-aware feature selection, and severity-aware evaluation—rather than an incremental classifier-accuracy claim.[^1][^2][^3][^4][^5][^6][^7]

## 1. Introduction and Scope

CICIDS2017 remains one of the most cited NIDS benchmarks, but a growing body of work argues that headline accuracy figures reported against it are frequently inflated by dataset defects, evaluation shortcuts, or both. Rather than surveying algorithms in isolation, this landscape review is organized around the structural problems that determine whether a reported result is trustworthy: is the dataset itself sound, are the selected features meaningful, does the evaluation protocol leak information, and does the model's decision-making reflect operational priorities such as attack severity. This framing follows recent methodological critiques showing that protocol choices (padding scheme, split strategy) can shift macro-F1 by over 0.2 — larger than most claimed architectural improvements.[^2][^1]

## 2. Dataset Reliability and Corrected Variants

### 2.1 Documented flaws in the original CICIDS2017

Multiple independent audits have identified concrete defects in the original CICIDS2017 release. Engelen, Rimmer, and Joosen re-ran the CICFlowMeter pipeline and found errors in TCP flow termination logic, incorrect handling of RST packets, and bugs affecting bulk-transfer and idle-time features, all of which distort the derived flow statistics. Lanvin et al. separately identified labeling flaws — including packet misordering, packet duplication, and attacks that were executed but never correctly labeled as malicious — which materially change detection performance when corrected. Rosay et al. found redundant columns (e.g., a duplicated "Fwd Header Length" feature) and proposed a new extraction tool, LycoSTand, producing the LYCOS-IDS2017 variant.[^6][^8][^7][^9][^10][^1][^2]

### 2.2 Corrected variants and their implications

| Variant | Key corrections | Reported impact |
| :-- | :-- | :-- |
| Original CICIDS2017 (CIC) | None; original CICFlowMeter output | Baseline reference, but contains labeling and flow-construction bugs [^1][^2] |
| Improved/Regenerated CICIDS2017 (Engelen et al., WTMC2021) | Fixed TCP termination, RST handling, bulk/idle-time bugs; adds "Attempted"-attack labels | Materially changes flow counts and class composition (e.g. 1,657,069 benign flows vs. original counts) [^10][^1] |
| Corrected labeling (Lanvin et al.) | Fixed mislabeled/duplicated/misordered packets | Significant differences in reported detection performance pre/post correction [^2][^6] |
| LYCOS-IDS2017 (Rosay et al.) | New feature-extraction tool (LycoSTand) addressing flow-extraction bugs | Reports "significant improvements for all ML algorithms tested" versus original features [^7] |

The existence of at least three independently corrected variants is itself evidence that the original CICIDS2017 CSVs should not be treated as ground truth without disclosure of which version is used. This has direct implications for reproducibility: two papers reporting 99%+ accuracy on "CICIDS2017" may not be comparable if one used corrected labels and the other did not.[^7][^1][^2]

### 2.3 Critical assessment

No single corrected variant has become a de facto standard; each addresses a different layer of the pipeline (flow construction vs. labeling vs. feature extraction), and none has been shown to dominate the others across all attack classes. For this project, the defensible position is not to prematurely adopt one "best" variant, but to explicitly document which correction(s) are applied and to treat dataset provenance as a reportable experimental variable rather than a fixed constant.[^1][^2][^7]

## 3. Feature Redundancy and Selection Strategies

CICIDS2017's 78–80 flow-level features contain acknowledged redundancy, including duplicated columns and highly correlated feature pairs, which several studies exploit for dimensionality reduction. Reis et al. used permutation importance with Random Forest to reduce the feature set from 69 to just 10 features while maintaining detection performance. Separately, information-gain-based ranking on a cleaned 77-feature set (after removing the duplicated header-length column) has been used to group features by weight and evaluate multiple classifiers on each subset.[^3][^11][^12]

Genetic Algorithms enter this landscape as one wrapper-style feature-selection method among several. GA-based feature selection combined with MLP classifiers has demonstrated improved detection performance versus using the full feature set, and hybrid GA-particle swarm optimization (GPSO) approaches paired with adaptive neural networks report accuracy gains over CNN-based baselines on CICIDS2017. More recent hybrid evolutionary approaches (e.g., Cauchy-Gaussian genetic-arithmetic optimizers) report outperforming both conventional Arithmetic Optimization Algorithm (AOA) and plain GA on CICIDS2017 and IoT variants, suggesting GA alone is not the strongest evolutionary option available.[^4][^5][^13]


| Feature-selection approach | Mechanism | Reported strength | Reported limitation |
| :-- | :-- | :-- | :-- |
| Permutation importance + RF [^3] | Filter/embedded, model-driven ranking | Reduces 69→10 features with maintained detection rate | Ties feature importance to one base model (RF), may not transfer |
| Information Gain ranking [^11] | Filter method | Fast, interpretable, model-agnostic | Ignores feature interactions |
| Genetic Algorithm wrapper [^4] | Evolutionary search, wrapper | Captures feature interactions via fitness-driven search | Computationally expensive; sensitive to fitness function design |
| GA + PSO hybrid [^13] | Hybrid evolutionary wrapper | Reported accuracy gains over CNN-GPSO baselines | Added complexity, more hyperparameters to tune |
| Cauchy-Gaussian genetic-arithmetic optimizer [^5] | Hybrid evolutionary + active sampling | Outperforms conventional GA/AOA; lower false-positive rate | Novel/less validated; higher implementation complexity |

The evidence supports treating GA as a legitimate, curriculum-aligned candidate for feature selection, but not as demonstrably superior to filter methods (information gain, permutation importance) or to newer hybrid evolutionary optimizers on this specific dataset. A defensible claim would frame GA as one wrapper method benchmarked against simpler filter baselines, rather than as an assumed best-in-class solution.[^11][^5][^3]

## 4. Learning Models for Intrusion Detection

Across the surveyed literature, no single model family dominates CICIDS2017 once evaluation protocol is controlled for. Classical ensemble methods (Random Forest, XGBoost) remain highly competitive with deep sequential models (LSTM, GRU, CNN, Transformer). A rigorous recent benchmark reformulating CICIDS2017 as a genuine temporal sequence task found that Random Forest was the most robust model under a leakage-free, conversation-level split — actually improving slightly (macro-F1 +0.009) — while LSTM, GRU and 1D-CNN lost only marginal performance, and a CNN-Transformer hybrid lost 0.226 macro-F1, almost entirely attributable to a padding artifact rather than genuine temporal generalization. This directly undercuts many prior claims of Transformer or deep-sequence superiority on CICIDS2017, since those claims were typically based on random splits and degenerate "sequence-length-one" inputs that never exercised real temporal modeling.[^14][^1]

Reinforcement-learning-based IDS (Q-Learning, DQN, PPO) constitute a separate and less mature branch. A fairness-aware comparison found PPO outperforming Q-Learning and DQN on CICIDS2017 (accuracy 96.3%, MCC 0.913), with DQN more stable than tabular Q-Learning but less stable than PPO. This suggests DQN/RL approaches are promising for adaptive, evolving-threat scenarios but are not yet established as more reliable than supervised ensemble baselines for this dataset, and introduce added training instability and tuning burden.[^15][^1]

## 5. Optimization Methods Beyond Genetic Algorithms

Genetic Algorithms sit within a broader family of evolutionary and metaheuristic optimizers applied to IDS feature selection and hyperparameter tuning, including Particle Swarm Optimization, Gorilla Troops Optimizer, Oppositional Crow Search Algorithm, and hybrid genetic-arithmetic optimizers. Comparative results suggest hybrid optimizers (GA+PSO, Cauchy-Gaussian genetic-arithmetic) consistently edge out single-strategy GA on accuracy and false-positive rate, while Gorilla-Troops-based feature selection combined with CNN feature extraction reports superiority over unspecified baseline IDS techniques on CICIDS2017 among other datasets. The pattern across this literature is that hybridization tends to outperform any single metaheuristic, but comparisons are rarely conducted under identical, leakage-free evaluation protocols, making absolute superiority claims weak.[^5][^13][^16]

## 6. Class Imbalance

CICIDS2017 is severely imbalanced, with reported ratios up to 1:206,645 for the rarest attack class relative to benign traffic. The dominant mitigation strategy in the literature is oversampling — SMOTE, Borderline-SMOTE, and ADASYN — applied strictly to the training partition to avoid leakage. A rigorous comparison found Random Forest combined with Borderline-SMOTE achieved the highest macro-F1 (0.881), a 21.4-percentage-point improvement over the unresampled baseline. Deep-learning approaches combining SMOTE with Tomek-link undersampling and focal-loss variants have also been reported to improve minority-class detection on LSTM/CNN architectures. However, none of these studies address whether oversampling merely inflates macro-F1 for classes affected by the labeling and flow-construction bugs discussed in Section 2, an unresolved interaction between class-imbalance correction and dataset-quality correction.[^17][^18][^19][^20][^21]

## 7. Severity-Aware Decision Making

Most CICIDS2017 literature treats intrusion detection as flat multi-class classification, largely ignoring that different attack types carry different operational severity (e.g., Heartbleed or infiltration versus a port scan). The temporal-evaluation benchmark found that Infiltration was "essentially undetectable across every model" (best mean F1 of 0.04), and rare classes such as Web Attack–XSS showed wide performance spread across architectures. This indicates that aggregate accuracy or even macro-F1 can mask severity-critical failures: a model can score well overall while systematically missing the rarest, often most dangerous, attack categories. A severity-aware framing — weighting misclassification cost by attack impact rather than treating all classes equally — is under-explored in the surveyed literature and represents a genuine, addressable gap rather than an incremental accuracy claim.[^20][^1]

## 8. Evaluation Robustness and Temporal Leakage

This is the most consequential and underappreciated problem area. A 2026 benchmark study demonstrates that padding convention and train/test split protocol — not model architecture — determine much of the reported performance difference between classical and deep sequence models on CICIDS2017. Specifically:[^1]

- Random splits with repeat-last padding let attention-based models exploit an artificial repetition cue, inflating Transformer macro-F1 by 0.243 versus a genuine zero-padded, masked evaluation.[^1]
- A naive chronological (time-based) split is "degenerate" on CICIDS2017 because attacks are scheduled day-by-day, so most attack labels appear only in the training window, collapsing every model to near-majority-class performance.[^1]
- A leakage-free group-by-five-tuple split (keeping all flows from one network conversation on one side of the split) is a stricter generalization test, under which Random Forest was the most robust model (macro-F1 0.769 random, 0.778 grouped). The CNN-Transformer fell from 0.775 to 0.549, but the authors trace almost all of that drop, and its much higher false-alarm rate, to the change in padding rather than to the split.[^1]
- Prior published Transformer-IDS papers on CICIDS2017 were found to feed effectively sequence-length-one inputs to their "temporal" modules, meaning no genuine sequence modeling occurred despite headline accuracy above 99%.[^1]

These findings mean that many high-accuracy claims in the CICIDS2017 literature — including some cited in Sections 4–6 — may not be replicable under leakage-free, severity-sensitive evaluation. This elevates evaluation methodology itself to a first-class research contribution rather than a mere implementation detail.

## 9. Realistic Deployment Considerations

Deployment-realistic IDS evaluation requires low inference latency, robustness to unseen traffic conversations, and resilience to class imbalance simultaneously. Latency benchmarking shows Random Forest and lightweight RNN/CNN models operate an order of magnitude faster than Transformer-based architectures (0.09–0.27 ms/sample vs. 1.73 ms/sample at equivalent sequence length), with negligible accuracy trade-off. Combined with Section 8's robustness findings, this suggests that computationally expensive deep architectures are difficult to justify for CICIDS2017-based IDS under current evidence, since simpler models match or exceed them once leakage and padding artifacts are controlled.[^1]

## 10. Synthesis: Comparing Candidate Directions

| Candidate direction | Evidence of value | Evidence against exclusivity | Curriculum fit |
| :-- | :-- | :-- | :-- |
| GA-based feature selection | Improves MLP/CNN performance versus full feature set [^4][^13] | Outperformed by hybrid evolutionary optimizers and matched by simple filter methods [^5][^3][^11] | High (ML curriculum aligned) |
| Deep sequential models (LSTM/Transformer) | High accuracy under random split; Transformer best on genuinely non-padded sequences [^1] | Fragile under leakage-free split and padding correction; high latency [^1] | Medium |
| Reinforcement learning (DQN/PPO) | PPO outperforms DQN/Q-Learning on fairness-aware metrics [^15] | Immature, less benchmarked, training instability [^15] | Medium |
| Class-imbalance correction (SMOTE variants) | Large macro-F1 gains when properly train-only applied [^20] | Interacts unexamined with dataset labeling defects [^20][^2] | Medium |
| Corrected dataset adoption | Fixes documented labeling/flow bugs [^1][^2][^7] | No single variant is a settled standard [^1][^2][^7] | High (methodological rigor) |
| Leakage-free/severity-aware evaluation | Reveals hidden failure modes invisible in prior work [^1] | Requires more engineering effort, not a "quick win" | High (novel contribution) |

## 11. Research Gap and Methodology Justification

The literature is saturated with marginal accuracy claims on the uncorrected, randomly-split CICIDS2017 dataset, many of which are now shown to be artifacts of evaluation protocol rather than genuine model superiority. The most realistic and defensible gap for this project is not "beat the state of the art on accuracy," but rather to combine (a) explicit use of a corrected or relabeled CICIDS2017 variant, (b) leakage-free, conversation-aware evaluation splits, (c) a benchmarked feature-selection stage — including but not limited to GA — compared fairly against simpler filter baselines, and (d) severity-aware metrics (per-class recall weighted by operational impact, false-alarm cost) rather than flat accuracy or macro-F1 alone.[^2][^1]

This positions Genetic Algorithms as a legitimate, curriculum-appropriate component of the feature-selection stage, evaluated objectively against information-gain and permutation-importance baselines, rather than as an assumed final methodology. The evidence does not support GA as uniquely superior, but it does support GA as a defensible, comparably competitive choice when transparently benchmarked. The strongest, most original contribution available to this project is therefore a rigorous, leakage-aware, severity-sensitive evaluation pipeline built on a corrected CICIDS2017 variant, with GA-based feature selection as one clearly justified — not presumed — component within that pipeline.[^3][^5]

## 12. Handoff Summary (One Page)

**Purpose:** This document establishes the research landscape and defends the methodological direction for a CICIDS2017-based NIDS project. Future artifacts (model design, feature-selection implementation, experiment design) should build directly on the conclusions below without repeating this literature review.

**Key findings to carry forward:**

1. The original CICIDS2017 CSVs contain documented labeling errors, flow-construction bugs, and duplicated features; at least three corrected variants exist (Engelen et al. regenerated dataset, Lanvin et al. relabeled dataset, LYCOS-IDS2017). The project must explicitly select and document which dataset variant it uses.[^7][^2][^1]
2. Feature redundancy is real and well-documented (e.g., duplicated "Fwd Header Length"); feature selection is justified but should be benchmarked, not assumed. GA is one valid wrapper method among several (information gain, permutation importance, GA, PSO-hybrid, genetic-arithmetic hybrids).[^13][^4][^11][^5][^3]
3. No model family (RF, LSTM, GRU, Transformer, RL) is unambiguously superior once evaluation protocol is controlled; Random Forest is consistently the most robust baseline under leakage-free evaluation.[^1]
4. Evaluation protocol (train/test split strategy, padding scheme) is the single largest determinant of reported performance differences on this dataset — larger than architecture choice. A group-by-conversation (five-tuple) split is the recommended leakage-free protocol; naive time-based splits are degenerate on CICIDS2017 due to day-by-day attack scheduling.[^1]
5. Class imbalance is severe (up to 1:206,645); SMOTE/Borderline-SMOTE applied to training data only is the established mitigation, with Borderline-SMOTE + Random Forest as a strong reported baseline (macro-F1 0.881).[^20]
6. Severity-aware evaluation (per-class, cost-weighted metrics) is largely absent from the literature and represents a genuine open gap, particularly for rare/high-impact classes like Infiltration, which remain near-undetectable across all model families.[^1]

**Recommended methodology direction for next artifact:** Adopt a corrected CICIDS2017 variant; implement a leakage-free (group-by-five-tuple or equivalent) train/test split; benchmark GA-based feature selection against at least one filter-based baseline (information gain or permutation importance); use Random Forest as the primary robustness baseline against any deep or evolutionary-optimized model; report macro-F1, per-class recall, and a severity-weighted cost metric rather than raw accuracy alone. Treat GA as a justified but not exclusive component — its inclusion must be evidenced by head-to-head benchmarking within this project's own experiments, not asserted from prior literature alone.
<span style="display:none">[^22][^23][^24][^25][^26][^27][^28][^29][^30]</span>

<div align="center">⁂</div>

[^1]: https://intrusion-detection.distrinet-research.be/WTMC2021/Resources/wtmc2021_Engelen_Troubleshooting.pdf

[^2]: https://hal.science/hal-03775466v1/document

[^3]: https://www.semanticscholar.org/paper/Selection-and-Performance-Analysis-of-CICIDS2017-Reis-Maia/808d03bca739d9ae4a3c5b9aad5e680d4279ec2d

[^4]: https://www.irejournals.com/formatedpaper/1707438.pdf

[^5]: https://pubmed.ncbi.nlm.nih.gov/41422319/

[^6]: https://www.youtube.com/watch?v=qk-Y-o4ERcg

[^7]: https://www.semanticscholar.org/paper/Network-Intrusion-Detection:-A-Comprehensive-of-Rosay-Cheval/2faed40ef507fb9eca36cdfdca22a72188e19032

[^8]: https://dl.acm.org/doi/10.1007/978-3-031-31108-6_2

[^9]: https://www.scitepress.org/Papers/2022/107740/107740.pdf

[^10]: https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html

[^11]: https://scispace.com/pdf/cicids-2017-dataset-feature-analysis-with-information-gain-5gdh5inehd.pdf

[^12]: https://scispace.com/pdf/important-features-of-cicids-2017-dataset-for-anomaly-4fs5j21o9k.pdf

[^13]: https://journals.sagepub.com/doi/abs/10.3233/JIFS-222120

[^14]: https://ui.adsabs.harvard.edu/abs/2024AIPC.3168b0003K/abstract

[^15]: https://journal.yrpipku.com/index.php/jaets/article/view/8819

[^16]: https://onlinelibrary.wiley.com/doi/10.1155/2022/6131463

[^17]: https://files.sdiarticle5.com/wp-content/uploads/2026/02/Revised-ms_JERR_153469_v1.pdf

[^18]: https://arxiv.org/abs/2310.01850

[^19]: https://www.scribd.com/document/949310414/An-Intrusion-Detection-System-for-Imbalanced-Dataset-Based-on-Deep-Learning

[^20]: https://journals.rasetass.org/index.php/ijs/article/view/424

[^21]: http://www.ijnc.org/index.php/ijnc/article/view/293

[^22]: https://intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html

[^23]: https://spectrum.library.concordia.ca/id/eprint/995937/1/Shabanfar_MASc_F2025.pdf

[^24]: https://www.jait.us/articles/2026/JAIT-V17N5-895.pdf

[^25]: https://liu.diva-portal.org/smash/get/diva2:1975165/FULLTEXT01.pdf

[^26]: https://github.com/noushinpervez/Intrusion-Detection-CICIDS2017

[^27]: https://www.semanticscholar.org/paper/SMOTE:-Class-Imbalance-Problem-In-Intrusion-System-ALFRHAN-ALHUSAIN/e75c01af5bd7437c1e0430d1ddb9201b873b9974

[^28]: https://www.scitepress.org/publishedPapers/2026/144639/pdf/index.html

[^29]: https://www.tandfonline.com/doi/full/10.1080/24751839.2026.2640249

[^30]: https://arxiv.org/html/2606.11098v1

