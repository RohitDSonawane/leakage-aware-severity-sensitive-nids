# Why version 2?

[← Data guide](02_Data_Guide.md) · [All documents](README.md) · Next: [Stage A](Version_1/Stage_A.md) or [Phase 0](Version_2/Phase_0.md)

**Version 1 gave us a score of 99.85% accuracy. Version 2 asks what that score is worth.** When we checked our own work the way a strict examiner would, we found seven problems. None of them was a program error that made the result invalid. But each one could make the result look better, or more certain, than it is.

## The seven problems

| # | Problem in version 1 | What version 2 does |
|---|---|---|
| 1 | The data was cleaned, not repaired | Compares original and repaired data |
| 2 | Near-copies were in both training and test | Tests with seven kinds of split |
| 3 | One feature method was judged on its own practice data | Judges it on data it never saw |
| 4 | One test, and very few rare attacks | Five test rounds, attack families, stated uncertainty |
| 5 | The simple model never had a fair chance | Prepares its input properly |
| 6 | The prices of mistakes were our guess, for one model only | Tries ranges of prices on four models |
| 7 | Only one network was tested | Adds a second network, in both directions |

Problem 7 turned out to be the largest by far.

## 1. Cleaned, not repaired

Version 1 removed empty, impossible and repeated rows. But the original files have deeper faults: conversations cut in the wrong places, and wrong labels. A badly cut flow is not empty and not repeated, so cleaning cannot find it. The [data guide](02_Data_Guide.md) shows examples.

## 2. Near-copies in training and test

A port scan knocks on thousands of ports in the same way. Two such flows are identical except for the port number:

| | Port | Packets | Bytes | Label |
|---|---|---|---|---|
| In training | 1027 | 2 | 6 | Port Scan |
| In the test | 5631 | 2 | 6 | Port Scan |

*Made-up values, to show the idea.*

Version 1 removed exact copies. These are not exact copies, so they stayed. We measured it: of 13,604 port-scan flows in the version 1 test, **13,380 (98.4%) match a training flow once the port is ignored**. With the port included, only 43 match.

Does this make the version 1 score false? Not automatically. It only shows that a model *could* pass by memory. To know the real effect, one must build a stricter test and compare. [Phase 5](Version_2/Phase_5.md) did that, and the answer surprised us: the stricter tests gave nearly the same scores.

## 3. A method that marked its own homework

A genetic algorithm (GA) tried hundreds of feature sets on practice data and kept the best. It was then scored on the *same* practice data. Its lead of 9.2 points was therefore too optimistic. Imagine a suit tailored to one person: asking that person whether it fits tells you little about others. [Stage B](Version_1/Stage_B.md) has the details, [Phase 4](Version_2/Phase_4.md) the fair contest.

## 4. "5 out of 6" can mean almost anything

Version 1 found 5 of the 6 most dangerous attack flows in its test. That is 83%. But with only six examples, the true rate could be anywhere between 36% and 99.6% (this range is called a 95% interval). Version 1 also had one split and one test, so we could not say how much the score depends on luck.

## 5. A simple model without a fair chance

Logistic Regression, the simplest of our models, scored between 4% and 37% macro-F1 over 15 classes. Always answering "normal" would give about 6%. Such a result is usually a sign of wrong preparation. Some features run from 0 to 1, others into the billions, and a few giant values drown the rest.

Version 2 first shrinks large values and then brings all features to the same scale. The same kind of model then reached 90.5% on the original data. (That is over seven families instead of 15 classes, so the two numbers cannot be compared exactly. We also did not prove the cause inside version 1.)

## 6. Guessed prices

Version 1 gave each mistake a price: 24 for missing the most dangerous attack, 1 to 4 for a false alarm. We chose these numbers. No source supports the ratio of 24 to 1. And because only one model was priced, we could not see whether prices would change *which* model is best. [Phase 7](Version_2/Phase_7.md) takes up both points. Some of its prices are still **waiting for the guide's approval**.

## 7. One network only

All training and all testing used one recording. A detector is made to be installed in new places, and we had no test of that. [Phase 6](Version_2/Phase_6.md) is that test.

## A problem of a different kind: our text

Some public text did not match our own saved results. This was corrected first, before any new experiment. See [Phase 0](Version_2/Phase_0.md).

## What we kept from version 1

- Written rules before each step
- Programs that stop when a sum does not add up
- A test part that is opened only once
- Macro-F1 instead of accuracy as the main score
- The idea that mistakes have different prices

Version 1 itself was not changed. It stays as a starting point with a clear label: *remove repeated rows, then split at random, on the original data*. The same recipe appears again in version 2 as split P2, so we can see how it compares with stricter ones.

## Where the evidence is

| What | Where |
|---|---|
| Near-copies in version 1 | [document_numbers.json](../NIDS_Project/v2/results/checks/document_numbers.json) |
| Lead of the genetic algorithm | [B4 report](../NIDS_Project/data/stage_b/comparison/B4_comparison_report.md) |
| Scores of the simple model | [D2 report](../NIDS_Project/data/stage_d/D2_tier1_benchmark_report.md), [phase5/analysis.json](../NIDS_Project/v2/results/phase5/analysis.json) |
| The six most dangerous flows | [E1 report](../NIDS_Project/data/stage_e/E1_tier_recall_report.md) |
| Prices in version 1 | [E2 report](../NIDS_Project/data/stage_e/E2_cost_matrix_report.md) |
