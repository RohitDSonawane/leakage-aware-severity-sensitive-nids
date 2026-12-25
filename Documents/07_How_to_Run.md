# How to run it

[← Limits and open work](06_Limits_and_Open_Work.md) · [All documents](README.md) · Next: [Glossary](08_Glossary.md)

**You can look at the website without any data. Repeating the experiments needs large downloads, and some scripts must not be run again.** Please read [What must not be run again](#what-must-not-be-run-again) first.

The commands are for Windows PowerShell. On Linux or macOS, write `.venv/bin/python` instead of `.venv/Scripts/python.exe`.

## 1. Set up

You need **Python 3.12** and, only for the browser tests, **Node 22 or newer**. From the main folder of the project:

```powershell
python -m venv NIDS_Project/.venv
```

```powershell
NIDS_Project/.venv/Scripts/python.exe -m pip install -r requirements.txt
```

The environment must be in `NIDS_Project`, because the version 2 scripts look for it there.

**Exact versions matter.** `requirements.txt` gives the lowest versions. The saved results were made with these:

| Package | Version | Package | Version |
|---|---|---|---|
| numpy | 2.5.2 | scipy | 1.18.1 |
| pandas | 3.0.5 | pyarrow | 25.0.1 |
| scikit-learn | 1.9.0 | fastapi, uvicorn | 0.168.4, 0.58.0 |

We used one laptop with an AMD Ryzen 5 7535HS and about 15 GB of memory.

## 2. See the detector

From the main folder:

```powershell
NIDS_Project/.venv/Scripts/python.exe -m http.server 8017 --bind 127.0.0.1 --directory Showcase/site
```

Then open `http://127.0.0.1:8017`. Only your own PC can reach this address. Ctrl+C stops it.

- Opening `index.html` with a double-click does not work, because browsers block data files that way.
- This needs no dataset. The demo runs from the files in the repository.
- **Real retraining** needs our own server and the prepared data of version 2. Without that data, the server does not start. Run it from `NIDS_Project/v2/src/nids`:

```powershell
../../../.venv/Scripts/python.exe server.py
```

## 3. Run the tests

| What | Command | Run it from | Needs data? |
|---|---|---|---|
| Browser engine | `node --test Showcase/tests/` | Main folder | No |
| Python code | `../.venv/Scripts/python.exe -m unittest discover -s tests` | `NIDS_Project/v2` | **Yes.** Without the prepared data, only `test_ingest`, `test_splits` and `test_stats` pass. The other six files give errors |

## 4. Get the data

About 27 GB for version 2. The [data guide](02_Data_Guide.md#where-the-data-comes-from) has the links, and [datasets.json](../NIDS_Project/v2/configs/datasets.json) has the sizes and checksums.

| Data | Put it in |
|---|---|
| Eight CICIDS2017 CSV files (O17) | `NIDS_Project/data/raw/` |
| O17L, W17, R17, R18 | `NIDS_Project/v2/data/raw/`, in the folders `017`, `W17`, `R17`, `R18` |

The folder is called `017` with a **zero**. The settings point to this name, so do not rename it.

## 5. Order of the scripts

Each script starts with a short note on how to use it.

**Version 1**, in [scripts](../NIDS_Project/scripts): `stage_a1` to `stage_e5`, in the order of their names.

**Version 2**, in [v2/src](../NIDS_Project/v2/src). Scripts marked ⛔ are explained in the next section.

| Phase | Folder | Order |
|---|---|---|
| 2 | `ingest` | `build_parquet`, `audit`, `audit_checks`, `compare_o17`, `flow_structure`, `shared_groups` |
| 3 | `splits` | `build_index`, `make_splits`, then the four `check_` scripts |
| 4 | `selection` | Build the tables with `build_matrix` in `lib.py`, then `run_all.sh`, `run_scores.sh`, `score_boost`, `analyse` |
| 5 | `experiments` | `tune pilot`, `tune tune`, `freeze`, `final` ⛔, `analyse5`, `reproduce` ⛔ |
| 6 | `transfer` | `build18`, `index18`, `pool`, `run6 tune`, `run6 freeze`, `run6 final` ⛔, `analyse6` |
| 6B | `transfer` | `run6b B`, `run6b C`, `run6b A`, `choose6b`, `final6b freeze`, `final6b final` ⛔, `analyse6b` |
| 7 | `severity` | `analyse7` |
| 8 | `nids` | `build_model`, `drift`, `export_site results`, `export_site rehearse`, `export_site freeze`, `export_site open` ⛔, `rules` ⛔, `package_site weights` ⛔, `package_site pack`, `replay soak`, `acceptance` |

The longest step was the genetic search of version 1, planned at about 27 hours.

## What must not be run again

A test part is like a sealed exam. If it is opened again and again, and something is changed each time, the score loses its meaning. We opened ours as rarely as possible and wrote each opening into a log.

**Do not run these on the saved results.** They open test data:

| Script | Phase |
|---|---|
| `stage_d5_test_evaluation.py` | Version 1, Stage D |
| `final.py`, `reproduce.py` | 5 |
| `run6.py final` | 6 |
| `final6b.py final` | 6B |
| `export_site.py open`, `package_site.py weights`, `rules.py` | 8 |

**Take care with these.** They do not train a model, but they write over saved result files: `analyse.py`, `analyse5.py`, `analyse6.py`, `analyse6b.py`, `analyse7.py`.

**Do not change these files.** Their checksums are part of the record, and even a corrected spelling mistake breaks the match:

- `Phase6_Design.md`, `Phase6B_Design.md` and `Phase7_Design.md` in [reports](../NIDS_Project/v2/reports)
- Reports E1 to E4 of version 1

To repeat everything yourself, use a **separate copy** of the project. There you can run every script.

## 6. The slides

Open [NIDS_From_Zero_to_Whole.html](../Presentation/NIDS_From_Zero_to_Whole.html) in a browser. It is one file and works offline. The [presentation README](../Presentation/README.md) explains how to build it again.
