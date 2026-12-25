# Stage D: choosing and testing a model

[← Stage C](Stage_C.md) · [All documents](../README.md) · [Stage E →](Stage_E.md)

## 1. In one minute

We compared three kinds of model and tested the winner once. A Random Forest with 23 features named 99.85% of the test flows correctly. But the average over all 15 classes, macro-F1, was 89.8%, because rare web attacks were often confused with each other. The simplest model did very badly, most likely because its input was not prepared well.

## 2. The question

Which model names the 15 traffic classes best, and how well does it do on flows it has never seen?

## 3. What we did, and why this way

| Model | How it works | Why we chose it |
|---|---|---|
| **Logistic Regression** | Adds up weighted measurements | The simplest rival. If it does as well, nothing more complex is needed |
| **Decision Tree** | A chain of yes/no questions | Fast, and a person can read it |
| **Random Forest** | Many trees that vote | Usually steadier than one tree |

The choice was made in three rounds, always with five folds inside the training data:

1. **All combinations:** three models × seven feature sets.
2. **Help for rare classes:** the same 21, now giving rare classes more weight.
3. **Fine-tuning:** different settings for the best three.

We chose by macro-F1, not by accuracy. In this data 83% of the flows are normal, so a program that always says "normal" is 83% accurate and useless. [Two ways to score](../01_Overview.md#two-ways-to-score) explains the difference.

The winner was then trained on all training flows and tested **once**. Deep learning was left out of scope. *That choice is waiting for the guide's approval.*

## 4. What we found

**In practice (five folds), the leaders were nearly equal:**

| Model after tuning | Macro-F1, 15 classes |
|---|---|
| Random Forest, 23 features | 89.0% ± 1.9 |
| Decision Tree, 69 features | 88.8% ± 3.6 |

The difference is much smaller than the variation between folds. Random Forest was chosen, but it did not clearly win.

**In the final test (378,112 flows):**

| Measure | Result | In words |
|---|---|---|
| Accuracy | 99.85% | 377,531 flows named correctly, 581 wrongly |
| Macro-F1, 15 classes | 89.8% | Every class counts the same |
| Weakest class, XSS | 40 of 98 | See below |

**The web attack example.** XSS and "Web Attack – Brute Force" are two attacks on web pages. Of 98 XSS flows, the model named 40 correctly and called 54 "Web Attack – Brute Force". **Only 4 passed as normal traffic.** So the model usually noticed the attack but gave it the wrong name.

**Bot had many false alarms.** It found 286 of 292 Bot flows, but also called 137 normal flows Bot.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| Logistic Regression scored between 4% and 37% | Recorded as it was. Version 2 prepared the input differently and the same kind of model did well. We did not prove the exact cause |
| The statistical test for class weights could not succeed: five folds never give a p-value below 0.0625 | The report says so. Weights were used because the winner scored higher with them, not because of a test |
| The README once gave other scores (99.81% and 86.6%) | Corrected from the saved results in [Phase 0](../Version_2/Phase_0.md) |

## 6. What changed because of it

- The model was saved (71 MB) and used in [Stage E](Stage_E.md).
- Version 2 scores **families** instead of 15 classes. Confusing two web attacks with each other no longer counts as an error, and rare classes have more examples.
- Version 2 added a fourth model and better preparation of the input.

## 7. What it does not show

- **That Random Forest is the best model.** Its lead was within normal variation.
- **Anything about very rare attacks.** The test had 1 Heartbleed, 3 SQL injection and 5 Infiltration flows.
- **Anything about another network, or later traffic.**
- **Real speed.** The measured 2.13 millionths of a second per flow is for one large batch, without reading or preparing the data.
- These scores **cannot be compared directly with version 2**, which counts seven families instead of 15 classes and uses other data.

## 8. Where the evidence is

| What | Where |
|---|---|
| All combinations | [D2 report](../../NIDS_Project/data/stage_d/D2_tier1_benchmark_report.md) |
| Help for rare classes | [D3 report](../../NIDS_Project/data/stage_d/D3_imbalance_benchmark_report.md) |
| Fine-tuning and choice | [D4 report](../../NIDS_Project/data/stage_d/D4_tuning_and_selection_report.md) |
| Final test | [D5 report](../../NIDS_Project/data/stage_d/D5_test_evaluation_report.md) |
| Which class was called what | [E3 report](../../NIDS_Project/data/stage_e/E3_dual_stream_report.md), `test_confusion_matrix.parquet` in [stage_d](../../NIDS_Project/data/stage_d) |
| Decisions | [Stage D record](../../NIDS_Project/data/stage_d/stage_d_decision_record.md) |
| Code | `stage_d1` to `stage_d5` in [scripts](../../NIDS_Project/scripts). `stage_d5` opens the test part: do not run it again |
