# Stage C: rules for a fair test

[← Stage B](Stage_B.md) · [All documents](../README.md) · [Stage D →](Stage_D.md)

## 1. In one minute

A model must be tested on flows it has not seen. We split the cleaned data at random into 70% training, 15% validation and 15% test, and fixed strict rules for using them. We wanted to keep whole conversations together, but the published files have no addresses, so this was impossible. The split is therefore a random split without exact copies, not more. Near-copies of port scans stayed on both sides.

## 2. The question

How must the data be divided so that the final score says something about new traffic?

Three things can make a test too easy. This is called **leakage**, because information about the test slips into the training:

| Source of leakage | Example |
|---|---|
| Copies | The same row is in training and test |
| Conversations | One attack produces hundreds of similar flows; some land in training, some in the test |
| The day | Each attack happened on one day, so a model can learn the day instead of the attack |

## 3. What we did, and why this way

| Part | Rows | Used for |
|---|---|---|
| Training | 1,764,535 | Learning |
| Validation | 378,116 | Set aside and left unused; choices were made with five folds inside the training part |
| Test | 378,112 | The final score, **once** |

Each class has the same share in all three parts (a *stratified* split). The rarest class, Heartbleed, has 8, 2 and 1 flows.

**Four rules for Stage D:**

1. Scaling is learned from training data only.
2. Balancing rare classes happens in training data only.
3. Validation and test data keep their natural mix.
4. The test part is used once, for the final model.

**Why not split by day?** Each attack occurs on one day. A split by day would leave whole attacks out of training.

**A fingerprint for ten key files** was saved, so that later changes can be noticed.

## 4. What we found

- The three parts share no exact copy (same features *and* same label).
- All 15 classes are present in every part.
- **The grouping had no effect.** We had built a group number from file, label and all features, hoping to keep related flows together. After repeated rows were removed, every flow had its own group: 2,520,763 groups for 2,520,763 flows. The Stage C report states this limit openly.

## 5. What went wrong, and how we handled it

**Some sentences in the C2 report are too strong.** It says "with mathematical certainty" that "no identical flow vector exists across partition boundaries". This is true if the label is counted as part of the row. Without the label, it is not:

| Measured on 25 December 2026 | Result |
|---|---|
| Feature vectors that occur in both training and test | 121, all with *different* labels on the two sides |
| Port-scan test flows that match a training flow | 43 of 13,604 |
| The same, ignoring the destination port | **13,380 of 13,604 (98.4%)** |

The 121 vectors exist because the source files give some identical measurements different labels. The port scans are near-copies: they differ only in the port number. We did not know their number when Stage C was finished.

**Two fingerprints no longer match.** Of the ten files on the list, eight are unchanged, including the data and the split. Two programs differ: `stage_c2_leakage_limitation.py` and `stage_c5_handoff_package.py`. The list was made at 21:46 on 12 September 2026. The reports of these two programs were written at 21:50. So they were most likely edited in those minutes. Git has only the later version, so we cannot show what changed. They write reports and do not touch the data or the split.

## 6. What changed because of it

- Stage D followed the four rules, and the test part was used once.
- The missing conversations became a main reason for [version 2](../03_Why_Version_2.md). It uses files with addresses and [seven kinds of split](../Version_2/Phase_3.md).

## 7. What it does not show

- That conversations or attack campaigns were kept apart. They were not.
- That the model would score the same on later traffic or on another network.
- That the version 1 score is wrong. In version 2, stricter splits gave nearly the same scores ([Phase 5](../Version_2/Phase_5.md)).

## 8. Where the evidence is

| What | Where |
|---|---|
| The split | [B1 report](../../NIDS_Project/data/stage_b/partitions/B1_group_partition_report.md), [C1 report](../../NIDS_Project/data/stage_c/C1_partition_audit_report.md) |
| What the split can and cannot promise | [C2 report](../../NIDS_Project/data/stage_c/C2_leakage_claim_report.md) |
| Fingerprints | [C3 report](../../NIDS_Project/data/stage_c/C3_reproducibility_manifest.md) |
| The four rules | [C4 report](../../NIDS_Project/data/stage_c/C4_boundary_governance_spec.md) |
| Decisions | [Stage C record](../../NIDS_Project/data/stage_c/stage_c_decision_record.md) |
| Copies and near-copies | [document_numbers.json](../../NIDS_Project/v2/results/checks/document_numbers.json) |
| Code | `stage_c1` to `stage_c5` in [scripts](../../NIDS_Project/scripts) |
