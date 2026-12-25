# Version 2

Version 1 (Stages A to E, in `../scripts` and `../data`) is frozen. All newer work is here.

## Folders

| Folder | Contents |
|---|---|
| `configs/` | All settings: datasets, splits, features, experiments, costs |
| `data/` | Downloads and rebuilt files, about 27 GB, not in Git |
| `src/` | Code, one folder per topic. `src/checks` measures four numbers for the documents |
| `tests/` | Automatic checks of the code |
| `results/` | Saved numbers and logs, one folder per phase, and `checks/` for the documents |
| `reports/` | What each phase planned (`_Design`) and found (`_Report`). Phase 2 has one file, `Phase2_Data_Audit`. Phase 3 has no design file. Phases 0 and 1 are explained in [Documents/Version_2](../../Documents/Version_2/Phase_0.md) |

## Dataset codes

| Code | Meaning | Original download |
|---|---|---|
| O17 | Original CICIDS2017, no IP addresses (used in version 1) | `../data/raw/` |
| O17L | The same flows with IP addresses and times (O17-L in the text) | `data/raw/017/` |
| W17 | Repaired CICIDS2017, WTMC 2021 release | `data/raw/W17/` |
| R17 | Repaired CICIDS2017, CNS 2022 release, our main data | `data/raw/R17/` |
| R18 | Repaired CSE-CIC-IDS2018, the second network | `data/raw/R18/` |

The folder `017` starts with a zero. Do not rename it: `configs/datasets.json` points to it. Sources, sizes and checksums are in the same file.

## Inside `data/`

| Folder | Contents | Can it be rebuilt? |
|---|---|---|
| `raw/` | Original zip files | Only by downloading again |
| `interim/` | The same tables as Parquet | Yes, from `raw/` |
| `splits/` | Which flow is in which part | Yes |
| `matrix/` | Feature tables ready for the models | Yes |
| `pred/` | Saved Phase 5 predictions | Yes, but only by training again |
| `nids/` | Trained Phase 8 models, replay files and alert databases | The models yes. The replay files only by opening the test part again |

## Order of the scripts

Each file starts with a short note on what it does and how to run it.

| Phase | Folder | Order |
|---|---|---|
| 2 Data audit | `src/ingest` | `build_parquet`, `audit`, `audit_checks`, `compare_o17`, `flow_structure`, `shared_groups` |
| 3 Splits | `src/splits` | `build_index`, `make_splits`, then the `check_` scripts |
| 4 Feature selection | `src/selection` | `run_all.sh`, `run_scores.sh`, `score_boost`, `analyse` (first, `lib.build_matrix` makes the feature tables) |
| 5 Main experiment | `src/experiments` | `tune pilot`, `tune tune`, `freeze`, `final`, `analyse5`; `reproduce` refits saved cells as a check |
| 6 Second network | `src/transfer` | `build18`, `index18`, `pool`, `run6 tune`, `run6 freeze`, `run6 final`, `analyse6` |
| 6B Adapting | `src/transfer` | `run6b`, `choose6b`, `final6b freeze`, `final6b final`, `analyse6b` |
| 7 Cost of mistakes | `src/severity` | `analyse7` |
| 8 Working system | `src/nids` | `build_model`, `drift`, `export_site` (results, rehearse, freeze, open), `rules`, `package_site`, `replay soak`, `acceptance`. `server` runs the website on this PC; its files are in `../../Showcase` |

Every opening of a test part is written to `test_openings.log` in the results folder of that phase. Finished results are frozen.

**Please do not run these again:** `final`, `reproduce`, `run6.py final`, `final6b.py final`, `rules.py`, `export_site.py open` and `package_site.py weights`. They read test data. Scripts called `analyse` read saved results, but they overwrite the result file.

## Tests

From this folder:

```
../.venv/Scripts/python.exe -m unittest discover -s tests
```
