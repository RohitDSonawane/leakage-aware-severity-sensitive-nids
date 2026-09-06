"""Stage A.1: Dataset Inspection (Read-Only)
Specification: Stage_A_Implementation_Spec.md (Stage-A-v3)
Project: ML-based NIDS on CICIDS2017

Executes a comprehensive, strictly read-only audit of the 8 raw CSV files
in data/raw/ and generates:
- data/reports/A1_dataset_inspection_report.md
- data/reports/A1_dataset_inspection_report.json
"""

import sys
import os
import json
import hashlib
import platform
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow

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

GROUP2_NEGATIVE_COLS = [
    "Flow Duration",
    "Flow IAT Mean",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Min",
    "Flow Bytes/s",
    "Flow Packets/s",
]

SENTINEL_COLS = [
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
]

CANDIDATE_PAIRS = [
    ("Total Fwd Packets", "Subflow Fwd Packets"),
    ("Total Backward Packets", "Subflow Bwd Packets"),
    ("Fwd Packet Length Mean", "Avg Fwd Segment Size"),
    ("Total Length of Fwd Packets", "Subflow Fwd Bytes"),
    ("Bwd Packet Length Mean", "Avg Bwd Segment Size"),
    ("Total Length of Bwd Packets", "Subflow Bwd Bytes"),
]


def compute_sha256(filepath: Path) -> str:
    """Compute SHA-256 checksum of a file on disk."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1024 * 1024):  # 1MB chunks
            hasher.update(chunk)
    return hasher.hexdigest()


def check_power_of_two(val: int) -> dict:
    """Check deviation of abs(val) from nearest power of two 2^n for n in [20, 40]."""
    abs_val = abs(val)
    best_n = None
    min_diff = float("inf")
    best_power = None
    for n in range(20, 41):
        p = 2**n
        diff = abs(abs_val - p)
        if diff < min_diff:
            min_diff = diff
            best_n = n
            best_power = p
    rel_diff = (min_diff / best_power) * 100.0
    return {
        "nearest_n": best_n,
        "nearest_2_power": best_power,
        "absolute_difference": min_diff,
        "relative_difference_pct": rel_diff,
    }


def main():
    parser = argparse.ArgumentParser(description="Stage A.1 Dataset Inspection")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing inspection report artifacts",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    raw_dir = project_root / "data" / "raw"
    reports_dir = project_root / "data" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    report_md_path = reports_dir / "A1_dataset_inspection_report.md"
    report_json_path = reports_dir / "A1_dataset_inspection_report.json"
    config_json_path = reports_dir / "stage_a_config.json"

    # Overwrite protection (§2.3)
    if not args.overwrite:
        for p in [report_md_path, report_json_path]:
            if p.exists():
                print(
                    f"ERROR: Target output file {p} already exists. Refusing to run without --overwrite flag.",
                    file=sys.stderr,
                )
                sys.exit(1)

    print(f"=== Stage A.1 Dataset Inspection ({SPEC_VERSION}) ===")
    print(f"Project root: {project_root}")
    print(f"Raw data dir: {raw_dir}")

    # Section 2.2: Verify raw directory contents
    if not raw_dir.exists():
        print(f"ERROR: Raw data directory {raw_dir} does not exist.", file=sys.stderr)
        sys.exit(1)

    found_files = sorted([f.name for f in raw_dir.glob("*.csv")])
    missing_files = [f for f in EXPECTED_FILES if f not in found_files]
    extra_files = [f for f in found_files if f not in EXPECTED_FILES]

    if missing_files:
        print(f"ERROR: Missing expected files: {missing_files}", file=sys.stderr)
        sys.exit(1)
    if extra_files:
        print(f"ERROR: Unexpected extra files found in data/raw: {extra_files}", file=sys.stderr)
        sys.exit(1)

    print("All 8 expected CSV files confirmed present in data/raw/.")

    # Section 2.4: Environment metadata
    env_info = {
        "python_version": sys.version,
        "pandas_version": pd.__version__,
        "numpy_version": np.__version__,
        "pyarrow_version": pyarrow.__version__,
        "platform": platform.platform(),
        "script_name": os.path.basename(__file__),
        "spec_version": SPEC_VERSION,
    }

    # Section 3.3 (1): SHA-256 checksums
    print("\nComputing SHA-256 checksums for raw files...")
    raw_checksums = {}
    for fname in EXPECTED_FILES:
        fpath = raw_dir / fname
        chk = compute_sha256(fpath)
        raw_checksums[fname] = chk
        print(f"  {fname}: {chk}")

    # Inspect each file
    file_stats = {}
    global_labels = {}
    global_file_labels = {}
    label_byte_details = {}
    unclassified_issues = []

    # Missing & inf tracking
    missing_inf_by_col = {}
    missing_inf_rows_by_label = {}
    total_missing_inf_rows = 0

    # Negative values tracking
    all_neg_cols = GROUP1_NEGATIVE_COLS + GROUP2_NEGATIVE_COLS
    neg_counts_by_col = {c: 0 for c in all_neg_cols}
    neg_min_by_col = {c: float("inf") for c in all_neg_cols}
    neg_max_by_col = {c: float("-inf") for c in all_neg_cols}
    neg_values_freq = {c: {} for c in all_neg_cols}
    neg_by_label = {c: {} for c in all_neg_cols}

    # Sentinel -1 tracking
    sentinel_counts = {c: 0 for c in SENTINEL_COLS}
    sentinel_by_label = {c: {} for c in SENTINEL_COLS}

    # Numeric summary accumulators (for 78 numeric features)
    # Using streaming sums: N, sum, sum_sq, min, max, unique_vals (sampled/exact)
    num_cols_summary = {}

    # Duplicate row tracking: 64-bit row hashes
    seen_hashes_global = {}  # hash -> first seen file
    duplicate_rows_per_file = {}
    duplicate_rows_global_by_label = {}
    total_duplicate_rows_global = 0
    incremental_cross_file_duplicates = 0

    # Redundant feature tracking
    pair_equal_counts = {pair: 0 for pair in CANDIDATE_PAIRS}
    pair_valid_counts = {pair: 0 for pair in CANDIDATE_PAIRS}
    fwd_header_len_duplicate_pos = []
    fwd_header_len_identical_count = 0
    fwd_header_len_valid_count = 0

    raw_headers_first_file = None
    stripped_headers_first_file = None
    total_raw_rows = 0

    for file_idx, fname in enumerate(EXPECTED_FILES):
        fpath = raw_dir / fname
        print(f"\nProcessing [{file_idx+1}/8] {fname}...")

        # Read CSV with UTF-8, strict comma
        try:
            # Read first line to inspect exact raw headers
            with open(fpath, "r", encoding="utf-8") as f:
                header_line = f.readline().rstrip("\r\n")
            raw_cols = [c for c in header_line.split(",")]
        except UnicodeDecodeError as e:
            print(f"ERROR: UTF-8 decoding error in {fname} at byte offset {e.start}: {e}", file=sys.stderr)
            sys.exit(1)

        stripped_cols = [c.strip() for c in raw_cols]

        if raw_headers_first_file is None:
            raw_headers_first_file = raw_cols
            stripped_headers_first_file = stripped_cols
            # Find duplicate positions for Fwd Header Length in raw headers
            for idx, c in enumerate(stripped_cols):
                if c == "Fwd Header Length":
                    fwd_header_len_duplicate_pos.append(idx)
        else:
            if stripped_cols != stripped_headers_first_file:
                unclassified_issues.append(
                    f"Column names mismatch in {fname} compared to Monday-WorkingHours"
                )

        # Load file into DataFrame
        df = pd.read_csv(
            fpath,
            encoding="utf-8",
            sep=",",
            quotechar='"',
            skipinitialspace=False,
        )

        n_rows = len(df)
        n_cols = len(df.columns)
        total_raw_rows += n_rows

        file_stats[fname] = {
            "rows": n_rows,
            "columns": n_cols,
            "raw_columns_sample": raw_cols[:5],
            "dtypes": {raw_cols[i]: str(df.dtypes.iloc[i]) for i in range(min(5, n_cols))},
        }

        # Check for Fwd Header Length duplicate positions row-wise
        if len(fwd_header_len_duplicate_pos) >= 2:
            p1, p2 = fwd_header_len_duplicate_pos[0], fwd_header_len_duplicate_pos[1]
            col1 = df.iloc[:, p1]
            col2 = df.iloc[:, p2]
            valid_mask = col1.notna() & col2.notna()
            fwd_header_len_valid_count += int(valid_mask.sum())
            fwd_header_len_identical_count += int((col1[valid_mask] == col2[valid_mask]).sum())

        # Normalize column names in memory for reliable lookup
        df_norm = df.copy()
        # Rename duplicate columns with suffix so lookups are unambiguous
        renamed_cols = []
        counts_seen = {}
        for c in stripped_cols:
            if c in counts_seen:
                counts_seen[c] += 1
                renamed_cols.append(f"{c}.{counts_seen[c]}")
            else:
                counts_seen[c] = 0
                renamed_cols.append(c)
        df_norm.columns = renamed_cols

        # Label inspection
        raw_labels = df_norm["Label"]
        file_label_counts = raw_labels.value_counts(dropna=False).to_dict()
        global_file_labels[fname] = {str(k): int(v) for k, v in file_label_counts.items()}

        for lbl, cnt in file_label_counts.items():
            str_lbl = str(lbl)
            global_labels[str_lbl] = global_labels.get(str_lbl, 0) + cnt
            # Check byte patterns for Web Attack replacement character
            raw_bytes = str_lbl.encode("utf-8", errors="surrogateescape")
            if b"\xef\xbf\xbd" in raw_bytes:
                label_byte_details[str_lbl] = {
                    "raw_bytes_hex": raw_bytes.hex(),
                    "has_replacement_char": True,
                }

        # Check for empty / whitespace / unrecognised labels
        for lbl in file_label_counts.keys():
            if pd.isna(lbl) or str(lbl).strip() == "":
                unclassified_issues.append(f"Empty or null label in {fname}: count = {file_label_counts[lbl]}")

        # Missing and infinite values inspection
        numeric_cols = [c for c in df_norm.columns if c != "Label"]
        row_has_missing_or_inf = pd.Series(False, index=df_norm.index)

        for col in numeric_cols:
            col_data = df_norm[col]
            if not pd.api.types.is_numeric_dtype(col_data):
                unclassified_issues.append(
                    f"Non-numeric column found: {col} in {fname} (dtype={col_data.dtype})"
                )
                continue

            n_nan = int(col_data.isna().sum())
            n_posinf = int(np.isposinf(col_data).sum())
            n_neginf = int(np.isneginf(col_data).sum())

            if n_nan > 0 or n_posinf > 0 or n_neginf > 0:
                if col not in missing_inf_by_col:
                    missing_inf_by_col[col] = {"nan": 0, "posinf": 0, "neginf": 0, "total": 0}
                missing_inf_by_col[col]["nan"] += n_nan
                missing_inf_by_col[col]["posinf"] += n_posinf
                missing_inf_by_col[col]["neginf"] += n_neginf
                missing_inf_by_col[col]["total"] += (n_nan + n_posinf + n_neginf)

                col_anomaly = col_data.isna() | np.isinf(col_data)
                row_has_missing_or_inf |= col_anomaly

        # Cross-tabulate missing/inf by label
        affected_rows_count = int(row_has_missing_or_inf.sum())
        total_missing_inf_rows += affected_rows_count
        if affected_rows_count > 0:
            lbl_breakdown = df_norm.loc[row_has_missing_or_inf, "Label"].value_counts().to_dict()
            for lbl, cnt in lbl_breakdown.items():
                str_lbl = str(lbl)
                missing_inf_rows_by_label[str_lbl] = missing_inf_rows_by_label.get(str_lbl, 0) + int(cnt)

        # Negative values inspection for 10 columns
        for col in all_neg_cols:
            if col in df_norm.columns:
                series = df_norm[col]
                # drop nan and inf before check
                valid_num = series[series.notna() & ~np.isinf(series)]
                neg_mask = valid_num < 0
                n_neg = int(neg_mask.sum())
                if n_neg > 0:
                    neg_counts_by_col[col] += n_neg
                    neg_vals = valid_num[neg_mask]
                    min_val = float(neg_vals.min())
                    max_val = float(neg_vals.max())
                    if min_val < neg_min_by_col[col]:
                        neg_min_by_col[col] = min_val
                    if max_val > neg_max_by_col[col]:
                        neg_max_by_col[col] = max_val

                    for v, count in neg_vals.value_counts().items():
                        fv = float(v)
                        neg_values_freq[col][fv] = neg_values_freq[col].get(fv, 0) + int(count)

                    neg_lbls = df_norm.loc[valid_num[neg_mask].index, "Label"].value_counts().to_dict()
                    for lbl, cnt in neg_lbls.items():
                        str_lbl = str(lbl)
                        neg_by_label[col][str_lbl] = neg_by_label[col].get(str_lbl, 0) + int(cnt)

        # Sentinel -1 in TCP window columns
        for col in SENTINEL_COLS:
            if col in df_norm.columns:
                series = df_norm[col]
                mask_sentinel = series == -1
                n_sent = int(mask_sentinel.sum())
                sentinel_counts[col] += n_sent
                if n_sent > 0:
                    lbls = df_norm.loc[mask_sentinel, "Label"].value_counts().to_dict()
                    for lbl, cnt in lbls.items():
                        str_lbl = str(lbl)
                        sentinel_by_label[col][str_lbl] = sentinel_by_label[col].get(str_lbl, 0) + int(cnt)

        # Candidate redundant pairs
        for col_a, col_b in CANDIDATE_PAIRS:
            if col_a in df_norm.columns and col_b in df_norm.columns:
                s_a = df_norm[col_a]
                s_b = df_norm[col_b]
                valid_pair = s_a.notna() & s_b.notna() & ~np.isinf(s_a) & ~np.isinf(s_b)
                pair_valid_counts[(col_a, col_b)] += int(valid_pair.sum())
                pair_equal_counts[(col_a, col_b)] += int((s_a[valid_pair] == s_b[valid_pair]).sum())

        # Constant feature inspection & statistics accumulators
        for col in numeric_cols:
            if col.endswith(".1"):  # Duplicate column handled separately
                continue
            series = df_norm[col]
            valid_s = series[series.notna() & ~np.isinf(series)]
            n_valid = len(valid_s)
            if col not in num_cols_summary:
                num_cols_summary[col] = {
                    "count": 0,
                    "sum": 0.0,
                    "sum_sq": 0.0,
                    "min": float("inf"),
                    "max": float("-inf"),
                    "unique_sample": set(),
                }
            if n_valid > 0:
                s_min = float(valid_s.min())
                s_max = float(valid_s.max())
                if s_min < num_cols_summary[col]["min"]:
                    num_cols_summary[col]["min"] = s_min
                if s_max > num_cols_summary[col]["max"]:
                    num_cols_summary[col]["max"] = s_max
                num_cols_summary[col]["count"] += n_valid
                num_cols_summary[col]["sum"] += float(valid_s.sum())
                num_cols_summary[col]["sum_sq"] += float((valid_s**2).sum())
                # Add sample of unique values up to 100
                if len(num_cols_summary[col]["unique_sample"]) < 100:
                    for u in valid_s.unique()[:100]:
                        num_cols_summary[col]["unique_sample"].add(float(u))

        # Duplicate rows within file & global tracking
        # Compute 64-bit hash across all 79 original columns
        print(f"  Computing row hashes for {n_rows} rows in {fname}...")
        row_hashes = pd.util.hash_pandas_object(df, index=False)
        dup_mask_within = row_hashes.duplicated()
        n_dup_within = int(dup_mask_within.sum())
        duplicate_rows_per_file[fname] = {
            "total_rows": n_rows,
            "duplicate_rows": n_dup_within,
            "duplicate_pct": (n_dup_within / n_rows) * 100.0 if n_rows > 0 else 0.0,
        }

        # Global deduplication tracking
        for idx, h in enumerate(row_hashes):
            lbl_val = str(df_norm["Label"].iloc[idx])
            if h in seen_hashes_global:
                first_file = seen_hashes_global[h]
                total_duplicate_rows_global += 1
                duplicate_rows_global_by_label[lbl_val] = duplicate_rows_global_by_label.get(lbl_val, 0) + 1
                if first_file != fname and not dup_mask_within.iloc[idx]:
                    incremental_cross_file_duplicates += 1
            else:
                seen_hashes_global[h] = fname

    print("\nAll 8 CSV files processed successfully.")

    # Post-process numeric column statistics (mean, std, constant check)
    constant_columns = {}
    near_constant_columns = {}
    feature_stats_table = []

    for col, stat in sorted(num_cols_summary.items()):
        cnt = stat["count"]
        if cnt > 0:
            mean = stat["sum"] / cnt
            var = max(0.0, (stat["sum_sq"] / cnt) - (mean**2))
            std = np.sqrt(var)
        else:
            mean, std = 0.0, 0.0

        n_unique_sample = len(stat["unique_sample"])
        is_exact_constant = (stat["min"] == stat["max"]) and (cnt > 0)
        if is_exact_constant:
            constant_columns[col] = stat["min"]
        elif n_unique_sample == 1:
            constant_columns[col] = list(stat["unique_sample"])[0]

        feature_stats_table.append({
            "feature": col,
            "min": stat["min"],
            "max": stat["max"],
            "mean": mean,
            "std": std,
            "is_constant": is_exact_constant,
        })

    # Power of two deviation check for Group 1 negative columns
    group1_boundary_results = {}
    for col in GROUP1_NEGATIVE_COLS:
        min_v = neg_min_by_col[col]
        if min_v < 0:
            group1_boundary_results[col] = check_power_of_two(int(min_v))

    # Duplicate feature equality percentage
    fwd_header_len_match_pct = (
        (fwd_header_len_identical_count / fwd_header_len_valid_count) * 100.0
        if fwd_header_len_valid_count > 0
        else 0.0
    )

    candidate_pairs_results = []
    for pair in CANDIDATE_PAIRS:
        v_cnt = pair_valid_counts[pair]
        eq_cnt = pair_equal_counts[pair]
        pct = (eq_cnt / v_cnt) * 100.0 if v_cnt > 0 else 0.0
        candidate_pairs_results.append({
            "col_a": pair[0],
            "col_b": pair[1],
            "valid_rows": v_cnt,
            "equal_rows": eq_cnt,
            "match_pct": pct,
            "is_100_pct": (eq_cnt == v_cnt and v_cnt > 0),
        })

    # Prepare JSON structured output
    inspection_json = {
        "metadata": env_info,
        "raw_file_checksums": raw_checksums,
        "files_summary": {
            "expected_count": len(EXPECTED_FILES),
            "total_rows": total_raw_rows,
            "per_file": file_stats,
        },
        "labels": {
            "global_counts": global_labels,
            "per_file_counts": global_file_labels,
            "byte_corruption_details": label_byte_details,
        },
        "missing_and_infinite_values": {
            "total_affected_rows": total_missing_inf_rows,
            "per_column": missing_inf_by_col,
            "by_label": missing_inf_rows_by_label,
        },
        "negative_values": {
            "group1_columns": {
                c: {
                    "count": neg_counts_by_col[c],
                    "min": None if neg_min_by_col[c] == float("inf") else neg_min_by_col[c],
                    "max": None if neg_max_by_col[c] == float("-inf") else neg_max_by_col[c],
                    "by_label": neg_by_label[c],
                    "top_negative_values": dict(sorted(neg_values_freq[c].items())[:10]),
                    "power_of_two_check": group1_boundary_results.get(c),
                }
                for c in GROUP1_NEGATIVE_COLS
            },
            "group2_columns": {
                c: {
                    "count": neg_counts_by_col[c],
                    "min": None if neg_min_by_col[c] == float("inf") else neg_min_by_col[c],
                    "max": None if neg_max_by_col[c] == float("-inf") else neg_max_by_col[c],
                    "by_label": neg_by_label[c],
                    "top_negative_values": dict(sorted(neg_values_freq[c].items())[:10]),
                }
                for c in GROUP2_NEGATIVE_COLS
            },
            "group2_scope_notice": (
                "Group 2 negative values are documented and quantified here, "
                "but are NOT removed by any current Stage-A rule per Section 7a."
            ),
        },
        "sentinel_values": {
            c: {
                "count": sentinel_counts[c],
                "pct_of_dataset": (sentinel_counts[c] / total_raw_rows) * 100.0,
                "by_label": sentinel_by_label[c],
            }
            for c in SENTINEL_COLS
        },
        "duplicate_rows": {
            "within_file": duplicate_rows_per_file,
            "total_duplicate_rows_global": total_duplicate_rows_global,
            "total_unique_rows_global": len(seen_hashes_global),
            "incremental_cross_file_duplicates": incremental_cross_file_duplicates,
            "by_label": duplicate_rows_global_by_label,
            "hash_method": "64-bit row hash via pandas.util.hash_pandas_object (birthday bound collision p ~ 10^-7)",
        },
        "constant_features": {
            "exact_constant_columns": constant_columns,
            "exact_count": len(constant_columns),
        },
        "duplicate_features": {
            "fwd_header_length_positions": fwd_header_len_duplicate_pos,
            "fwd_header_length_identical_rows": fwd_header_len_identical_count,
            "fwd_header_length_total_valid": fwd_header_len_valid_count,
            "fwd_header_length_match_pct": fwd_header_len_match_pct,
            "candidate_pairs": candidate_pairs_results,
        },
        "unclassified_issues": unclassified_issues,
    }

    print(f"\nWriting JSON report to {report_json_path}...")
    with open(report_json_path, "w", encoding="utf-8") as f:
        json.dump(inspection_json, f, indent=2)

    # Generate comprehensive Markdown report
    print(f"Writing Markdown report to {report_md_path}...")
    md_content = f"""# Stage A.1 — Dataset Inspection Report

**Specification Version:** `{SPEC_VERSION}`  
**Project:** Machine Learning-based NIDS on CICIDS2017  
**Scope:** Strictly Read-Only Inspection of Raw Data  

---

## 1. Environment and Reproducibility Metadata

| Item | Value |
|---|---|
| **Python Version** | `{env_info['python_version'].split()[0]}` |
| **pandas Version** | `{env_info['pandas_version']}` |
| **NumPy Version** | `{env_info['numpy_version']}` |
| **PyArrow Version** | `{env_info['pyarrow_version']}` |
| **Operating System** | `{env_info['platform']}` |
| **Script Name** | `{env_info['script_name']}` |
| **Specification Version** | `{SPEC_VERSION}` |

---

## 2. Raw File Integrity & SHA-256 Checksums

Each raw CSV file in `data/raw/` was hashed directly on disk (read-only binary streaming) prior to any parsing.

| File Name | File Size (Bytes) | Row Count | SHA-256 Checksum |
|---|---:|---:|---|
"""
    for fname in EXPECTED_FILES:
        fsize = os.path.getsize(raw_dir / fname)
        rows = file_stats[fname]["rows"]
        chk = raw_checksums[fname]
        md_content += f"| `{fname}` | {fsize:,} | {rows:,} | `{chk}` |\n"

    md_content += f"\n**Total Raw Records:** {total_raw_rows:,} rows across 8 files.\n\n---\n\n"
    md_content += "## 3. Label Analysis & Encoding Corruption\n\n"
    md_content += "### 3.1 Global Class Distribution\n\n"
    md_content += "| Class Label | Row Count | Percentage | Expected Class? |\n|---|---:|---:|:---:|\n"

    for lbl, count in sorted(global_labels.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_raw_rows) * 100.0
        # Check matching expected class
        is_exp = "YES" if lbl in EXPECTED_CLASSES or any(b"\xef\xbf\xbd" in lbl.encode('utf-8', errors='surrogateescape') for _ in [1]) else "NO (UNCLASSIFIED)"
        md_content += f"| `{lbl}` | {count:,} | {pct:.4f}% | {is_exp} |\n"

    md_content += "\n### 3.2 Byte-Level Corruption in Web Attack Labels\n\n"
    md_content += "The following raw labels were confirmed to contain the Unicode replacement character (`U+FFFD`, UTF-8 byte sequence `0xEF 0xBF 0xBD`):\n\n"
    md_content += "| Raw Label String | Byte Hex Pattern | Required Normalization (Stage A.2) |\n|---|---|---|\n"
    for lbl, details in label_byte_details.items():
        if "Brute Force" in lbl:
            target = "Web Attack – Brute Force"
        elif "XSS" in lbl:
            target = "Web Attack – XSS"
        elif "Sql Injection" in lbl:
            target = "Web Attack – Sql Injection"
        else:
            target = "UNKNOWN"
        md_content += f"| `{lbl}` | `{details['raw_bytes_hex'][:30]}...` | `{target}` |\n"

    md_content += "\n---\n\n## 4. Missing (`NaN`) and Infinite (`±inf`) Numeric Values\n\n"
    md_content += f"Total unique rows containing missing or infinite values: **{total_missing_inf_rows:,}** ({ (total_missing_inf_rows/total_raw_rows)*100.0:.4f}% of dataset).\n\n"
    md_content += "### 4.1 Per-Column Breakdown\n\n"
    md_content += "| Column Name | `NaN` Count | `+inf` Count | `-inf` Count | Total Cells |\n|---|---:|---:|---:|---:|\n"
    for col, cdata in missing_inf_by_col.items():
        md_content += f"| `{col}` | {cdata['nan']:,} | {cdata['posinf']:,} | {cdata['neginf']:,} | {cdata['total']:,} |\n"

    md_content += "\n### 4.2 Breakdown by Class Label\n\n"
    md_content += "| Class Label | Rows with NaN / ±inf | % of Class |\n|---|---:|---:|\n"
    for lbl, count in sorted(missing_inf_rows_by_label.items(), key=lambda x: x[1], reverse=True):
        total_lbl = global_labels.get(lbl, 1)
        md_content += f"| `{lbl}` | {count:,} | {(count/total_lbl)*100.0:.4f}% |\n"

    md_content += "\n---\n\n## 5. Negative Values in Conceptually Non-Negative Columns\n\n"
    md_content += "### 5.1 Group 1: Large-Magnitude Overflow Columns (Covered by Rule 4 in Stage A.2)\n\n"
    md_content += "| Column Name | Negative Rows | Observed Min | Observed Max | Nearest $2^n$ | Rel. Deviation |\n|---|---:|---:|---:|:---:|---:|\n"
    for col in GROUP1_NEGATIVE_COLS:
        c_cnt = neg_counts_by_col[col]
        c_min = neg_min_by_col[col] if neg_min_by_col[col] != float("inf") else 0
        c_max = neg_max_by_col[col] if neg_max_by_col[col] != float("-inf") else 0
        p2 = group1_boundary_results.get(col, {})
        n_str = f"2^{p2.get('nearest_n')}" if p2 else "N/A"
        dev_str = f"{p2.get('relative_difference_pct'):.6f}%" if p2 else "N/A"
        md_content += f"| `{col}` | {c_cnt:,} | {c_min:,.0f} | {c_max:,.0f} | `${n_str}$` | {dev_str} |\n"

    md_content += "\n### 5.2 Group 2: Small-Magnitude Timing/Rate Columns (Deliberately Preserved per Section 7a)\n\n"
    md_content += "> [!IMPORTANT]\n"
    md_content += "> **Scope Notice:** Group 2 negative values stem from clock-rounding and timestamp jitter. Per Section 7a of the specification, these columns are **not** removed by Rule 4 in Stage A.2 and are left untouched for human evaluation.\n\n"
    md_content += "| Column Name | Negative Rows | Observed Min | Observed Max | Primary Affected Classes |\n|---|---:|---:|---:|---|---|\n"
    for col in GROUP2_NEGATIVE_COLS:
        c_cnt = neg_counts_by_col[col]
        c_min = neg_min_by_col[col] if neg_min_by_col[col] != float("inf") else 0
        c_max = neg_max_by_col[col] if neg_max_by_col[col] != float("-inf") else 0
        top_lbls = ", ".join([f"{k} ({v})" for k, v in list(neg_by_label[col].items())[:2]]) or "None"
        md_content += f"| `{col}` | {c_cnt:,} | {c_min:,.2f} | {c_max:,.2f} | {top_lbls} |\n"

    md_content += "\n---\n\n## 6. TCP Window Size Sentinel (`-1`) Values (Rule 5)\n\n"
    md_content += "| Column Name | Rows with `-1` | % of Entire Dataset | Action in Stage A.2 |\n|---|---:|---:|---|---|\n"
    for col in SENTINEL_COLS:
        cnt = sentinel_counts[col]
        pct = (cnt / total_raw_rows) * 100.0
        md_content += f"| `{col}` | {cnt:,} | {pct:.2f}% | **Preserve unchanged** (Rule 5) |\n"

    md_content += "\n---\n\n## 7. Duplicate Rows Analysis (Rule 6)\n\n"
    md_content += "### 7.1 Within-File Duplication\n\n"
    md_content += "| File Name | Total Rows | Duplicate Rows (Within File) | Duplicate % |\n|---|---:|---:|---:|\n"
    sum_within_dups = 0
    for fname, dinfo in duplicate_rows_per_file.items():
        sum_within_dups += dinfo['duplicate_rows']
        md_content += f"| `{fname}` | {dinfo['total_rows']:,} | {dinfo['duplicate_rows']:,} | {dinfo['duplicate_pct']:.2f}% |\n"

    within_pct = (sum_within_dups / total_raw_rows) * 100.0
    md_content += f"| **Sum (Within-File)** | **{total_raw_rows:,}** | **{sum_within_dups:,}** | **{within_pct:.2f}%** |\n\n"

    md_content += "### 7.2 Combined Global Duplication (All 8 Files)\n\n"
    global_pct = (total_duplicate_rows_global / total_raw_rows) * 100.0
    md_content += f"- **Total Unique Rows Across Dataset:** {len(seen_hashes_global):,}\n"
    md_content += f"- **Total Duplicate Rows (Global, Keeping First):** {total_duplicate_rows_global:,} ({global_pct:.2f}% of dataset)\n"
    md_content += f"- **Incremental Cross-File-Only Duplicates:** {incremental_cross_file_duplicates:,} ({(incremental_cross_file_duplicates/total_raw_rows)*100.0:.2f}% of dataset)\n"
    md_content += f"- **Hashing Methodology:** 64-bit row hash over all 79 original columns (`Label` included, `__source_file__` excluded). Hash collision probability bounded by $\\approx 10^{{-7}}$.\n\n"

    md_content += "---\n\n## 8. Constant & Duplicate Features Analysis\n\n"
    md_content += f"### 8.1 Exactly Constant (Zero-Variance) Features (Rule 7): {len(constant_columns)} Columns\n\n"
    md_content += "| Column Name | Constant Value | Rule 7 Action |\n|---|---:|:---:|\n"
    for col, val in sorted(constant_columns.items()):
        md_content += f"| `{col}` | {val} | **Drop Column** |\n"

    md_content += f"\n### 8.2 Duplicate Features (Rule 8)\n\n"
    md_content += f"- **Header Duplicate `Fwd Header Length`:** Detected at raw header positions **{fwd_header_len_duplicate_pos}**.\n"
    md_content += f"- **Row-wise Equality:** {fwd_header_len_identical_count:,} / {fwd_header_len_valid_count:,} valid rows (**{fwd_header_len_match_pct:.4f}%**).\n"
    md_content += f"- **Rule 8 Action:** Drop redundant column `Fwd Header Length.1`, retain first copy.\n\n"

    md_content += "### 8.3 Candidate Redundant Pairs (Near-Duplicates Kept for Stage B)\n\n"
    md_content += "| Feature A | Feature B | Equal Rows / Total | Match % | Action |\n|---|---|---:|---:|---|---|\n"
    for pdata in candidate_pairs_results:
        act = "**Exact Duplicate**" if pdata['is_100_pct'] else "Keep for Stage B"
        md_content += f"| `{pdata['col_a']}` | `{pdata['col_b']}` | {pdata['equal_rows']:,} / {pdata['valid_rows']:,} | {pdata['match_pct']:.4f}% | {act} |\n"

    md_content += "\n---\n\n## 9. Unclassified Issues\n\n"
    if unclassified_issues:
        md_content += "**UNCLASSIFIED ISSUES IDENTIFIED (Awaiting Human Review):**\n\n"
        for issue in unclassified_issues:
            md_content += f"- ⚠️ {issue}\n"
    else:
        md_content += "✅ **No unclassified issues found.** All observed data characteristics align with `Stage_A_Implementation_Spec.md`.\n"

    md_content += "\n---\n*Report generated deterministically by `stage_a1_inspect.py` in read-only mode.*"

    with open(report_md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    print("\nStage A.1 inspection completed successfully!")
    print(f"Markdown Report: {report_md_path}")
    print(f"JSON Report:     {report_json_path}")


if __name__ == "__main__":
    main()
