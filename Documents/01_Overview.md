# Overview

[All documents](README.md) · Next: [Data guide](02_Data_Guide.md)

**Our detector is almost perfect on the network it was trained on, and it fails on another one.** On its home network it scores 98.8%. On a second network the same detector scores 28.3%. After a person labels 200 flows from the second network, it scores 78.7%. (The score is macro-F1, explained below.)

## The problem

A **network intrusion detection system** (NIDS) watches network traffic and raises an alarm when something looks like an attack. Ours uses machine learning: it studies recorded traffic in which every attack is already marked, and learns to tell attacks from normal use.

It does not read messages. It reads **flows**. A flow is a summary of one conversation between two computers: how long it lasted, how many packets were sent, how large they were.

Such detectors often score above 99% in tests. We had such a score too, and asked three questions about it:

1. Is the test fair, or has the model already seen something very similar?
2. Does the score hold on a different network?
3. Are all mistakes equally bad?

## What we built

| | Version 1 | Version 2 |
|---|---|---|
| Data | CICIDS2017 as published, a recording of one test network | A repaired release of it, and a second network recorded in 2018 (CSE-CIC-IDS2018) |
| Test | Random split, after removing repeated rows | Several stricter splits, each repeated up to five times |
| Models | Three | Four |
| Outcome | One tested model | Answers to 12 research questions, a working detector and a website (built, not published yet) |

Version 1 is finished and frozen. Version 2 exists because we found problems in version 1. [Why version 2](03_Why_Version_2.md) lists them.

## Two ways to score

Imagine 1,000 flows: 990 normal and 10 attacks. A program that always answers "normal" is right 990 times.

- **Accuracy** is the share of right answers. This useless program gets 99%.
- **Macro-F1** gives each kind of traffic its own score and takes the plain average. The score, called F1, is high only if the program finds most of that kind *and* is usually right when it names it. The useless program gets about 50%: nearly 100% for normal traffic and 0% for attacks.

Macro-F1 treats a rare attack as equal to normal traffic. That is why version 2 uses it as its main score.

## Main results

**Version 1** had 99.85% accuracy on 378,112 test flows, but a macro-F1 of 89.8% over 15 kinds of traffic. The gap comes from rare kinds. Of 98 "XSS" web attacks, it named 40 correctly, called 54 by the name of another web attack, and let 4 pass as normal.

**Version 2**, macro-F1 over seven groups (normal traffic and six attack families), Gradient Boosting model, all five test rounds together:

| Tested on | Trained on | Score |
|---|---|---|
| 2017 network | The same network | 98.8% |
| 2018 network | The 2017 network only | **28.3%** |
| 2018 network | 2017, plus 200 labelled flows from 2018 | 78.7% |
| 2018 network | 2017, plus 2,000 labelled flows from 2018 | 82.3% |
| 2018 network | The 2018 network itself | 95.9% |

The two rows with labels are *exploratory*: we tried the idea after seeing the 28.3%. They show what looks promising, not what is confirmed.

**Why does it fail?** One reason is that the model had learned details of one particular network. An example is an attack called Hulk, which requests a web page again and again. In 2017 the victim's page was about 11,600 bytes. In 2018 it was about 900. When we put the old size back, Gradient Boosting noticed 41% to 86% of these attacks again, and Random Forest almost all. So the models had partly learned the size of the old page. But that is not the whole reason: trained without the reply sizes, Gradient Boosting still found none of them. [Phase 6](Version_2/Phase_6.md) shows how we checked this.

## What we can and cannot say

Before testing, we fixed how large and how certain a difference must be to count. Of the 12 research questions, **three were supported and nine ended "inconclusive"**. Inconclusive means that our data cannot decide. It does not mean "no effect".

| Supported | How far |
|---|---|
| Repairing the data changes the score | 3 of 4 models |
| Repairing the data changes which measurements look important | 6 of 9 settings |
| Performance is lost on another network | All 8 tests |

Some popular ideas could not be confirmed: that a random split inflates the score, that cleaner training data transfers better, and that pricing mistakes changes which model is best. [Results and answers](05_Results_and_Answers.md) covers all twelve.

## What is not finished

- **The detector is a prototype.** It judges recorded traffic. It does not block attacks, and nobody has tried it in a real company or against unknown attacks.
- **It was too slow in one test.** Our limit was 1 second. In the busiest 10 seconds, one flow waited 1.31 seconds. During a separate 30-minute run, the longest wait was 6.0 seconds.
- **Reading live packets** was planned as a later level and was not built or tested.
- **Three choices are waiting for the guide's approval:** the prices for mistakes on brute force, Bot and Heartbleed; scoring seven families; and leaving out deep learning.

More in [Limits and open work](06_Limits_and_Open_Work.md).

## Where the numbers come from

| Number | Saved in |
|---|---|
| Version 1 scores | [D5 report](../NIDS_Project/data/stage_d/D5_test_evaluation_report.md), [E2 report](../NIDS_Project/data/stage_e/E2_cost_matrix_report.md) |
| 98.8%, 28.3%, 95.9% | [phase6/analysis.json](../NIDS_Project/v2/results/phase6/analysis.json) |
| 78.7%, 82.3% | [phase6b/analysis.json](../NIDS_Project/v2/results/phase6b/analysis.json) |
| Page sizes, and the test with the old size | [side_hist.json](../Presentation/src/side_hist.json), [side_swap.json](../Presentation/src/side_swap.json) |
| Verdicts | `analysis.json` of [phase 4](../NIDS_Project/v2/results/phase4/analysis.json), [5](../NIDS_Project/v2/results/phase5/analysis.json), [6](../NIDS_Project/v2/results/phase6/analysis.json) and [7](../NIDS_Project/v2/results/phase7/analysis.json) |
| Delays | [phase8/soak.json](../NIDS_Project/v2/results/phase8/soak.json) |
