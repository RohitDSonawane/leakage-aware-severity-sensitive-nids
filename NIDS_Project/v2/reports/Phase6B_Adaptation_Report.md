# Phase 6B: adapting the detector to a new network

25 December 2026. Status: **complete. All results are exploratory.**

The 2018 results of Phase 6 were known before these ideas were tested, so nothing here is a confirmed claim. Numbers come from `../results/phase6b/analysis.json` and `choice.json`; the rules are in the [design](Phase6B_Design.md). R17 and R18 are the repaired 2017 and 2018 datasets.

## 1. Main answers

| Idea | Result |
|---|---|
| **A. Smart labelling:** label one flow from each group of similar flows | Higher on average than random picks in all eight comparisons (+1 to +13 points), but every interval includes zero. **Used in the final system** |
| **B. Local normal:** describe flows relative to local normal traffic | **Failed.** 18% at best on validation data, against 38% unchanged |
| **C. Anomaly detector:** learn normal traffic only | **Dropped.** 48% average recall, against 51% for the better old model |
| **A few labels plus a reset alarm level** | **The most useful result:** with 200 labels, 80% to 98% average recall over attack families at about 1% false alarms |

## 2. Smart labelling on the test part

Macro-F1 over seven families. The old network's 200,000 training flows are used together with the labels.

| Direction | Model | No labels | 200 random | **200 smart** | 2,000 random | **2,000 smart** | Trained at home |
|---|---|---|---|---|---|---|---|
| 2017 → 2018 | Random Forest | 32.6% | 65.8% | **78.6%** | 84.1% | **85.7%** | 97.5% |
| 2017 → 2018 | Gradient Boosting | 28.3% | 68.9% | **78.7%** | 79.9% | **82.3%** | 95.9% |
| 2018 → 2017 | Random Forest | 25.6% | 64.6% | **75.6%** | 82.5% | **93.7%** | 98.9% |
| 2018 → 2017 | Gradient Boosting | 52.7% | 76.6% | **77.7%** | 85.8% | **93.8%** | 98.8% |

Gain of smart over random picks, in points (95% interval):

| Direction | Model | 200 labels | 2,000 labels |
|---|---|---|---|
| 2017 → 2018 | Random Forest | +12.8 (-18.8 to 44.4) | +1.6 (-4.9 to 8.2) |
| 2017 → 2018 | Gradient Boosting | +9.8 (-13.6 to 33.2) | +2.3 (-0.4 to 5.1) |
| 2018 → 2017 | Random Forest | +11.0 (-5.2 to 27.3) | +11.3 (-9.1 to 31.6) |
| 2018 → 2017 | Gradient Boosting | +1.2 (-13.9 to 16.2) | +8.0 (-3.5 to 19.5) |

- Smart picks scored higher in 34 of 40 single comparisons. The runs share data, so this is not a formal test.
- The gain comes from finding more *kinds* of attack, not more attacks. In 2017 → 2018, both methods found about 11 to 12 attack flows among 200, but the smart picks averaged one brute-force and one Bot flow per run, against 0.4 and 0.2 at random.
- A family with no labelled example usually stays weak. With 200 labels, no Bot flow was ever picked in 2018 → 2017, and Bot F1 is 0.

## 3. Raising an alarm is easier than naming the attack

Alarm level set for 1% false alarms on local normal traffic. Recall is averaged over the six attack families, and any alarm on an attack flow counts.

| Direction | Model | No labels (Phase 6) | 200 smart labels | 2,000 smart labels |
|---|---|---|---|---|
| 2017 → 2018 | Random Forest | 66% | **98%** | 99% |
| 2017 → 2018 | Gradient Boosting | 26% | **94%** | 98% |
| 2018 → 2017 | Random Forest | 28% | **88%** | 99.8% |
| 2018 → 2017 | Gradient Boosting | 43% | **80%** | 99.96% |

- With 200 random labels the recall is also high for 2017 → 2018 (98% and 93%), so most of this benefit comes from having labels at all.
- The low macro-F1 partly reflects *which attack is it?*, and false alarms on rare families, rather than missed attacks.
- **1% is not a small number.** The 2018 network has about 6 million normal flows a day, so 1% means about 60,000 false alarms a day. The final system must group alarms and allow a stricter level.

## 4. What did not work

**Local normal (validation data).** Both versions lost about 20 points on average. Local attacks are not simply "larger than local normal", and rescaling removed information that did carry over.

**Anomaly detectors (validation data).** Average recall over attack families at 1% false alarms:

| Method | 2017 → 2018 | 2018 → 2017 |
|---|---|---|
| Nearest normal flows | 30% | **67%** |
| PCA reconstruction | 13% | 9% |
| Isolation Forest | 1% | 2% |
| Old Random Forest, reset level | **68%** | 35% |
| Old Gradient Boosting, reset level | 26% | 55% |

The nearest-flow method is best in one direction and poor in the other. It needs no attack labels, so it could be studied later as a second opinion. That combination was not tested.

## 5. Decisions and changes to note
- The plan did not say which old model idea C had to beat. The stricter reading was chosen after the scores were seen; under the looser one it would have gone to the test part.
- After the final run, two import lines in `analyse6b.py` were swapped because the script did not start. No calculation changed, but the file no longer matches its frozen checksum.
- The test part was opened once.

## 6. Limits
- Exploratory, with five repeats and very wide intervals. A firm claim needs a third network.
- Labels come from the dataset. A real analyst makes mistakes and needs time.
- The 50,000 candidate flows already contain the attacks, at the shares of these datasets (about 6% in 2018, about 24% in 2017). Real networks see far fewer, so 200 labels would find fewer attacks.
- Labels and test flows come from the same days and attack campaigns. New attacks were not tested here.

## 7. What this changes in the final system
1. **Set-up step for each network:** collect traffic → group it → ask a person to label one flow per group → retrain together with the old data → set the alarm level on local normal traffic.
2. **Two outputs:** first "alarm or not", then "probable attack type", shown as less certain.
3. **Dashboard:** show the detector before and after set-up.

## 8. How to repeat
From `NIDS_Project/v2/src/transfer`: `run6b.py B`, `run6b.py C`, `run6b.py A`, `choose6b.py`, `final6b.py freeze`, `final6b.py final`, `analyse6b.py`. Tests: `tests/test_adapt.py`.
