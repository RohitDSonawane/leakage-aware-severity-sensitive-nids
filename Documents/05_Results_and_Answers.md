# Results and answers

[← Problems and fixes](04_Problems_and_Fixes.md) · [All documents](README.md) · Next: [Limits and open work](06_Limits_and_Open_Work.md)

**Of 12 research questions, three were supported and nine ended "inconclusive".** The clearest answer is also the most important one: a detector that is almost perfect at home fails on another network.

## The main numbers

Macro-F1 over seven families, all five test rounds together. The [overview](01_Overview.md#two-ways-to-score) explains the score.

| Model | 2017, trained at home | 2018, trained at home | 2018, trained on 2017 | The same, plus 200 smart labels |
|---|---|---|---|---|
| Random Forest | 98.9% | 97.5% | 32.6% | 78.6% |
| Gradient Boosting | 98.8% | 95.9% | 28.3% | 78.7% |

*The website and the demo replay only the first test round (split 0), where Gradient Boosting scores 14.8% instead of 28.3%.*

Version 1 had 99.85% accuracy and 89.8% macro-F1 over **15 classes**. These numbers must not be placed beside the table above: other data, other classes.

## How we reach a verdict

Before the test, we fixed the smallest difference that would matter to us. This is the **margin**. After five rounds we know the average difference and a **95% interval**: the range of values that fit our data.

| Verdict | Meaning | Example with a margin of 1 point |
|---|---|---|
| **Supported** | The whole interval lies beyond the margin | +3.1 to +4.8 |
| **Negligible** | Shown to be too small to matter: the (90%) interval lies inside the margin | −0.3 to +0.3 |
| **Inconclusive** | Anything else. Our data cannot decide | −1.0 to +3.8 |

If one question needs several tests, chance has several tries. A stricter rule, the **Holm correction**, makes up for this.

**"Inconclusive" does not mean "no effect".** Our five rounds share training data, so the intervals are wide on purpose.

## The twelve questions

| Test | Question | What we measured | Verdict |
|---|---|---|---|
| **T1** | Does repaired data change the score? | +1.0 to +6.7 points | **Supported** for 3 of 4 models |
| T2a | Does a random split give higher scores than keeping conversations together? | −0.2 to +1.4 points | Inconclusive in 7 of 8 tests, negligible in 1 |
| T2b | Is that effect larger on original data? | −1.1 to −0.2 points | Inconclusive (4 tests) |
| T2c | Do the other splits change the score? | −0.7 to +8.3 points | Inconclusive overall: 1 of 24 supported, 2 negligible |
| **T3** | Does repair change which features look important? | Overlap falls by 0.04 to 0.65 | **Supported** in 6 of 9 tests |
| T4 | Does the genetic algorithm beat the simple ranking? | +1.9 (original), +0.6 (repaired) | Inconclusive (2 tests) |
| T5 | Does help for rare attacks work differently after repair? | −1.0 to +6.7 points | Inconclusive (12 tests) |
| T6 | Does the price of mistakes change the ranking of models? | 31% of comparisons, interval from below 0% to 86% | Inconclusive (1 test) |
| **T7a** | Is performance lost on another network? | 46 to 73 points | **Supported** in all 8 tests |
| T7b | Does repaired data transfer better? | +3 to +19 points | Inconclusive (4 tests) |
| T7c | Does it help to remove port and window features? | 2 to 24 points *worse* | Inconclusive (4 tests) |
| T7d | Is old data still useful beside new labels? | +0.2 to +21 points | Inconclusive (9 tests) |

T2c counts as inconclusive because only one of its 24 tests was supported: on original data, Random Forest loses 3.9 points on later traffic.

## The answers in words

**Can we trust a score of 99%?** Only for the same network. Better data and stricter splits hardly lowered our scores at home. Another network did.

**Is the original dataset good enough?** Not for training a detector. Its Bot labels contradict themselves: the same kind of flow is an attack until 12:59 and normal after that. And a model trained on it missed nearly every port scan in the repaired data.

**Which model is best?** We cannot say. Random Forest and Gradient Boosting are nearly equal at home. We use Gradient Boosting, because it was cheapest in 17 of 20 cost settings.

**Do we need to choose features?** Not on repaired data. 23 random features did as well as all 78.

**What helps on a new network?** Local labels. This part is *exploratory*: we tried it after seeing the failure. The gain from having labels is large. The extra gain from choosing them cleverly was not confirmed.

**How strict should the alarm be?** It depends on how common attacks are. With 1 attack in 100,000 flows, a level with 1% false alarms costs more than no detector.

## What went against our expectations

| We expected | What happened |
|---|---|
| Random splits raise the score, mostly on original data | Not found |
| Repaired data transfers better | Better on average, not confirmed |
| Removing the port and window features helps on a new network | Worse on average |
| Prices would change the order of models clearly | No clear change |

## Where the evidence is

| Tests | Saved results | Page |
|---|---|---|
| T3, T4 | [phase4/analysis.json](../NIDS_Project/v2/results/phase4/analysis.json) | [Phase 4](Version_2/Phase_4.md) |
| T1, T2a to T2c, T5 | [phase5/analysis.json](../NIDS_Project/v2/results/phase5/analysis.json) | [Phase 5](Version_2/Phase_5.md) |
| T7a to T7d | [phase6/analysis.json](../NIDS_Project/v2/results/phase6/analysis.json) | [Phase 6](Version_2/Phase_6.md) |
| Local labels (no verdict) | [phase6b/analysis.json](../NIDS_Project/v2/results/phase6b/analysis.json) | [Phase 6B](Version_2/Phase_6B.md) |
| T6, cost | [phase7/analysis.json](../NIDS_Project/v2/results/phase7/analysis.json) | [Phase 7](Version_2/Phase_7.md) |
| Version 1 | [D5 report](../NIDS_Project/data/stage_d/D5_test_evaluation_report.md) | [Stage D](Version_1/Stage_D.md) |
