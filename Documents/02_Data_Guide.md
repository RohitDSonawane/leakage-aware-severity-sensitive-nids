# Data guide

[← Overview](01_Overview.md) · [All documents](README.md) · Next: [Why version 2](03_Why_Version_2.md)

We used recordings of two test networks, in five versions. **The main data is a repaired release of the 2017 recording (R17). The second network is a repaired release of the 2018 recording (R18).** The original 2017 files contain faults that no simple cleaning can remove, which is why the repaired releases matter.

## What one row looks like

A network sends data in small pieces called **packets**. A program collects all packets of one conversation and writes one summary row, called a **flow**. A shortened example, with made-up values:

| Destination port | Duration | Packets sent | Packets returned | Bytes returned | Label |
|---|---|---|---|---|---|
| 80 | 0.16 s | 8 | 6 | 11,595 | DoS Hulk |
| 443 | 2.40 s | 12 | 14 | 5,300 | Benign |

- Each measured column is a **feature**. Version 2 uses 78 of them.
- The **label** is the right answer: normal ("Benign") or the name of an attack.
- A **port** is a number that tells a computer which service a message is for. Web pages usually use port 80 or 443.

## The five versions

| Code | What it is | Rows | Used for |
|---|---|---|---|
| **O17** | CICIDS2017 as published, without addresses or times | 2,830,743 | Version 1 |
| **O17L** | The same flows, with addresses and times. Reports write O17-L | 2,830,743 | The "original" side of version 2 |
| **W17** | First repaired release (WTMC 2021) | 2,100,814 | A middle step |
| **R17** | Second repaired release (CNS 2022) | 2,099,976 | **Main data of version 2** |
| **R18** | CSE-CIC-IDS2018, repaired in the same way (CNS 2022) | 63,195,145 | **The second network** |

The letter tells you the state (O = original, W and R = repaired), the number tells you the year. The 2017 recording covers one working week. The 2018 recording covers ten days.

## Which attacks are inside

We group similar attacks into **families**. A row marked "Benign" is normal traffic.

| Family | What the attacker does | O17, O17L | R17 | R18 |
|---|---|---|---|---|
| Benign | Nothing; normal use | 2,273,097 | 1,594,545 | 59,659,723 |
| DoS | One computer overloads a server | 252,661 | 171,634 | 1,834,210 |
| DDoS | Many computers overload a server | 128,027 | 95,144 | 1,374,148 |
| Port Scan | Knocks on many ports to see which are open | 158,930 | 230,833 | 89,374 |
| Brute Force | Tries many passwords | 13,835 | 6,933 | 94,197 |
| Bot | An infected computer calls its controller | 1,966 | 736 | 142,921 |
| Web Attack | Abuses a web page, for example with harmful input | 2,180 | **104** | **283** |
| Infiltration | Works from inside after a break-in | 36 | 36 | 289 |
| Heartbleed | Reads a server's memory through a known bug | 11 | 11 | 0 |

**Seven groups are scored:** Benign and the six families down to Web Attack. Infiltration and Heartbleed are too rare. All 11 Heartbleed flows in R17 belong to one single conversation. We report them as counts only. *This choice is waiting for the guide's approval.*

## What is wrong with the original data

| Fault | How we know | Is it repaired in R17? |
|---|---|---|
| **Conversations are cut in the wrong places.** The tool ended a conversation too early and glued the rest to the next one | 57.0% of the original DoS flows contain a silence of more than a minute. In W17 it is 1.9% | Yes |
| **Wrong labels.** For example, a port scan from inside the network was marked as normal | The original has 66,272 such flows, all labelled Benign. R17 labels 71,767 | Yes |
| **Some features were calculated wrongly** | Even for identical conversations, only 27 of 78 features agree in at least 99% of TCP flows | Partly |
| **Traces of the recording set-up.** Some "packets" are larger than a network cable can carry | In R17 they appear in 99.98% of DDoS rows and 12.52% of normal rows | **No.** The trace is even stronger |
| **Repeated rows** | 308,381 of 2,830,743 rows repeat an earlier row | R17 still has 258,629, mostly port scans and normal traffic |

This is why we say "a repaired release" and never "clean data".

**Example of the first fault.** An attack tool opens three short connections with a pause between them. The original tool writes one long "flow" that is mostly silence. A typical original DoS flow lasts 84.56 seconds. In W17 it lasts 0.16 seconds. Much of the "attack duration" in the original data is waiting time.

## "Attempted" attacks

The repaired releases mark some flows as *Attempted*: they belong to an attack but did nothing harmful, for example because the connection was refused. The authors advise counting them as normal traffic when in doubt. We do that.

It explains why Bot and Web Attack are so small in R17. Of 4,803 flows with the botnet's server, 4,067 are marked Attempted and 736 count as Bot. We also tested the other choice, removing them. No model's score changed by more than one point ([Phase 5](Version_2/Phase_5.md)).

## Why the number of repeated rows differs between reports

All three numbers are right. They count different things:

| Repeated rows | Counted in |
|---|---|
| 308,381 | O17, before any cleaning |
| 307,078 | O17, after rows with missing or infinite values were removed (this is the number version 1 removed) |
| 308,151 | O17L, whose Monday file is rounded slightly differently |

## Rules we follow

- **Never used for learning:** addresses, source port, time and row number. A model could learn "this address is the attacker", which is useless anywhere else.
- **Tested with and without:** the destination port and two window sizes, because they describe the set-up.
- **Missing window values** are written as −1 in O17L and as 0 in R17. We change −1 to 0. Otherwise a model could tell the releases apart by this alone.
- **Times in O17L** have no AM or PM. Hours 1 to 7 are read as afternoon. Every file then lies between 08:42 and 17:10.

## Where the data comes from

The data itself is not in this repository.

| Data | Source |
|---|---|
| O17, O17L | [CICIDS2017 page](https://www.unb.ca/cic/datasets/ids-2017.html), University of New Brunswick |
| W17 | [WTMC 2021 release](https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html), KU Leuven |
| R17, R18 | [CNS 2022 releases](https://intrusion-detection.distrinet-research.be/CNS2022/Dataset_Download.html), KU Leuven. R18 came from a [Kaggle copy](https://www.kaggle.com/datasets/ernie55ernie/improved-cicids2017-and-csecicids2018) whose ten files match the official ones |
| Original 2018 data | [Dataset page](https://www.unb.ca/cic/datasets/ids-2018.html) and [AWS page](https://registry.opendata.aws/cse-cic-ids2018/) |

**Please cite the authors if you use the data:**

- Sharafaldin, Lashkari and Ghorbani (2018), *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization*, ICISSP: the 2017 and 2018 recordings.
- Engelen, Rimmer and Joosen (2021), *Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study*, WTMC: release W17.
- Liu and others (2022), *Error Prevalence in NIDS Datasets*, IEEE CNS: releases R17 and R18.

## Where the evidence is

| What | Where |
|---|---|
| Report | [Phase2_Data_Audit.md](../NIDS_Project/v2/reports/Phase2_Data_Audit.md) |
| Counts and checks for each version | [results/phase2](../NIDS_Project/v2/results/phase2) |
| Counts for R18 | [phase6/pool.json](../NIDS_Project/v2/results/phase6/pool.json) |
| Comparison of features and of the missing scan | [Phase3_Splits_Report.md](../NIDS_Project/v2/reports/Phase3_Splits_Report.md) |
| Bot flows | [side_data.json](../Presentation/src/side_data.json) |
| Sources, sizes and checksums | [datasets.json](../NIDS_Project/v2/configs/datasets.json) |
