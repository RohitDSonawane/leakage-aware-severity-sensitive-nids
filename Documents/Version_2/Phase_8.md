# Phase 8: a detector that runs

[← Phase 7](Phase_7.md) · [All documents](../README.md) · Next: [Problems and fixes](../04_Problems_and_Fixes.md)

## 1. In one minute

We built a working detector from the results of the earlier phases. It plays recorded traffic as if it were live, raises alarms, groups them and can be adapted to a new network. A website runs the same trained model in the visitor's browser. One of our ten tests clearly failed: in the busiest ten seconds, a flow waited 1.31 seconds, and our limit was 1 second. The website is built but not published.

## 2. The question

Can the results of Phases 5 to 7 be turned into a program that works, gives the same answers as the experiments, and is honest about its limits?

## 3. What we did, and why this way

```
recorded flows → input check → detector → grouping → storage → web page
                                  │
                    1. attack or not?   2. probably which kind?
```

| Part | Why it is there |
|---|---|
| Input check | Bad rows are counted and set aside, never silently dropped |
| Two answers per flow | Noticing an attack is easier than naming it (Phase 6B) |
| Grouping | Same source, target and family within 60 seconds become one entry. Without it, one attack fills the screen |
| Two counting rules | More than 20 ports or 20 logins in a minute. Unseen password-guessing tools were often missed in Phase 5 |
| "Same network?" check | Warns if traffic no longer looks like the training traffic |
| Set-up step | The method of Phase 6B: group, label, train again, set the level |

**Why does the model run in the browser?** A public website then needs no server, and visitors see real detection instead of a recording of answers. The full version, with real retraining, runs on our own PC.

**Only round 0 is used.** This is the first of our five test rounds. We fixed it in advance, so that we could not pick the best-looking one. The website says so.

## 4. What we found

**What the demo shows.** Gradient Boosting, macro-F1 over seven families. *One test round (split 0)* and *all five together* are different numbers:

| Scene | One round (split 0) | All five together |
|---|---|---|
| Trained on 2017, tested on 2017 | 98.6% | 98.8% |
| Same model on 2018 traffic | **14.8%** | **28.3%** |
| After 200 labels from 2018 | 78.9% | 78.7% |
| After 2,000 labels | 82.5% | 82.3% |

Round 0 fails harder than the average. Showing only 14.8% would make the recovery look bigger than it is, so the website shows both.

**The ten tests:**

| # | Test | Result |
|---|---|---|
| 1 | The models give the saved results of Phases 6 and 6B | Passed |
| 2, 4 | Browser and Python give the same answers and the same alert entries | Passed |
| 3 | Live and batch scoring are the same | Passed |
| **5** | **30 minutes of traffic, then the busiest 10 seconds** | **Failed on delay** |
| 6 | Damaged input, wrong checksum, wrong flow tool are refused | Passed |
| 7 | Earlier tests still pass, frozen files unchanged | All 45 tests passed. One of 106 frozen files had changed, so the saved result is "not passed". The change is known and explained in [Phase 6B](Phase_6B.md) |
| 8 | Every number on the page matches a saved result | Passed after corrections |
| 9 | Works offline, by keyboard and in phone size | Passed in one desktop browser |
| 10 | The page sends nothing to other sites | Passed |

**The failed test.** No flow was lost: 2,700,000 in 30 minutes, then 8,541 in ten seconds. But the longest wait in the ten seconds was **1.31 seconds**. Five repeats gave 0.72 to 1.58 seconds. In the 30 minutes, the longest wait was 6.0 seconds. Other programs were running on the PC, but we did not test whether they were the cause.

**The rules and the check**, tested once on all 63 million flows of 2018 (rules) and on both networks (check):

| Part | Result |
|---|---|
| Login rule | Caught 92 of 92 attack minutes. Also flagged 167 of 34,315 normal minutes |
| Port rule | Weak: 39 of 298 attack minutes |
| "Same network?" check, normal traffic | 0 of 78 features shifted on 2017, 43 on 2018 |

The check cannot tell a new network from an attack. It also gave a warning in 26 of 83 time windows on the *unchanged* 2017 network.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| The delay limit was missed | Reported as failed. **Not solved** |
| The 30-minute test program stopped with an error at the very end, when it tried to play a part with no flows | No flow was affected. The program was already frozen, so the error stayed in and is written down |
| Data for the website left out part of the weight of the 2018 attack flows | Corrected after the test part had been opened. Only the weights were read again, nothing was tuned, and the log shows it |
| Seven sentences on the website were wrong | Found by an independent check and corrected |
| Web attacks are still missed after 2,000 labels at the normal setting: 0 of 57 in round 0 | None was among the labels. The page warns about it. **Not solved** |

## 6. What changed because of it

The project now has something to show: the detector works at home, fails on another network, and mostly recovers with local labels.

## 7. What it does not show

- **That it can stop an attack.** It reports, it does not block.
- **That it works on a real network, or on real packets.** It was tested with recorded *flows*. The steps "read a packet recording" and "attack our own isolated computers" were **not built**, so the packet check of our plan was not done.
- **That it reacts at once.** A flow is judged when it *ends*, which can be up to two minutes after it starts.
- **That it catches unknown attacks.**
- **How it works for other people.** No real phone, screen reader, Firefox or Safari was tried, and no analyst used it.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan. No checksum of it was saved | [Phase8_Design.md](../../NIDS_Project/v2/reports/Phase8_Design.md) |
| Report. It is the only source for the results of tests 2, 4, 8, 9 and 10 | [Phase8_System_Report.md](../../NIDS_Project/v2/reports/Phase8_System_Report.md) |
| Delay | [soak.json](../../NIDS_Project/v2/results/phase8/soak.json) |
| Counting rules | [rules.json](../../NIDS_Project/v2/results/phase8/rules.json) |
| "Same network?" check | [drift.json](../../NIDS_Project/v2/results/phase8/drift.json) |
| Scores of round 0 | [results.json](../../Showcase/site/data/results.json) of the website |
| Openings of the test part | [phase8/test_openings.log](../../NIDS_Project/v2/results/phase8/test_openings.log) |
| Code | [src/nids](../../NIDS_Project/v2/src/nids), [Showcase](../../Showcase/README.md) |
