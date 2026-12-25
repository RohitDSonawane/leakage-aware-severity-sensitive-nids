# Phase 2: what is really in the data?

[← Phase 1](Phase_1.md) · [All documents](../README.md) · [Phase 3 →](Phase_3.md)

## 1. In one minute

We collected four versions of the 2017 recording and counted everything in them. Repair changes the data a lot: port scans rise from 158,930 to 230,833 flows, and web attacks fall from 2,180 to 104. The original tool had cut conversations in the wrong places. Repair fixes that, but some traces of the recording set-up remain.

## 2. The question

What exactly does repair change, and are our copies of the data correct?

## 3. What we did, and why this way

| Step | Reason |
|---|---|
| Downloaded each version and saved its checksum | So that anyone can check they have the same files |
| Compared our class counts with the published ones | To catch a wrong or incomplete download |
| Counted attacks, repeated rows and contradicting labels in each version | To see what repair changes |
| Looked for the same conversations in original and repaired data | Only then can the two be compared fairly later |

The versions are called O17, O17L, W17 and R17. The [data guide](../02_Data_Guide.md) explains them. No model was trained in this phase.

## 4. What we found

**Our copies are right.** All counts match the published ones, or the difference is explained.

**Repair changes which attacks are in the data:**

| Family | Original (O17L) | Repaired (R17) | Main reason |
|---|---|---|---|
| Port Scan | 158,930 | 230,833 | A scan from inside the network had been labelled normal |
| DoS | 252,661 | 171,634 | One connection is no longer cut into several rows |
| Bot | 1,966 | 736 | Calls that delivered nothing now count as normal |
| Web Attack | 2,180 | 104 | Most were attempts without effect |

**The original tool glued separate connections together.** 57.0% of the original DoS flows contain a silence of more than a minute. In W17 it is 1.9%. The typical DoS flow lasts 84.56 seconds in the original and 0.16 seconds in W17.

**Both versions hold the same conversations.** 99.9% of the conversation groups in O17L are also in R17. So both can later be split in the same way.

**Repeated rows are not always a fault.** In R17, 230,833 port-scan flows have only 7,709 different sets of values once the port is ignored. A scan simply repeats the same knock on many doors.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| 288,602 rows of O17L are completely blank | Dropped and counted. All 2,830,743 real rows are there |
| Times in O17L have no AM or PM | A rule: hours 1 to 7 are afternoon. All files then lie between 08:42 and 17:10 |
| 71,767 flows are called "Infiltration - Portscan" in R17 | Counted as Port Scan, because that is what the traffic does |
| "Packets" larger than a network cable can carry appear in 99.98% of repaired DDoS rows and 12.52% of normal rows | They show how the traffic was recorded. **Repair does not remove this.** Tested later in [Phase 5](Phase_5.md) |

## 6. What changed because of it

- **R17 became the main data**, and O17L the original side of each comparison.
- Attempted attacks count as normal in the main analysis. Removing them is a second check.
- Port scans needed a split of their own ([Phase 3](Phase_3.md), split P6).
- Infiltration and Heartbleed were marked as too rare to score.

## 7. What it does not show

- That R17 is free of faults. We say "a repaired release", not "clean data".
- Whether repair makes detection better or worse. No model was used here.
- Anything about the 2018 data. It was added in [Phase 6](Phase_6.md).

## 8. Where the evidence is

| What | Where |
|---|---|
| Report | [Phase2_Data_Audit.md](../../NIDS_Project/v2/reports/Phase2_Data_Audit.md) |
| Counts for each version | `audit_*.json` in [results/phase2](../../NIDS_Project/v2/results/phase2) |
| Length of flows and silences | [flow_structure.json](../../NIDS_Project/v2/results/phase2/flow_structure.json) |
| Shared conversations | [shared_groups.json](../../NIDS_Project/v2/results/phase2/shared_groups.json) |
| Code | [src/ingest](../../NIDS_Project/v2/src/ingest) |
