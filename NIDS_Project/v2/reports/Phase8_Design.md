# Phase 8 design: building the working NIDS

Written 25 December 2026, before any Phase 8 code. **Status: for discussion. Nothing is built, installed or downloaded yet.**

> **Note, 25 December 2026:** this was the state before the build. Level 1 was approved and built the same day, with the changes listed at the end. Results: [Phase 8 report](Phase8_System_Report.md). The set-up time below was an estimate; 106 seconds were measured for 200 labels.

R17 and R18 are the repaired 2017 and 2018 datasets. GB is Gradient Boosting and RF is Random Forest. A *flow* is the summary of one conversation between two computers.

## 1. Summary

We build a program that reads recorded traffic as if it were live, decides which flows are attacks, groups the alarms and shows them on a web page. It also has a set-up step that adapts it to a new network.

| Level | What it adds | My advice |
|---|---|---|
| **1. Flow replay** | The complete system, fed with recorded flows | **Build this. It is enough for the final demo** |
| **2. Packet mode** | Starts from a real packet recording and makes the flows itself | Build after Level 1 works, if there is time |
| **3. Docker lab** | Attacks between our own isolated containers | Skip unless your guide asks for it |

Five decisions are needed from you. They are in section 13.

## 2. What earlier phases tell us to build

| Finding | Source | What it means for the system |
|---|---|---|
| Every model loses 46 to 73 points on the other network | Phase 6 | A set-up step for each network |
| 200 well-chosen labels raise GB from 28% to 79% on 2018 traffic | Phase 6B | The set-up step asks a person to label one flow per group |
| Noticing an attack is easier than naming it | Phase 6B | Two separate answers: *attack or not*, then *probably which* |
| An alarm level from one network fails on another | Phase 6 | The level is set again on each network |
| The best level depends on how common attacks are | Phase 7 | The operator can change the level |
| Even 1% false alarms can swamp the real ones | Phases 6, 7 | Alarms are grouped and ranked |
| A model works only with the flow tool it was trained on | Phase 5 | The model file records its flow tool; other input is refused |
| Password guessing by an unseen tool is often missed | Phase 5 | Two simple counting rules beside the model |

GB is the default model because it was cheapest in 17 of 20 cost settings. RF can be selected instead. Neither is a proven winner.

## 3. How it works

```
 Recorded flows ─► Input check ─► Detector ─────────► Grouping ─► Storage ─► Web page
 (Level 2: packets    78 columns,   1. attack or not?    and         SQLite     live view
  ─► flow tool)       right tool    2. probably which?   ranking
                          │                                 ▲
                          ├────────► Counting rules ────────┘
                          └────────► "Is this still the same network?" check

 Set-up for a new network: collect ─► group ─► person labels ─► retrain ─► set alarm level
```

| Part | What it does |
|---|---|
| **Replay** | Sends flows in the order they *ended*, because a flow's numbers exist only when it is over. Speed can be changed |
| **Input check** | Checks columns and values. Bad rows are counted and set aside, never silently dropped |
| **Detector** | Gives an attack score and a probable family. If the family is doubtful, it says "attack, type unsure" |
| **Counting rules** | One source trying many ports, or many logins, within a minute. Shown separately from the model |
| **Grouping** | Same source, target and family, less than 60 seconds apart, becomes one entry |
| **Ranking** | By seriousness first, using the Phase 7 price bands, then by score and size |
| **Network check** | Compares recent traffic with the training traffic and warns if they differ |

IP addresses are used only for grouping and display. The model never sees them.

**Change from the master plan:** it said "Unknown attack" for low confidence. I suggest "attack, type unsure", because we have no evidence that low confidence means a *new* attack.

## 4. What I checked before writing this

These were small trials on one split (repeat 0). Models were scored on validation rows only.

| Question | Result |
|---|---|
| Is it fast enough? | **Yes.** GB scores 1,000 flows in about 0.04 s. The 2018 network averages 133 flows per second on its first day; the busiest second in 2017 had 1,491 |
| One flow at a time? | No: 0.018 s each, so only about 55 per second. Flows must be scored in small batches |
| Does live scoring equal batch scoring? | **Yes**, identical on 3,700 flows sent in pieces of 37, for both models |
| How long does set-up take the computer? | About 45 seconds for 2,000 labels. The person's labelling time is extra |
| Can we notice a different network? | **Yes, in this one case.** For normal traffic, 0 of 78 features had shifted strongly within 2017, against 43 of 78 in 2018 |
| Does the public flow tool give our 78 features? | **Yes, by name.** Its code is newer than our dataset, so the values still need checking |

### Grouping helps with real attacks, not with false alarms

GB on 2017 validation traffic, about one fifth of the week:

| Alarm level | Alarmed flows | Entries after grouping | Entries with a real attack | False entries |
|---|---|---|---|---|
| Normal decision | 101,159 | **189** | 161 | 28 |
| 0.1% false alarms | 101,482 | 426 | 167 | 259 |
| 1% false alarms | 104,348 | 2,574 | 167 | 2,407 |

Attacks repeat, so they shrink into a few entries. False alarms are scattered, so they do not. **I therefore suggest starting at the normal decision, not at 1%.** This is the home network; a new network still needs its own level.

**This choice has a price.** Phase 5 tested attack tools the model had never seen. At the normal decision, GB flagged 44% of DoS Hulk flows and no password guessing at all. At the 1% level it flagged all of DoS Hulk and FTP guessing, but only 0.3% of SSH guessing. So the page must show this trade-off beside the level control, and the login rule covers part of the gap.

### The counting rules look useful

Limit of 20 per minute for one source and one target, on 2017 rows outside the test part:

| Rule | Attack minutes caught | Normal minutes flagged |
|---|---|---|
| More than 20 different ports | 60 of 106 | 18 of 294,758 |
| More than 20 login flows (FTP or SSH) | 123 of 126 | 6 of 4,671 |

I saw these results before fixing the limit, so they are not a fair test. The fair test is 2018 traffic with the limit unchanged.

## 5. Which data the demo may use

| Purpose | 2017 | 2018 |
|---|---|---|
| Train the model | Training part | Not used |
| Pick flows to label | – | Training part |
| Set the alarm level, fix bugs | Validation part | Validation part |
| **Replay to the audience** | **Test part: 420,412 flows** | **Test part: 592,185 flows** |

- Everything uses repeat 0, the first of our five splits. It is fixed now, so we cannot pick the best-looking one later.
- The test parts were already scored in Phases 5 and 6. The demo **shows** those results; it is not new evidence.
- The replay file is made once, after the detector is frozen, and the opening is logged.

**Two things the audience must be told:**
1. The 2017 replay holds about one fifth of the traffic, because the rest was used for training and validation.
2. The 2018 replay holds far more attacks than the real network, because we kept only a small share of its normal traffic. Rates on screen must be corrected for this.

## 6. What the demo should show

From saved results, GB. Score is macro-F1 over seven families.

| Scene | Score, repeat 0 (demo) | Score, all 5 repeats combined | Attacks noticed at about 1% false alarms (repeat 0) |
|---|---|---|---|
| 2017 model on 2017 traffic | 98.6% | 98.8% | 100% |
| Same model on 2018 traffic | **14.8%** | **28.3%** | 11.6% |
| After 200 labels | 78.9% | 78.7% | 86.3% |
| After 2,000 labels | 82.5% | 82.3% | 99.2% |

"Attacks noticed" is averaged over the six attack families.

**Repeat 0 fails harder on 2018 than the five repeats combined**, which is the figure in our reports. The page must show both numbers, or the demo would exaggerate the improvement.

In this run, neither 200 nor 2,000 labels included a web attack, and the normal decision then finds none of the 57 in the replay. The system must warn "no local example of web attacks". It makes a good, honest demo moment.

## 7. The web page

| Tab | Content |
|---|---|
| **Live** | Flows per second, ranked alerts, play, pause and speed |
| **Alert detail** | Who, whom, when, how many flows, score, probable family |
| **Set-up** | The set-up steps, with scores before and after |
| **Alarm level** | Choose the level; see expected false alarms per day and the cheapest level for a given attack rate |
| **Honesty** | Scores at home and away, what is missed, what is not proven |
| **Health** | Flows received, scored and set aside; delay; network-changed warning |

In the set-up tab, you can label a few flows by hand. The remaining labels come from the dataset, and the page says so.

**Technology:** the plan named FastAPI plus Streamlit. I suggest **FastAPI plus one web page of our own**, without Streamlit. Streamlit re-runs its script on each update, which suits reports better than a live alert list. Our own page also needs far fewer packages and works offline.

## 8. Files

```
v2/configs/nids.json        all settings
v2/src/nids/                build_model, make_replay, replay, check_input, detector, rules,
                            group, store, setup_site, drift, server, web/
v2/tests/test_nids.py
v2/results/phase8/          test results, freeze and opening log
v2/data/nids/               models, replay files, alert database (not in Git)
```

Earlier code, results and data are read, never changed.

**Safety:** the server is reachable only from this PC. A saved model can run code when opened, so only files matching our recorded checksum are loaded. The system detects and reports; it does not block traffic.

## 9. Build order

| Step | Work | Done when |
|---|---|---|
| 1 | Save the model with its feature list, flow tool and checksum | It gives exactly the Phase 6 results for repeat 0 |
| 2 | Input check and detector | Live and batch answers are identical; damaged input does not crash it |
| 3 | Replay | Flows in = flows scored + flows set aside |
| 4 | Grouping, ranking, storage | Hand-made examples give the expected entries; a restart loses nothing |
| 5 | Counting rules and network check | Rules tested once on 2018 traffic with fixed limits |
| 6 | Set-up step | It gives exactly the Phase 6B results for repeat 0 |
| 7 | Server and web page | Every tab works offline and matches the saved results |
| 8 | Full test and report | All of section 10 passes |
| 9 | *Level 2:* packet mode | See section 11 |

**Time for Level 1:** I estimate two to three hours of my working time, including the 30-minute test run. Your reviews between steps will probably take longer than that.

I suggest stopping for your review after **step 4** (it works without a page), **step 7** (you can click through it) and **step 8**.

## 10. Acceptance tests

1. Live answers equal batch answers for every replayed flow.
2. The saved model and the set-up step reproduce the Phase 6 and 6B numbers.
3. A 30-minute run loses no flow.
4. The busiest 10 seconds of 2017 (8,522 flows) are handled without falling behind.
5. Missing columns, text in number fields, infinite values and an empty file are all handled.
6. A model with the wrong flow tool or checksum is refused.
7. All 45 existing tests still pass, and the earlier frozen files are unchanged.
8. The system runs with the internet switched off.

If a test fails, the report says so.

## 11. Level 2: starting from real packets

| Item | Finding |
|---|---|
| Flow tool | [Improved CICFlowMeter](https://github.com/GintsEngelen/CICFlowMeter); its authors provide a Docker recipe. Docker is installed here but not running |
| Recording | Friday 2017 has Bot, port scan and DDoS in one file of **8.8 GB**. That size is from an [unofficial copy](https://huggingface.co/datasets/bencorn/CICIDS2017/tree/main/pcaps); the official source is [UNB](https://www.unb.ca/cic/datasets/ids-2017.html) |
| Disk | 100 GB free, enough for one day |
| Test | Make flows from a slice of the recording and compare them with the same flows in R17 |

**Main risk:** the tool was changed after our dataset was made, including how it handles repeated packets. If the values differ, we try an older version of the tool. If that fails too, packet mode is reported as not working. We do not adjust the numbers to fit.

**Level 3, the Docker lab,** would be a third network, so by our own results the model would probably do badly there without set-up. That makes it a weak use of time.

## 12. Limits and risks

**What we will not claim**
- That it is ready for a real company network.
- That it catches new kinds of attack.
- That smart labelling is proven better than random picks.
- That it reacts instantly. A flow is judged when it ends, up to two minutes after it starts. A typical web-attack flow lasts 34 seconds.

**One assumption to state openly:** setting the alarm level needs local traffic known to be normal. In the demo, the dataset tells us. A real site would need a checked, quiet period.

| Risk | Response |
|---|---|
| Little time before the demo | Level 1 stops at a usable system after step 7 |
| New packages disturb the frozen setup | Install only what is approved; compare package versions before and after; run all tests again |
| Memory: 3.1 GB was free when checked | Read the replay in pieces; close other programs during the demo |
| Something fails on the day | Offline copy and a recorded video (Phase 9) |

## 13. Decisions I need from you

| # | Question | My recommendation |
|---|---|---|
| 1 | How far do we build? | Level 1 now; decide on Level 2 after it works |
| 2 | What are the deadline and demo date? | Needed before we commit to Level 2 |
| 3 | May I install FastAPI and Uvicorn, with the small packages they need? | Yes. Nothing else is needed for Level 1 |
| 4 | Our own web page instead of Streamlit? | Yes |
| 5 | Can your guide confirm the seriousness of brute force, Bot and Heartbleed? | Use the provisional bands until then; changing them later takes minutes |

Level 2 would need a separate yes for the 8.8 GB recording and the flow tool.

## 14. After Phase 8

Phase 9 is the demonstration: 2017 traffic works, 2018 traffic fails, set-up runs, 2018 traffic recovers, then the honesty tab. Phase 10 is the writing. Neither starts without your word.

*Later changes to this design will be listed below, with reasons.*

### 25 December 2026, before the build
You approved Level 1, a web page of our own, FastAPI and Uvicorn, and building with several agents.

| Change | Reason |
|---|---|
| The trained model also runs in the visitor's browser | The project should be public and easy to host. A trial gave the same answer as Python on all 43,000 validation flows |
| The page becomes a public showcase with a story, not only a dashboard | It should make sense to founders, recruiters and engineers |
| The public site replays a sample of the test part; the PC version replays all of it | The full test parts are too large to download |
| FastAPI is used only on our own PC | It runs the real retraining; the public site needs no server |

The price bands for brute force, Bot and Heartbleed stay **provisional**, because the guide has not confirmed them.

Details: [Showcase/docs](../../../Showcase/docs/2_ARCHITECTURE.md).
