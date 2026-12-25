# Phase 5: do better data and fairer tests change the score?

[← Phase 4](Phase_4.md) · [All documents](../README.md) · [Phase 6 →](Phase_6.md)

## 1. In one minute

Three of four models score 2 to 7 points higher on repaired data. Almost all of this gain comes from one attack family, Bot, whose original labels contradict themselves. To our surprise, stricter splits hardly changed the scores. But a model trained on original data missed nearly every port scan in the repaired data.

## 2. The question

| Test | Question |
|---|---|
| T1 | Does repaired data change the score? |
| T2a | Does a random split give better scores than keeping conversations together? |
| T2b | Is that effect larger on the original data? |
| T2c | Do the other splits change the score? |
| T5 | Do methods that help rare attacks work differently after repair? |

## 3. What we did, and why this way

- **200 models** in the main experiment: 2 versions of the data × 5 splits × 4 kinds of model × 5 rounds. Everything else was kept the same, so a difference can only come from the data or the split.
- **Four kinds of model:** Logistic Regression, Decision Tree, Random Forest and Gradient Boosting (many small trees, each correcting the ones before).
- **Better preparation for Logistic Regression**, which had failed in version 1.
- **Limits fixed in advance.** A difference below 0.5 points (T1) or 1 point (the others) does not count as important.
- **The test part stayed closed** until code, settings and data had a saved checksum.

The score is macro-F1 over seven families, all five rounds together.

## 4. What we found

**T1: repair raises the score for three of four models** (split P3):

| Model | Original | Repaired | Difference | Verdict |
|---|---|---|---|---|
| Logistic Regression | 90.48% | 97.17% | +6.68 points | Supported |
| Decision Tree | 95.25% | 96.21% | +0.96 | Inconclusive |
| Random Forest | 96.60% | 98.85% | +2.25 | Supported |
| Gradient Boosting | 96.69% | 98.80% | +2.11 | Supported |

**The example that explains it.** On the original data, Random Forest raised 815 "false" Bot alarms. We looked at where these flows went: **766 of them (94%) were infected computers contacting the botnet's own server.** The original files call such flows an attack until 12:59 and normal after that, so the labels contradict themselves. The repaired data marks all 766 as [Attempted](../02_Data_Guide.md#attempted-attacks), which we count as normal. The labels became consistent. **We cannot say that the detector became better.** With Bot left out, no model shows a clear gain.

**T2a, T2b: we did not find that random splitting raises the score.** The differences are −0.2 to +1.4 points. One is shown to be unimportant; the other seven are inconclusive. This went against our prediction. A likely reason, which we did not test: flows from one tool look so alike that a model can recognise them even when the exact conversation is new.

**T2c: later traffic is harder on the original data.** Random Forest loses 3.9 points. This is the only supported one of 24 comparisons. On repaired data no such drop was shown.

**T5: not shown** in any of 12 tests. Extra weight or artificial examples for rare attacks brought no useful gain.

**Tools must match.** A Random Forest trained on original data called 230,414 of 230,833 repaired port scans normal. Almost every scan reply has a length of 6 bytes in the original files and 0 in the repaired ones. The model had learned the 6.

**New tools are often missed.** With one attack tool hidden from training (split P7), the normal decision found no password guessing at all by the hidden tool, and 24% to 44% of DoS Hulk.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| Two of our predictions were wrong (T2a, T2b) | Reported as they are |
| "Later traffic" rounds overlap | Marked as approximate |
| Models might use traces of the recording | Trained again without packet sizes. Scores moved by −0.13 to +0.56 points. At home the models do not depend on them |
| Is the program able to score well without a real pattern? | Trained once with shuffled labels: 14%, about the same as always answering "normal" (13%) |

## 6. What changed because of it

- The final system must be trained on repaired data and must use the **same flow tool** in training and in use.
- No special treatment for rare attacks in later phases.
- Random Forest and Gradient Boosting went on as candidates.
- The next question: do these high scores survive on [another network](Phase_6.md)?

## 7. What it does not show

- **"Splits do not matter."** We say: *we did not find an effect here*. Inconclusive does not mean zero.
- **That models became better detectors.** The two versions have different test flows and labels, so T1 compares *data*.
- **That unknown attacks are caught.** Split P7 shows the opposite for some tools.
- **Anything outside one week in one lab.**

Findings about the 766 alarms, the 6 bytes and the packet sizes are *exploratory*: we looked for them after seeing the results, so they have no verdict.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan, written before the test scores | [Phase5_Design.md](../../NIDS_Project/v2/reports/Phase5_Design.md) |
| Report | [Phase5_Main_Experiment_Report.md](../../NIDS_Project/v2/reports/Phase5_Main_Experiment_Report.md) |
| All numbers | [phase5/analysis.json](../../NIDS_Project/v2/results/phase5/analysis.json) |
| The 766 alarms, and their labels in the repaired data | [document_numbers.json](../../NIDS_Project/v2/results/checks/document_numbers.json) |
| Checksums before opening | [phase5/freeze.json](../../NIDS_Project/v2/results/phase5/freeze.json). It covers code, settings and data, **not** the plan itself |
| Openings of the test part | [phase5/test_openings.log](../../NIDS_Project/v2/results/phase5/test_openings.log): five, one main run and four repeats as a check |
| Code | [src/experiments](../../NIDS_Project/v2/src/experiments) |
