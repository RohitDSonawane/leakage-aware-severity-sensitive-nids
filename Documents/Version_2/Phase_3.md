# Phase 3: seven ways to set the exam

[← Phase 2](Phase_2.md) · [All documents](../README.md) · [Phase 4 →](Phase_4.md)

## 1. In one minute

A test is only fair if the model has not seen its questions before. One split cannot close every loophole, so we built seven, each closing a different one. A separate program searched each split for forbidden overlap and found none. The main split keeps every conversation completely on one side.

## 2. The question

How can we divide the flows so that a model cannot pass by memory?

## 3. What we did, and why this way

| Split | Rule | What it tests |
|---|---|---|
| P1 | Shuffle all rows | The common, easy exam |
| P2 | Remove repeated rows, then shuffle | What version 1 did |
| **P3, the main split** | Keep whole conversations together | No flow from a known conversation in the test |
| P4 | Train on the early part of each attack, test on the later part | Does it still work later? |
| P5 | Hide one infected computer | Can it spot a new infected computer? |
| P6 | Keep flows together that differ only in the port | No near-copies of port scans |
| P7 | Hide one complete attack tool | Can it spot a tool it never saw? |

A **conversation** means all flows on one day between the same two addresses and ports.

**Five rounds.** For P1, P2, P3 and P6 the data is cut into five equal parts. In each round three parts train, one is for practice (*validation*) and one is the test. After five rounds, every flow has been tested once. This gives rare attacks as many test examples as possible.

**The same exam for both versions.** If a conversation is in the test for the original data, it is also in the test for the repaired data. So a difference between the two cannot come from a different draw.

## 4. What we found

**The splits do their job.** A separate program rebuilt all 1,343,465 conversations from the raw columns and searched for forbidden overlap: 57 checks on the original data (O17L), and 57 and 24 on the two repaired releases (R17 and W17). None failed.

**A random split leaves many relatives.** Share of test flows whose conversation also appears in training or validation, with split P1:

| Family | Original | Repaired |
|---|---|---|
| DoS | 100% | 100% |
| Brute Force | 84.0% | 0.3% |
| Web Attack | 81.3% | 3.9% |
| Bot | 60.1% | 1.0% |
| Port Scan | 0.5% | 5.3% |

Repair removes most of this overlap, because one connection is no longer cut into many rows. DoS stays at 100%, because those tools use the same ports again and again. With P3 every family is at zero.

**Removing repeated rows does not fix port scans.** After P2, 96% to 98% of port-scan test flows still have a near-copy that differs only in the port. Only P6 removes them.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| P3 and P6 cannot be combined on the original data: 99.6% of DoS flows would become one block that cannot be divided | Kept them as two separate splits |
| A missing window value is −1 in O17L and 0 in R17 | Rule: change −1 to 0. Otherwise a model would notice the release, not the attack |
| A split by whole days would leave attacks out of training, because each happened on one day | P4 cuts *inside* each attack instead |
| Heartbleed is one single conversation, Infiltration six | Reported as counts, never averaged into the score |

## 6. What changed because of it

- P3 became the main split of [Phase 5](Phase_5.md).
- **The main score is macro-F1 over seven families.** With all nine, 47 flows would decide two ninths of it. *This choice is waiting for the guide's approval.*
- Web attacks are scored over all five rounds together, because one round has only about 20.
- We predicted that a stricter split would matter more on the original data. Phase 5 did **not** confirm this.

## 7. What it does not show

- **How much overlap changes the score.** Overlap only shows that memory *could* help. Phase 5 measures whether it does.
- **Full independence.** P3 still allows near-copies, and P4 and P6 still allow shared conversations.
- **A real test over time.** All data comes from one week.

One round's practice part is another round's test part. So every choice must be made inside its own round.

## 8. Where the evidence is

| What | Where |
|---|---|
| Report | [Phase3_Splits_Report.md](../../NIDS_Project/v2/reports/Phase3_Splits_Report.md) |
| Results of the checks | [results/phase3](../../NIDS_Project/v2/results/phase3) |
| Settings | [splits.json](../../NIDS_Project/v2/configs/splits.json) |
| Code | [src/splits](../../NIDS_Project/v2/src/splits) |
| Tests | [test_splits.py](../../NIDS_Project/v2/tests/test_splits.py) |
