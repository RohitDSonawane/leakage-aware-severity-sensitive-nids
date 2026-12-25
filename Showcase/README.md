# Showcase

A website that shows the project working, failing on a new network, and recovering. It is built and tested, but not published yet.

| Folder | Contents |
|---|---|
| `site/` | The website. Plain files, ready to publish |
| `docs/` | Experience, architecture, data format, publishing, design |
| `tests/` | Tests of the browser engine |

**See it:** from the project folder, run this command and open `http://127.0.0.1:8017`. It needs no dataset. Ctrl+C stops it.

```
NIDS_Project/.venv/Scripts/python.exe -m http.server 8017 --bind 127.0.0.1 --directory Showcase/site
```

**Real retraining:** from `NIDS_Project/v2/src/nids`, run `../../../.venv/Scripts/python.exe server.py` and open the same address. This needs the prepared version 2 data. Without it, the server does not start.

Opening `index.html` by double-click does not work, because browsers block data files that way.

**Test it:** `node --test Showcase/tests/` from the project folder.

The files in `site/data/` are written by `NIDS_Project/v2/src/nids/`. Do not edit them by hand.
