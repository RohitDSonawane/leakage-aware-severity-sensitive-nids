# Showcase

A public website that shows the project working, failing on a new network, and recovering.

| Folder | Contents |
|---|---|
| `site/` | The website. Plain files, ready to publish |
| `docs/` | Experience, architecture, data format, publishing, design |
| `tests/` | Tests of the browser engine |

**See it:** from `NIDS_Project/v2/src/nids`, run `../../../.venv/Scripts/python.exe server.py` and open `http://127.0.0.1:8017`. Opening `index.html` by double-click does not work, because browsers block data files that way.

**Test it:** `node --test Showcase/tests/` from the project folder.

The files in `site/data/` are written by `NIDS_Project/v2/src/nids/`. Do not edit them by hand.
