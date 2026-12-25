# Phase 5 design: repair, splits and imbalance

Written 24 December 2026, **before any test score was computed.** Later changes are listed at the end.

## Questions and predictions

| Test | Effect measured | Predicted direction | Margin |
|---|---|---|---|
| **T1** repair | Macro-F1 on R17 minus O17-L, split P3 | Higher on R17 | 0.5 points |
| **T2a** main split effect | P1 minus P3, each model and version | Random split scores higher | 1 point |
| **T2b** split × repair (our new part) | (P1 minus P3) on O17-L minus the same on R17 | Larger on O17-L | 1 point |
| **T2c** other splits | P1 minus P2, P4 and P6 | Random split scores higher | 1 point |
| **T5** imbalance × repair | (treated minus untreated) on R17 minus the same on O17-L | None; tested both ways | 1 point |

Holm correction is applied inside each of the five rows. T5 is supported if either direction passes; its p-value is doubled for this.

## Runs

| Part | Content |
|---|---|
| Main grid | O17-L, R17 × P1, P2, P3, P4, P6 × 4 models × 5 repeats = 200 fits |
| Cross-version | O17-L models from P3 scored on the R17 test part of the same repeat |
| W17 middle step | P2 and P3 |
| Feature checks (P3; RF, boosting) | Without Destination Port and initial windows; without packet-size features; IG-23 chosen inside each repeat |
| Imbalance (P2, P3; LR, RF, boosting) | Class weights (balanced, at most 50); SMOTE to 10,000 rows per small family, training data only |
| Attempted flows removed | R17, P3, 4 models |
| P5 | Bot against benign, one host held out; RF, boosting |
| P7 | One attack tool held out; share of its flows still flagged as any attack; RF, boosting |
| Shuffled labels | RF on P3 repeat 0, as a check that the pipeline cannot score without signal |

## Fixed choices
- **Features:** all 78 shared features. The value -1 for "no TCP window" becomes 0 in every version.
- **Score:** macro-F1 over seven families. Infiltration and Heartbleed are reported as counts only.
- **Training sample:** 200,000 rows from the training part, at least 2,000 per family where available. Same rule and seed in every cell.
- **Models:** Dummy, Logistic Regression (signed log, then standardised), Decision Tree, Random Forest (100 trees), histogram gradient boosting.
- **Tuning:** four settings per model, on a 60,000-row sample, scored on that repeat's validation part. Extra runs reuse the settings of the matching main cell. The final model trains on the training part only.
- **Alarm thresholds** for 1% and 0.1% false alarms are set on validation data, then applied to the test part.

## Uncertainty
- Folds P1, P2, P3 and P6 cover every row once, so the score is **pooled over the five test parts**. This is how rare web attacks are counted. P4 cuts overlap, so its pooled score is approximate.
- Interval: delete-one-repeat jackknife of the pooled score, widened by √(1 + 5 × 1/3) for overlapping training data, t with 4 degrees of freedom. This is cautious.
- Second interval, for P1, P3, T1 and T2b: bootstrap of whole conversations with fixed predictions. It gives no verdict.
- **Margins:** a pilot on validation data measures variation between training samples. If its root-mean-square standard deviation over models and versions exceeds a margin, that margin is raised to the next half point before the freeze.

## Opening the test part
1. Pilot and tuning use training and validation parts only.
2. `freeze.py` records checksums of code, settings, splits and margins.
3. `final.py` refuses to run unless the checksums match. It logs every start.
4. If a fault is found afterwards, it is fixed, logged and reported. Settings are not improved after seeing test scores.

**Known limits.** Test parts of one repeat are validation parts of another. Phase 4 used validation data to drop GA, to propose all 78 features and to form the T1 prediction. Every setting is still tuned inside its own repeat.
