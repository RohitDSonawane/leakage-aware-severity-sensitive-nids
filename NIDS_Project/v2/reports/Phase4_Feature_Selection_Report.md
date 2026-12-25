# Phase 4: feature selection

24 December 2026. Status: **complete, gate decided: GA is not used in later phases.**

Numbers come from `../results/phase4/analysis.json`. The [design](Phase4_Design.md) was written before any result was seen. It lists one later correction. O17-L is the original data, R17 the CNS-2022 repaired release. Scores are macro-F1 over seven families on validation data. No final test has been run.

## 1. T4: does GA beat information gain (IG)?

| Version | GA | IG | Difference, points | 95% interval | Verdict (margin 1 point) |
|---|---|---|---|---|---|
| O17-L | 96.84% | 94.97% | +1.87 | 1.12 to 2.62 | Inconclusive after Holm correction |
| R17 | 99.36% | 98.74% | +0.62 | 0.23 to 1.01 | Inconclusive |

- GA scored higher than IG in all ten comparisons, so a small gain is likely. It was not shown to exceed the margin.
- On O17-L the uncorrected interval lies beyond the margin; the corrected test does not pass (p = 0.066).
- On R17 the lead disappears with a different judge, gradient boosting: +0.09 points (-1.97 to +2.15). On O17-L it grows to +6.82 (5.83 to 7.80).
- One R17 validation part has about 21 web-attack flows, so one or two of them can move macro-F1 by about half a point.

**By the rule fixed in advance, later phases do not use GA.**

Stage B reported a GA lead of 9.2 points at 23 features (0.799 against 0.707). It used other data, labels and scoring, and scored GA on the folds it had searched. The two leads are therefore not directly comparable.

## 2. T3: do the chosen features change after repair?

Overlap is the Jaccard similarity: 1 means the same set, 0 means nothing shared.

| Selector | Size | Within O17-L | Within R17 | Between versions | Drop | Verdict (margin 0.10) |
|---|---|---|---|---|---|---|
| IG | 10 | 1.00 | 0.78 | 0.24 | 0.65 | Supported |
| IG | 15 | 0.95 | 1.00 | 0.58 | 0.40 | Supported |
| IG | 23 | 0.95 | 1.00 | 0.73 | 0.25 | Supported |
| IG | 30 | 1.00 | 1.00 | 0.76 | 0.24 | Supported |
| RF importance | 10 | 0.72 | 0.57 | 0.32 | 0.32 | Inconclusive |
| RF importance | 15 | 0.78 | 0.63 | 0.42 | 0.29 | Supported |
| RF importance | 23 | 0.86 | 0.78 | 0.58 | 0.23 | Supported |
| RF importance | 30 | 0.77 | 0.85 | 0.63 | 0.18 | Inconclusive |
| GA | 23 | 0.22 | 0.29 | 0.22 | 0.04 | Inconclusive |

**For IG and RF importance, repair changes the chosen features by more than normal variation in 6 of 8 tests.** The effect is largest for small sets. Full rankings correlate at 0.83 (IG) and 0.71 (RF) between versions, against 0.96 or more within a version.

**GA is unstable everywhere.** Two GA runs on the same version share few features. Its stability index is 0.10 (O17-L) and 0.22 (R17), where 0 is chance level and IG scores 0.96 and 1.00. A GA feature list should not be read as "the important features".

## 3. Does the choice matter?

Macro-F1 at 23 features, random-forest judge:

| Features | O17-L | R17 |
|---|---|---|
| All 78 | 96.48% | 98.85% |
| GA | 96.84% | 99.36% |
| IG | 94.97% | 98.74% |
| RF importance | 91.07% | 98.66% |
| Random | 90.03% | 98.83% |

- **On R17, choice hardly matters.** Random sets do as well as IG and RF importance. Even 10 random features reach 98.5%.
- **On O17-L it matters, almost only for web attacks.** With IG or RF importance, web-attack F1 falls to 0.85 or 0.57, against 0.97 with all features. With gradient boosting it falls to about 0.50 and 0.42. RF importance also swings between draws (0.41 to 0.98). All five GA sets kept `Fwd IAT Min`, a timing feature that IG did not always keep.
- **Swapping sets.** On R17, features chosen on O17-L lose at most 0.15 points on average. On O17-L, IG features chosen on R17 lose 3.3 points.

So on repaired data, different feature lists carry nearly the same information. "Different features" does not mean "worse detection".

## 4. What this changes in Phase 5

**Proposed: use all 78 features in the main Phase 5 grid, with IG-23 as a second analysis.** IG at 23 features removes web-attack information on O17-L but not on R17. Using it in the main grid would make the original data look worse than it is and exaggerate the benefit of repair.

Between the two simple selectors, IG is preferred: it is more stable and scored higher on both versions.

## 5. Checks and limits

- The binned IG ranking agrees with Stage B's nearest-neighbour method: rank correlation 0.996 in both versions, with 21 (R17) and 23 (O17-L) of the top 23 shared. The neighbour method was run on 15,000 rows.
- Intervals rest on five repeats with overlapping training data, so they are approximate. IG at size 30 had no variation at all, so its interval has no width and should not be quoted.
- GA was run only at 23 features, once per repeat. It used 120,000 rows and three inner folds; Stage B used 250,000 and five. A longer search might do better.
- Removing GA used all validation parts, which are also test parts of other repeats. Phase 5 must state this.
- Scores are on validation parts under split P3 only. They are not final results.
- Infiltration and Heartbleed are left out of the main score. Nine-family scores are in the results file.
- The PC restarted during the runs and damaged one GA checkpoint. That run was repeated from its fixed seed; its first generations matched exactly.

## 6. How to repeat

From `NIDS_Project/v2`:
1. Build the matrices: `build_matrix("O17L")` and `build_matrix("R17")` in `src/selection/lib.py`
2. `sh src/selection/run_all.sh`, then `sh src/selection/run_scores.sh`
3. In `src/selection/`: `score_boost.py`, then `analyse.py`
4. `tests/test_selection.py` and `tests/test_stats.py`
