# Architecture

## 1. The main decision: the detector runs in the browser

| Option | For | Against |
|---|---|---|
| Python server scores the flows | Simple to write | Needs paid or sleeping hosting; can crash during a demo; slow for distant visitors |
| Page plays back saved answers | Easiest | Not a real demo |
| **The trained model runs in the browser** | Real detection, free static hosting, works offline, unlimited visitors | The model must be translated exactly |

**We choose the third.** A trial on 25 December 2026 compared the browser version with Python on 43,000 validation flows:

| Check | Result |
|---|---|
| Flows given a different answer | **0 of 43,000** |
| Largest difference in any probability | 0.0000000000000002 (rounding) |
| Speed on this PC | About 48,000 flows per second |
| Download size of the model | 0.17 MB compressed |
| Download size of the traffic | About 1.5 MB (2017) and 2.5 MB (2018) |

This was an early trial; its output was not saved. The official check is acceptance test 2.

## 2. The whole system

```
 RESEARCH (exists, frozen)          ENGINE (Python, on our PC)            WEBSITE (HTML, CSS, JavaScript)
┌──────────────────────┐   ┌────────────────────────────────┐   ┌─────────────────────────────┐
│ Repaired 2017 + 2018 │──►│ build_model   train and check  │   │ model.js     decision trees │
│ Splits and settings  │   │ detector      two answers      │   │ player.js    plays flows    │
│ Saved results        │   │ rules, group, store, drift     │   │ grouping.js  ranked alerts  │
└──────────────────────┘   │ setup_site    adapt to network │   │ story and demo pages        │
                           │ replay        full test runs   │   └──────────────▲──────────────┘
                           │ export_site ───────────────────┼── data files ────┘
                           │ server        optional, local  │
                           └────────────────────────────────┘
```

There are two ways to run it:

| | Public website | Lab mode on our PC |
|---|---|---|
| Needs | Any static host | Python, FastAPI |
| Traffic | A sample of the test part | The complete test part |
| Detection | In the browser | In Python |
| Set-up for a new network | Models trained beforehand | **Retrains for real**, about 2 minutes (106 seconds measured with 200 labels) |
| Counting rules, network check | Results shown | Running |
| Audience | Everyone | Viva, technical interview |

Both use the same page. When the page finds the local server, it offers the extra functions.

## 3. Python engine: `NIDS_Project/v2/src/nids/`

| File | Job |
|---|---|
| `build_model.py` | Trains the three models of split 0 and proves they match the saved Phase 6 and 6B results |
| `check_input.py` | Checks columns, types and values. Bad rows are counted and set aside |
| `detector.py` | Attack or not, then the probable family, or "type unsure" |
| `rules.py` | More than 20 ports, or more than 20 logins, per minute for one source and target |
| `group.py` | Joins alarms with the same source, target and family, at most 60 seconds apart |
| `store.py` | Saves alerts in SQLite |
| `drift.py` | Warns when traffic no longer looks like the training traffic |
| `setup_site.py` | Groups local flows, takes labels, retrains, sets the alarm level |
| `replay.py` | Sends flows in the order they ended, at a chosen speed |
| `export_site.py` | Writes the website's data files |
| `package_site.py` | Compresses the website's files and corrects the 2018 weights |
| `acceptance.py` | Collects the results of tests 1, 3, 5, 6 and 7 |
| `server.py` | Local FastAPI server, reachable only from this PC |

## 4. Website: `Showcase/site/`

Plain HTML, CSS and JavaScript modules. No framework and no build step, so the folder can be uploaded as it is.

```
Showcase/
├── docs/            these files
├── site/            everything that is deployed
│   ├── index.html    the demo
│   ├── research.html how we got here
│   ├── css/
│   ├── fonts/
│   ├── js/engine/   model, reel, detector, grouping, player, whatif
│   ├── js/ui/       both pages: main.js starts the demo, research.js the research page
│   └── data/        written by export_site.py and package_site.py
└── tests/           browser-engine tests, run with Node
```

## 5. The flow of one decision

1. A flow ends. Its 78 measurements are complete.
2. 900 small decision trees vote. The votes become nine probabilities.
3. **Attack or not:** at the standard alarm level, the most probable family decides. At a stricter or looser setting, the attack probability is compared with the alarm level.
4. **Which attack:** the most probable attack family. If it holds under 80% of the attack probability, the page says "type unsure".
5. Alarms are joined into alert entries and ranked: seriousness first, then attack probability, then size.

IP addresses are used for grouping and display only. The model never sees them.

## 6. Data and honesty rules

| Data part | Used for |
|---|---|
| Training part | Training the models, picking flows to label |
| Validation part | Alarm levels, development, bug fixing |
| Test part | The replay shown to visitors. Opened once, after the engine is frozen, and logged |

- **The website sample.** The full test parts hold 420,412 and 592,185 flows, too many to download. We take a random sample per day and family, and keep every flow of rare families. Each flow carries a weight, so totals still estimate the full test part.
- The numbers beside the demo come from the full test part, not from the sample.
- Public IP addresses are replaced by names such as "outside host 12".
- The price bands for brute force, Bot and Heartbleed are still provisional. They affect only the order of alerts.

## 7. Safety

- The website has no login, form, cookie, tracker or outside request.
- Saved Python models can run code when opened, so only files that match our recorded checksum are loaded.
- The local server listens on this PC only.
- The system detects and reports. It never blocks or attacks.

## 8. Acceptance tests

| # | Test | Result |
|---|---|---|
| 1 | The three models reproduce the saved Phase 6 and 6B confusion matrices exactly | Passed |
| 2 | Browser and Python give the same answer for every flow on the website | Passed |
| 3 | Live and batch scoring in Python are identical | Passed |
| 4 | Browser and Python produce the same alert entries | Passed |
| 5 | A 30-minute replay loses no flow; the busiest 10 seconds (8,522 flows between full clock marks, 8,541 when the window may start at any moment) keep up | **Failed on delay:** 1.31 s against a limit of 1 s in the busiest 10 seconds, and up to 6.0 s during the 30 minutes. No flow was lost |
| 6 | Damaged input, a wrong checksum and a wrong flow tool are handled or refused | Passed |
| 7 | All 45 earlier tests pass and earlier frozen files are unchanged | All 45 tests passed. One of 106 frozen files, `analyse6b.py`, had changed, so the saved result is "not passed". The change was known and is explained in the Phase 6B report |
| 8 | Every number on the page matches a saved result | Passed after corrections |
| 9 | The site works offline, on a phone, by keyboard and with reduced motion | Passed in one desktop browser, with phone size simulated |
| 10 | No request leaves the site | Passed |

Failures are reported, not hidden. Details: [Phase 8 report](../../NIDS_Project/v2/reports/Phase8_System_Report.md).
