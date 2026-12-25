# Phase 4: do we need to choose features?

[← Phase 3](Phase_3.md) · [All documents](../README.md) · [Phase 5 →](Phase_5.md)

## 1. In one minute

Version 1 found that a genetic algorithm picks better measurements than a simple ranking, but the contest was unfair. We repeated it on data the search had never seen. The lead was too small to confirm, so we dropped the method. On repaired data, even 23 random features did as well as all 78. We kept all 78.

## 2. The question

- **T3:** Does repair change *which* features are chosen?
- **T4:** Does the genetic algorithm (GA) beat Information Gain (IG) on data its search never saw?

[Stage B](../Version_1/Stage_B.md) explains both methods.

## 3. What we did, and why this way

| Choice | Reason |
|---|---|
| Search inside the training part, judge on the practice part | The GA can no longer mark its own homework |
| Five rounds, original and repaired data | To see how much luck plays a part |
| **Random features as a control** | If random does as well, no method deserves praise |
| A second kind of model as judge | The GA searches with a Random Forest and may suit it too well |
| A rule fixed in advance: no confirmed lead on repaired data, no GA later | So that we could not change our mind after seeing the result |

The test part was not opened. All scores here are macro-F1 over seven families on practice data.

## 4. What we found

**T4: the lead of the GA is small.**

| Data | GA | IG | Lead | 95% interval | Verdict |
|---|---|---|---|---|---|
| Original | 96.84% | 94.97% | +1.87 points | 1.12 to 2.62 | Inconclusive |
| Repaired | 99.36% | 98.74% | +0.62 points | 0.23 to 1.01 | Inconclusive |

We had agreed that a lead must be clearly larger than 1 point. The GA was ahead in all ten comparisons, so a small real lead is likely. But it was not shown to pass our limit. (On the original data the interval lies above 1 point, but the stricter rule for making two tests at once is not met.) With the second judge, the lead on repaired data was only +0.09 points.

**Random features do as well on repaired data:**

| 23 features chosen by | Original | Repaired |
|---|---|---|
| All 78, no choice | 96.48% | 98.85% |
| GA | 96.84% | 99.36% |
| IG | 94.97% | 98.74% |
| Chance | 90.03% | 98.83% |

**T3: repair changes the "important" features.** We measured how much two lists overlap, from 0 (nothing) to 1 (same list). For the ten best IG features, two draws from the *same* version share 0.78 to 1.00. Original against repaired share only **0.24**. In 6 of 9 such tests, the change was clearly larger than normal variation. So a published list of "the ten most important features" may partly describe faults in the files.

**The GA has no stable list.** Two GA runs on the same data share only 0.22 to 0.29.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| The second judge broke down with its standard settings (scores of 0.26 to 0.45) | One setting was corrected using training data only. All its scores were computed again. The change is listed in the design |
| The PC restarted and damaged one GA run | Repeated from its fixed starting number. The first rounds were identical |
| Dropping the GA used all five practice parts, which are also test parts in other rounds | It is one yes-or-no choice by a fixed rule. Stated openly in Phase 5 |

## 6. What changed because of it

- **The GA is not used in version 2.**
- **All 78 features are used.** IG drops features that web attacks need on the original data (F1 falls from 0.97 to 0.85). That would make the original data look worse than it is.

## 7. What it does not show

- **That the GA is useless.** It got one search per round, with less data than in version 1.
- **That different features mean worse detection.** On repaired data, lists chosen on original data cost at most 0.15 points.
- **Final scores.** These come in Phase 5.
- **A comparison with the 9.2-point lead of version 1.** Data, labels and scoring are different.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan, written before the results | [Phase4_Design.md](../../NIDS_Project/v2/reports/Phase4_Design.md). No checksum of it was saved |
| Report | [Phase4_Feature_Selection_Report.md](../../NIDS_Project/v2/reports/Phase4_Feature_Selection_Report.md) |
| All numbers | [phase4/analysis.json](../../NIDS_Project/v2/results/phase4/analysis.json) |
| Code | [src/selection](../../NIDS_Project/v2/src/selection) |
| Tests | [test_selection.py](../../NIDS_Project/v2/tests/test_selection.py), [test_stats.py](../../NIDS_Project/v2/tests/test_stats.py) |
