# Phase 2: data acquisition and audit

23 December 2026. Status: **complete.** All four datasets are on disk, converted and audited.

Every number here comes from the JSON files in `../results/phase2/`. The downloaded files were not changed.

## 1. Data cards

| | O17, original | W17, WTMC-2021 | R17, CNS-2022 |
|---|---|---|---|
| Source | UNB, MachineLearningCSV | [KU Leuven](https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html) | [KU Leuven](https://intrusion-detection.distrinet-research.be/CNS2022/Dataset_Download.html) |
| Zip size | already on disk | 333,841,436 bytes | 343,549,013 bytes |
| Rows | 2,830,743 | 2,100,814 | 2,099,976 |
| Columns / candidate features | 79 / 78 | 84 / 78 | 91 / 83 |
| IPs, source port, timestamp | No | Yes, to the second | Yes, UTC, to the microsecond |
| Rows with missing or infinite values | 2,867 | 793 | 5 |
| "Attempted" flows | none marked | 9,144 | 11,979 |

SHA-256
- W17: `4d535da19795d85376ae1397d161329e3b06fc47d9a5a68cd9be2cd7ecee0f2a`
- R17: `97fdb91d339e2d8cf5627f981b831e5e7e400b981c58181c451a38fd03c48883`

The publisher lists no checksums, so these prove only that our copies stay unchanged. W17 timestamps run two hours ahead of R17.

### O17-L, original files with IP addresses

| Item | Value |
|---|---|
| Source | UNB, GeneratedLabelledFlows.zip, stored in `data/raw/017/` |
| Zip size | 283,876,488 bytes |
| SHA-256 | `7bdbef286f8893f31c6db12105fa097fa5c2dcc6733179037a08129d150ea27a` |
| Rows | 2,830,743, after dropping 288,602 completely blank rows in the web-attack file |
| Columns / candidate features | 85 / 79 (O17's 78 plus Protocol) |
| Timestamps | 12-hour clock without AM/PM; to the minute, except Monday (to the second) |

- **Same flows as O17.** All rows match in the same order, with the same labels. Seven of eight files agree in every cell. Monday differs only by rounding, at most 5 parts in a billion.
- **Counts shift slightly.** That rounding gives 308,151 repeated rows and 697 conflicting vectors, against 308,381 and 698 in O17. Removing Protocol does not change this. The paper's figures stand for the files it used.
- **AM/PM rule.** Hours 1 to 7 are read as afternoon. Every file then falls between 08:42 and 17:10.
- **Order within a minute is unknown**, except on Monday. Time blocks (P4) must be cut at minute boundaries.

## 2. Does our copy match published figures?

| Check | Result |
|---|---|
| O17-L, 9 family counts, against O17 | All match |
| O17 repeated rows and conflicting vectors, against the submitted paper | 308,381 and 698: exact match |
| W17, 25 class counts, against the authors' page | All match |
| R17, 8 family counts, against RobustNIDS | All match |
| R17 oversized packets in DDoS and benign rows, against flowlint | 99.98% and 12.52%: match |

## 3. Class counts (Attempted counted as Benign)

O17-L has the same counts as O17.

| Family | O17 | W17 | R17 |
|---|---|---|---|
| Benign | 2,273,097 | 1,666,837 | 1,594,545 |
| Port Scan | 158,930 | 159,151 | 230,833 |
| DoS | 252,661 | 171,779 | 171,634 |
| DDoS | 128,027 | 95,123 | 95,144 |
| Brute Force | 13,835 | 6,953 | 6,933 |
| Bot | 1,966 | 738 | 736 |
| Web Attack | 2,180 | 190 | **104** |
| Infiltration | 36 | 32 | 36 |
| Heartbleed | 11 | 11 | 11 |

Removing Attempted flows instead changes only Benign: 1,657,693 in W17 and 1,582,566 in R17.

R17 has more port scans because 71,767 flows are labelled "Infiltration - Portscan". We count them as Port Scan.

## 4. Repeated rows and conflicting labels

| | O17 | W17 | R17 |
|---|---|---|---|
| Repeated rows, features and label | 308,381 (10.9%) | 259,258 (12.3%) | 258,629 (12.3%) |
| Repeated when destination port is ignored | 596,780 (21.1%) | 385,994 (18.4%) | 384,633 (18.3%) |
| Port Scan rows repeated | 42.9% | 43.0% | 42.9% |
| DoS rows repeated | 23.3% | 0.2% | 0.0% |
| Brute Force rows repeated | 33.9% | 0.0% | 0.0% |
| Feature vectors with more than one family | 698 | 4,338 | **7** |

The first row includes destination port as a feature and compares all candidate features, which differ slightly between releases.

## 5. Findings that change the design

### Port scans are mostly copies
R17 has 230,833 port-scan flows but only **7,709 different feature vectors** once destination port is ignored. 97.8% of these flows share a vector with another. W17 has 1,673 vectors for 159,151 flows. A random split will place copies on both sides, so protocol P6 matters here.

### The other attacks have no exact copies in R17
P6 can therefore change only Port Scan and Benign directly. Similar flows from one attack remain, because their timing values differ slightly.

### "Conversation" does not mean what we assumed
In R17, 171,634 DoS flows fall into only 14,116 address-and-port groups. The median gap between neighbouring flows in a DoS group is 98 seconds, and all gaps exceed one second. This fits **the attacker reusing source ports for new connections**, not one connection cut into pieces.

- P3 still makes a valid stricter split, but on R17 it mostly groups reused ports.
- 6,224 R17 groups contain more than one family, mostly Benign with DoS. A group must go to one side as a whole.

### In the original data, connections were cut in the wrong places
O17-L and W17 contain nearly the same DoS groups and packets, but divide them into flows differently.

| DoS, all flows in the attack groups | O17-L | W17 |
|---|---|---|
| Address-and-port groups | 14,118 | 14,116 |
| Packets in those groups | 2,433,810 | 2,440,427 |
| DoS flows | 252,661 | 171,779 |
| DoS flows with 3 packets or fewer | 26.9% | 0.3% |
| DoS flows containing a silence over 60 s | 57.0% | 1.9% |
| Median DoS flow duration | 84.56 s | 0.16 s |

This fits the known fault in the original tool: a flow ends too early, and the leftover packets start a new flow that absorbs the next connection. Many "DoS durations" in the original data are therefore waiting time between connections. DDoS shows the same pattern more weakly (16.6% against 0.0%).

- P3 has a real job on the original data, where neighbouring flows can share one connection. On repaired data it mostly groups reused ports.
- Mixed groups fall from 28,914 in O17-L to 6,224 in R17. In O17-L, 19,913 mix Benign with DDoS.

### One split can serve both versions
Every attack group in O17-L also exists in R17, and the reverse, except about 0.1% of Port Scan groups. Across all groups, 99.9% are shared. **P3 can therefore use one identical train/test assignment for original and repaired data.** Differences between the versions then cannot come from a different draw of groups.

### Some classes have too few independent groups

| Family in R17 | Flows | Conversation groups | Use |
|---|---|---|---|
| Heartbleed | 11 | 1 | Cannot be split by conversation; description only |
| Infiltration | 36 | 6 | Description only |
| Web Attack | 104 | 104 | Usable as one family, with wide intervals. The types (73, 18 and 13 flows) are too few to separate |

### A packet-size shortcut survives repair
Oversized packets appear in 99.98% of DDoS and 96.96% of DoS rows in R17, against 12.52% of benign rows. In O17 the figures are 63.54%, 64.37% and 9.64%. The signal is **stronger** after repair, so the test without packet-length features is required.

## 6. Gate

| Condition | Status |
|---|---|
| Counts match published figures or differences are explained | Met for all four |
| Memory below about 10 GB | Met: peak 3.4 GB |
| All planned datasets present | Met |

**Phase 2 gate: passed.**

Still to do in Phase 3: a table matching O17-L feature names to R17 names. The train-on-original, test-on-repaired comparison needs it.

## 7. How to repeat

From `NIDS_Project`, with `.venv/Scripts/python.exe`:
1. `v2/tests/test_ingest.py`
2. `v2/src/ingest/build_parquet.py O17` (then `O17L`, `W17`, `R17`)
3. `v2/src/ingest/audit.py O17` (then `O17L`, `W17`, `R17`)
4. `v2/src/ingest/audit_checks.py O17L` (then `W17`, `R17`)
5. `v2/src/ingest/compare_o17.py`, `flow_structure.py` and `shared_groups.py`
