# Stage B: choosing which measurements to use

[← Stage A](Stage_A.md) · [All documents](../README.md) · [Stage C →](Stage_C.md)

## 1. In one minute

Each flow has 69 measurements after cleaning. We compared two ways to pick a smaller set: a quick ranking and a long search. The long search, a genetic algorithm, scored higher, and its set of 23 features was used in the final model. But it was scored on the same data it had searched on, so its lead was too optimistic. A fairer contest in version 2 could not confirm it.

## 2. The question

Do we need all measurements, or do fewer work as well? And which method picks them better?

Fewer features make a model faster and easier to explain. Many published lists of "the best features" for this dataset exist, but we did not want to copy one without testing it.

## 3. What we did, and why this way

| Method | How it works | Why we chose it |
|---|---|---|
| **Information Gain** (IG) | Ranks each feature alone: how much does it tell about the label? | Fast, simple and widely used on this data |
| **Genetic algorithm** (GA) | Starts with 25 random sets, keeps the best, mixes and changes them, for up to 25 rounds | Can find features that are only useful together |

- Both picked sets of **10, 23 and 40** features.
- The GA depends on chance, so we ran it with five different starting points for each size: 15 runs.
- Every set was judged with a small Random Forest on **250,000 training rows** in five folds. (A *fold* means: train on four fifths, score on the last fifth, and rotate.) A trial had shown that rankings hardly change above this size. Even so, the 15 runs were expected to take about 27 hours.
- The test part was not touched.

## 4. What we found

Scores are macro-F1 over 15 classes, measured inside the training data:

| Features | IG | GA, best of five runs | Difference |
|---|---|---|---|
| 10 | 68.3% | 81.0% | +12.8 points |
| 23 | 70.7% | 79.9% | +9.2 points |
| 40 | 70.6% | 78.3% | +7.7 points |

**The GA gives a different answer each time.** At 23 features, two runs shared on average only 0.29 on a scale from 0 (nothing in common) to 1 (same list). So its list is *a* good set, not *the* important features.

## 5. What went wrong, and how we handled it

**The report's verdict is stronger than its evidence.** The B4 report says "GA Superior". Three reasons for caution:

1. **Same data for search and score.** The GA tried 625 sets per run on the five folds and was then scored on those folds. IG never looked at scores, so it had no such advantage. The report itself warns that its numbers do not describe new data.
2. **The statistical test could not succeed.** Five folds can never give a p-value below 0.0625, and the usual limit is 0.05. The report says this too, next to the verdict.
3. **The lead shrank with a full-size model.** In [Stage D](Stage_D.md), a normal Random Forest on all training rows scored 86.8% with the GA's 23 features and 85.2% with IG's. At 40 features, IG was ahead (86.6% against 83.7%).

**One sentence described groups that did not exist.** The Stage B record said that flows were grouped by day, source address and destination address. The files contain no addresses. The record was corrected on 23 December 2026, with a dated note. No result changed. See [Phase 0](../Version_2/Phase_0.md).

The reports themselves stay as they are, because they record what was concluded at the time.

## 6. What changed because of it

- All seven sets (IG and GA at three sizes, and all 69) went on to Stage D. No winner was declared in advance.
- The final version 1 model uses the GA's 23 features.
- Version 2 repeated the contest on unseen data, with random sets as a control. The GA's lead was not large enough to confirm, and it was dropped. See [Phase 4](../Version_2/Phase_4.md).

## 7. What it does not show

- That the GA is better than IG. The test was not fair to IG.
- That these 23 features are "the most important". Another run finds others.
- That the set works elsewhere. It contains the **destination port**, which can act as a shortcut that does not hold on another network.

## 8. Where the evidence is

| What | Where |
|---|---|
| Choice of sample size and search effort | [B0 report](../../NIDS_Project/data/stage_b/calibration/B0_calibration_report.md) |
| Ranking by IG | [B2 report](../../NIDS_Project/data/stage_b/ig/B2_ig_ranking_report.md) |
| GA runs | [10](../../NIDS_Project/data/stage_b/ga/B3_ga_seed_report_k10.md), [23](../../NIDS_Project/data/stage_b/ga/B3_ga_seed_report_k23.md) and [40](../../NIDS_Project/data/stage_b/ga/B3_ga_seed_report_k40.md) features |
| Comparison | [B4 report](../../NIDS_Project/data/stage_b/comparison/B4_comparison_report.md) |
| Decisions | [Stage B record](../../NIDS_Project/data/stage_b/stage_b_decision_record.md) |
| Code | `stage_b0` to `stage_b4` in [scripts](../../NIDS_Project/scripts) |
