# Survey reproduction files (IJSSE submission 47405)

These files reproduce the dataset numbers used in the survey "A Survey of Data Quality, Feature Selection, Class Imbalance, and Evaluation Robustness in Network Intrusion Detection".

| File | What it reproduces |
|---|---|
| `../../scripts/paper_duplicate_audit.py` | Repeated rows, label conflicts, non-finite cells and Table 4 (Section 6.1) |
| `paper_duplicate_audit.json` | Output of the audit, including the SHA-256 checksum of each input file |
| `../../scripts/paper_cost_sweep.py` | Worked cost example, break-even prior (Eq. 5) and the 729-point sweep (Section 7.2, Figure 1) |
| `paper_cost_sweep.json` | Summary of the sweep; the full grid is written to `paper_cost_sweep.csv` when the script runs |

Input: the eight CICIDS2017 MachineLearningCSV files (`*.pcap_ISCX.csv`). Their SHA-256 checksums are listed in `paper_duplicate_audit.json` and in `../reports/A1_dataset_inspection_report.md`. These checksums are identical to those of the eight CSV files inside `MachineLearningCSV.zip` from the original release (https://www.unb.ca/cic/datasets/ids-2017.html; zip SHA-256 `c3f26274b36c837ccf28ffd2dbf4582941c30b3ee70a635c6e5b2f87c4727928`, checked 10 December 2026), so results from the Kaggle mirror and from the official download are the same.

```
python NIDS_Project/scripts/paper_duplicate_audit.py <folder with the 8 CSV files> NIDS_Project/data/paper/paper_duplicate_audit.json
python NIDS_Project/scripts/paper_cost_sweep.py NIDS_Project/data/paper
```

Expected results: 2,830,743 rows; 308,381 repeated (10.89%), 256,479 within one file; 309,079 with the label ignored; 698 feature vectors with more than one label (7,020 rows); 1,358 NaN and 4,376 infinite cells in 2,867 rows; 596,780 repeated with Destination Port excluded. Cost sweep: M_B cheaper in 61.3% of 729 points (50.2%, 61.3%, 72.4% by infiltration severity); break-even infiltration prior 5.8e-7 at a probe prior of 1e-4.
