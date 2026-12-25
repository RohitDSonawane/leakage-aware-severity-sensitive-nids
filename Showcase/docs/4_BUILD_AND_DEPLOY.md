# Building and publishing

## Who builds what

Several agents work at the same time. Each one owns its own files, so they cannot overwrite each other.

| Worker | Owns | Checked by |
|---|---|---|
| **Engine** | `v2/src/nids/`, `v2/configs/nids.json`, `v2/tests/test_nids.py`, `v2/results/phase8/`, `site/data/` | Acceptance tests 1, 3, 5, 6, 7 |
| **Browser engine** | `site/js/engine/`, `Showcase/tests/` | Acceptance tests 2 and 4 |
| **Website** | `site/index.html`, `site/research.html`, `site/css/`, `site/js/ui/`, `site/fonts/` | Acceptance tests 9 and 10 |
| **Fact checker** | Nothing; reads only | Acceptance test 8 |
| **First-time visitor** | Nothing; uses the site only | The goals in [1_EXPERIENCE.md](1_EXPERIENCE.md) |

Only the engine worker runs heavy Python jobs, because this PC has little free memory. The lead reviews every result before it is accepted.

## Order

1. Engine: models that reproduce the saved results, then `results.json`.
2. At the same time: browser engine, and the page design.
3. Engine is frozen. The test part is opened once, and the website sample is written.
4. The page is connected to the real data.
5. Fact checker and first-time visitor go through it. Problems are fixed.
6. Full tests, then the Phase 8 report.

## Running it on this PC

These commands will work once the build is finished. Start from `NIDS_Project/v2/src/nids`:

```
../../../.venv/Scripts/python.exe server.py
```

Then open `http://127.0.0.1:8017`.

## Publishing

`Showcase/site/` is a plain folder. It needs no server program, database or key.

| Host | How | Note |
|---|---|---|
| GitHub Pages | A workflow publishes `Showcase/site/` | The project is already on GitHub; needs a push |
| Netlify | Drag the folder onto their page | Needs an account; nothing else to push |
| Vercel, Cloudflare Pages | Connect the repository | Also need a push |

**Before anything goes public:**
- [ ] You have looked at the final page and said yes.
- [ ] The team agrees with the page. It shows no personal names.
- [ ] A contact address is chosen, or the page stays without one.
- [ ] The reports linked from the research page are on GitHub (phases 2 to 7 are).
- [ ] The datasets are credited, with links and the requested citations.
- [ ] The terms of the repaired datasets allow publishing a small sample. Not confirmed yet.
- [ ] No personal path, email or key is in the folder.

Nothing is pushed or published without your explicit yes.
