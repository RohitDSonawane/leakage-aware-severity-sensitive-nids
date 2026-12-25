# Phase 8: the working system

25 December 2026. Rules are in the [design](Phase8_Design.md). Numbers come from `../results/phase8/`. The website is described in [Showcase/docs](../../../Showcase/docs/2_ARCHITECTURE.md).

## 1. What was built

| Part | Where | What it does |
|---|---|---|
| **Engine** (Python) | `src/nids/` | Checks flows, detects attacks, groups and ranks alerts, adapts to a new network |
| **Browser engine** (JavaScript) | `Showcase/site/js/engine/` | Runs the same trained model in a visitor's browser |
| **Website** | `Showcase/site/` | Live demo and project story |
| **Lab mode** | `src/nids/server.py` | The same page on our PC, with real retraining |

The traffic is recorded and the detection is real. Packet capture (Level 2) and the Docker lab (Level 3) were not built.

## 2. Acceptance tests

| # | Test | Result |
|---|---|---|
| 1 | Models reproduce the saved Phase 6 and 6B results | **Passed.** All four model and network pairs match exactly |
| 2 | Browser and Python agree on every flow of the website | **Passed.** 0 different answers; largest probability difference 0.0000000000000002 |
| 3 | Live and batch scoring are identical | **Passed** on every test flow |
| 4 | Browser and Python give the same alert entries | **Passed** |
| 5 | 30-minute replay; busiest 10 seconds | **Failed on delay.** See below |
| 6 | Damaged input, wrong checksum, wrong flow tool | **Passed** |
| 7 | Earlier tests pass, earlier frozen files unchanged | 45 of 45 pass. One known mismatch, `analyse6b.py`, already explained in the Phase 6B report |
| 8 | Every number on the page matches a saved result | **Passed after corrections.** See below |
| 9 | Works offline, on a phone, by keyboard and with reduced motion | **Passed in one desktop browser**, with phone size simulated. No real phone, Firefox, Safari or screen reader was tried |
| 10 | No request leaves the site | **Passed** |

**Test 8 in detail.** An independent check of about 130 statements found every number read from the results file correct. It also found 7 wrong sentences and several misleading ones, now corrected. One detail is given in words only: how many of the missed XSS flows passed as normal (4).

**Speed of the page.** At 10 Mbps on this PC, playback starts after 1.5 seconds and the first attack appears after 2.4 seconds.

**Test 5 in detail.** No flow was lost: 2,700,000 flows in 30 minutes, then 8,541 flows in 10 seconds. But the longest wait in the 10-second burst was 1.31 seconds, against a limit of 1 second set before the test. Five repeats gave 0.72 to 1.58 seconds. During the 30 minutes, the longest wait was 6.0 seconds. Other programs were running on the PC, but we did not test whether they caused it.

**A known bug.** After its full 30 minutes, the test program itself stopped with an error, because it tried to start one more part with no flows. No flow was affected. The result file was put together from the log and checked against the database. The program was already frozen, so the bug was left in and is listed here.

## 3. The counting rules on 2018 traffic

The limits were fixed beforehand and not changed. All 63 million flows were used, once.

| Rule | Attack minutes caught | Normal minutes flagged |
|---|---|---|
| Many logins | **92 of 92** | 167 of 34,315 |
| Many ports | **39 of 298** | 12 of 22,256,433 |

The login rule is useful. The port rule is weak: most scans here tried 20 ports or fewer per minute against one target.

## 4. The "is this still the same network?" check

- **Normal traffic only:** 0 of 78 features shifted strongly on 2017, and 43 on 2018.
- **Mixed traffic:** 2 and 47.
- **Over time:** 26 of 83 time windows on the *unchanged* 2017 network also gave a warning. None of those windows was nearly free of attacks.

So a warning can mean a new network **or** an attack. It cannot tell which.

## 5. What was opened, and when

The test part was scored once, after the engine was frozen. Later, only its row weights were read again, because the first data format left out part of the weight of 2018 attack flows. Nothing was tuned after opening. Both entries are in `test_openings.log`.

## 6. Limits

- The website plays a sample. Its totals differ slightly from the saved results, by up to 1.5 points of macro-F1. The page shows the saved results.
- The demo uses split 0, the worst of the five on 2018 traffic: 14.8%, against 28.3% for all five together.
- Set-up took 106 seconds on this PC for 200 labels, not the 45 seconds estimated in the design. A person's labelling time is extra and was not measured.
- After 2,000 labels, web attacks are still missed at the normal setting, because none was among the labels.
- The seriousness of brute force, Bot and Heartbleed is provisional.
- Not tested on real packets, on a real network or with real analysts.

## 7. How to repeat

From `src/nids`: `server.py` runs lab mode, `package_site.py check` compares the website files with the originals, and `acceptance.py` lists the test results. Each file starts with a note on how to run it. Please do not run `export_site.py open` again: it opens the test part. Tests: `tests/test_nids.py` here, and `node --test Showcase/tests/` from the project folder.
