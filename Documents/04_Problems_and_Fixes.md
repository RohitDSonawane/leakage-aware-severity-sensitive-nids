# Problems and fixes

[← Phase 8](Version_2/Phase_8.md) · [All documents](README.md) · Next: [Results and answers](05_Results_and_Answers.md)

This page lists every important problem of the project in one place. **Most are solved or worked around. Five are not:** the delay limit, missed web attacks on a new network, the packet check, traces of the recording set-up, and the loss on another network, which is only partly repaired.

**Solved?** *Yes* means the cause is gone. *Worked around* means we avoid it. *Partly* and *No* mean it still matters.

## In the data

| What happened | How we noticed | Effect | What we did | Solved? | More |
|---|---|---|---|---|---|
| The original tool cut conversations in the wrong places and glued separate ones together | 57.0% of DoS flows contain a silence of more than a minute | Durations and counts are wrong | Used repaired releases | Worked around | [Phase 2](Version_2/Phase_2.md) |
| Bot labels stop at 12:59, but the bot traffic goes on | 766 of 815 "false" Bot alarms involved the botnet's server | The same kind of flow is an attack before 12:59 and normal after it | Used repaired releases. They mark these 766 as Attempted, which we count as normal | Worked around. The labels are consistent now; that does not show a better detector | [Phase 5](Version_2/Phase_5.md) |
| A port scan from inside the network was labelled normal | Same conversations, different labels in the two releases | Scan traffic counted as normal | Used repaired releases | Worked around | [Data guide](02_Data_Guide.md) |
| Traces of the recording survive the repair: "packets" larger than a cable can carry | 99.98% of repaired DDoS rows have them, 12.52% of normal rows | A model could learn the recording, not the attack | Trained without packet sizes. At home the scores hardly moved | **No.** The traces are still there | [Phase 5](Version_2/Phase_5.md) |
| 288,602 blank rows, and times without AM or PM | Count of rows, and hours such as 1 to 5 in a daytime recording | Wrong order in time | Dropped the blank rows; hours 1 to 7 are afternoon | Yes | [Phase 2](Version_2/Phase_2.md) |
| A missing window value is −1 in one release and 0 in the other | Comparison of the same flows in both | A model would notice the release | −1 becomes 0 | Yes | [Phase 3](Version_2/Phase_3.md) |

## In how we tested

| What happened | How we noticed | Effect | What we did | Solved? | More |
|---|---|---|---|---|---|
| Version 1 could not keep conversations together, because its files have no addresses | Every flow had its own group | The split was a random split | Said so; used files with addresses in version 2 | Yes, in version 2 | [Stage C](Version_1/Stage_C.md) |
| Port scans that differ only in the port were in training and test | Measured: 13,380 of 13,604 (98.4%) in version 1 | The test could be passed by memory | Split P6 keeps them together. The score hardly changed | Yes | [Phase 3](Version_2/Phase_3.md) |
| The genetic algorithm was scored on the data it had searched | Check of our own method | Its lead of 9.2 points was too optimistic | Judged again on unseen data; dropped | Yes | [Phase 4](Version_2/Phase_4.md) |
| With five folds, a statistical test could never reach the usual limit | The smallest possible p-value is 0.0625 | "Superior" was not shown | New rule with intervals and margins | Yes | [Stage B](Version_1/Stage_B.md) |
| Logistic Regression scored 4% to 37% in version 1 | Worse than any other model by far | No fair simple rival | Better preparation of the input | Yes, in version 2 | [Phase 5](Version_2/Phase_5.md) |
| Gradient Boosting broke down with standard settings | Scores of 0.26 to 0.45 | Second judge unusable | One setting corrected on training data; all its scores computed again | Yes | [Phase 4](Version_2/Phase_4.md) |

## In use on other data

| What happened | How we noticed | Effect | What we did | Solved? | More |
|---|---|---|---|---|---|
| Every model lost 46 to 73 points on another network | Planned test | The detector is useless there without set-up | Local labels and a new alarm level | **Partly.** 200 labels: 28% to 79% (Gradient Boosting) | [Phase 6](Version_2/Phase_6.md), [6B](Version_2/Phase_6B.md) |
| Port-scan replies of 6 bytes in the original data are 0 in the repaired data | A model from the original data missed 230,414 of 230,833 scans | A change of tool breaks the model | Rule: the same flow tool for training and use. Other input is refused | Worked around | [Phase 5](Version_2/Phase_5.md) |
| An alarm level with 1% false alarms can cost more than no detector | Costs with 1 attack in 100,000 flows | Good detection can still be useless | The level can be changed; it starts at the normal decision | Worked around | [Phase 7](Version_2/Phase_7.md) |
| Web attacks are still missed after 2,000 labels at the normal setting | 0 of 57 found in round 0 | A whole family passes | The page warns that no local example exists | **No** | [Phase 8](Version_2/Phase_8.md) |

## In the working system

| What happened | How we noticed | Effect | What we did | Solved? | More |
|---|---|---|---|---|---|
| The delay limit was missed: 1.31 s against 1 s | Planned test | Alarms can come late in busy moments | Reported as failed | **No** | [Phase 8](Version_2/Phase_8.md) |
| The check with real packets was not done | It was in the plan | We do not know whether live packets give the same flows | Said so everywhere | **No** | [Limits](06_Limits_and_Open_Work.md) |
| The 30-minute test ended with an error | The program stopped at the very end | No flow was lost | Written down. The program was already frozen, so it stayed | Known, left in | [Phase 8](Version_2/Phase_8.md) |
| Data for the website had incomplete weights for 2018 attacks | First review of the page | Wrong totals on the page | Corrected and logged; nothing was tuned | Yes | [Phase 8](Version_2/Phase_8.md) |

## In our own records

| What happened | How we noticed | Effect | What we did | Solved? | More |
|---|---|---|---|---|---|
| The README had old scores, and one record spoke of IP addresses that the data does not contain | Compared text and results | Readers were misled | Corrected on 23 December 2026 | Yes | [Phase 0](Version_2/Phase_0.md) |
| Some sentences in version 1 reports are stronger than their evidence | Read them again | Could be misunderstood | Reports kept; explained in the new pages | Yes | [Stages B](Version_1/Stage_B.md), [C](Version_1/Stage_C.md), [E](Version_1/Stage_E.md) |
| Three version 1 files no longer match their saved checksum | Checked them again | Doubt about what changed | Two are report programs, cause not certain; one had local paths removed | Explained | [Stage C](Version_1/Stage_C.md), [E](Version_1/Stage_E.md) |
| `analyse6b.py` was changed after its checksum was saved | The program did not start | Checksum no longer matches | Two import lines swapped, no calculation changed; written in the report | Explained | [Phase 6B](Version_2/Phase_6B.md) |
| The rule for the anomaly detector was unclear | With the practice scores already in view | We could have chosen the better-looking reading | Took the stricter one and wrote it down | Explained | [Phase 6B](Version_2/Phase_6B.md) |
| The PC restarted and damaged one run | A saved in-between file was damaged | One genetic search was lost | Repeated from its fixed starting number | Yes | [Phase 4](Version_2/Phase_4.md) |

## What we learned

1. **A very high score is a reason to ask questions.** Ours was real, but it was only true at home.
2. **Look at the "mistakes" of a model.** 94% of the "false" Bot alarms were calls to the botnet's server. Following them led us to labels that contradict themselves.
3. **Write the rule before the result.** Where a rule was unclear, we had to decide with the scores in view.
4. **Save every number in a file.** Three of our numbers had no file and had to be measured again.

The evidence for each row is on the linked page.
