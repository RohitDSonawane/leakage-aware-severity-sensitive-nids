# Phase 0: does our public text match our results?

[← Stage E](../Version_1/Stage_E.md) · [All documents](../README.md) · [Phase 1 →](Phase_1.md)

## 1. In one minute

Before starting version 2, we compared our public documents with our own saved results. Several statements were wrong: old scores, a wrong number of features, and text about addresses that the data does not contain. We corrected the text on 23 December 2026. No experiment was run again and no result changed.

## 2. The question

Does every number and every claim in the main README agree with a saved result file?

## 3. What we did, and why this way

We went through the README line by line and looked up each number in the result files of [version 1](../Version_1/Stage_A.md). Where they differed, the result file won. We did this first because version 2 compares itself with version 1. A wrong starting point would spoil every later comparison.

## 4. What we found

| Topic | The README said | The saved results say |
|---|---|---|
| Accuracy | 99.81% | 99.85% |
| Macro-F1, 15 classes | 0.8660 | 0.8984 |
| Features in the final model | 39, "without destination port" | 23, **with** destination port |
| Rows after cleaning | 2,522,299 | 2,520,763 |
| Repeated rows removed | 296,558 | 307,078 |
| Prices of mistakes | A table that was never used | The table used in the program |
| Effect of other prices | "The conclusions do not depend on the specific numbers chosen" | The total changes by up to 3.53 times |

Two of the wrong scores were *lower* than the real ones. The text was out of date, not made to look better.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| The README spoke of "strict group-level isolation" | Now it says plainly: a random split after repeated rows were removed |
| The Stage B record said flows were grouped by IP address, but the files have no addresses | Corrected in the record, with a dated note, and in the program that writes it |
| There was no section on limits | Added |
| Four links in the document index were broken | Repaired |

## 6. What changed because of it

- The README became a fair starting point for version 2.
- We set a rule for all later work: **every number in a text must come from a saved result file.**
- Three numbers that were still without a file were measured again on 25 December 2026 and saved in [document_numbers.json](../../NIDS_Project/v2/results/checks/document_numbers.json).

## 7. What it does not show

It shows that the text agrees with the results. It does not show that the results are good enough. That is the subject of [Why version 2](../03_Why_Version_2.md).

## 8. Where the evidence is

This phase has **no report and no result file**. The evidence is the change itself in Git: commit `1391957` of 23 December 2026. To see it:

```powershell
git show 1391957
```

| What | Where |
|---|---|
| The corrected record | [Stage B record](../../NIDS_Project/data/stage_b/stage_b_decision_record.md) |
| Final test of version 1 | [D5 report](../../NIDS_Project/data/stage_d/D5_test_evaluation_report.md) |
| Cleaning | [A2 report](../../NIDS_Project/data/reports/A2_cleaning_audit_report.md) |
| Prices | [E2](../../NIDS_Project/data/stage_e/E2_cost_matrix_report.md) and [E4](../../NIDS_Project/data/stage_e/E4_sensitivity_report.md) reports |
