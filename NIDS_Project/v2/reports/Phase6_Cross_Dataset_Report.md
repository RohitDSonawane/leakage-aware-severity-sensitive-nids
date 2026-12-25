# Phase 6: does the detector work on another network?

24 December 2026. Status: **complete, gate passed.** The optional NetFlow track was not run.

Numbers come from `../results/phase6/analysis.json`. The [design](Phase6_Design.md) was frozen before the 2018 test part was opened. R17 and R18 are the repaired 2017 and 2018 datasets (CNS-2022 releases); O17-L is the original 2017 release. Scores are macro-F1 over seven families, pooled over five test parts. R18 scores are weighted to represent all 63,195,145 flows. "Points" are percentage points. *Exploratory* results were not planned and carry no verdict.

## 1. Main answers

| Question | Answer |
|---|---|
| **T7a** Is performance lost on another network? | **Yes, for every model in both directions:** 46 to 73 points |
| **T7b** Does repaired 2017 data transfer better than original data? | **Not shown.** All four averages favour repaired data (+3 to +19), but they vary too much |
| **T7c** Does removing port and window features help transfer? | **Not shown.** All four averages are worse, against our prediction |
| **T7d** Do 2017 data add value once a few 2018 flows are labelled? | **Not shown.** All nine averages are positive, with wide intervals |
| How many labels are needed? *(exploratory)* | 200 labelled flows raise Random Forest from 33% to 70%; 10,000 raise it to 92% |

Only the first prediction was confirmed.

## 2. T7a: the loss

| Model | 2017 → 2017 | **2017 → 2018** | 2018 → 2018 | **2018 → 2017** |
|---|---|---|---|---|
| Logistic Regression | 97.2% | **22.9%** | 88.0% | **50.0%** |
| Decision Tree | 96.2% | **35.5%** | 90.2% | **41.0%** |
| Random Forest | 98.9% | **32.6%** | 97.5% | **25.6%** |
| Gradient Boosting | 98.8% | **28.3%** | 95.9% | **52.7%** |

Loss = home-trained minus away-trained model on the same test flows. All eight tests are supported.

| Model | Loss on 2018 (95% interval) | Loss on 2017 (95% interval) | Retention 2017 → 2018 | Retention 2018 → 2017 |
|---|---|---|---|---|
| Logistic Regression | 65.1 (54.6 to 75.6) | 47.2 (41.6 to 52.7) | 0.24 | 0.57 |
| Decision Tree | 54.7 (51.3 to 58.1) | 55.2 (30.9 to 79.5) | 0.37 | 0.45 |
| Random Forest | 64.9 (36.0 to 93.9) | 73.3 (60.9 to 85.7) | 0.33 | 0.26 |
| Gradient Boosting | 67.5 (55.1 to 79.9) | 46.1 (23.7 to 68.4) | 0.29 | 0.55 |

Retention is cross-dataset F1 divided by in-dataset F1, as defined in the paper.

- **Models trained on 2017 flag only 4% to 8% of 2018 attack flows** as any kind of attack. Trained on 2018, they flag 22% to 62% of 2017 attacks.
- **A home score does not predict an away score.** Random Forest is the best model at home in both datasets and the worst from 2018 to 2017.
- **Not everything is lost.** From 2017 to 2018, Random Forest flags 78% of port scans and Gradient Boosting 80% of Bot flows.

## 3. Why it fails (exploratory, training rows only)

Such a large drop could come from a data fault, so the same attacks were compared across the two years.

| Attack | Feature (median) | 2017 | 2018 |
|---|---|---|---|
| DoS Hulk | Bytes sent back by the victim | 11,595 | 935 |
| DoS GoldenEye | Bytes sent back by the victim | 11,632 | 972 |
| DDoS LOIC HTTP | Bytes sent back by the victim | 11,595 | 964 |
| SSH password guessing | Duration of one attempt | 12.1 s | 0.38 s |
| Bot | Duration | 77 ms | 12 ms |

**The models learned details of the 2017 setup.** The two Hulk attacks use the same tool, but the reply size reflects the victim's web page. A model trained only on 2017 Hulk finds 0% of 2018 Hulk. Slowloris hardly depends on the reply, and a model trained only on 2017 Slowloris finds 99% of it in 2018.

These are plausible measurements, not unit or column errors: both releases have the same columns and flow tool, and normal traffic looks similar (mean distribution distance 0.15, against 0.18 to 0.54 for the attacks).

**Removing the port and window features does not solve this,** because sizes and timing carry the setup too. Changes on the other network: RF -3.5 (2017 → 2018) and -7.3 (2018 → 2017); GB -2.4 and -23.6 points.

## 4. Original or repaired training data?

| Model | O17-L → 2018 | R17 → 2018 | Difference (95% interval) |
|---|---|---|---|
| Logistic Regression | 15.2% | 22.9% | +7.7 (-5.1 to 20.5) |
| Decision Tree | 26.2% | 35.5% | +9.3 (4.5 to 14.2) |
| Random Forest | 14.1% | 32.6% | +18.5 (-6.2 to 43.2) |
| Gradient Boosting | 25.6% | 28.3% | +2.8 (-27.2 to 32.7) |

All are inconclusive after correction. Both choices transfer badly. **Cleaner data did not make the detector general.**

## 5. The alarm level must be reset

Level set for 1% false alarms on 2017 traffic, then used on 2018:

| Model from 2017 | False alarms, level carried over | Attacks caught | False alarms, level reset | Attacks caught |
|---|---|---|---|---|
| Random Forest | **36.6%** | 33% | 1.0% | 17% |
| Gradient Boosting | **11.3%** | 24% | 0.9% | 5% |

Resetting needs only normal traffic from the new network. It repairs the false-alarm rate but not the detection.

**Rare attacks, even at home:** if 1 flow in 1,000 is an attack and the alarm level allows 1% false alarms, only about 10% of the 2018 home model's alarms are real. At 0.1% false alarms it is about 50%.

## 6. A few local labels help most

Macro-F1 on 2018 (exploratory comparison with zero labels):

| Labelled 2018 flows | RF: 2017 + labels | RF: labels only | GB: 2017 + labels | GB: labels only |
|---|---|---|---|---|
| 0 | 32.6% | – | 28.3% | – |
| 200 | 69.6% | 57.8% | 68.7% | 52.6% |
| 2,000 | 85.7% | 77.1% | 80.1% | 74.6% |
| 10,000 | 91.7% | 88.0% | 88.4% | 86.3% |
| Full 2018 training sample | – | 97.5% | – | 95.9% |

- The gain from 200 labels over none is 36.9 points for RF (18.0 to 55.8) and 40.4 for GB (20.0 to 60.7).
- Adding them changes the score on 2017 traffic by at most 0.4 points.
- Whether the 2017 data still help beside the labels is T7d: likely at 200 labels (+12 to +21 on average), but not shown.
- The 200 flows were drawn at random and held about 11 attack flows. A real site with far fewer attacks would need more, or targeted, labelling. Families absent from the labels stay weak: GB finds almost no web attacks before 10,000 labels.

## 7. A slower attacker

Attack flows stretched 5 times in time, 2017 models on 2017 traffic: RF falls from 98.9% to 97.2% and GB from 98.8% to 95.7%. Port scans suffer most: RF flags 86% instead of nearly 100%. At the 1% alarm level almost all attacks are still caught. On 2018 traffic the scores were already low and stay near 28% to 29%.

This changes recorded numbers, not real traffic, and gives no verdict.

## 8. Checks

- **Download:** all ten 2018 files match the official names, sizes and CRC-32, and were read to the end.
- **Sample:** weights restore the full counts for every fold and tool. 600 sampled rows matched the converted data exactly.
- **Freeze:** 16 checksums matched. The 2018 test part was opened once.
- **Reproduction:** all 40 results shared with Phase 5 are identical, confusion matrix by confusion matrix.
- **Rehearsal:** before the freeze, a small run on validation rows printed rough scores. Nothing was changed after it.

## 9. Limits

- 2017 and 2018 come from one research group with similar tools. A truly foreign network could be harder.
- The attack mix differs: 2018 has HOIC and a UDP flood that 2017 lacks, and no successful FTP attack. Part of the loss is novelty, not only setup.
- 298,874 failed FTP attempts count as benign.
- Web attacks: 104 flows in 2017, 283 in 2018. They move macro-F1 strongly.
- Intervals are wide, with only five repeats. "Not shown" does not mean "no effect".
- Transfer between repaired 2017 and 2018 data was already studied by Cantone et al. (2024). We do not claim to be first. Our part is the matched original and repaired training, the alarm reset and the label budget.

## 10. What this changes later

1. **Final system:** it must have a set-up step for each network: reset the alarm level on normal traffic, then add local labels.
2. **Demonstration:** show the 2017 model on 2018 traffic, before and after a few labels. This is the project's clearest message.
3. **Model:** Random Forest and Gradient Boosting both stay candidates. Phase 7 compares them by the cost of mistakes.
4. **NetFlow track:** optional. The main answer is already clear, so skipping it is recommended unless the guide wants a third network.

## 11. How to repeat

From `NIDS_Project/v2/src/transfer`: `build18.py check`, `build18.py`, `index18.py`, `pool.py`, `run6.py tune`, `run6.py freeze`, `run6.py final`, `analyse6.py`. Tests: `tests/test_transfer.py`.
