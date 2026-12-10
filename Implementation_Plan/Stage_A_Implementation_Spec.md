# Stage A — Dataset Integrity Implementation Specification

### For direct use by an agentic coding IDE (e.g., Claude Code, Cursor, Copilot Workspace)

**Project:** ML-based Network Intrusion Detection System (NIDS) on CICIDS2017
**Document scope:** Stage A only — Dataset Inspection (A.1), Cleaning (A.2), Validation (A.3)
**Status:** **COMPLETED & VERIFIED.** Stage A output (`cleaned_dataset.parquet`, 2,520,763 rows, 70 columns) sealed in `NIDS_Project/data/cleaned/`. Validation reports A.1, A.2, and A.3 audited and signed off in `NIDS_Project/data/reports/`.
**Source of truth:** This document consolidates decisions made across `04_Dataset_Characterisation.md`, `06_Preprocessing_FeatureSelection.md`, `07_Evaluation_Protocol.md`, `08_ModelDev_SeverityEvaluation.md`, and the planning conversation that locked the Stage-A policy. It supersedes any ambiguity left open in those research documents — where the research documents say "this needs a decision," this document gives the decision.

**Revision note (v3):** A third pass, focused on implementation-hardening rather than new research content, closed 19 of 20 gaps identified in a detailed review of v2: exact CSV parsing/encoding/delimiter rules and numeric-type-failure handling (Section 2.1); missing/unexpected raw-file handling (Section 2.2); output-overwrite refusal (Section 2.3); environment/version logging and a `stage_a_config.json` version file (Sections 2.4–2.5); an exact byte-level label-normalisation mapping restricted to the three known corrupted "Web Attack" labels (Section 3.3 item 2); explicit exclusion of `__source_file__` from duplicate-row comparison, now stated as a MANDATORY rule rather than a recommendation (Rule 6, Section 4.2; Section 7); NaN-handling ordering notes for constant-feature and duplicate-feature detection (Section 3.3 items 7–8); locked column-order and row-order preservation rules (Section 4.3); an internal, non-overlapping removal-reason tracking mechanism with an explicit precedence rule for rows matching multiple removal criteria (Section 4.3); a mandatory automated arithmetic-reconciliation assertion (Section 4.4a); SHA-256 checksumming of raw files in A.1, re-verified in A.3, replacing the weaker file-size comparison (Sections 3.3 item 1, 5.2 item 4); a universal stop-don't-improvise failure rule (Section 0); and a consolidated "Cleaned Dataset Contract" (Section 7b) as a single definition-of-done. The **one point left deliberately open** is the treatment of the seven "Group 2" negative-value columns (Section 7a) — this remains a genuine, unresolved research decision that only the human can make, not an implementation ambiguity that can be tightened away.

**Revision note (v2):** A second, closer pass through all source documents (including `01_Literature_Review.md`, `02_Research_Landscape.md`, `03_Papers_Catalog.md`, `05_Methodology_Overview.md`) surfaced one material gap not caught in v1: the dataset contains negative values in **ten** conceptually non-negative columns, not three — see the new Section 7a. Inspection scope in Section 3.3(4) has been widened accordingly, exact header duplicate positions and reference figures for duplicates/constants have been added throughout Section 3.3, and the "eight constant features" claim has been flagged as internally inconsistent in the source data (Section 3.3 item 7) so the agent computes the real count rather than targeting a pre-stated number. No previously locked decision (Section 6) was changed — this revision only adds inspection precision and visibility, it does not alter Rules 1–9.

---

## 0. How to use this document

You (the coding agent) are being asked to execute **three sequential, strictly separated sub-stages**:

| Sub-stage Name Can it modify data? Can it decide new rules?  |            |                                                  |                                                     |
| ------------------------------------------------------------ | ---------- | ------------------------------------------------ | --------------------------------------------------- |
| A.1                                                          | Inspection | **No** — read-only                               | **No** — report only, ask if something new is found |
| A.2                                                          | Cleaning   | **Yes** — produces a new cleaned dataset         | **No** — execute the rules below exactly            |
| A.3                                                          | Validation | **No** — read-only comparison of raw vs. cleaned | **No** — report only                                |

Do not skip ahead. Do not merge sub-stages. Do not perform any operation belonging to a later project stage (feature selection, scaling, encoding, splitting, imbalance handling — see Section 8, "Do-Not-Do List").

At the end of each sub-stage, stop and produce the specified report artifact. A human will review it before you proceed to the next sub-stage.

**Universal failure-mode rule (applies to every sub-stage, every script):** When any unexpected condition is encountered, **stop and report — do not improvise, guess, repair, or silently skip.** This applies without exception to: CSV parsing failures, an unexpected number of columns in a row, a numeric-parsing failure in a supposedly numeric cell, an unexpected or duplicate column name, a missing expected file, an unexpected extra file, a label value that doesn't match the known set, a checksum mismatch on the raw files, a failed validation check in A.3, or a corrupted/partial output file. In every one of these cases the correct behavior is to halt the script and print/log a clear description of what was found, not to work around it.

---

## 1. Dataset Provenance (locked)

- **Source:** Kaggle mirror — "Network Intrusion Dataset" (`chethuhn/network-intrusion-dataset`), itself a redistribution of the official CICIDS2017 dataset published by the Canadian Institute for Cybersecurity (CIC), University of New Brunswick (UNB): `https://www.unb.ca/cic/datasets/ids-2017.html`.
- **Variant:** This is the "MachineLearningCSV" flow-feature distribution (CICFlowMeter output; no raw packets, no IP/port/timestamp fields except `Destination Port`).
- **Files expected (8 total):** 
  1. `Monday-WorkingHours.pcap_ISCX.csv`
  2. `Tuesday-WorkingHours.pcap_ISCX.csv`
  3. `Wednesday-workingHours.pcap_ISCX.csv`
  4. `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv`
  5. `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv`
  6. `Friday-WorkingHours-Morning.pcap_ISCX.csv`
  7. `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv`
  8. `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`
- **Expected shape:** \~2,830,743 total rows, 79 columns per file (78 numeric features + `Label`), byte-identical headers across files.
- **Provenance statement to carry into the dissertation (do not silently omit):** *"The dataset used is the Kaggle-hosted redistribution of the original CICIDS2017 flow-feature CSVs, originating from the UNB/CIC IDS-2017 project. Exact byte-for-byte equivalence to the canonical CIC release could not be independently verified, as no checksum, license file, or data dictionary accompanied the archive."*

---

## 2. Repository / Data Directory Structure (create exactly this layout)

```text
project_root/
├── data/
│   ├── raw/                          # original 8 CSVs — NEVER modified, NEVER overwritten
│   │   ├── Monday-WorkingHours.pcap_ISCX.csv
│   │   ├── ... (7 more)
│   │
│   ├── cleaned/
│   │   └── cleaned_dataset.csv       # (or .parquet — see note below) output of A.2 only
│   │
│   └── reports/
│       ├── A1_dataset_inspection_report.md   (+ .json with raw numbers)
│       ├── A2_cleaning_audit_report.md       (+ .json with raw numbers)
│       └── A3_validation_report.md           (+ .json with raw numbers)
│
├── scripts/
│   ├── stage_a1_inspect.py
│   ├── stage_a2_clean.py
│   └── stage_a3_validate.py
│
└── logs/
    └── (any raw console logs, optional)

```

**Format note:** CSV is acceptable for `cleaned_dataset.csv`, but given the row count (\~2.5–2.8M rows), prefer writing a `.parquet` copy alongside it (`cleaned_dataset.parquet`) for faster reloads in later stages. Both are optional as long as one canonical file exists; `.parquet` preserves dtypes more reliably and is recommended as primary, with CSV as a human-readable secondary if disk space allows.

**Absolute rule:** `data/raw/` is read-only from the moment this project starts. No script may write into it, rename files in it, or modify it in place. Every script that touches raw data opens it in read mode only.

### 2.1 CSV reading rules (locked)

To guarantee A.1 inspects the data exactly as supplied, without silently altering it during load, every script that reads a raw CSV must follow these rules:

- **Encoding:** read as UTF-8. If a file fails to decode as UTF-8, do not fall back silently to another encoding (e.g. `latin-1`) — stop and report the decoding error, including the byte offset if available. (This matters specifically because the three "Web Attack" labels are known to contain a Unicode replacement-character artifact — see Section 3.3, item 2 — but that is a *label content* issue to be handled at the label-normalisation step, not a file-encoding failure; if the file cannot be decoded as UTF-8 at all, that is a different, more serious problem and must be reported as such.)
- **Delimiter:** comma (`,`). Do not auto-detect.
- **Header:** the first row of every file is the header row. Do not skip rows, do not treat any data row as a header.
- **Quoting:** use standard CSV quoting rules (fields may be quoted with `"`); do not disable quote handling.
- **Whitespace inside values:** preserve exactly as read (do not strip whitespace from cell values at load time — column *header* whitespace is normalized per Rule 1 in Section 4.2, but that is a header-only operation, not a cell-value operation).
- **Malformed rows:** if a row has a different number of fields than the header (too many or too few columns), do not skip it and do not attempt to repair it — stop and report the exact file, line number, and the malformed content.
- **Row count / column count mismatch across files:** if any file's column count doesn't match the others (after whitespace-only header normalization), stop and report — do not attempt to align or reconcile columns automatically.
- **Numeric type inference:** columns expected to be numeric (all 78 feature columns; every column except `Label`) are parsed as numeric based on the schema established in A.1's structural confirmation (Section 3.3, item 1), not by ad hoc per-file type sniffing. If any cell in a column expected to be numeric fails to parse as a number (e.g., contains a stray non-numeric string), **do not silently coerce it to** **`NaN`** — report it explicitly as an "UNCLASSIFIED ISSUE — non-numeric value in numeric column" with the exact file, row, column, and raw string value, and stop for a human decision on that specific case before continuing. This is important because a downstream rule (Rule 3, missing/infinite values) removes rows containing `NaN` — if bad strings were silently converted to `NaN` first, they would be deleted under a rule that was never actually about them, and the audit trail would misattribute the removal reason.

### 2.2 Missing / unexpected file handling (locked)

- If any of the 8 expected files (Section 1) is missing from `data/raw/`, **stop A.1 immediately** and report exactly which file(s) are missing. Do not proceed with a partial dataset.
- If `data/raw/` contains any file not in the expected list of 8, **report it but do not include it** in any inspection, cleaning, or validation step without an explicit human decision to add it.

### 2.3 Output overwrite behavior (locked)

- Scripts must **never silently overwrite** an existing `cleaned_dataset.parquet`/`.csv`, or any existing report file (`A1_*`, `A2_*`, `A3_*`).
- Default behavior: if the target output file already exists, **refuse to run and report the conflict**, rather than overwriting it.
- If the human genuinely wants to re-run a sub-stage, that must be an explicit, deliberate action (e.g., an explicit `--overwrite` flag or manually removing the old output first) — never the default path.

### 2.4 Reproducibility / environment logging (locked)

Every one of the three reports (A1, A2, A3) must record, near the top of the report:

- Python version
- pandas version
- NumPy version
- PyArrow version (if Parquet is used)
- Operating system
- The exact script filename and, if available, a Git commit hash or other version identifier for the script that produced the report
- The specification version this run was executed against (see Section 2.5)

### 2.5 Stage-A configuration/version file (locked)

Create a single machine-readable configuration file, `data/reports/stage_a_config.json` (written once, at the start of A.1, and read — not rewritten — by A.2 and A.3), containing at minimum:

```json
{
  "spec_version": "Stage-A-v3",
  "expected_files": ["Monday-WorkingHours.pcap_ISCX.csv", "... (8 total)"],
  "expected_classes": ["BENIGN", "DoS Hulk", "... (15 total)"],
  "group1_negative_value_columns": ["Fwd Header Length", "Bwd Header Length", "min_seg_size_forward"],
  "group2_negative_value_columns": ["Flow Duration", "Flow IAT Mean", "Flow IAT Max", "Flow IAT Min", "Fwd IAT Min", "Flow Bytes/s", "Flow Packets/s"],
  "sentinel_columns_preserved": ["Init_Win_bytes_forward", "Init_Win_bytes_backward"],
  "output_format": "parquet"
}

```

Every report should print `Specification version: Stage-A-v3` (or whatever version is current) so a reader can immediately tell which locked ruleset produced the numbers. If this document is revised again later (Stage-A-v4, etc.), bump this version string — do not reuse an old version string for a changed ruleset.

---

## 3. Stage A.1 — Dataset Inspection (READ-ONLY)

### 3.1 Objective

Produce a factual, numeric inspection report of the dataset **exactly as supplied**, with zero modification, so that the cleaning rules in Section 4 can be executed against confirmed, real numbers rather than the approximate figures quoted in the research documents (those figures came from a similar but not necessarily identical copy of the dataset).

### 3.2 Hard constraints

- No row may be deleted, altered, imputed, or reordered.
- No column may be renamed, dropped, or recast in the underlying files.
- A.1 may write only the explicitly specified inspection reports and `stage_a_config.json`.
- If normalization of column names is needed to do the inspection safely (e.g., to look up `"Flow Bytes/s"` vs `" Flow Bytes/s"`), do this **in memory only**, never by rewriting the raw files.

### 3.3 What to inspect and report

**(1) File and structural confirmation**

- List each of the 8 filenames actually found in `data/raw/`.
- For each file: row count, column count, column names (raw, including whitespace as-is).
- Confirm (or flag mismatch) that all 8 files share identical column names once whitespace is stripped.
- Report each column's pandas/inferred dtype per file.
- **Compute and record a SHA-256 checksum of each raw CSV file exactly as stored on disk**, before any parsing. Save these 8 checksums in `A1_dataset_inspection_report.json` under a `raw_file_checksums` key. This is the baseline A.3 will re-verify against (see Section 5.2, item 4) — it is materially stronger evidence of "raw data untouched" than comparing file sizes or row counts alone, since two different files could coincidentally share a size.

**(2) Labels**

- List every unique value in the `Label` column, globally (across all 8 files) and per file.
- Count rows per unique label value, globally and per file.
- Explicitly check for: empty strings, whitespace-only values, `NaN`/`null`, and any label string not matching one of the 15 expected classes (`BENIGN`, `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `Heartbleed`, `Web Attack – Brute Force`, `Web Attack – XSS`, `Web Attack – Sql Injection`, `Infiltration`, `Bot`, `PortScan`, `DDoS`, `FTP-Patator`, `SSH-Patator`) — including byte-level mismatches such as the Unicode replacement character (`\xef\xbf\xbd`) reported in the three "Web Attack" labels. Report the exact raw bytes of any label that doesn't cleanly match ASCII expectations.
- Report count of rows with missing/blank/unrecognised labels.

**Exact label-normalisation mapping (locked — apply only this, nothing broader):**

| Raw label as found in file (byte pattern) Normalised final label                |                              |
| ------------------------------------------------------------------------------- | ---------------------------- |
| `Web Attack` + U+FFFD replacement character (`\xef\xbf\xbd`) + ` Brute Force`   | `Web Attack – Brute Force`   |
| `Web Attack` + U+FFFD replacement character (`\xef\xbf\xbd`) + ` XSS`           | `Web Attack – XSS`           |
| `Web Attack` + U+FFFD replacement character (`\xef\xbf\xbd`) + ` Sql Injection` | `Web Attack – Sql Injection` |
| Any of the other 12 expected class strings, exactly as they appear              | unchanged                    |

Rules governing this mapping, to prevent over-correction:

- **Only** the documented U+FFFD replacement-character pattern in the three named "Web Attack" labels is repaired. No other label substring is pattern-matched or "fixed."
- Leading/trailing whitespace **is** stripped from every label value before comparison (consistent with treating whitespace-only values as invalid, per the check above), but internal whitespace and punctuation are otherwise left untouched.
- No Unicode dash-variant normalisation (en-dash vs. em-dash vs. hyphen) is performed beyond the specific replacement-character repair above — if a label contains a dash variant not matching the expected en-dash (`–`) exactly, and it is not one of the three known corrupted values, it must be reported as an "UNCLASSIFIED ISSUE," not silently coerced.
- Any label that does not match either an expected class string exactly (after whitespace stripping) or one of the three documented corrupted patterns is treated as invalid under Rule 2 (Section 4.2) and is a candidate for removal — it must never be guessed into the "closest" known class.

**(3) Missing and infinite values**

- Run an explicit `NaN` check (`isna()`) AND an explicit infinite check (`isinf()` after isolating numeric columns) — do not rely on `isna()` alone, since `inf` is a valid float and will not be caught by it.
- Report, per column and per file: count of `NaN`, count of `+inf`, count of `-inf`.
- Report the total number of **unique rows** affected (a row with both a NaN and an inf in different columns should only be counted once in the "rows affected" total, but each column's individual count should also be shown).
- Cross-tabulate affected rows by `Label` (i.e., how many affected rows belong to each class) — this matters because the research documents found this anomaly to be class-concentrated, not uniform.

**(4) Negative values in conceptually non-negative columns — full scope, not just three columns**

The research documents actually report negative values in **ten** columns, not only the three that were named in the locked cleaning decision. It is essential that A.1 inspect and report on **all ten**, so the human can see exactly what is and is not being addressed by the locked Rule 4 (Section 4.2, row 4) before Stage A is signed off.

- **Group 1 — the three columns covered by the locked cleaning rule** (large-magnitude values, attributed to probable integer overflow): `Fwd Header Length` (and its duplicate-named counterpart — see item 8 below), `Bwd Header Length`, `min_seg_size_forward`.
- **Group 2 — columns with negative values that are** ***not*** **covered by any locked cleaning rule** (small-magnitude values in duration/rate/IAT statistics, attributed in the research documents to plausible clock-rounding or timestamp-ordering artifacts rather than overflow): `Flow Duration`, `Flow IAT Mean`, `Flow IAT Max`, `Flow IAT Min`, `Fwd IAT Min`, `Flow Bytes/s`, `Flow Packets/s`.

For **every one of these ten columns**, report: count of negative rows, exact observed minimum value, exact observed maximum value, and a value→count frequency table for the negative values. Cross-tabulate negative-row counts by `Label` for each column.

Do **not** apply any threshold or judgment call about "how negative is too negative" — report literally all negative values found, in both groups.

For Group 1 only, additionally run the power-of-two boundary check described in the research documents (compare `abs(observed minimum)` against the nearest 2ⁿ for n in a reasonable range, e.g. 20–40, and report the absolute and relative deviation) — this is supporting evidence for the overflow explanation and should be included in the report as context, not as a new cleaning criterion.

- **Flag for human decision if the actual counts/values differ substantially from the reference figures below** — a difference in magnitude does not itself require a new decision (Rule 4 still applies to Group 1 exactly as written), but a difference in *which columns exhibit negative values*, or *new anomaly types not listed here*, must be reported as an "UNCLASSIFIED ISSUE."
- **Explicitly restate in the A.1 report** that Group 2 negative values are known and quantified but are **not removed by any current Stage-A rule** (this is a deliberate, documented scope limitation from the locked decisions — see Section 7a below — not an oversight).

**Reference figures from the research documents (approximate — from a possibly different copy of the archive; use only as a sanity check, not ground truth):**

| Column Group Reported negative rows Reported min value  |   |       |                 |
| ------------------------------------------------------- | - | ----- | --------------- |
| `Flow Duration`                                         | 2 | 115   | −13             |
| `Flow IAT Mean`                                         | 2 | 115   | −13             |
| `Flow IAT Max`                                          | 2 | 115   | −13             |
| `Flow IAT Min`                                          | 2 | 2,891 | −14             |
| `Fwd IAT Min`                                           | 2 | 17    | −12             |
| `Flow Bytes/s`                                          | 2 | 85    | −261,000,000    |
| `Flow Packets/s`                                        | 2 | 115   | −2,000,000      |
| `Fwd Header Length` (+ duplicate)                       | 1 | 35    | −32,212,234,632 |
| `Bwd Header Length`                                     | 1 | 22    | −1,073,741,320  |
| `min_seg_size_forward`                                  | 1 | 35    | −536,870,661    |

If your computed figures differ meaningfully from this table, report the actual figures — they govern the cleaning step, not this reference table.

**(5)** **`-1`** **sentinel values in TCP window columns**

- Inspect `Init_Win_bytes_forward` and `Init_Win_bytes_backward`.
- Report count and percentage of rows with exactly `-1` in each column, globally and per `Label`.
- Do not alter these values. This is inspection only, and per the locked policy (Section 4) these values will be **kept**, not removed or recoded.

**(6) Duplicate rows**

- Compute duplicate rows **within each individual file** (report count and % per file).
- Compute duplicate rows **across the combined 8-file dataset** (i.e., after concatenation, using a full-row hash across all 79 columns including `Label`). Report: 
  - total unique rows,
  - total duplicate-beyond-first-occurrence rows,
  - how many of those cross-file duplicates were NOT already counted as within-file duplicates (i.e., the incremental cross-file-only duplicate count).
- Cross-tabulate duplicate rows by `Label` (which classes are most affected by deduplication — this is critical given how few rows some classes have).

**Reference figures from the research documents (approximate — sanity check only, not ground truth):** within-file duplicates ≈9.06% (≈256,479 rows) summed across the 8 files individually, ranging from ≈1.17% (Friday-Afternoon-DDos) up to ≈25.26% (Friday-Afternoon-PortScan); combined cross-file total ≈10.89% (≈308,381 rows), implying an incremental cross-file-only duplicate contribution of ≈1.83% (≈51,902 rows). Use 64-bit (or stronger) row hashing across all columns including `Label` for tractability at this row count; note the (very small) theoretical hash-collision probability in the report rather than treating the hash-based count as absolutely exact.

**(7) Constant (zero-variance) features**

- For every one of the 78 numeric columns, report: min, max, mean, std, and number of unique values.
- Explicitly list every column where the number of unique values is exactly 1 (fully constant) and report its constant value.
- Also separately list any column that is *not* exactly constant but is >99.9% dominated by a single value (this matches the `Fwd URG Flags` case noted in the research documents as "negligible but not exactly zero variance") — report these as a distinct "near-constant" category for the human to review; they are **not** auto-removed under the current locked policy (only exact 1-unique-value columns are removed — see Section 4).
- **Known ambiguity to resolve empirically, not by assumption:** the research documents' headline claim of "eight constant columns" is internally inconsistent with their own footnote — one of the nine listed columns (`Fwd URG Flags`) is explicitly flagged there as non-zero in 315 of 2,830,743 rows, i.e., *not* exactly constant. Do not import the "eight" figure as a target count. Compute unique-value counts directly from this dataset and report however many columns are *actually* exactly 1-unique-value (this may be eight, seven, or a different number depending on this specific archive copy) — the true count found here is what Rule 7 (Section 4) removes, nothing else.
- **NaN handling for "unique value count":** `NaN` is never counted as a distinct value when determining whether a column is constant. In practice this is moot for the *final* Rule 7 application, because constant-feature detection in A.2 happens after missing/infinite rows have already been removed (Section 4.3, step 9 occurs after step 6) — so no `NaN` values remain in the dataset by the time constancy is evaluated for removal purposes. However, the **A.1 inspection** report (which runs on the still-uncleaned raw data) must state explicitly, for any column where `NaN` is present, whether its "1 unique value" count is being computed on non-null values only or is being inflated/deflated by nulls — do not let a report from A.1 imply a column is constant when it is really "constant among non-null values, plus some NaNs," since that is a different, weaker claim.

**(8) Duplicate / redundant features**

- Explicitly check whether the literal column name `Fwd Header Length` appears twice in the header row of the raw files. Report the exact column indices/positions where this occurs (the research documents report this at header positions 34 and 55 — verify against the actual files rather than assuming).
- For the duplicate-named column and its twin, verify row-wise equality across the full dataset and report the exact percentage of matching rows.
- Additionally check equality for these specific candidate pairs (as flagged in the research documents) and report exact match percentages for each, even though **only the exact 100% duplicate will be removed in A.2** (see Section 4): 
  - `Total Fwd Packets` vs `Subflow Fwd Packets`
  - `Total Backward Packets` vs `Subflow Bwd Packets`
  - `Fwd Packet Length Mean` vs `Avg Fwd Segment Size`
  - `Total Length of Fwd Packets` vs `Subflow Fwd Bytes`
  - `Bwd Packet Length Mean` vs `Avg Bwd Segment Size`
  - `Total Length of Bwd Packets` vs `Subflow Bwd Bytes`
- Report which pairs are exactly 100% equal (these are candidates for the "exact duplicate feature" removal rule) versus which are only near-equal (>99% but <100% — these are **not** removed in Stage A; they are left for the Stage B feature-selection benchmark to handle).
- **NaN-handling ordering note:** row-wise equality between two candidate duplicate columns is evaluated using ordinary value equality (where `NaN == NaN` is `False`, per standard pandas/NumPy semantics). This only matters in principle, not in practice here, because — exactly as with constant-feature detection above — the **final Rule 8 application** in A.2 happens after missing/infinite-value rows have already been removed (Section 4.3, step 10 occurs after step 6), so no column pair being evaluated for duplication at that point contains any `NaN`. The **A.1 inspection**, however, runs on raw, uncleaned data and may encounter `NaN` in either or both columns of a candidate pair; when that happens, report the equality percentage computed strictly on non-null-in-both-columns rows, and separately report how many rows were excluded from that percentage because one or both values were null, so the reported match percentage cannot be misread as covering 100% of rows when it does not.

**(9) Anything else unexpected**

- If the inspection script finds any anomaly not covered by items 1–8 above (e.g., an unexpected data type, an out-of-range port number, a new sentinel-like pattern, a column with an unexpected number of columns in one file, encoding errors elsewhere), **report it explicitly and do not decide how to treat it.** Flag it clearly as "UNCLASSIFIED ISSUE — awaiting decision" in the report.

### 3.4 A.1 Deliverable

A written report (`A1_dataset_inspection_report.md`) containing all of the above as concrete tables/numbers, plus a machine-readable `A1_dataset_inspection_report.json` with the same figures in structured form (for A.3 to diff against later). No dataset file is created in this sub-stage.

**Do not proceed to A.2 until the human has reviewed the A.1 report.**

---

## 4. Stage A.2 — Apply Dataset Cleaning (EXECUTES LOCKED RULES ONLY)

### 4.1 Objective

Transform `data/raw/*.csv` into a single cleaned dataset using **exactly** the rules below, in **exactly** the order below. This sub-stage executes a specification; it does not create one. If a rule doesn't clearly apply to something found in A.1 (an "UNCLASSIFIED ISSUE"), stop and ask — do not improvise.

### 4.2 Locked cleaning rules (final — do not alter)

| # Issue Rule Rationale (for the audit report)  |                                               |                                                                                                                                                                                                                                                                                                                                                                                                                                         |                                                                                                                                                                                                                                                                                                                                                                    |
| ---------------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1                                              | Column header whitespace                      | Strip leading/trailing whitespace from every column name. Do not otherwise rename columns.                                                                                                                                                                                                                                                                                                                                              | Formatting artifact only; safe, reversible, no information loss.                                                                                                                                                                                                                                                                                                   |
| 2                                              | Invalid/missing `Label`                       | Remove rows where `Label` is null, empty, whitespace-only, or does not match one of the 15 expected class strings (after normalizing the Unicode-replacement-character issue in the three "Web Attack" labels to a consistent representation — do not discard "Web Attack" rows because of the encoding artifact itself).                                                                                                               | Never silently assign a class to an unlabeled row.                                                                                                                                                                                                                                                                                                                 |
| 3                                              | Missing / infinite numeric values             | Remove rows containing `NaN`, `+inf`, or `-inf` in **any** numeric column (in practice this is expected to be confined to `Flow Bytes/s` and `Flow Packets/s`, but the check must be applied dataset-wide, not hard-coded to only those two columns, in case A.1 found something different).                                                                                                                                            | Given the dataset's scale, dropping a very small number of unreliable rate calculations is preferable to inventing replacement values.                                                                                                                                                                                                                             |
| 4                                              | Extreme negative anomalies                    | Remove rows where `Fwd Header Length` (and its duplicate-named column), `Bwd Header Length`, or `min_seg_size_forward` is negative. Do **not** apply this rule to any other column, and do **not** treat small negative values in duration/IAT columns (e.g., `Flow Duration`, `Flow IAT Min`) as part of this rule — those are out of scope for removal under the current locked policy unless a human decision extends it.            | These three specific columns are conceptually non-negative and the negativity is attributable to integer overflow, not measurement. Other small negative timing artifacts are not addressed by this rule and must not be silently swept in.                                                                                                                        |
| 5                                              | `-1` TCP window sentinel values               | **Keep unchanged.** Do not remove rows, do not recode to 0 or NaN, do not touch `Init_Win_bytes_forward` / `Init_Win_bytes_backward` in any way during Stage A.                                                                                                                                                                                                                                                                         | These are treated as a meaningful "not applicable" sentinel, not a data-quality defect, per the locked decision.                                                                                                                                                                                                                                                   |
| 6                                              | Exact duplicate rows                          | After combining all 8 files into one table, remove exact duplicate rows, keeping the first occurrence. Duplicate comparison uses **only the 79 original dataset columns (78 features +** **`Label`****)**. The `__source_file__` metadata column (added during combination — see Section 4.3, step 3) **must be excluded** from the duplicate-comparison key. This must be done **globally on the combined dataset**, not file-by-file. | Duplicates occur both within and across files; file-by-file deduplication would miss cross-file duplicates. Including `__source_file__` in the comparison would make a row in Monday's file and an identical row in Tuesday's file appear "different" purely because of which file they came from, defeating the entire purpose of the cross-file duplicate check. |
| 7                                              | Constant (zero-variance) features             | Remove every column found in A.1 to have exactly 1 unique value across the full dataset. Do **not** remove "near-constant" columns (e.g., the `Fwd URG Flags` case) — those are out of scope for this rule.                                                                                                                                                                                                                             | Zero information content; safe to remove. Near-constant columns are a feature-selection-stage decision, not a Stage-A cleaning decision.                                                                                                                                                                                                                           |
| 8                                              | Exact duplicate feature(s)                    | Remove the redundant copy of any column pair found in A.1 to be **100% row-wise identical** (this is expected to be the duplicate-named `Fwd Header Length` column, but must be driven by the actual A.1 findings, not assumed). Keep one copy; record which name was kept and which was dropped. Do **not** remove the near-duplicate pairs (99.99%–99.9998% match) listed in A.1 §3.3(8) — those remain for Stage B.                  | Only true, 100%-verified duplicates are structurally redundant by construction; near-duplicates require a feature-selection judgment reserved for Stage B.                                                                                                                                                                                                         |
| 9                                              | Anything found in A.1 as "UNCLASSIFIED ISSUE" | Do not touch it. Leave the relevant rows/columns exactly as they are and carry the issue forward into the A.2 report as "not addressed — pending decision."                                                                                                                                                                                                                                                                             | Stage A.2 executes agreed rules only; it must never invent a new rule mid-run.                                                                                                                                                                                                                                                                                     |

### 4.3 Exact execution order (do not reorder)

1. Load all 8 raw CSV files (read-only), following the CSV reading rules in Section 2.1.
2. Normalize column names (strip whitespace) — in the in-memory copy only.
3. Concatenate all 8 files into a single combined table. Immediately add a `__source_file__` metadata column recording which of the 8 files each row came from. **This column is metadata, not a dataset feature: it is excluded from every duplicate-row comparison (Rule 6) and must never be supplied to any model in later stages, but it is retained permanently in the cleaned output file (see step 13).**
4. Record the original combined row count and column count (baseline for the audit report).
5. Apply Rule 2 (invalid/missing labels, using the exact normalisation mapping in Section 2.3, item 2) — remove and record count. **Internally tag every row removed at this step with removal reason** **`invalid_label`** (see note below).
6. Apply Rule 3 (missing/infinite numeric values) — remove and record count, per-column breakdown. Internally tag removed rows `missing_or_infinite`.
7. Apply Rule 4 (extreme negative anomalies, Group 1 columns only) — remove and record count, per-column breakdown. Internally tag removed rows `negative_anomaly`.
8. Apply Rule 6 (exact duplicate rows, global, comparison key excludes `__source_file__`) — remove and record count. Internally tag removed rows `duplicate_row`.
9. Apply Rule 7 (constant features, evaluated on the row-cleaned data, i.e. after steps 5–8) — remove and record exact column names + their constant values.
10. Apply Rule 8 (exact duplicate feature, evaluated on the row-cleaned and constant-column-removed data) — remove and record which column was dropped and which was retained.
11. Run a final internal integrity check, including the automated arithmetic reconciliation described in Section 4.4a (this is a pre-check before formal A.3; do not skip A.3 because of it).
12. Save the cleaned dataset to `data/cleaned/cleaned_dataset.parquet` (and optionally `.csv`), preserving column order and row order per the rules below.
13. Confirm `__source_file__` is present as the final retained column in the saved cleaned dataset (mandatory — see step 3).
14. Save the full cleaning audit log/report, per Section 2.3's overwrite-behavior rule.

**Internal removal-reason tracking (locked):** while row-level cleaning executes (steps 5–8), the script must be able to attribute every removed row to exactly one of the four reasons above. **Precedence rule for rows that would satisfy more than one removal rule:** a row is removed and counted **only at the first applicable step in the execution order above**, and is not re-evaluated or double-counted at any later step. For example, a row with both a missing `Flow Bytes/s` value and a negative `Fwd Header Length` value is removed at step 6 (`missing_or_infinite`) and never reaches step 7's negative-anomaly check, so it is counted once, under `missing_or_infinite`, not twice. This removal-reason tag does not need to be persisted as a column in the final cleaned dataset, but it must be computed and used to produce the per-category counts in the A.2 audit report (Section 4.4), so that `N1 + N2 + N3 + N4` sums to the true total number of rows removed with no double-counting.

**Column ordering (locked):** the cleaned dataset preserves the **original column order** of all retained feature columns (i.e., the order they appeared in the raw files, after only whitespace normalisation and the removal of constant/duplicate columns — no columns are reordered or grouped). `Label` remains in its original position. `__source_file__` is appended as the **last** column, since it did not exist in the original schema.

**Row ordering (locked):** the cleaned dataset preserves the **original row order** among surviving rows (rows are never sorted, shuffled, or reordered by any Stage-A operation). Rows removed by any rule simply leave a gap; the remaining rows keep their relative order from the raw concatenation (Monday's rows first, in their original order, then Tuesday's, etc.).

**Why this order:** combine-then-deduplicate is mandatory (a row unique to Monday's file but identical to a row in Tuesday's file must be caught, which is only possible after concatenation). Label and value-validity cleaning happens before duplicate-row removal so that duplicate counts reported in the audit are computed on a dataset that no longer contains invalid rows for unrelated reasons. Feature-level cleaning (constant/duplicate columns) happens after row-level cleaning since row removal could theoretically (though not expected to) affect which columns are constant.

### 4.4 Mandatory audit output format

Produce `A2_cleaning_audit_report.md` containing, at minimum, this table (fill with real numbers from the run — do not estimate):

```text
STAGE A.2 — CLEANING AUDIT

Rows
----
Original combined rows:                         N0
Removed — invalid/missing labels:                N1
Removed — missing/infinite numeric values:       N2
Removed — extreme negative anomalies:            N3
Removed — exact duplicate rows (global):         N4
Final cleaned rows:                              N0 - N1 - N2 - N3 - N4

Features
--------
Original numeric features:                       78
Removed — constant features (list names+values): N5
Removed — exact duplicate feature (name+partner):N6
Final numeric features:                          78 - N5 - N6 (+ Label, + retained source-file column if kept)

Per-column breakdown for Rule 3 (missing/inf):
  <column name>: NaN=<n>, +inf=<n>, -inf=<n>, rows removed=<n>

Per-column breakdown for Rule 4 (negative anomalies):
  <column name>: negative rows removed=<n>, value range observed=[min,max]

Constant features removed (Rule 7):
  <column name> = <constant value>
  ...

Duplicate feature removed (Rule 8):
  <dropped column name> (identical to <retained column name>, match=100%)

Sentinel values preserved (Rule 5) — confirmation only, no removal:
  Init_Win_bytes_forward: <count> rows with -1, unchanged
  Init_Win_bytes_backward: <count> rows with -1, unchanged

Unclassified issues carried forward (Rule 9), if any:
  <description> — NOT addressed, pending decision

```

Also save the same numbers as `A2_cleaning_audit_report.json`.

### 4.4a Mandatory automated reconciliation check (locked)

Before the A.2 script finishes, it must automatically verify the following arithmetic and **fail loudly (per the universal failure-mode rule in Section 0) if either check does not hold exactly**:

```text
Row check:
    N0 - N1 - N2 - N3 - N4 == final_row_count

Feature check:
    78 - N5 - N6 == final_numeric_feature_count

```

Where `N1`–`N4` are the row-removal counts by reason (invalid label, missing/infinite, negative anomaly, duplicate row, respectively — using the precedence-based, non-overlapping counts from Section 4.3) and `N5`, `N6` are the constant-feature and duplicate-feature removal counts. This is not merely a number printed in the report — it must be an executable assertion in the script. A mismatch means a row or column was miscounted or double-counted somewhere in the pipeline, and the script must stop rather than produce a report with numbers that don't add up.

### 4.5 Explicit Do-Not-Do list for A.2

- Do not scale, normalize, or standardize any numeric column.
- Do not encode the `Label` column (leave as the original string values).
- Do not apply SMOTE, class weighting, or any other imbalance treatment.
- Do not perform feature selection (Information Gain, GA, or otherwise).
- Do not create train/validation/test splits.
- Do not remove or alter `-1` sentinel values.
- Do not remove near-duplicate feature pairs (<100% match).
- Do not remove near-constant (but not exactly constant) columns.
- Do not overwrite anything inside `data/raw/`.

---

## 5. Stage A.3 — Cleaning Validation (READ-ONLY comparison)

### 5.1 Objective

Independently verify that A.2 did what it claims to have done, and quantify the effect of cleaning on class balance so the human can judge whether cleaning disproportionately harmed any rare class.

### 5.2 Checks to perform (all read-only, against `data/cleaned/cleaned_dataset.parquet`)

1. **Re-run every A.1 check** against the cleaned dataset and confirm:
   - `NaN` count = 0
   - `+inf` / `-inf` count = 0
   - Negative-value count in the **Group 1** columns (`Fwd Header Length`, `Bwd Header Length`, `min_seg_size_forward`) = 0
   - Negative-value count in the **Group 2** columns is **unchanged from the A.1 baseline** (confirming these were deliberately left untouched per Section 7a — report this as PASS if unchanged, not as a defect)
   - Exact duplicate row count (global, using the same `__source_file__`-excluded comparison key as A.2 Rule 6) = 0
   - No column has exactly 1 unique value
   - The specific duplicate-feature pair identified in A.1/A.2 no longer both exist (only the retained one remains)
   - No invalid/missing/blank labels remain
   - `Init_Win_bytes_forward` / `Init_Win_bytes_backward` `-1` counts are **unchanged** from the A.1 figures (confirming Rule 5 was correctly left alone)
   - `__source_file__` column is present, is the last column, and is fully populated (no nulls) for every row
   - Row order matches the original concatenation order (spot-check: within each `__source_file__` group, row order is unchanged relative to that file's raw order)
   - Column order (excluding removed columns) matches the original raw schema order, with `__source_file__` appended last
   - Report each as PASS/FAIL, not just a number.
2. **Before-vs-after comparison table**, per class label:
   | Label Raw count Cleaned count Removed % removed  |     |     |     |      |
   | ------------------------------------------------ | --- | --- | --- | ---- |
   | BENIGN                                           | ... | ... | ... | ...% |
   | DoS Hulk                                         | ... | ... | ... | ...% |
   | ... (all 15 classes)                             |     |     |     |      |
   | **Total**                                        | ... | ... | ... | ...% |
   Flag explicitly, in prose, whether any of the three smallest classes (`Heartbleed`, `Web Attack – Sql Injection`, `Infiltration`) lost a disproportionately large share of their rows relative to the dataset-wide removal rate. If any of these three classes dropped by more than, say, double the overall average removal percentage, call this out as a finding requiring human attention before Stage B — do not silently accept it.
3. **Feature structure confirmation:**
   - List final retained feature columns (should be 78 minus constant-removed minus duplicate-removed, plus `Label`, plus `__source_file__` if retained).
   - Confirm `Label` column is present and unmodified in content (values only reduced in row count, not altered in spelling/values).
   - Confirm dtypes of retained columns match their pre-cleaning dtypes (no unintended type coercion).
   - Explicitly list which columns were removed and cross-reference each removal against the A.2 audit report reason.
4. **Raw-data integrity confirmation:**
   - Recompute the SHA-256 checksum of every file in `data/raw/*.csv` and compare it, byte-for-byte, against the `raw_file_checksums` recorded in `A1_dataset_inspection_report.json` (Section 3.3, item 1). Require **exact equality** for all 8 files. Report per-file as PASS/FAIL: 
     ```text
     Monday-WorkingHours.pcap_ISCX.csv  SHA256 (A.1 baseline) = <hash>  SHA256 (A.3 recheck)  = <hash>  PASS

     ```
   - This is materially stronger evidence than comparing file sizes or row counts alone (two different byte sequences could coincidentally share a size), and is the authoritative check for the "raw files untouched" PASS/FAIL line in the final summary block below.
5. **Final summary block** (fill with real numbers):

```text
STAGE A — DATASET INTEGRITY — FINAL SUMMARY

Raw:
    Rows: ...
    Features: 78 (+ Label)
    Classes: 15

Cleaning (from A.2 audit):
    Invalid labels removed: ...
    Missing/infinite rows removed: ...
    Extreme anomaly rows removed: ...
    Duplicate rows removed: ...
    Constant features removed: ...
    Duplicate features removed: ...

Cleaned:
    Rows: ...
    Features: ...
    Classes: ... (must equal 15 — confirm no class was fully eliminated)

Validation:
    Missing/infinite:                     PASS/FAIL
    Extreme anomalies (Group 1):          PASS/FAIL
    Group 2 negatives unchanged:          PASS/FAIL
    Duplicate rows:                       PASS/FAIL
    Constant features:                    PASS/FAIL
    Duplicate feature:                    PASS/FAIL
    Labels valid:                         PASS/FAIL
    TCP -1 sentinels preserved:           PASS/FAIL
    __source_file__ present & populated:  PASS/FAIL
    Row order preserved:                  PASS/FAIL
    Column order preserved:               PASS/FAIL
    Raw files untouched (SHA-256):        PASS/FAIL
    No class fully eliminated:            PASS/FAIL
    Arithmetic reconciliation (4.4a):     PASS/FAIL

```

### 5.3 A.3 Deliverable

`A3_validation_report.md` (+ `.json`) containing all of the above. **This is the artifact to hand to the human for sign-off.** Stage A is only considered complete once every check above reads PASS and the per-class removal table has been reviewed for disproportionate impact on rare classes.

---

## 6. Full Locked Decision Log (for traceability)

| # Decision point Locked answer  |                                        |                                                                                                                                                                                                                                   |
| ------------------------------- | -------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1                               | Missing/infinite numeric values        | Remove affected rows                                                                                                                                                                                                              |
| 2                               | Extreme negative anomalies (3 columns) | Remove affected rows                                                                                                                                                                                                              |
| 3                               | `-1` TCP window sentinel values        | Keep unchanged                                                                                                                                                                                                                    |
| 4                               | Exact duplicate rows                   | Remove globally, after combining all files                                                                                                                                                                                        |
| 5                               | Constant features                      | Remove all exactly-constant columns                                                                                                                                                                                               |
| 6                               | Exact duplicate feature                | Remove the redundant copy, keep one                                                                                                                                                                                               |
| 7                               | Column header whitespace               | Normalize (strip)                                                                                                                                                                                                                 |
| 8                               | Invalid/missing labels                 | Report count, then remove                                                                                                                                                                                                         |
| 9                               | Dataset provenance                     | Kaggle redistribution of UNB/CIC CICIDS2017; document limitation, do not block on it                                                                                                                                              |
| 10                              | Cleaning audit log                     | Mandatory — full traceability of every row/column removal, with reasons                                                                                                                                                           |
| 11                              | Removed feature naming                 | Every removed feature recorded by exact name + reason (constant value, or duplicate partner) before removal                                                                                                                       |
| 12                              | Cleaning operation order               | Load → normalize headers → combine → baseline count → labels → missing/inf → negative anomalies → duplicate rows (global) → constant features → duplicate feature → final integrity check → save cleaned data → save audit report |

---

## 7. `__source_file__` Treatment — Locked

The `__source_file__` / day-of-origin column: the research design (`06_Preprocessing_FeatureSelection.md` §4.3.8, `07_Evaluation_Protocol.md` §5.3.2) requires that file-of-origin information be preserved through cleaning so that Stage C's leakage-aware, day-aware split design can use it later. **This is now locked as follows, with no remaining ambiguity:**

> **MANDATORY:** **`__source_file__`** **is retained as the final column of** **`cleaned_dataset.parquet`****/****`.csv`****. It is metadata, not a model feature — it must be excluded from every duplicate-row comparison in Stage A (Rule 6, Section 4.2) and must never be passed to any model as an input feature in Stage D. It must be fully populated (no nulls) for every surviving row.**

Confirm in the A.2/A.3 reports that this column survived cleaning, is correctly excluded from deduplication, and is populated for every row (see the A.3 checklist in Section 5.2, item 1).

---

## 7a. Known Scope Gap Surfaced on Re-Reading the Source Documents (not blocking, must be visible)

A closer pass over `04_Dataset_Characterisation.md` §6.1 shows the dataset actually contains negative values in **ten** conceptually non-negative columns, not the three originally summarized in the planning conversation. The locked Rule 4 (Section 4.2) only removes rows for the three large-magnitude, overflow-attributed columns (`Fwd Header Length`, `Bwd Header Length`, `min_seg_size_forward`). The remaining seven columns (`Flow Duration`, `Flow IAT Mean`, `Flow IAT Max`, `Flow IAT Min`, `Fwd IAT Min`, `Flow Bytes/s`, `Flow Packets/s`) also contain small-magnitude negative values, attributed in the source document to plausible clock-rounding/timestamp-ordering artifacts rather than overflow, and **no locked decision currently addresses them**.

This document does **not** unilaterally extend Rule 4 to cover these seven columns, because doing so would be a new methodological decision, not an execution of an already-agreed rule — and Stage A.2 is explicitly restricted to executing agreed rules only (Section 4.1). Instead:

- A.1 must quantify and report these seven columns fully (see Section 3.3 item 4, Group 2).
- A.2 must leave rows with these negative values untouched, and must explicitly list this as a documented, deliberate non-action in the audit report (Rule 9 — "unclassified/pending" category), not silently omit it.
- A.3 must reconfirm that these Group-2 negative values are still present, unchanged, in the cleaned dataset (this is a PASS condition for A.3, not a FAIL — it confirms the scope boundary was respected).
- Before Stage A is signed off, the human should be shown this finding explicitly and asked whether Group 2 should remain untouched permanently (e.g., on the grounds that single-digit-to-low-teens magnitude timing noise is immaterial) or whether it should become an eleventh locked decision. Either answer is acceptable; what matters is that it is a conscious choice, not a gap that goes unnoticed until Stage D results look strange.

**This is the single remaining item in this document that is a genuine open research decision, not an implementation-hardening detail.** Every other point raised during review of this specification (CSV parsing, numeric type handling, label normalisation, `__source_file__` treatment, ordering, checksums, reconciliation checks, failure behavior, versioning) has been resolved and locked directly in this document without requiring further human input, because those were all ways of executing the already-agreed research decisions unambiguously, not new decisions in themselves. Group-2 negative values are different: whether to remove them changes what the cleaned dataset actually contains, so it cannot be resolved by the agent or by tightening wording — it requires an explicit answer from the human before Stage A can be marked fully complete (see the Deliverables Checklist, Section 10).

## 7b. Cleaned Dataset Contract (definition of "done" for A.2's output)

At the end of Stage A, `data/cleaned/cleaned_dataset.parquet` must satisfy every line of this contract. A.3 (Section 5) is precisely the process of checking this contract; treat the two as the same requirement expressed twice, for the implementer's convenience.

```text
CLEANED DATASET CONTRACT

Rows:
    > 0

Columns:
    retained original numeric features (78 minus constant-removed minus duplicate-feature-removed)
    Label (original string values, unencoded)
    __source_file__ (last column, fully populated, excluded from dedup and from modelling)

Labels:
    exactly 15 valid classes, none silently merged or renamed beyond the locked Web-Attack repair

Missing/infinite (any column):
    0

Group 1 negative anomalies (Fwd Header Length, Bwd Header Length, min_seg_size_forward):
    0

Group 2 negative values (Flow Duration, Flow IAT Mean/Max/Min, Fwd IAT Min, Flow Bytes/s, Flow Packets/s):
    unchanged from raw baseline (present by design, per the locked Section 7a decision)

Exact duplicate rows (comparison excludes __source_file__):
    0

Constant features (exactly 1 unique value):
    0

Exact duplicate feature pairs (100% match):
    0

TCP -1 sentinels (Init_Win_bytes_forward / Init_Win_bytes_backward):
    preserved, counts unchanged from raw baseline

Row order:
    preserved (original per-file concatenation order)

Column order:
    preserved (original schema order; __source_file__ appended last)

Raw files (data/raw/*.csv):
    unchanged (SHA-256 identical to A.1 baseline)

Arithmetic reconciliation (Section 4.4a):
    PASS

Scaling / normalization:
    not performed

Label encoding:
    not performed

Class-imbalance handling:
    not performed

Feature selection:
    not performed

Train/validation/test splitting:
    not performed

```

## 8. Do-Not-Do List (applies across all of A.1–A.3)

The following belong to **later stages** (B: Feature Selection, C: Evaluation Protocol/Splitting, D: Model Development, E: Severity Evaluation) and must **not** be performed anywhere in this document's scope:

- Feature scaling / normalization / standardization
- Label encoding (one-hot, integer, etc.)
- Any form of class-imbalance handling (SMOTE, class weights, undersampling, etc.)
- Feature selection of any kind (Information Gain ranking, Genetic Algorithm search, correlation filtering)
- Train/validation/test splitting, grouping, or cross-validation fold construction
- Model training or evaluation of any kind
- Severity/cost-matrix scoring
- Removal of near-duplicate (non-100%-exact) feature pairs
- Removal of near-constant (non-exactly-constant) columns
- Any modification to `-1` sentinel values
- Any modification to files inside `data/raw/`

If the agent finds itself about to do any of the above while "just trying to help," stop — it is out of scope for Stage A.

---

## 9. What comes after Stage A (explicitly out of scope here)

Once A.3 passes with all checks green and the per-class removal table shows no disproportionate loss on rare classes, the next unit of work is **Stage B.1 — designing the exact feature-selection experiment** (Information Gain subset sizes, Genetic Algorithm chromosome/fitness/population design), followed by **Stage C.1 — freezing exact train/validation/test proportions and the group-level splitting/cross-validation mechanics**. Per the planning conversation, these remain deliberately undecided and are **not** to be inferred or started by the agent under this document. A separate implementation specification will be issued for those stages once the corresponding decisions are locked.

---

## 10. Deliverables Checklist (what "Stage A done" looks like)

- [ ] `data/raw/` contains all 8 original CSVs, byte-for-byte unmodified, verified via SHA-256 in A.3.
- [ ] `data/reports/stage_a_config.json` created at the start of A.1 and referenced (not rewritten) by A.2/A.3.
- [ ] `A1_dataset_inspection_report.md` + `.json` produced (including raw-file SHA-256 checksums and environment/version info), human-reviewed.
- [ ] `data/cleaned/cleaned_dataset.parquet` (+ optional `.csv`) produced by A.2, satisfying the Cleaned Dataset Contract (Section 7b).
- [ ] `A2_cleaning_audit_report.md` + `.json` produced, listing every removed row-category count (non-overlapping, precedence-based) and every removed column name with reason, with the arithmetic reconciliation (Section 4.4a) passing.
- [ ] `A3_validation_report.md` + `.json` produced, all checks PASS (including the expanded checklist in Section 5.2), per-class impact table reviewed.
- [ ] `__source_file__` column present, last-positioned, fully populated, and confirmed excluded from duplicate-row detection.
- [ ] Row order and column order confirmed preserved (A.3).
- [ ] No script anywhere wrote to `data/raw/`; no output file was silently overwritten.
- [ ] Group-2 negative-value columns (Section 7a) quantified in A.1/A.3 and explicitly acknowledged by the human as either "leave as-is" or "promote to a new Rule 4b" before Stage B begins — **this is the one remaining genuine research decision.**
- [ ] Human sign-off recorded before Stage B begins.