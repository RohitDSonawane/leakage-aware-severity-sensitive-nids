# Building and publishing

## Running it on this PC

**The website, without any dataset.** From the project folder:

```
NIDS_Project/.venv/Scripts/python.exe -m http.server 8017 --bind 127.0.0.1 --directory Showcase/site
```

Then open `http://127.0.0.1:8017`. Ctrl+C stops it.

**With real retraining.** This needs the prepared version 2 data. Without it, the server does not start. From `NIDS_Project/v2/src/nids`:

```
../../../.venv/Scripts/python.exe server.py
```

Then open the same address.

## Publishing

`Showcase/site/` is a plain folder. It needs no server program, database or key.

| Host | How | Note |
|---|---|---|
| GitHub Pages | A workflow publishes `Showcase/site/` | Already pushed. Start it by hand: Actions, Publish showcase, Run workflow |
| Netlify | Drag the folder onto their page | Needs an account; nothing else to push |
| Vercel, Cloudflare Pages | Connect the repository | Also need a push |

**Before anything goes public:**
- [ ] You have looked at the final page and said yes.
- [ ] The team agrees with the page. It shows no personal names.
- [ ] A contact address is chosen, or the page stays without one.
- [x] The reports linked from the research page are on GitHub. Done: phases 2 to 8 are.
- [ ] The datasets are credited, with links and the requested citations.
- [ ] The terms of the repaired releases are not stated. Ask their authors before publishing the website.
- [ ] No personal path, email or key is in the folder.

**Terms of the original datasets**, checked on their official pages on 25 December 2026:
- [CSE-CIC-IDS2018](https://registry.opendata.aws/cse-cic-ids2018/) may be redistributed in any form, with a citation and a link to its AWS page.
- The [CICIDS2017](https://www.unb.ca/cic/datasets/ids-2017.html) page says the data is publicly available for researchers and asks for a citation.

Nothing is pushed or published without your explicit yes.
