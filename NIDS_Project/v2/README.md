# Version 2

Version 1 (Stages A to E, in `../scripts` and `../data`) is frozen. All newer work is here.

## Folders

| Folder | Contents |
|---|---|
| `configs/` | All settings: datasets, splits, features, experiments, costs |
| `data/` | Downloads and rebuilt files, about 27 GB, not in Git |
| `src/` | Code, one folder per topic |
| `tests/` | Automatic checks of the code |
| `results/` | Saved numbers and logs, one folder per phase |
| `reports/` | What each phase planned (`_Design`) and found (`_Report`) |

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

## Order of the scripts

Each file starts with a short note on what it does and how to run it.

| Phase | Folder | Order |
|---|---|---|
| 2 Data audit | `src/ingest` | `build_parquet`, `audit`, `audit_checks`, `compare_o17`, `flow_structure` |
| 3 Splits | `src/splits` | `build_index`, `make_splits`, then the `check_` scripts |
| 4 Feature selection | `src/selection` | `run_all.sh`, `run_scores.sh`, `score_boost`, `analyse` |
| 5 Main experiment | `src/experiments` | `tune`, `freeze`, `final`, `analyse5` |
| 6 Second network | `src/transfer` | `build18`, `index18`, `pool`, `run6`, `analyse6` |
| 6B Adapting | `src/transfer` | `run6b`, `choose6b`, `final6b`, `analyse6b` |
| 7 Cost of mistakes | `src/severity` | `analyse7` |
| 8 Working system | `src/nids` | `build_model`, `export_site`, `package_site`, `server`; the website is in `../../Showcase` |

Every opening of a test part is written to `test_openings.log` in the results folder of that phase. Finished results are frozen; please do not run `final` or `final6b` again just to look around.

## Tests

From this folder:

```
../.venv/Scripts/python.exe -m unittest discover -s tests
```
