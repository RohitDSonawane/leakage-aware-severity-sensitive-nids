# Phase 5: repair, splits and imbalance

24 December 2026. Status: **complete, gate passed.**

Numbers come from `../results/phase5/analysis.json`. The [design](Phase5_Design.md) was written and frozen before any test score was seen. O17-L is the original data, R17 the CNS-2022 repaired release. Scores are macro-F1 over seven families, pooled over five test parts. "Points" are percentage points. Sections marked *exploratory* were not planned and carry no verdict.

## 1. Main answers

| Question | Answer |
|---|---|
| **T1** Does repair change the score? | **Yes for 3 of 4 models:** +2.1 to +6.7 points. The gain comes almost entirely from the Bot family |
| **T2a** Does a random split inflate scores compared with keeping conversations together? | **Not shown.** Differences are -0.2 to +1.4 points; one is proven negligible |
| **T2b** Is that inflation larger on the original data? | **Not shown** for any model |
| **T2c** Do other splits change scores? | Testing on later traffic costs 3.9 points on the original data (supported for Random Forest). No drop is shown on repaired data |
| **T5** Does repair change the value of SMOTE or class weights? | **Not shown** in any of 12 tests |

Our prediction for T1 held. Our predictions for T2a and T2b did not.

## 2. T1: original against repaired data (conversation split)

| Model | Original | Repaired | Difference | 95% interval | Verdict (margin 0.5) |
|---|---|---|---|---|---|
| Logistic Regression | 90.48% | 97.17% | +6.68 | 5.23 to 8.14 | Supported |
| Decision Tree | 95.25% | 96.21% | +0.96 | -1.85 to 3.77 | Inconclusive |
| Random Forest | 96.60% | 98.85% | +2.25 | 1.12 to 3.38 | Supported |
| Gradient Boosting | 96.69% | 98.80% | +2.11 | 0.86 to 3.36 | Supported |

The two versions have different test flows and labels, so this compares *datasets*. It does not show that a model became better at detecting attacks.

### Where the gain comes from (exploratory)

| Family, Random Forest F1 | Original | Repaired | Effect on macro-F1 |
|---|---|---|---|
| Bot | 0.795 | 1.000 | +2.94 points |
| Web Attack | 0.979 | 0.922 | -0.81 points |
| Other five | 0.996 or more | 0.999 or more | +0.13 points together |

With Bot left out of the average, no model shows a clear gain: LR +1.29 (-0.99 to 3.57), DT -2.49 (-6.46 to 1.49), RF -0.79 (-1.97 to 0.38), GB -0.85 (-2.07 to 0.38).

**The Bot scores on the original data are held down by wrong labels.**

> Note, 25 December 2026: 'contradictory' is more exact than 'wrong'. All 766 flows are marked Attempted in R17, which our rule counts as normal.

- Random Forest raised 815 "false" Bot alarms. **766 of them (94%) are infected PCs contacting the botnet's own server**, 205.174.165.73.
- The original labels call 973 Friday flows with that server benign. Its Bot labels stop at 12:59, but the traffic continues into the afternoon.
- R17 has no benign flow with that server. It labels 736 Botnet and 4,067 "Botnet - Attempted". Our main rule counts Attempted flows as benign, and models still separate the two.
- If the 973 flows are counted as Bot, without retraining, Random Forest's Bot F1 rises from 0.795 to 0.930. That would close about 1.9 of the 2.25 points.

Repaired web attacks score lower partly because only 104 flows remain, so a few errors move the score.

## 3. T2: how the split changes the score

| Split | RF original | RF repaired | GB original | GB repaired |
|---|---|---|---|---|
| P1 random | 96.45% | 99.10% | 96.69% | 99.07% |
| P2 repeats removed, then random | 96.47% | 98.93% | 96.67% | 99.41% |
| P3 whole conversations | 96.60% | 98.85% | 96.69% | 98.80% |
| P6 feature twins together | 96.45% | 98.85% | 96.65% | 98.94% |
| **P4 later traffic** | **92.52%** | 98.68% | **92.05%** | 98.94% |

- **Random against conversation split:** gradient boosting on the original data is negligible (+0.01 points). The other seven comparisons are inconclusive. The largest is the Decision Tree on repaired data, +1.40 (-0.99 to 3.79).
- **Heavy overlap did not raise the score.** Phase 3 found that 84% of original brute-force test flows shared a conversation with earlier data under P1. The attacks are easy enough to recognise without it.
- **Later traffic on the original data:** RF loses 3.93 points (3.08 to 4.78), supported. LR (5.0), DT (8.3) and GB (4.6) lose more on average but vary too much to pass.
- **Exploratory:** the time drop is larger on original than on repaired data for all four models, by 3.5 to 8.4 points, with every 95% interval above zero. Bot causes most of the RF drop (0.79 to 0.57). Labels that stop at 12:59 are a likely reason, but this was not tested separately.

**Wording for the paper:** "we did not find that random splitting inflates scores here", not "leakage does not matter".

## 4. Train on original, test on repaired

| Model | Tested on original | Tested on repaired | Port-scan F1 on repaired |
|---|---|---|---|
| Logistic Regression | 90.48% | 19.41% | 0.000 |
| Decision Tree | 95.25% | 61.28% | 0.007 |
| Random Forest | 96.60% | 73.12% | 0.003 |
| Gradient Boosting | 96.69% | 79.10% | 0.002 |

**Random Forest calls 230,414 of 230,833 repaired port-scan flows benign.** This was checked and is not a mapping fault. In the original data almost every scan reply has a length of 6 bytes; in the repaired data it is 0. Six bytes is what Ethernet padding would add. Flag counts and subflow counts also differ. A small test tree still missed the scans after its 12 most changed features were removed.

At a threshold set for 1% false alarms, Random Forest raises 30.8% on repaired traffic. **A model trained on the original files should not be used with the repaired flow tool.** The final system must train and run on the same tool.

## 5. Imbalance

| Conversation split, change in points | LR weights | LR SMOTE | RF weights | RF SMOTE | GB weights | GB SMOTE |
|---|---|---|---|---|---|---|
| Original | -16.5 | -10.0 | -5.2 | -0.3 | -1.3 | -0.8 |
| Repaired | -15.6 | -9.9 | +0.1 | +0.3 | -0.3 | +0.0 |

Neither treatment gives a useful gain in macro-F1. Both hurt Logistic Regression badly, mostly through false alarms on rare families. **Recommendation: no imbalance treatment in later phases.**

## 6. Feature checks (exploratory, conversation split)

| Change against all 78, points | RF original | GB original | RF repaired | GB repaired |
|---|---|---|---|---|
| Without destination port and initial windows | -5.68 | -5.75 | -0.06 | +0.08 |
| Without packet-size features | -0.03 | -0.05 | +0.56 | -0.13 |
| IG-23 only | -2.65 | -6.76 | -0.29 | -0.09 |

Models on the original data lean on three connection details that say more about the test setup than about attacks. On repaired data they are not needed.

## 7. Unseen host and unseen attack tool (descriptive)

**Unseen infected host:** on repaired data RF finds 734 of 736 Bot flows and GB all 736. On original data they find 55% and 56% of 1,962.

**Unseen tool, repaired data:** share of flows flagged as any attack.

| Tool held out | Flows | RF, normal decision | GB, normal decision | RF at 1% alarms | GB at 1% alarms |
|---|---|---|---|---|---|
| DoS Hulk | 158,468 | 24% | 44% | 100% | 100% |
| DoS GoldenEye | 7,567 | 67% | 77% | 100% | 100% |
| DoS Slowhttptest | 1,740 | 80% | 94% | 100% | 100% |
| DoS slowloris | 3,859 | 46% | 55% | 100% | 100% |
| FTP-Patator | 3,972 | 0% | 0% | 100% | 100% |
| SSH-Patator | 2,961 | 0% | 0% | 100% | **0.3%** |

Unseen brute-force tools are missed by the normal decision. An alarm threshold helps, but not reliably. High scores on known attacks do not mean new attacks are caught.

## 8. Checks

- **Freeze:** 77 checksums matched when the final run started. No setting changed afterwards.
- **Test openings:** the log shows five: the final run, then four single-model refits for the check below.
- **Reproduction:** LR and RF (original) and DT and GB (repaired), refitted for P1 repeat 0, gave identical confusion matrices.
- **Convergence:** Logistic Regression needed at most 343 iterations of 3,000 in the main grid.
- **Shuffled labels:** macro-F1 falls to 14%, against 13% for always answering "benign".
- **Attempted flows removed (repaired):** at most 0.8 points of change, so that rule does not drive the results.
- **Bootstrap over whole conversations:** intervals are in the results file. They hold predictions fixed and give no verdict.

## 9. Limits

- Five repeats with overlapping training data give wide intervals. "Inconclusive" does not mean "no effect".
- Test parts of one repeat are validation parts of another. Phase 4 also used validation data to choose 78 features and to form the T1 prediction.
- P4 cuts overlap, so its pooled scores are approximate.
- Models train on 200,000 sampled rows. All traffic comes from one week in one lab.
- Infiltration (36 flows) and Heartbleed (11) are not in the main score. Under the conversation split, no model finds any Heartbleed flow in either of the two main versions.
- The seven-family score still needs the guide's confirmation. Nine-family scores are saved.

## 10. What this changes later

1. **Final system:** train on repaired data and use the matching flow tool. Random Forest and Gradient Boosting are the candidates.
2. **Combined-repair extension:** recommended to skip. Sections 2 and 4 already locate the main causes.
3. **Phase 6** will show whether these high scores survive on another network.

## 11. How to repeat

From `NIDS_Project/v2/src/experiments`: `tune.py pilot`, `tune.py tune`, `freeze.py`, `final.py`, `analyse5.py`; then `reproduce.py O17L P1 0 RF`. Tests: `tests/test_experiments.py` and `tests/test_stats.py`.
