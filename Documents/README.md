# Start here

This folder explains the whole project in plain words: what we did, why, what went wrong, what we found and what is still open. You need some computing background. You do not need to know security or machine learning.

**The project in three sentences.** We built a program that reads summaries of network traffic and says which ones look like attacks. On the network it was trained on, it is almost always right. On a second network it misses most attacks, and much of the project is about measuring that, explaining it and repairing it with a few local examples.

## Where to begin

| You are | Read, in this order |
|---|---|
| **New to the topic** | [Overview](01_Overview.md), then [Phase 6](Version_2/Phase_6.md). Keep the [glossary](08_Glossary.md) open |
| **Our guide or an examiner** | [Overview](01_Overview.md), [why version 2](03_Why_Version_2.md), [results and answers](05_Results_and_Answers.md), [limits](06_Limits_and_Open_Work.md), then any phase page |
| **A visitor who wants to run it** | [Overview](01_Overview.md), [Phase 8](Version_2/Phase_8.md), [how to run](07_How_to_Run.md) |
| **A new team member** | [Overview](01_Overview.md), [data guide](02_Data_Guide.md), all of Version 1 and Version 2, [problems and fixes](04_Problems_and_Fixes.md), [how to run](07_How_to_Run.md) |

## All pages

| Page | What it answers |
|---|---|
| [01 Overview](01_Overview.md) | What is the problem, and what did we find? |
| [02 Data guide](02_Data_Guide.md) | Which data did we use, and what is wrong with it? |
| [03 Why version 2](03_Why_Version_2.md) | Which problems did we find in our own first version? |
| [04 Problems and fixes](04_Problems_and_Fixes.md) | What went wrong along the way, and is it solved? |
| [05 Results and answers](05_Results_and_Answers.md) | What is the answer to each research question? |
| [06 Limits and open work](06_Limits_and_Open_Work.md) | What does the project not show, and what remains? |
| [07 How to run](07_How_to_Run.md) | How do I set it up, and what must not be run again? |
| [08 Glossary](08_Glossary.md) | What does this word mean? |

**Version 1: the first detector, on the original data**

| Page | Topic |
|---|---|
| [Stage A](Version_1/Stage_A.md) | Cleaning the data |
| [Stage B](Version_1/Stage_B.md) | Choosing which measurements to use |
| [Stage C](Version_1/Stage_C.md) | Rules for a fair test |
| [Stage D](Version_1/Stage_D.md) | Comparing models, and the one final test |
| [Stage E](Version_1/Stage_E.md) | Weighing mistakes by how serious they are |

**Version 2: repaired data, stricter tests and a second network**

| Page | Topic |
|---|---|
| [Phase 0](Version_2/Phase_0.md) | Correcting our own public text |
| [Phase 1](Version_2/Phase_1.md) | Checking what others had already done |
| [Phase 2](Version_2/Phase_2.md) | Getting repaired data and checking it |
| [Phase 3](Version_2/Phase_3.md) | Seven ways to split the data |
| [Phase 4](Version_2/Phase_4.md) | Choosing measurements, judged more fairly |
| [Phase 5](Version_2/Phase_5.md) | The main experiment |
| [Phase 6](Version_2/Phase_6.md) | Does it work on another network? |
| [Phase 6B](Version_2/Phase_6B.md) | Learning a new network from a few examples |
| [Phase 7](Version_2/Phase_7.md) | What mistakes cost |
| [Phase 8](Version_2/Phase_8.md) | A working detector and a website |

Every stage and phase page has the same eight headings, so you can always find "What went wrong" or "What it does not show" in the same place.

## How to trust a number

These pages explain. They do not hold the evidence. Each stage or phase page ends with links to its report, its saved results and its code. If a page and a saved result file ever disagree, the result file is right.

Two rules when you compare scores:

1. **Accuracy and macro-F1 are different scores.** The [overview](01_Overview.md#two-ways-to-score) explains both.
2. **Do not compare version 1 with version 2 directly.** Version 1 tells 15 kinds of traffic apart, version 2 scores seven groups, and the data differ.

## Older names in the version 1 reports

The version 1 reports were written by scripts and are kept as they were. Some name documents that are no longer here. Their content is now explained in these pages:

| Name in the old reports | Read instead |
|---|---|
| `07_Evaluation_Protocol.md` | [Stage C](Version_1/Stage_C.md) |
| `08_ModelDev_SeverityEvaluation.md` | [Stage D](Version_1/Stage_D.md) and [Stage E](Version_1/Stage_E.md) |
| `Stage_A_Implementation_Spec.md` to `Stage_E_Implementation_Spec.md` | The page of the same stage |

The files numbered 07 and 08 in this folder are new and have different topics.
