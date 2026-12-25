# Presentation

Open `NIDS_From_Zero_to_Whole.html` in a browser. It is one file and works offline.

The slides cover the project up to Phase 7, as of 25 December 2026. Phase 8 was finished later; see [its report](../NIDS_Project/v2/reports/Phase8_System_Report.md).

The parts are in `src/`:

| File | Purpose |
|---|---|
| `ch00.html` to `ch10.html` | Slides and explanations, one file per chapter |
| `charts.js`, `app.js`, `style.css`, `glossary.json` | Charts, navigation, look, word list |
| `data.py` | Reads the numbers for the charts from the saved results |
| `build.py` | Puts everything into the one HTML file |
| `check_numbers.py` | Compares the numbers on the slides with the saved results |
| `side_checks.py`, `side_*.json` | Extra checks made for the slides, and their results |

After a change, run from `src/`:

```
../../NIDS_Project/.venv/Scripts/python.exe build.py
../../NIDS_Project/.venv/Scripts/python.exe check_numbers.py
```
