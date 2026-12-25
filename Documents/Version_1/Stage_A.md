# Stage A: cleaning the data

[← Why version 2](../03_Why_Version_2.md) · [All documents](../README.md) · [Stage B →](Stage_B.md)

## 1. In one minute

The published CICIDS2017 files contain broken, empty and repeated rows. We removed them by fixed rules and checked that every removed row is accounted for. 2,520,763 of 2,830,743 rows remained, with 69 of 78 features. Cleaning did not repair the deeper faults of the dataset, and we found out later how much that matters.

## 2. The question

Can we turn the published files into a table that a model can learn from, without hiding what we removed?

## 3. What we did, and why this way

The work had three steps, each with its own program: **look** (change nothing), **clean** (by written rules), **check** (compare the result with the rules).

| Rule | Reason |
|---|---|
| Repair the names of three web attacks | They contained a broken character, which would confuse any program that compares names |
| Remove rows with missing or infinite values | They appear only in two "per second" columns, where a value was divided by zero |
| Remove rows with impossible negative sizes | A header cannot be −32 billion bytes long |
| Remove repeated rows, across all files | An exact copy in training and test would make the test too easy |
| Remove eight features that are always 0 | They carry no information |
| Remove one feature that is an exact copy of another | It adds nothing |

Two things were **kept on purpose**:

- The value −1 in the two window-size columns. It means "no window", which is information.
- Small negative times of a few millionths of a second, in up to 2,891 rows. They come from clock rounding. We had no safe rule for them.

## 4. What we found

| Step | Rows |
|---|---|
| Published rows | 2,830,743 |
| Missing or infinite values | − 2,867 |
| Impossible negative sizes | − 35 |
| Repeated rows | − 307,078 |
| **Left** | **2,520,763** |

The program adds these up itself and stops if the sum is wrong.

Repeated rows are not spread evenly. Cleaning removed 45% of the SSH password-guessing rows and 43% of the port scans, but only 0.01% of DDoS. No attack class disappeared.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| Two numbers for repeated rows (308,381 and 307,078) look like a contradiction | They are not. The first counts all published rows, the second counts after the broken rows were gone. The check report says so |
| The README once gave other numbers for the removed rows | Corrected in [Phase 0](../Version_2/Phase_0.md) |

## 6. What changed because of it

All later stages of version 1 use this one cleaned table. Its checksum (a fingerprint that changes if the file changes) was saved in [Stage C](Stage_C.md), and it still matches.

## 7. What it does not show

- **Cleaned is not repaired.** Conversations cut in the wrong places, wrongly calculated features and wrong labels are still inside. They can only be repaired from the original packet recordings. See the [data guide](../02_Data_Guide.md).
- **No exact copies does not mean no near-copies.** Port scans that differ only in the port number remain. See [Stage C](Stage_C.md).

## 8. Where the evidence is

| What | Where |
|---|---|
| Inspection | [A1 report](../../NIDS_Project/data/reports/A1_dataset_inspection_report.md) |
| What was removed | [A2 report](../../NIDS_Project/data/reports/A2_cleaning_audit_report.md) |
| Check of the result | [A3 report](../../NIDS_Project/data/reports/A3_validation_report.md) |
| Code | [stage_a1_inspect.py](../../NIDS_Project/scripts/stage_a1_inspect.py), [stage_a2_clean.py](../../NIDS_Project/scripts/stage_a2_clean.py), [stage_a3_validate.py](../../NIDS_Project/scripts/stage_a3_validate.py) |
