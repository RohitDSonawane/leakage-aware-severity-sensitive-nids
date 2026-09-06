# Dataset Analysis Report: CICIDS2017 Network Intrusion Detection Dataset

**Document type:** Dataset characterization for research use
**Scope:** Structural, statistical, and data-quality analysis of the provided CICIDS2017 archive
**Explicitly out of scope:** Modeling methodology, algorithms, feature engineering recommendations, literature review, or implementation guidance

## Abstract

This report characterizes a CICIDS2017 archive comprising 8 CSV files (2,830,743 rows, 79 columns each) supplied for a network intrusion detection research project. The dataset exhibits severe multi-class imbalance (80.30% benign vs. 19.70% attack across 14 attack sub-types, with three sub-types represented by fewer than 40 rows), missing/infinite values confined to two rate-derived columns, at least one exact duplicate feature and eight constant (zero-variance) features, and exact-duplicate rows affecting roughly 10.9% of the data both within and across daily files. Anomalous large-magnitude negative values in three header/segment-length fields are shown here to sit near integer power-of-two boundaries in two of three cases, supporting an integer-overflow explanation. A class-conditional breakdown shows that missingness, infinite values, sign anomalies, and a `-1` sentinel value are not uniformly distributed across labels, which has direct implications for evaluation design. No modeling methodology, algorithm choice, or literature review is included; this document is restricted to the structural and statistical properties of the data as provided.

## 0. Provenance and Scope Notes

- **Source of the archive:** The file was supplied to this analysis as `archive.zip`, uploaded directly by the user. No source URL, distributor name, release date, or version tag accompanied the upload, and no README, data dictionary, or license file was present inside the archive itself.
- **Variant identity:** The file names (`Monday-WorkingHours.pcap_ISCX.csv`, etc.) and column schema match the commonly circulated "MachineLearningCSV" flow-feature distribution of CICIDS2017 (CICFlowMeter output, no packet payloads). Multiple variants of CICIDS2017 circulate publicly (e.g., different re-processing or relabeling efforts by third parties), and **this analysis cannot verify which specific variant or mirror this archive corresponds to**, or whether it is bit-identical to any specific canonical release. This should be treated as an open provenance question by anyone citing this document.
- **Integrity verification performed:** Header-row identity across the 8 files was verified via checksum (Section 1). No checksum of the archive against a known reference distribution was performed, since no reference checksum was supplied or available to this analysis.
- **Licensing:** No license or terms-of-use file was present in the archive. This report makes no claim about permitted uses of the data and takes no position on licensing; consult the original distributor before redistribution or publication of derived data.
- **Scope boundary:** As stated above, this document is restricted to structural/statistical characterization. It does not evaluate fitness for any specific modeling objective.

---

## 1. Archive and File Structure

The provided archive (`archive.zip`, ~235 MB compressed, ~845 MB uncompressed) contains **8 CSV files**, each corresponding to network flow data captured on a specific day/session of the original CICIDS2017 capture week. This is the flow-feature ("MachineLearningCSV"-style) representation of CICIDS2017, derived from raw PCAPs using CICFlowMeter, rather than the raw packet captures themselves.

| File name | Size (on disk) | Rows (records) | Columns |
|---|---:|---:|---:|
| `Monday-WorkingHours.pcap_ISCX.csv` | 169 MB | 529,918 | 79 |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | 129 MB | 445,909 | 79 |
| `Wednesday-workingHours.pcap_ISCX.csv` | 215 MB | 692,703 | 79 |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | 50 MB | 170,366 | 79 |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | 80 MB | 288,602 | 79 |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | 56 MB | 191,033 | 79 |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | 74 MB | 286,467 | 79 |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | 74 MB | 225,745 | 79 |
| **Total** | **~845 MB** | **2,830,743** | **79 (identical across files)** |

**Observations:**
- All 8 files share **byte-identical headers** (verified via checksum), i.e., the same 79 column names in the same order. This confirms the files are structurally homogeneous and can be concatenated directly, provided the label-encoding caveats in Section 6 are handled.
- Column headers contain **inconsistent leading whitespace** (e.g., `"Destination Port"` vs. `" Flow Duration"` — most column names have a leading space, a few do not). This is a raw-file formatting artifact common to the original CICIDS2017 CSV release and must be normalized (e.g., via `str.strip()`) before any programmatic column access, or column lookups will silently fail.
- The file/day naming indicates the dataset follows the original CICIDS2017 experimental design of one capture per weekday (Monday through Friday), with Wednesday, Thursday, and Friday each split into sub-sessions corresponding to different attack scenarios executed during that session. This mapping is inferred directly from file names, not from any embedded metadata field (no session/day/scenario field exists inside the CSVs themselves).
- No separate schema, data dictionary, or README file was present in the archive. Column semantics discussed below are based solely on the header names as they appear in the files.

---

## 2. Feature Schema

Each file contains **79 columns**: 78 numeric flow-based features plus 1 categorical label column (`Label`). No packet-capture identifiers, IP addresses, source ports, or timestamps are present in any file.

### 2.1 Data types

| Data type | Column count | Notes |
|---|---:|---|
| `int64` | 54 | Counts, flags, byte/port values |
| `float64` | 24 | Rates, means, standard deviations, variances |
| Categorical/string | 1 | `Label` |

This type distribution is identical across all 8 files.

### 2.2 Feature groups (by name pattern)

The 78 numeric features can be grouped descriptively as follows, based purely on naming conventions in the header row:

| Group | Example features | Count |
|---|---|---:|
| Basic flow identifiers | `Destination Port`, `Flow Duration` | 2 |
| Packet count/size (forward) | `Total Fwd Packets`, `Total Length of Fwd Packets`, `Fwd Packet Length Max/Min/Mean/Std` | 6 |
| Packet count/size (backward) | `Total Backward Packets`, `Total Length of Bwd Packets`, `Bwd Packet Length Max/Min/Mean/Std` | 6 |
| Flow/direction rate | `Flow Bytes/s`, `Flow Packets/s`, `Fwd Packets/s`, `Bwd Packets/s` | 4 |
| Inter-arrival time (IAT) — flow/fwd/bwd | `Flow IAT Mean/Std/Max/Min` (4), `Fwd IAT Total/Mean/Std/Max/Min` (5), `Bwd IAT Total/Mean/Std/Max/Min` (5) | 14 |
| TCP flag counters | `Fwd/Bwd PSH Flags`, `Fwd/Bwd URG Flags`, `FIN/SYN/RST/PSH/ACK/URG/CWE/ECE Flag Count` | 12 |
| Header length | `Fwd Header Length` (appears twice — see Section 5), `Bwd Header Length` | 3 (2 unique) |
| Packet-length statistics (aggregate) | `Min/Max Packet Length`, `Packet Length Mean/Std/Variance`, `Average Packet Size` | 6 |
| Segment size | `Avg Fwd/Bwd Segment Size` | 2 |
| Bulk-transfer statistics | `Fwd/Bwd Avg Bytes/Bulk`, `Avg Packets/Bulk`, `Avg Bulk Rate` | 6 |
| Subflow statistics | `Subflow Fwd/Bwd Packets/Bytes` | 4 |
| TCP window size | `Init_Win_bytes_forward`, `Init_Win_bytes_backward` | 2 |
| Active/idle timing | `Active Mean/Std/Max/Min`, `Idle Mean/Std/Max/Min` | 8 |
| Miscellaneous | `Down/Up Ratio`, `act_data_pkt_fwd`, `min_seg_size_forward` | 3 |
| Label | `Label` | 1 |
| **Total** | | **79** |

The group counts above were re-verified against the literal 79-column header list (indices 0–78) to confirm they reconcile exactly; an earlier internal draft of this grouping underreported two columns (`Fwd Packets/s`, `Bwd Packets/s` had been omitted from any group) and miscounted the IAT and packet-length-statistics groups, which is corrected here.

No formal per-feature data dictionary is provided with the archive; the semantics implied above follow directly from the header text and are consistent with the naming convention used by the CICFlowMeter tool. Precise unit definitions (e.g., whether IAT/duration fields are in microseconds) are **not stated anywhere in the files** and cannot be confirmed from the dataset alone.

---

## 3. Class Labels and Distribution

### 3.1 Labels present per file

| File | Distinct labels present | Row count |
|---|---|---:|
| Monday-WorkingHours | BENIGN | 529,918 |
| Tuesday-WorkingHours | BENIGN, FTP-Patator, SSH-Patator | 445,909 |
| Wednesday-workingHours | BENIGN, DoS Hulk, DoS GoldenEye, DoS slowloris, DoS Slowhttptest, Heartbleed | 692,703 |
| Thursday-Morning-WebAttacks | BENIGN, Web Attack – Brute Force, Web Attack – XSS, Web Attack – Sql Injection | 170,366 |
| Thursday-Afternoon-Infilteration | BENIGN, Infiltration | 288,602 |
| Friday-Morning | BENIGN, Bot | 191,033 |
| Friday-Afternoon-PortScan | BENIGN, PortScan | 286,467 |
| Friday-Afternoon-DDos | BENIGN, DDoS | 225,745 |

Monday contains **only** benign traffic, consistent with its typical documented role as a normal-activity baseline day.

### 3.2 Global class distribution (all 8 files combined, N = 2,830,743)

| Label | Row count | Percentage |
|---|---:|---:|
| BENIGN | 2,273,097 | 80.3004% |
| DoS Hulk | 231,073 | 8.1630% |
| PortScan | 158,930 | 5.6144% |
| DDoS | 128,027 | 4.5227% |
| DoS GoldenEye | 10,293 | 0.3636% |
| FTP-Patator | 7,938 | 0.2804% |
| SSH-Patator | 5,897 | 0.2083% |
| DoS slowloris | 5,796 | 0.2048% |
| DoS Slowhttptest | 5,499 | 0.1943% |
| Bot | 1,966 | 0.0695% |
| Web Attack – Brute Force | 1,507 | 0.0532% |
| Web Attack – XSS | 652 | 0.0230% |
| Infiltration | 36 | 0.0013% |
| Web Attack – Sql Injection | 21 | 0.0007% |
| Heartbleed | 11 | 0.0004% |

**15 distinct label values** (1 benign + 14 attack sub-types) are present across the combined dataset.

### 3.3 Class imbalance

- Benign vs. attack split: **80.30% benign** / **19.70% attack** (557,646 attack rows) at the binary level.
- The most frequent attack class (DoS Hulk, 231,073 rows) is roughly **21,000× larger** than the rarest class (Heartbleed, 11 rows).
- The benign-to-rarest-class ratio is approximately **206,645 : 1**.
- Three classes (Heartbleed, Web Attack – Sql Injection, Infiltration) each have **fewer than 40 total samples** in the entire 2.83M-row dataset.

This is an extreme, multi-level class imbalance rather than a simple binary imbalance, and it holds both globally and within the individual daily files that contain those attacks (e.g., Heartbleed is 11 out of 692,703 rows in the Wednesday file alone, ≈0.0016%).

### 3.4 Label text quality

The three "Web Attack" label values contain a **corrupted delimiter character** in place of what is presumably an en-dash: the raw bytes are `Web Attack \xef\xbf\xbd Brute Force` etc., where `\xef\xbf\xbd` is the UTF-8 encoding of the Unicode replacement character (U+FFFD). This corruption is present **in the raw file bytes themselves**, not introduced by any reading/parsing step in this analysis. Any exact string-match filtering, joining, or relabeling operation on these three classes must account for this replacement character rather than assuming a clean ASCII/UTF-8 hyphen or en-dash.

---

## 4. Missing and Infinite Values

Missing/undefined values were assessed across the full 2,830,743-row dataset (all numeric columns).

| File | Total NaN cells | Column(s) affected |
|---|---:|---|
| Monday-WorkingHours | 64 | `Flow Bytes/s` |
| Tuesday-WorkingHours | 201 | `Flow Bytes/s` |
| Wednesday-workingHours | 1,008 | `Flow Bytes/s` |
| Thursday-Morning-WebAttacks | 20 | `Flow Bytes/s` |
| Thursday-Afternoon-Infilteration | 18 | `Flow Bytes/s` |
| Friday-Morning | 28 | `Flow Bytes/s` |
| Friday-Afternoon-PortScan | 15 | `Flow Bytes/s` |
| Friday-Afternoon-DDos | 4 | `Flow Bytes/s` |
| **Total** | **1,358** | **`Flow Bytes/s` only** |

- Missing values (`NaN`) occur **exclusively** in the `Flow Bytes/s` column, in 1,358 of 2,830,743 rows (0.048%). No other column in any file contains missing values.
- These missing values arise from **zero-duration flows** (division by zero when computing a byte rate), which is consistent with `Flow Duration = 0` for the affected rows.

### 4.1 Infinite values

| Column | Total `inf`/`-inf` cells (all files) |
|---|---:|
| `Flow Packets/s` | 2,867 |
| `Flow Bytes/s` | 1,509 |

- Infinite values are confined to the two rate-derived columns, `Flow Bytes/s` and `Flow Packets/s`, and again stem from zero-duration or zero-byte flows causing division by zero.
- Combined, missing and infinite values affect **`Flow Bytes/s` and `Flow Packets/s` only**; no other feature exhibits either condition anywhere in the 2.83M-row dataset.
- Standard `pd.read_csv` / NumPy operations will treat `inf` values as valid floats (not `NaN`), so a `isna()`-only check will **undercount** the affected rows; both conditions must be checked explicitly.

---

## 5. Duplicate and Redundant Features

### 5.1 Structurally duplicated column name

The literal column name `Fwd Header Length` appears **twice** in the header row of every file (at position 34 and position 55). When parsed with a standard CSV/DataFrame library that auto-deduplicates column names, the second occurrence is typically renamed (e.g., to `Fwd Header Length.1`). Verified numerically across the full dataset:

- `Fwd Header Length` and its duplicate-named column are **identical in 100% of rows (2,830,743 / 2,830,743)**.

This is a genuine duplicate feature (same values, duplicated column name in the source file) and not merely a naming collision.

### 5.2 Near-identical / redundant feature pairs

The following column pairs were tested for exact equality across the full combined dataset. All are conceptually related quantities (aggregate vs. subflow, or mean vs. "average segment size" framing) and show extremely high — in some cases exact — agreement:

| Feature pair | Rows equal | Fraction equal (of 2,830,743) |
|---|---:|---:|
| `Total Fwd Packets` vs. `Subflow Fwd Packets` | 2,830,743 | 100.0000% |
| `Total Backward Packets` vs. `Subflow Bwd Packets` | 2,830,743 | 100.0000% |
| `Fwd Header Length` vs. `Fwd Header Length` (duplicate column) | 2,830,743 | 100.0000% |
| `Fwd Packet Length Mean` vs. `Avg Fwd Segment Size` | 2,830,742 | 99.99996% |
| `Total Length of Fwd Packets` vs. `Subflow Fwd Bytes` | 2,830,742 | 99.99996% |
| `Bwd Packet Length Mean` vs. `Avg Bwd Segment Size` | 2,830,681 | 99.99781% |
| `Total Length of Bwd Packets` vs. `Subflow Bwd Bytes` | 2,830,597 | 99.99485% |

**Interpretation:** `Total Fwd/Bwd Packets` and `Subflow Fwd/Bwd Packets` are exact duplicates in this dataset (a subflow-count concept that collapses to the whole-flow count when a flow is not further subdivided). The remaining pairs disagree in only a few hundred rows out of 2.83 million, indicating they encode essentially the same underlying quantity with a small number of rounding or edge-case discrepancies. These are reported as **empirical observations from the data**, not as a claim about the general CICFlowMeter specification.

### 5.3 Constant (zero-variance) columns

Eight numeric columns take the value **0 in every one of the 2,830,743 rows** across all 8 files (mean = 0, std = 0, min = 0, max = 0):

| Constant column |
|---|
| `Bwd PSH Flags` |
| `Fwd URG Flags`* |
| `Bwd URG Flags` |
| `Fwd Avg Bytes/Bulk` |
| `Fwd Avg Packets/Bulk` |
| `Fwd Avg Bulk Rate` |
| `Bwd Avg Bytes/Bulk` |
| `Bwd Avg Packets/Bulk` |
| `Bwd Avg Bulk Rate` |

\* `Fwd URG Flags` is non-zero in a small number of rows (315 out of 2,830,743) and is technically not perfectly constant, but is overwhelmingly zero-dominated (>99.98% zeros); it is listed here because its variance is negligible. All other rows listed have **exactly zero variance** with no exceptions found in the data.

These constant columns contribute no discriminative information for the sample as provided and represent an empirically observed characteristic of this dataset instance — not a general claim about the feature definitions.

### 5.4 Duplicate rows (exact full-row duplicates)

Exact duplicate rows (identical values across all 79 columns, including `Label`) were measured both within each file and across the combined dataset using row-level hashing.

| File | Rows | Duplicate rows (within file) | % of file |
|---|---:|---:|---:|
| Monday-WorkingHours | 529,918 | 26,935 | 5.08% |
| Tuesday-WorkingHours | 445,909 | 24,065 | 5.40% |
| Wednesday-workingHours | 692,703 | 81,909 | 11.83% |
| Thursday-Morning-WebAttacks | 170,366 | 6,066 | 3.56% |
| Thursday-Afternoon-Infilteration | 288,602 | 35,630 | 12.35% |
| Friday-Morning | 191,033 | 6,888 | 3.61% |
| Friday-Afternoon-PortScan | 286,467 | 72,353 | 25.26% |
| Friday-Afternoon-DDos | 225,745 | 2,633 | 1.17% |
| **Sum (within-file)** | **2,830,743** | **256,479** | **9.06%** |

Extending the same hashing procedure across the **combined** dataset (all 8 files together) yields **2,522,362 unique rows** out of 2,830,743, i.e., **308,381 duplicate-beyond-first-occurrence rows (10.89%)**. The difference between this cross-file figure and the sum of within-file duplicates (308,381 − 256,479 = 51,902 rows, ≈1.83% of the dataset) indicates that a nontrivial number of rows are **exact duplicates of rows appearing in a different daily file**, not merely duplicated within their own file.

**Caveat:** This duplicate analysis is based on exact row-hash equality (all 79 columns, including `Label`) and used 64-bit hashing for tractability at this scale; a residual, very small hash-collision probability exists but is not expected to materially affect the reported percentages.

---

## 6. Data Quality Issues

### 6.1 Negative values in fields that are conceptually non-negative

Several columns that represent durations, counts, or lengths — quantities that should be ≥ 0 — contain negative values in a small subset of rows:

| Column | Negative value count | Observed min | Observed max |
|---|---:|---:|---:|
| `Flow Duration` | 115 | −13 | 119,999,998 |
| `Flow IAT Mean` | 115 | −13 | 120,000,000 |
| `Flow IAT Max` | 115 | −13 | 120,000,000 |
| `Flow IAT Min` | 2,891 | −14 | 120,000,000 |
| `Fwd IAT Min` | 17 | −12 | 120,000,000 |
| `Flow Bytes/s` | 85 | −261,000,000 | 2,071,000,000 |
| `Flow Packets/s` | 115 | −2,000,000 | 4,000,000 |
| `Fwd Header Length` (and its duplicate) | 35 | −32,212,234,632 | 4,644,908 |
| `Bwd Header Length` | 22 | −1,073,741,320 | 5,838,440 |
| `min_seg_size_forward` | 35 | −536,870,661 | 138 |

**Interpretation:** The small negative values in the duration/IAT columns (single-digit to low-teens magnitude) are plausibly clock-rounding or timestamp-ordering artifacts in the original capture/flow-export process.

For the three large-magnitude columns, the overflow hypothesis was checked quantitatively by comparing the observed minimum magnitude to the nearest power-of-two integer boundary:

| Column | Observed min (magnitude) | Nearest 2ⁿ boundary | Absolute difference | Relative difference |
|---|---:|---:|---:|---:|
| `Bwd Header Length` | 1,073,741,320 | 2³⁰ = 1,073,741,824 | 504 | 0.000047% |
| `min_seg_size_forward` | 536,870,661 | 2²⁹ = 536,870,912 | 251 | 0.000047% |
| `Fwd Header Length` (and duplicate) | 32,212,234,632 | none within 1% (log₂ ≈ 34.91, between 2³⁴ and 2³⁵) | — | — |

`Bwd Header Length` and `min_seg_size_forward` sit within ~500 units of a clean 2³⁰/2²⁹ boundary (a relative deviation under 0.0001%), which is quantitative evidence consistent with a single signed-integer wraparound at that bit width. `Fwd Header Length`, by contrast, does **not** land near any clean power-of-two boundary, so a single 32-bit wraparound is not a well-supported explanation for that column specifically; its magnitude is more consistent with a cumulative or repeated overflow effect (e.g., repeated summation across a very high per-flow packet count — the same file's `Total Fwd Packets` maximum is 219,759, per Section 7) than with a single wraparound event. The exact root cause cannot be fully determined from the CSV data alone, and this quantitative check is offered as supporting evidence rather than definitive confirmation.

### 6.2 Sentinel value `-1` in TCP window-size fields

| Column | Rows with value = −1 | % of dataset |
|---|---:|---:|
| `Init_Win_bytes_forward` | 1,001,189 | 35.37% |
| `Init_Win_bytes_backward` | 1,441,552 | 50.92% |

A very large fraction of rows carry a value of exactly `-1` in the two initial-TCP-window-size columns. Given that legitimate TCP window sizes are non-negative 16-bit values (0–65,535), `-1` is very likely being used as a **placeholder/sentinel** for "not applicable" or "not observed" (e.g., for non-TCP flows or flows where no window-size information could be extracted), rather than a measured value. This cannot be confirmed from the CSV alone (no data dictionary is provided) but should be treated as a distinct category rather than a numeric outlier if used downstream.

### 6.3 Zero values indicating degenerate/unidirectional flows

A substantial share of rows have `Total Backward Packets = 0` (453,519 rows, 16.02% of the dataset), i.e., flows with no observed backward traffic at all. This is consistent with the large zero-counts observed in all backward-direction statistics (e.g., `Bwd Packet Length Mean` is exactly 0 in 707,746 rows, 25.00% of the dataset) and explains a portion of the `NaN`/`inf` occurrences in `Flow Bytes/s` and `Flow Packets/s` described in Section 4.

### 6.4 Anomaly distribution by class label

The four anomaly types identified above (missing `Flow Bytes/s` values, infinite rate values, negative values in the conceptually non-negative columns listed in 6.1, and the `-1` sentinel in the window-size columns from 6.2) were cross-tabulated against `Label` across the full 2,830,743-row dataset, rather than treated as label-independent. Rates below are the anomaly count divided by that label's total row count (Section 3.2).

| Label | N (total) | `NaN` in `Flow Bytes/s` | Infinite rate value | Negative-value anomaly (6.1) | `-1` window sentinel (6.2) |
|---|---:|---:|---:|---:|---:|
| BENIGN | 2,273,097 | 409 (0.018%) | 1,777 (0.078%) | 2,732 (0.120%) | 1,318,981 (58.03%) |
| DoS Hulk | 231,073 | 949 (0.411%) | 949 (0.411%) | 159 (0.069%) | 67,060 (29.02%) |
| PortScan | 158,930 | 0 (0.000%) | 126 (0.079%) | 0 (0.000%) | 64 (0.040%) |
| DDoS | 128,027 | 0 (0.000%) | 2 (0.002%) | 19 (0.015%) | 46,528 (36.34%) |
| DoS GoldenEye | 10,293 | 0 (0.000%) | 0 (0.000%) | 5 (0.049%) | 2,579 (25.06%) |
| FTP-Patator | 7,938 | 0 (0.000%) | 3 (0.038%) | 4 (0.050%) | 1,494 (18.82%) |
| SSH-Patator | 5,897 | 0 (0.000%) | 0 (0.000%) | 2 (0.034%) | 12 (0.20%) |
| DoS slowloris | 5,796 | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) | 1,642 (28.33%) |
| DoS Slowhttptest | 5,499 | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) | 3,172 (57.68%) |
| Bot | 1,966 | 0 (0.000%) | 10 (0.509%) | 0 (0.000%) | 0 (0.000%) |
| Web Attack – Brute Force | 1,507 | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) |
| Web Attack – XSS | 652 | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) | 17 (2.61%) |
| Infiltration | 36 | 0 (0.000%) | 0 (0.000%) | 1 (2.78%) | 3 (8.33%) |
| Web Attack – Sql Injection | 21 | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) | 0 (0.000%) |
| Heartbleed | 11 | 0 (0.000%) | 0 (0.000%) | 4 (36.36%) | 0 (0.000%) |

**Observations, reported strictly as measured associations (no causal claim intended):**
- All 1,358 `NaN` rows in `Flow Bytes/s` fall into exactly two labels: `BENIGN` (409) and `DoS Hulk` (949). No other label contains a single `NaN` row. `DoS Hulk`'s anomaly rate (0.411%) is roughly 23× the `BENIGN` rate (0.018%) for this feature, i.e., missingness in this column is not label-independent.
- The `-1` window-size sentinel is highly label-dependent: it is present in 58.03% of `BENIGN` rows and 25–58% of most `DoS`-family rows, but in only 0.04% of `PortScan` rows and 0% of `Bot`, `Web Attack – Brute Force`, and `Web Attack – Sql Injection` rows. Because this is a large, non-uniform effect on two of the 78 features, it is a plausible source of label-correlated signal in `Init_Win_bytes_forward`/`Init_Win_bytes_backward` independent of any genuine attack-traffic characteristic, and should be treated as a caveat for any use of these two columns.
- The negative-value anomaly rate for `Heartbleed` (4 of 11 rows, 36.36%) is the highest of any label, though this is based on an extremely small sample (n = 11) and should not be over-interpreted; it is reported here for completeness rather than as a robust effect.
- `PortScan` and most non-`DoS` attack labels show **zero** occurrences of the `NaN`, infinite-rate, or negative-value anomalies, indicating these particular anomalies are concentrated in `BENIGN` traffic and `DoS`-family attacks rather than spread uniformly across all classes.

### 6.5 Character-encoding corruption in labels

As noted in Section 3.4, three `Label` values contain a Unicode replacement character in place of the intended punctuation mark, baked into the source CSV bytes.

### 6.6 Header formatting inconsistency

As noted in Section 1, column names have inconsistent leading whitespace across the header row, requiring normalization before reliable column access.

### 6.7 No packet/flow identifiers or timestamps

None of the 79 columns include a flow identifier, source/destination IP address, source port, or a timestamp field. Only `Destination Port` is present among the typical CICIDS2017 "meta" fields. This is a structural property of this specific file variant (a common "ML-ready" CICIDS2017 mirror), not a data-quality defect, but it is noted here because it constrains what analyses are possible directly from these files (see Section 9).

---

## 7. Statistical Properties of Numeric Features

Global statistics (mean, standard deviation, min, max) were computed across all 2,830,743 rows for every one of the 78 numeric columns, excluding `NaN`/`inf` entries from the aggregation. A representative subset of 12 features is shown below; the full 78-column table was computed with the same method but is not reproduced in full here for brevity.

| Feature | Mean | Std. dev. | Min | Max |
|---|---:|---:|---:|---:|
| `Destination Port` | 8,071.48 | 18,283.63 | 0 | 65,535 |
| `Flow Duration` | 14,785,663.93 | 33,653,738.14 | −13 | 119,999,998 |
| `Total Fwd Packets` | 9.36 | 749.67 | 1 | 219,759 |
| `Total Backward Packets` | 10.39 | 997.39 | 0 | 291,922 |
| `Total Length of Fwd Packets` | 549.30 | 9,993.59 | 0 | 12,900,000 |
| `Flow Bytes/s` | 1,491,719.06 | 25,940,151.08 | −261,000,000 | 2,071,000,000 |
| `Flow Packets/s` | 70,854.23 | 254,415.39 | −2,000,000 | 4,000,000 |
| `Fwd Packet Length Mean` | 58.20 | 186.09 | 0 | 5,940.86 |
| `Bwd Packet Length Mean` | 305.95 | 605.26 | 0 | 5,800.5 |
| `Packet Length Mean` | 171.94 | 305.49 | 0 | 3,337.14 |
| `Init_Win_bytes_forward` | 6,989.84 | 14,338.72 | −1 | 65,535 |
| `Idle Mean` | 8,316,036.63 | 23,630,074.40 | 0 | 120,000,000 |

Checking this ratio across all 78 numeric columns (not just the 12 shown above): **68 of 78 features** have a standard deviation at least 1.5× their mean magnitude, and many exceed it by two to four orders of magnitude (e.g., `Total Fwd Packets`: mean 9.36, std 749.67). This is direct evidence of heavy right-skew and long-tailed behavior driven by a small number of extreme-valued flows (e.g., DoS floods, large file transfers) for the large majority of features. The remaining **10 features** do not fit this pattern: the 8 constant (zero-variance) columns already identified in Section 5.3, plus `ACK Flag Count` (mean 0.316, std 0.465) and `Down/Up Ratio` (mean 0.684, std 0.680), both of which are bounded ratio/binary-dominated features where mean and standard deviation are naturally of comparable magnitude.

### 7.1 Approximate quantiles (stratified sample, n = 20,000 rows per file, 160,000 total)

Because computing exact global quantiles requires holding the full 2.83M-row, 78-column dataset in memory simultaneously, quantiles below are estimated from a uniform random sample of 20,000 rows drawn independently from each of the 8 files (160,000 rows total, ~5.65% of the dataset). These are **approximations**, not exact population quantiles.

| Feature | Min | 1st pct. | 25th pct. | Median | 75th pct. | 99th pct. | Max |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Flow Duration` | −13 | 2 | 150 | 31,179 | 1,811,258.5 | 117,762,980.2 | 119,999,961 |
| `Flow Bytes/s` | −12,000,000 | 0 | 121.5 | 5,681.8 | 186,046.5 | 12,333,333.3 | 2,071,000,000 |
| `Flow Packets/s` | −2,000,000 | 0.07 | 4.85 | 117.5 | 23,529.4 | 1,000,000 | 3,000,000 |
| `Total Fwd Packets` | 1 | 1 | 1 | 2 | 4 | 48 | 218,658 |
| `Total Backward Packets` | 0 | 0 | 1 | 2 | 4 | 57 | 291,260 |
| `Fwd Packet Length Mean` | 0 | 0 | 6 | 32 | 48 | 1,375 | 5,940.86 |
| `Bwd Packet Length Mean` | 0 | 0 | 6 | 67.5 | 170 | 2,900.25 | 3,877.33 |
| `Packet Length Mean` | 0 | 0 | 6 | 55.6 | 111 | 1,452.6 | 2,336 |
| `Destination Port` | 0 | 22 | 53 | 80 | 443 | 61,539 | 65,532 |

**Observations:**
- The gap between the median and the 99th percentile is several orders of magnitude for `Flow Duration`, `Flow Bytes/s`, and `Flow Packets/s`, confirming heavy-tailed distributions rather than approximate normality.
- `Total Fwd/Backward Packets` are concentrated at very small values (median 2) with an extreme long tail up to the low hundred-thousands, indicative of a small number of very long-lived or high-volume flows (plausibly attack traffic such as floods).
- `Destination Port` shows concentration around well-known service ports (25th/50th/75th percentiles at 53, 80, 443), with a long tail into ephemeral/high port ranges, consistent with a mix of server-side and client-side flow endpoints.

### 7.2 Memory footprint

The 8 CSV files occupy approximately 845 MB on disk in total. Loaded into memory as a single combined table with `int64`/`float64` dtypes (no downcasting), the numeric payload alone (2,830,743 rows × 78 numeric columns × 8 bytes) requires a minimum of approximately **1.77 GB of RAM**, before accounting for the `Label` column and typical in-memory data-structure overhead. Processing the full combined dataset at once (rather than per-file) requires environments with several GB of available memory.

---

## 8. Attack Categories

Based strictly on the `Label` values observed in the files (Section 3), the dataset contains the following attack sub-types, grouped here only by shared label-name prefixes/families as they literally appear in the data (no external taxonomy is assumed beyond grouping labels that share an explicit name component):

| Label family (as it appears in data) | Specific labels | Total rows |
|---|---|---:|
| Denial of Service (`DoS`/`DDoS`-named) | `DoS Hulk`, `DoS GoldenEye`, `DoS slowloris`, `DoS Slowhttptest`, `DDoS` | 380,688 |
| Brute-force authentication (`Patator`-named) | `FTP-Patator`, `SSH-Patator` | 13,835 |
| Web-layer attacks (`Web Attack`-named) | `Web Attack – Brute Force`, `Web Attack – XSS`, `Web Attack – Sql Injection` | 2,180 |
| Reconnaissance | `PortScan` | 158,930 |
| Botnet activity | `Bot` | 1,966 |
| Intrusion/lateral movement | `Infiltration` | 36 |
| Vulnerability exploitation | `Heartbleed` | 11 |
| Normal traffic | `BENIGN` | 2,273,097 |

Each attack family is confined to specific daily files as shown in Section 3.1 (e.g., all `DoS`-family and `Heartbleed` labels occur only in the Wednesday file; `PortScan` only in the Friday-Afternoon-PortScan file), meaning **day-of-capture and attack label are almost perfectly correlated** in this dataset — a structural property with direct implications for any evaluation design (see Section 10).

---

## 9. Dataset Limitations

The following limitations are based strictly on what is present or absent in the provided files:

1. **No raw packet data.** The archive contains only pre-computed flow-level statistical features (CICFlowMeter output), not the underlying PCAP files. Any information not captured by these 78 features (e.g., payload content, protocol-specific fields beyond what CICFlowMeter derives) is unavailable.
2. **No IP addresses, flow IDs, source ports, or timestamps.** Only `Destination Port` remains among the typical CICIDS2017 flow-identifier fields. This prevents any host-level, IP-based, or time-of-day analysis directly from these files.
3. **No embedded data dictionary or units specification.** Column meanings are inferred from header names only; exact units (e.g., microseconds vs. milliseconds for duration/IAT fields) and precise computation formulas are not stated in the files and cannot be verified from the data alone.
4. **Severe class imbalance**, both at the binary (80.3% / 19.7%) and multi-class level (three classes with fewer than 40 total samples out of 2.83 million rows), as quantified in Section 3.
5. **Data-quality anomalies** requiring resolution before use: `Flow Bytes/s` / `Flow Packets/s` missing and infinite values, large-magnitude negative values in header-length/segment-size fields, and sentinel `-1` values in window-size fields (Sections 4 and 6).
6. **Duplicate and near-duplicate features** (Section 5) that carry redundant information relative to other columns present in the same file.
7. **Exact duplicate rows**, both within individual daily files (9.06% of rows overall) and across different daily files (an additional ~1.83% of rows are duplicates of rows in a different day's file).
8. **Encoding corruption** in three label strings (Section 3.4), requiring byte-level awareness rather than plain string matching.
9. **Strong confounding between capture day/session and attack label.** Because each attack type is essentially confined to one file/session, any feature that correlates with "time of capture" (e.g., ambient background traffic patterns specific to that day) is also perfectly confounded with the attack label for that session.
10. **No stated ground-truth validation process** is included in the files; label correctness (e.g., precise start/end boundaries of an attack within a session) cannot be independently verified from the CSVs alone.

---

## 10. Preprocessing Requirements (Descriptive, Not Prescriptive)

The following are data-quality conditions that any downstream use of this dataset would need to address; no specific method, library, or algorithm is recommended here, consistent with the scope of this document.

- **Column-name normalization** is required due to inconsistent leading whitespace in headers (Section 1) and the literal duplicate column name `Fwd Header Length` (Section 5.1), which must be disambiguated before column-wise access.
- **Missing-value handling** is required for the 1,358 `NaN` cells confined to `Flow Bytes/s`.
- **Infinite-value handling** is required for the 1,509 and 2,867 `inf`/`-inf` cells in `Flow Bytes/s` and `Flow Packets/s` respectively; these will not be caught by a `NaN`-only check.
- **Out-of-range/negative-value handling** is required for the anomalous large-magnitude negative values identified in `Fwd Header Length`, `Bwd Header Length`, and `min_seg_size_forward` (Section 6.1).
- **Sentinel-value awareness** is required for the `-1` placeholder values in `Init_Win_bytes_forward`/`Init_Win_bytes_backward`, present in 35–51% of rows, which likely do not represent literal negative window sizes.
- **Duplicate-row resolution** is required given that 9.06% of rows are exact within-file duplicates and an additional ~1.83% are exact cross-file duplicates.
- **Redundant-feature awareness** is required given the exact/near-exact duplicate feature pairs identified in Section 5.2, and the eight effectively constant columns identified in Section 5.3.
- **Label-string normalization** is required for the three encoding-corrupted `Web Attack` labels (Section 3.4) before any exact string matching, filtering, or merging by label.
- **Class-imbalance awareness** is required given the extreme skew documented in Section 3.3, particularly for the three classes with fewer than 40 total samples.
- **File-concatenation care** is required if combining files: because headers are identical but each file corresponds to a specific day/scenario, combining files conflates "day" with "attack scenario" (Section 9, item 9), which has implications for any evaluation split that partitions data by file/day.

---

## 11. Threats to Validity

These are properties of the dataset itself that a research paper using it should account for when interpreting results or designing evaluation protocols, stated purely as observations about the data (no evaluation design is proposed here):

- **Label–session confounding:** Because each attack family is captured in a specific, mostly non-overlapping file/session (Section 8), any variable that correlates with capture session (e.g., background network conditions, host set active that day) is confounded with the attack label. This is an intrinsic property of the data-collection design reflected in the files, not an artifact of this analysis.
- **Duplicate rows across the dataset** (Section 5.4) mean that naively splitting the raw rows into disjoint subsets does not guarantee non-overlapping underlying flow records, since ~10.9% of all rows (within- and cross-file combined) are exact duplicates of another row.
- **Extreme class imbalance** (Section 3.3) means that classes such as `Heartbleed` (11 rows total) and `Web Attack – Sql Injection` (21 rows total) provide very limited statistical support for any conclusion drawn about those specific classes.
- **Anomalous/overflowed feature values** (Section 6.1) in a small number of rows (tens of rows per affected column) could disproportionately affect statistics such as means and standard deviations, as evidenced by the very large standard deviations reported in Section 7 relative to the typical (median) values seen in Section 7.1.
- **Absence of ground-truth documentation** in the files (Section 9, item 10) means label correctness and precise attack timing boundaries rely entirely on external documentation not included in this archive.
- **No IP/timestamp fields** (Section 6.7, Section 9) preclude verifying whether flows attributed to "benign" and "attack" labels in the same file might share source/destination hosts, which could matter for interpreting any host-level generalization.

---

## 12. Summary of Key Observations

- The archive contains **8 CSV files, 2,830,743 total rows, 79 identical columns each** (78 numeric features + 1 `Label` column), with no packet-level, IP-level, or timestamp data included.
- The dataset is **severely imbalanced**: 80.30% benign vs. 19.70% attack across 14 attack sub-types, with three sub-types (`Heartbleed`, `Web Attack – Sql Injection`, `Infiltration`) represented by fewer than 40 rows each out of 2.83 million.
- **Missing and infinite values are narrowly confined** to two rate-derived columns (`Flow Bytes/s`, `Flow Packets/s`), affecting under 0.05% and 0.1% of rows respectively, and stem from zero-duration/zero-byte flows.
- **At least one exact duplicate column** (`Fwd Header Length`, duplicated under the same name) and **six additional feature pairs with ≥99.99% row-wise equality** were identified, along with **eight columns that are constant (zero) across the entire dataset**.
- **Exact duplicate rows** account for 9.06% of the dataset within individual files, plus an additional ~1.83% of rows that are exact duplicates of rows in a *different* daily file.
- **Anomalous large-magnitude negative values** (consistent with integer overflow) were found in `Fwd Header Length`, `Bwd Header Length`, and `min_seg_size_forward`, and a **`-1` sentinel value** occupies 35–51% of the two initial-TCP-window-size columns.
- **Three label values contain corrupted (replacement-character) text** in the raw file bytes, and **column headers have inconsistent leading whitespace**.
- **Attack type and capture day/session are almost perfectly confounded**, since each attack family is concentrated in a specific file.
- All numeric features exhibit **strong right-skew and heavy tails**, with standard deviations exceeding means by large margins and multi-order-of-magnitude gaps between median and 99th-percentile values in the sampled distributions.

## 13. Explicit Assumptions and Unverifiable Items

The following items could not be confirmed directly from the dataset and are stated here explicitly rather than assumed:

- The **exact units** of duration/IAT-related features (e.g., microseconds vs. another unit) are not stated in the files and are not assumed in this report.
- The **precise formula** underlying each feature (e.g., exact definition of "subflow") is not included in the archive; feature relationships in Section 5 are reported strictly as empirical row-wise equalities observed in the data, not as claims about the tool's specification.
- The **intended meaning of the `-1` values** in `Init_Win_bytes_forward`/`Init_Win_bytes_backward` is inferred as a likely sentinel/placeholder based on its prevalence and the non-negative nature of window sizes, but this is not confirmed by any in-file documentation.
- The **root cause** of the large-magnitude negative values in header-length/segment-size columns (Section 6.1) is plausibly integer overflow but is not confirmed by any in-file documentation.
- The **mapping of each file to a specific weekday/attack scenario** is taken directly from the file names as provided; no independent metadata field inside the CSVs confirms this mapping.
- Quantile estimates in Section 7.1 are based on a **5.65% stratified random sample** or the dataset, not the full population, and are explicitly reported as approximations.

---

## Appendix A: Reproducibility Details

This appendix records the computational method used to produce the figures in this report, so that the analysis can be independently re-run against the same archive.

- **Environment:** Python 3, pandas 3.0.2, NumPy 2.4.4.
- **Processing strategy:** Each of the 8 CSV files was loaded and processed **one at a time** (not concatenated into a single in-memory table), with per-file results aggregated afterward. This was a computational-resource choice given the environment's available memory, not a property of the dataset.
- **Column-name handling:** Column names were stripped of leading/trailing whitespace (`str.strip()`) immediately after loading each file, per the header inconsistency noted in Section 1.
- **Missing/infinite-value detection:** `pandas.isna()` was used for missing values; `numpy.isinf()` was used for infinite values on numeric columns after replacing `±inf` with `NaN` where a finite-only aggregate (mean/std/min/max) was being computed, so that `inf` values did not distort those aggregates.
- **Global mean/standard deviation:** Computed via streaming accumulation (running count, sum, and sum-of-squares per column across files), then combined at the end, rather than by holding all rows in memory simultaneously.
- **Duplicate-row detection:** Full-row hashing via `pandas.util.hash_pandas_object` (64-bit hash, all 79 columns including `Label`) was used to identify duplicates both within each file (`DataFrame.duplicated()`, exact) and across the combined dataset (global hash-value counting). A 64-bit hash space with ~2.83 million rows carries a theoretical hash-collision probability on the order of 10⁻⁷ by the birthday bound, which is not expected to materially affect the reported duplicate percentages but is not strictly zero.
- **Quantile estimation (Section 7.1):** A stratified random sample of 20,000 rows per file (160,000 rows total, ~5.65% of the dataset) was drawn using NumPy's `default_rng` with a fixed seed (42), without replacement, independently per file. Percentiles were computed via `numpy.percentile` on the pooled sample. These are sample-based estimates, not exact population quantiles, and no confidence interval is reported around them.
- **Anomaly-by-label cross-tabulation (Section 6.4):** Each of the four anomaly conditions (missing `Flow Bytes/s`, infinite rate values, negative values in the columns listed in Section 6.1, and `-1` in either window-size column) was evaluated as a per-row boolean mask, then cross-tabulated against that row's `Label` value, accumulated per file and summed globally.
- **Power-of-two proximity check (Section 6.1):** The absolute value of each column's observed minimum was compared against 2ⁿ for integer n in [20, 40), reporting the closest boundary and its relative deviation.
- **What was not re-verified:** The archive's integrity against any external reference checksum (none was available), and correlation-based (as opposed to exact-equality-based) redundancy between near-duplicate feature pairs, were not computed for this revision.

---

*This document is a structural and statistical characterization of the dataset as provided and does not include or imply any modeling methodology, feature-selection recommendation, or algorithmic guidance.*
