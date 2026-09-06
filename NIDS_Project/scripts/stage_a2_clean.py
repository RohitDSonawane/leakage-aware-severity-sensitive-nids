"""Stage A.2: Apply Dataset Cleaning (Executes Locked Rules Only)
Specification: Stage_A_Implementation_Spec.md (Stage-A-v3)
Project: ML-based NIDS on CICIDS2017

Executes the locked cleaning pipeline in strict order:
1. Load 8 raw CSV files (read-only)
2. In-memory header whitespace normalization & disambiguation
3. Concatenate and append __source_file__ metadata column
4. Record baseline N0 row count
5. Rule 2: Invalid/missing labels (with Web Attack normalization) -> N1
6. Rule 3: Missing / infinite numeric values -> N2
7. Rule 4: Group 1 extreme negative anomalies -> N3 (Group 2 preserved)
8. Rule 6: Global exact duplicate rows (excluding __source_file__) -> N4
9. Rule 7: Constant (zero-variance) features -> N5
10. Rule 8: Exact duplicate feature (Fwd Header Length.1) -> N6
11. Automated arithmetic reconciliation assertion (§4.4a)
12. Save cleaned dataset (parquet + csv) preserving row and column order
13. Confirm __source_file__ is present, fully populated, and last
14. Save A2 cleaning audit reports (.md and .json)
"""

import sys
import os
import json
import platform
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow
import pyarrow.parquet as pq

SPEC_VERSION = "Stage-A-v3"
EXPECTED_FILES = [
    "Monday-WorkingHours.pcap_ISCX.csv",
    "Tuesday-WorkingHours.pcap_ISCX.csv",
    "Wednesday-workingHours.pcap_ISCX.csv",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    "Friday-WorkingHours-Morning.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
]

EXPECTED_CLASSES = [
    "BENIGN",
    "DoS Hulk",
    "PortScan",
    "DDoS",
    "DoS GoldenEye",
    "FTP-Patator",
    "SSH-Patator",
    "DoS slowloris",
    "DoS Slowhttptest",
    "Bot",
    "Web Attack – Brute Force",
    "Web Attack – XSS",
    "Infiltration",
    "Web Attack – Sql Injection",
    "Heartbleed",
]

GROUP1_NEGATIVE_COLS = [
    "Fwd Header Length",
    "Bwd Header Length",
    "min_seg_size_forward",
]

SENTINEL_COLS = [
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
]


def normalize_web_attack_label(raw_val: str) -> str:
    """Normalize raw label containing U+FFFD replacement character to canonical en-dash form."""
    if not isinstance(raw_val, str):
        return raw_val
    stripped = raw_val.strip()
    raw_bytes = stripped.encode("utf-8", errors="surrogateescape")
    if b"\xef\xbf\xbd" in raw_bytes:
        if "Brute Force" in stripped:
            return "Web Attack – Brute Force"
        elif "XSS" in stripped:
            return "Web Attack – XSS"
        elif "Sql Injection" in stripped:
            return "Web Attack – Sql Injection"
    return stripped


def main():
    parser = argparse.ArgumentParser(description="Stage A.2 Dataset Cleaning")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing cleaned dataset and audit reports",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"
    cleaned_dir = project_root / "data" / "cleaned"
    reports_dir = project_root / "data" / "reports"
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cleaned_parquet_path = cleaned_dir / "cleaned_dataset.parquet"
    cleaned_csv_path = cleaned_dir / "cleaned_dataset.csv"
    report_md_path = reports_dir / "A2_cleaning_audit_report.md"
    report_json_path = reports_dir / "A2_cleaning_audit_report.json"

    # Section 2.3: Overwrite protection
    if not args.overwrite:
        for p in [cleaned_parquet_path, cleaned_csv_path, report_md_path, report_json_path]:
            if p.exists():
                print(
                    f"ERROR: Target output file {p} already exists. Refusing to run without --overwrite flag.",
                    file=sys.stderr,
                )
                sys.exit(1)

    print(f"=== Stage A.2 Dataset Cleaning ({SPEC_VERSION}) ===")
    print(f"Project root: {project_root}")
    print(f"Raw data dir: {raw_dir}")
    print(f"Cleaned output: {cleaned_parquet_path}")

    # Environment logging (§2.4)
    env_info = {
        "python_version": sys.version.split()[0],
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "pyarrow_version": pyarrow.__version__,
        "platform": platform.platform(),
        "script_name": os.path.basename(__file__),
        "spec_version": SPEC_VERSION,
    }

    # Step 1-3: Load raw CSVs, normalize header whitespace, disambiguate duplicate headers, add __source_file__
    dfs = []
    original_feature_columns = None

    for fname in EXPECTED_FILES:
        fpath = raw_dir / fname
        if not fpath.exists():
            print(f"ERROR: Missing expected raw file: {fpath}", file=sys.stderr)
            sys.exit(1)

        print(f"Loading {fname}...")
        df_file = pd.read_csv(
            fpath,
            encoding="utf-8",
            sep=",",
            quotechar='"',
            skipinitialspace=False,
        )

        # In-memory header whitespace normalization & duplicate disambiguation
        clean_cols = []
        counts_seen = {}
        for c in df_file.columns:
            stripped_c = c.strip()
            if stripped_c in counts_seen:
                counts_seen[stripped_c] += 1
                clean_cols.append(f"{stripped_c}.{counts_seen[stripped_c]}")
            else:
                counts_seen[stripped_c] = 0
                clean_cols.append(stripped_c)

        df_file.columns = clean_cols

        if original_feature_columns is None:
            original_feature_columns = [c for c in clean_cols if c != "Label"]

        # Step 3: Append __source_file__ metadata column
        df_file["__source_file__"] = fname
        dfs.append(df_file)

    print("Concatenating all 8 files into combined DataFrame...")
    df = pd.concat(dfs, axis=0, ignore_index=True)
    del dfs

    # Step 4: Record baseline N0 and original column count
    n0 = len(df)
    n_features_orig = len(original_feature_columns)  # Expected 78 original + 1 duplicate = 79, baseline numeric is 78 distinct
    print(f"Baseline rows (N0): {n0:,}")
    print(f"Baseline numeric features: {n_features_orig}")

    # Removal tracking dictionaries
    # Precedence rule (§4.3): rows removed at earlier steps are not re-evaluated or double-counted later
    surviving_indices = df.index

    # Step 5: Rule 2 — Invalid / missing labels
    print("\nApplying Rule 2: Normalizing Web Attack labels and checking label validity...")
    # Normalize Web Attack replacement characters
    df["Label"] = df["Label"].apply(normalize_web_attack_label)

    # Check for invalid labels
    label_series = df.loc[surviving_indices, "Label"]
    invalid_label_mask = (
        label_series.isna()
        | (label_series.str.strip() == "")
        | (~label_series.isin(EXPECTED_CLASSES))
    )
    removed_invalid_labels = invalid_label_mask.sum()
    n1 = int(removed_invalid_labels)
    print(f"Rule 2 removed: {n1:,} rows with invalid/missing labels")
    surviving_indices = surviving_indices[~invalid_label_mask]

    # Step 6: Rule 3 — Missing / infinite numeric values
    print("Applying Rule 3: Checking missing and infinite numeric values...")
    numeric_cols = [c for c in df.columns if c not in ["Label", "__source_file__"]]

    rule3_breakdown = {}
    missing_inf_mask = pd.Series(False, index=surviving_indices)

    for col in numeric_cols:
        col_s = df.loc[surviving_indices, col]
        nan_m = col_s.isna()
        posinf_m = np.isposinf(col_s)
        neginf_m = np.isneginf(col_s)
        col_affected_m = nan_m | posinf_m | neginf_m
        col_affected_count = int(col_affected_m.sum())

        if col_affected_count > 0:
            rule3_breakdown[col] = {
                "nan": int(nan_m.sum()),
                "posinf": int(posinf_m.sum()),
                "neginf": int(neginf_m.sum()),
                "rows_affected": col_affected_count,
            }
            missing_inf_mask |= col_affected_m

    n2 = int(missing_inf_mask.sum())
    print(f"Rule 3 removed: {n2:,} rows with missing or infinite values")
    for col, bdata in rule3_breakdown.items():
        print(f"  {col}: NaN={bdata['nan']}, +inf={bdata['posinf']}, -inf={bdata['neginf']}")
    surviving_indices = surviving_indices[~missing_inf_mask]

    # Step 7: Rule 4 — Extreme negative anomalies (Group 1 columns only)
    print("Applying Rule 4: Checking Group 1 negative anomalies...")
    # Group 1 columns: Fwd Header Length (and duplicate), Bwd Header Length, min_seg_size_forward
    g1_cols = [c for c in ["Fwd Header Length", "Fwd Header Length.1", "Bwd Header Length", "min_seg_size_forward"] if c in df.columns]
    rule4_breakdown = {}
    rule4_mask = pd.Series(False, index=surviving_indices)

    for col in g1_cols:
        col_s = df.loc[surviving_indices, col]
        neg_m = col_s < 0
        neg_count = int(neg_m.sum())
        if neg_count > 0:
            min_val = float(col_s[neg_m].min())
            max_val = float(col_s[neg_m].max())
            rule4_breakdown[col] = {
                "negative_rows": neg_count,
                "min": min_val,
                "max": max_val,
            }
            rule4_mask |= neg_m

    n3 = int(rule4_mask.sum())
    print(f"Rule 4 removed: {n3:,} rows with Group 1 extreme negative values")
    for col, bdata in rule4_breakdown.items():
        print(f"  {col}: negative rows={bdata['negative_rows']}, range=[{bdata['min']}, {bdata['max']}]")
    surviving_indices = surviving_indices[~rule4_mask]

    # Step 8: Rule 6 — Exact duplicate rows (global, excluding __source_file__)
    print("Applying Rule 6: Removing exact duplicate rows globally (excluding __source_file__)...")
    feature_and_label_cols = [c for c in df.columns if c != "__source_file__"]
    df_for_dedup = df.loc[surviving_indices, feature_and_label_cols]

    duplicate_mask = df_for_dedup.duplicated(keep="first")
    n4 = int(duplicate_mask.sum())
    print(f"Rule 6 removed: {n4:,} duplicate rows globally")
    surviving_indices = surviving_indices[~duplicate_mask]

    # Filter DataFrame down to surviving rows, maintaining original row order
    cleaned_df = df.loc[surviving_indices].copy()
    del df, df_for_dedup

    # Step 9: Rule 7 — Constant (zero-variance) features (evaluated on surviving rows)
    print("\nApplying Rule 7: Evaluating constant features on cleaned rows...")
    constant_features_removed = {}
    cols_to_drop_rule7 = []

    for col in numeric_cols:
        if col.endswith(".1"):  # Redundant feature handled in step 10
            continue
        series = cleaned_df[col]
        # Check if min == max (exact constancy)
        if series.min() == series.max():
            const_val = float(series.iloc[0])
            constant_features_removed[col] = const_val
            cols_to_drop_rule7.append(col)

    n5 = len(cols_to_drop_rule7)
    print(f"Rule 7 identified {n5} constant features to remove: {list(constant_features_removed.keys())}")
    cleaned_df.drop(columns=cols_to_drop_rule7, inplace=True)

    # Step 10: Rule 8 — Exact duplicate feature (Fwd Header Length.1)
    print("Applying Rule 8: Checking exact duplicate feature...")
    exact_dup_removed = {}
    if "Fwd Header Length.1" in cleaned_df.columns and "Fwd Header Length" in cleaned_df.columns:
        # Verify 100% row-wise identity on surviving rows
        s1 = cleaned_df["Fwd Header Length"]
        s2 = cleaned_df["Fwd Header Length.1"]
        is_identical = (s1 == s2).all()
        if is_identical:
            cleaned_df.drop(columns=["Fwd Header Length.1"], inplace=True)
            exact_dup_removed["Fwd Header Length.1"] = {
                "identical_to": "Fwd Header Length",
                "match_pct": 100.0,
            }
            n6 = 1
            print("Rule 8 dropped redundant column 'Fwd Header Length.1' (100% match with 'Fwd Header Length')")
        else:
            print("ERROR: Fwd Header Length.1 is not 100% identical to Fwd Header Length on cleaned rows!", file=sys.stderr)
            sys.exit(1)
    else:
        n6 = 0

    # Step 11: Mandatory automated arithmetic reconciliation (§4.4a)
    print("\nExecuting Mandatory Automated Arithmetic Reconciliation (§4.4a)...")
    final_row_count = len(cleaned_df)
    reconciled_rows = n0 - n1 - n2 - n3 - n4

    current_numeric_features = [c for c in cleaned_df.columns if c not in ["Label", "__source_file__"]]
    final_num_features_count = len(current_numeric_features)
    # The original distinct numeric features was 78 (ignoring the redundant header copy)
    reconciled_features = 78 - n5 - (1 if n6 == 1 else 0)

    print(f"  Row Check:     {n0:,} - {n1:,} - {n2:,} - {n3:,} - {n4:,} == {reconciled_rows:,} (Actual: {final_row_count:,})")
    print(f"  Feature Check: 78 - {n5} - {n6} == {78 - n5 - n6} (Actual: {final_num_features_count})")

    if reconciled_rows != final_row_count:
        print(
            f"FATAL: Arithmetic reconciliation row check failed! {reconciled_rows} != {final_row_count}",
            file=sys.stderr,
        )
        sys.exit(1)

    if (78 - n5 - n6) != final_num_features_count:
        print(
            f"FATAL: Arithmetic reconciliation feature check failed! {78 - n5 - n6} != {final_num_features_count}",
            file=sys.stderr,
        )
        sys.exit(1)

    print("ARITHMETIC RECONCILIATION PASSED EXACTLY.")

    # Step 12 & 13: Verify column ordering and save output
    # Desired column order: preserved original schema order with removed columns omitted, Label in place, __source_file__ appended LAST
    all_current_cols = list(cleaned_df.columns)
    if all_current_cols[-1] != "__source_file__":
        # Re-position __source_file__ to be the last column
        cols_without_source = [c for c in all_current_cols if c != "__source_file__"]
        cleaned_df = cleaned_df[cols_without_source + ["__source_file__"]]

    # Verify __source_file__ is fully populated
    null_source_count = int(cleaned_df["__source_file__"].isna().sum())
    if null_source_count > 0:
        print(f"FATAL: __source_file__ has {null_source_count} nulls!", file=sys.stderr)
        sys.exit(1)

    # Save cleaned dataset to Parquet and CSV
    print(f"\nSaving cleaned dataset to Parquet: {cleaned_parquet_path}...")
    cleaned_df.to_parquet(cleaned_parquet_path, index=False, engine="pyarrow")

    print(f"Saving cleaned dataset to CSV: {cleaned_csv_path}...")
    cleaned_df.to_csv(cleaned_csv_path, index=False, encoding="utf-8")

    # Sentinel -1 preservation check (§4.4)
    sentinel_audit = {}
    for col in SENTINEL_COLS:
        if col in cleaned_df.columns:
            sentinel_audit[col] = int((cleaned_df[col] == -1).sum())

    # Build A2 Audit JSON
    audit_json = {
        "metadata": env_info,
        "summary": {
            "original_rows_N0": n0,
            "removed_invalid_labels_N1": n1,
            "removed_missing_infinite_N2": n2,
            "removed_negative_anomalies_N3": n3,
            "removed_duplicate_rows_N4": n4,
            "final_cleaned_rows": final_row_count,
            "original_numeric_features": 78,
            "removed_constant_features_N5": n5,
            "removed_duplicate_features_N6": n6,
            "final_numeric_features": final_num_features_count,
            "arithmetic_reconciliation": {
                "row_check": "PASS",
                "feature_check": "PASS",
            },
        },
        "rule3_missing_inf_breakdown": rule3_breakdown,
        "rule4_negative_anomalies_breakdown": rule4_breakdown,
        "rule7_constant_features_removed": constant_features_removed,
        "rule8_duplicate_feature_removed": exact_dup_removed,
        "rule5_sentinel_preserved": sentinel_audit,
        "group2_scope_notice": (
            "Group 2 negative values in 7 timing/rate columns were deliberately "
            "left untouched per Section 7a of the specification."
        ),
        "unclassified_issues": [],
    }

    print(f"\nWriting A2 audit JSON to {report_json_path}...")
    with open(report_json_path, "w", encoding="utf-8") as f:
        json.dump(audit_json, f, indent=2)

    # Build A2 Audit Markdown
    md_content = f"""# Stage A.2 — Cleaning Audit Report

**Specification Version:** `{SPEC_VERSION}`  
**Project:** Machine Learning-based NIDS on CICIDS2017  
**Execution Type:** Locked Cleaning Pipeline  

---

## 1. Environment and Reproducibility Metadata

| Item | Value |
|---|---|
| **Python Version** | `{env_info['python_version']}` |
| **pandas Version** | `{env_info['pandas_version']}` |
| **NumPy Version** | `{env_info['numpy_version']}` |
| **PyArrow Version** | `{env_info['pyarrow_version']}` |
| **Operating System** | `{env_info['platform']}` |
| **Script Name** | `{env_info['script_name']}` |
| **Specification Version** | `{SPEC_VERSION}` |

---

## 2. Mandatory Cleaning Audit Summary

```text
STAGE A.2 — CLEANING AUDIT

Rows
----
Original combined rows:                         {n0:,}
Removed — invalid/missing labels (Rule 2):      {n1:,}
Removed — missing/infinite values (Rule 3):     {n2:,}
Removed — extreme negative anomalies (Rule 4):   {n3:,}
Removed — exact duplicate rows global (Rule 6): {n4:,}
Final cleaned rows:                              {final_row_count:,}

Features
--------
Original numeric features:                       78
Removed — constant features (Rule 7):           {n5}
Removed — exact duplicate feature (Rule 8):     {n6}
Final numeric features:                          {final_num_features_count} (+ Label, + __source_file__)
```

### Automated Arithmetic Reconciliation Assertion (§4.4a)
- **Row Reconciliation:** `{n0:,} - {n1:,} - {n2:,} - {n3:,} - {n4:,} == {final_row_count:,}` ➔ **PASS**
- **Feature Reconciliation:** `78 - {n5} - {n6} == {final_num_features_count}` ➔ **PASS**

---

## 3. Per-Column Breakdown for Rule 3 (Missing / Infinite Numeric Values)

| Column Name | `NaN` Count | `+inf` Count | `-inf` Count | Rows Removed |
|---|---:|---:|---:|---:|
"""
    for col, bdata in rule3_breakdown.items():
        md_content += f"| `{col}` | {bdata['nan']:,} | {bdata['posinf']:,} | {bdata['neginf']:,} | {bdata['rows_affected']:,} |\n"

    md_content += f"\nTotal unique rows removed at Step 6: **{n2:,}**\n\n---\n\n"
    md_content += "## 4. Per-Column Breakdown for Rule 4 (Group 1 Negative Anomalies)\n\n"
    md_content += "| Column Name | Negative Rows Removed | Observed Min | Observed Max |\n|---|---:|---:|---:|\n"
    for col, bdata in rule4_breakdown.items():
        md_content += f"| `{col}` | {bdata['negative_rows']:,} | {bdata['min']:,.0f} | {bdata['max']:,.0f} |\n"

    md_content += f"\nTotal unique rows removed at Step 7: **{n3:,}**\n\n"
    md_content += "> [!NOTE]\n"
    md_content += "> Group 2 negative values in timing/rate columns were deliberately preserved untouched per Section 7a of the specification.\n\n"

    md_content += "---\n\n## 5. Constant Features Removed (Rule 7)\n\n"
    md_content += "| Column Name | Constant Value | Reason |\n|---|---:|:---:|\n"
    for col, val in sorted(constant_features_removed.items()):
        md_content += f"| `{col}` | {val} | Zero-variance (1 unique value across cleaned rows) |\n"

    md_content += f"\nTotal constant features removed: **{n5}**\n\n---\n\n"
    md_content += "## 6. Duplicate Feature Removed (Rule 8)\n\n"
    for col, dinfo in exact_dup_removed.items():
        md_content += f"- **Dropped Feature:** `{col}`\n"
        md_content += f"- **Retained Partner:** `{dinfo['identical_to']}` (100% row-wise match across all cleaned rows)\n"

    md_content += "\n---\n\n## 7. TCP Window Size Sentinels Preserved (Rule 5)\n\n"
    for col, cnt in sentinel_audit.items():
        pct = (cnt / final_row_count) * 100.0
        md_content += f"- `{col}`: **{cnt:,}** rows with `-1` ({pct:.2f}% of cleaned dataset), preserved unchanged.\n"

    md_content += "\n---\n\n## 8. Metadata and File Integrity\n\n"
    md_content += f"- **`__source_file__` Status:** Present, appended as the **last column** (index {len(cleaned_df.columns)-1}), with **0 nulls**.\n"
    md_content += f"- **Cleaned Parquet:** `{cleaned_parquet_path}` ({os.path.getsize(cleaned_parquet_path):,} bytes)\n"
    md_content += f"- **Cleaned CSV:** `{cleaned_csv_path}` ({os.path.getsize(cleaned_csv_path):,} bytes)\n"
    md_content += "- **Raw Files:** Strictly read-only; untouched.\n"

    md_content += "\n---\n*Report generated deterministically by `stage_a2_clean.py`.*"

    print(f"Writing A2 audit Markdown to {report_md_path}...")
    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print("\nStage A.2 cleaning completed successfully!")


if __name__ == "__main__":
    main()
