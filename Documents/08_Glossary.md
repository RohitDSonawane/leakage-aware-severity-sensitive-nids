# Glossary

[← How to run](07_How_to_Run.md) · [All documents](README.md)

Every technical word and short name used in these pages, in plain words.

## Network and attacks

| Word | Meaning |
|---|---|
| **Attempted** | A flow that belongs to an attack but did nothing harmful, for example a refused connection. We count it as normal |
| **Benign** | Normal, harmless traffic |
| **Bot, botnet** | An infected computer that takes orders from an attacker's server. Many of them form a botnet |
| **Brute force** | Trying many passwords until one works. FTP-Patator and SSH-Patator are such attacks |
| **CICFlowMeter** | The program that turns recorded packets into flows |
| **Conversation** | All flows of one day between the same two addresses and ports |
| **DoS, DDoS** | Overloading a server so that others cannot use it. DoS: from one computer. DDoS: from many |
| **Family** | A group of similar attacks |
| **Flow** | A summary of one conversation between two computers: how long, how many packets, how many bytes. One row in our data |
| **Heartbleed** | An attack that reads a server's memory through a known bug |
| **Hulk, GoldenEye, Slowloris, Slowhttptest, HOIC, LOIC** | Names of attack tools for DoS or DDoS |
| **Infiltration** | An attacker works from inside the network after a break-in |
| **IP address** | The number that identifies a computer on a network |
| **Label** | The right answer attached to a flow: normal, or the name of an attack |
| **NetFlow** | Another common format for flow summaries. Not used here |
| **NIDS** | Network intrusion detection system: a program that watches traffic and raises an alarm when something looks like an attack |
| **Packet** | A small piece of data travelling on a network, like one envelope in the post |
| **Port** | A number that tells a computer which service a message is for |
| **Port scan** | Knocking on many ports to see which are open |
| **Web attack** | An attack on a web page. Our data has three kinds: password guessing on a web form, SQL injection (commands for the database) and XSS (harmful script in a page) |
| **Window size** | How much data a computer is ready to receive. The first value is a feature |

## Data

| Word | Meaning |
|---|---|
| **CICIDS2017** | A recording of one test network over one working week in 2017 |
| **CSE-CIC-IDS2018** | A recording of a second test network over ten days in 2018 |
| **O17** | CICIDS2017 as published, without addresses. Used in version 1 |
| **O17L, O17-L** | The same flows with addresses and times |
| **W17** | First repaired release of the 2017 data (WTMC 2021) |
| **R17** | Second repaired release of the 2017 data (CNS 2022). Our main data |
| **R18** | Repaired release of the 2018 data (CNS 2022). Our second network |
| **CSV, Parquet, JSON** | File formats for tables (the first two) and for saved results |

## Learning and testing

| Word | Meaning |
|---|---|
| **Class** | One kind of traffic the model can name. Version 1 has 15 |
| **Data leakage** | Information about the test slips into the training, so the test becomes too easy |
| **Decision Tree** | A model that asks a chain of yes/no questions |
| **Deep learning** | Models with many layers of artificial neurons. Not used here |
| **Exploratory** | Found without a plan written beforehand. Interesting, but not confirmed |
| **Feature** | One measured column of a flow. Version 2 uses 78 |
| **Fold, round** | The data is cut into five parts. In each round another part is the test |
| **Genetic algorithm (GA)** | Tries many feature sets, keeps the best, mixes them and repeats |
| **Gradient Boosting (GB)** | Many small trees, each correcting the ones before |
| **Information Gain (IG)** | Ranks each feature by how much it alone tells about the label |
| **Logistic Regression (LR)** | A simple model that adds up weighted features |
| **P1 to P7** | Our seven ways to split the data. See [Phase 3](Version_2/Phase_3.md) |
| **Random Forest (RF)** | Many decision trees that vote |
| **SMOTE** | Creates artificial examples of rare attacks by mixing real ones |
| **Split** | A way of dividing the data into training, validation and test |
| **Split 0, round 0** | The first of our five test rounds. The website uses this one |
| **Training part** | The flows a model learns from |
| **Transfer** | Using a model on another network than the one it learned from |
| **Validation part** | Practice exam: used to make choices, never for the final score |
| **Test part** | The final exam, opened as rarely as possible |

## Scores

| Word | Meaning |
|---|---|
| **Accuracy** | Share of right answers. Misleading when almost everything is normal |
| **Alarm level** | How suspicious a flow must be before an alarm is raised |
| **F1** | One number that is high only if precision *and* recall are high |
| **False alarm** | A normal flow reported as an attack |
| **Macro-F1** | The plain average of F1 over all kinds of traffic. A rare attack counts as much as normal traffic |
| **MCC** | Another overall score. 1 is perfect, 0 is no better than chance |
| **Normal decision** | The model's own choice, without a special alarm level: the most likely answer wins |
| **Point** | One percentage point. From 90% to 95% is 5 points |
| **Precision** | Of all alarms of one kind, how many were right |
| **Recall** | Of all real attacks of one kind, how many were found |

## Judging a result

| Word | Meaning |
|---|---|
| **95% interval** | The range of true values that fit our data. Wide means unsure |
| **Checksum** | A fingerprint of a file. It changes if the file changes |
| **Freeze** | Saving the checksums of code, settings and data before the test part is opened |
| **Holm correction** | A stricter rule when one question needs several tests |
| **Jaccard overlap** | How much two lists share: 1 means the same list, 0 means nothing in common |
| **Margin** | The smallest difference that matters to us, fixed before the test |
| **p-value** | How likely a difference at least this large would be if there were no real difference |
| **Supported, negligible, inconclusive** | Our three verdicts: clearly larger than the margin, clearly too small to matter, cannot decide. See [how we reach a verdict](05_Results_and_Answers.md#how-we-reach-a-verdict) |
| **T1 to T7d** | Our 12 research questions. See [Results and answers](05_Results_and_Answers.md) |

## Names inside the project

| Word | Meaning |
|---|---|
| **Stage A to E** | The five steps of version 1 |
| **Phase 0 to 8, 6B** | The steps of version 2 |
| **Smart labels** | Flows chosen for labelling by grouping similar ones first |
| **Set-up step** | Adapting the detector to a new network with a few labels |
| **Showcase** | The website that runs the detector in a browser |
| **Lab mode** | The full version on our own PC, with real retraining |
