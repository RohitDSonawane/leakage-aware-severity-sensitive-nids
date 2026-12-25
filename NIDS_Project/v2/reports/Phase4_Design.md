# Phase 4 design: feature selection

Written 24 December 2026, **before any Phase 4 result was seen.** Later changes are listed at the end with reasons.

## Questions
- **T3:** Do selected features differ more between original and repaired data than between two training sets of the same version? Margin 0.10 Jaccard.
- **T4:** On data its search never saw, does the genetic algorithm (GA) beat information gain (IG)? Margin 1 point of macro-F1.

## Set-up
| Item | Choice |
|---|---|
| Data | O17-L and R17, split P3 (conversations, same assignment in both), five repeats |
| Candidates | The 78 features present in both versions, under R17 names, including Destination Port. No IPs, source port or timestamp |
| Training sample | 200,000 rows from the training part; at least 2,000 per family, or all if fewer |
| Selectors | IG with up to 256 equal-frequency bins; random-forest importance (RF, 100 trees); GA |
| Sizes | 10, 15, 23, 30 for IG and RF; GA at 23 |
| References | 10 random subsets at size 23, 5 at the other sizes, and all features. Drawn from features that vary in the training sample |
| Judge | A new random forest (100 trees), trained on the same sample and scored on the full validation part |
| Second judge | Histogram gradient boosting, for the main size only, because GA searches with a random forest and may suit it |
| Score | Macro-F1 over seven families. Infiltration and Heartbleed are left out (too few groups); the nine-family score is also saved |

Missing and infinite rates (zero-duration flows) are set to 0 in both versions.

## The GA
Same operators and budget as Stage B: 25 subsets, 25 generations, crossover 0.8, swap mutation 0.1, two elites, stop after 10 generations without gain. Its fitness uses three inner folds, split by conversation, inside the training part only. It never sees the validation part. Two changes from Stage B save time: 120,000 rows instead of 250,000, and three inner folds instead of five. One run per repeat and version gives ten runs.

## Tests
- **T3 effect** = average overlap within a version, minus average overlap between versions. Both averages use only pairs of different repeats, so shared training data is equal. Interval: delete-one-repeat jackknife, t with 4 degrees of freedom.
- **T4 effect** = GA minus IG macro-F1 in the same repeat, at 23 features. Interval: corrected resampled t-test (test-to-train ratio 1/3).
- **Verdicts** follow the paper: supported (95% interval beyond the margin), negligible (90% interval inside the margin), otherwise inconclusive. Holm correction inside each test.
- Also reported: stability index Φ, Spearman correlation of full rankings, and run-to-run variation from three sample draws at size 23 (other sizes use one draw).

Stage B used a nearest-neighbour estimate for IG, which takes about seven minutes per ranking here. The binned form is the usual definition of information gain and takes seconds. The two rankings are compared once.

- **Exploratory, no verdict:** train and score on one version with the 23 features chosen on the other. If scores hold, low overlap mostly means that several feature sets carry the same information.

## Rule fixed in advance
**If T4 is not supported on R17, later phases use IG or RF importance instead of GA.**

This choice uses all five validation parts, which are also test parts of other repeats. It is one yes-or-no choice made by a fixed rule, so the effect should be small, but Phase 5 must state it. The feature list itself is always chosen again inside each repeat.

## Changes after results were seen
1. **Second judge corrected.** With scikit-learn defaults, gradient boosting broke down (macro-F1 0.26 to 0.45) because some classes have only a few rows. It also collapsed inside the training data (0.10 to 0.23). `l2_regularization=1.0` was chosen on training data only and repaired it (0.995 and 0.965). All second-judge scores were run again. The broken scores stay in the raw files as `*_boost` and are not used. The main judge, T3, T4 and the fixed rule did not change.
