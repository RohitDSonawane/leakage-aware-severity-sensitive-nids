# Phase 6B design: can the detector adapt to a new network?

Written 24 December 2026, before any Phase 6B score was computed.

**Everything here is exploratory.** The 2018 results of Phase 6 were already known and shaped these ideas. A firm claim needs a third network.

## Setting
Old network with labels → new network, in both directions (R17 → R18, R18 → R17). From the new network we may use only what each idea states. Splits, repeats, features and weights are those of Phase 6. Classifiers: Random Forest and Gradient Boosting with their Phase 5 or 6 settings from the old network.

## Ideas
| Idea | Uses from the new network | Variants | Compared with |
|---|---|---|---|
| **A. Smart labelling** | 200 or 2,000 labels, picked from 50,000 unlabelled flows | *cluster*: one flow from each of n groups, weighted by group size; *unsure*: a quarter at random, then three rounds of the flows the model is least sure about; *cluster+unsure* | Random picks from the same 50,000 flows |
| **B. Local normal** | 50,000 normal flows, no attacks | *rank*: each value becomes its position among local normal values; *scale*: log value minus local median, divided by local spread | Unchanged features |
| **C. Anomaly detector** | 50,000 normal flows, no attacks | Isolation Forest; PCA reconstruction error; distance to the nearest normal flows | Old-network classifier with a reset alarm level |

## Measures
- **A and B:** macro-F1 over seven families.
- **C:** attack recall averaged over the six attack families, at an alarm level that gives 1% false alarms on local normal validation flows. Averaging over families stops the huge DDoS and DoS groups from deciding the result.

## Rules
1. **Development** uses training and validation parts of repeats 0, 1 and 2 only, with 60,000 training rows and at most 150,000 validation rows.
2. For each idea, the variant with the best mean over both directions, both classifiers (A, B) and all repeats is chosen. For A the mean covers both label budgets.
3. A variant goes to the test part only if that mean beats the comparison by at least 1 point. Otherwise the idea is reported as not helping.
4. Chosen variants, code and this file are then frozen. The test part is scored once, with 200,000 training rows and five repeats.
5. On the test part, chosen variants are compared with the baseline using the Phase 5 interval. Results are reported as estimates, not as supported claims.

## Known limits
- "Normal flows only" assumes that someone can supply clean normal traffic. If hidden attacks are in it, B and C may get worse. This is checked for the chosen variants by using unlabelled traffic, attacks included, instead.
- Validation parts of one repeat are test parts of another.

## Changes after writing
- **After development, before the freeze.** Rule 3 did not say which old-network classifier idea C must beat. Averaged over both directions, the best detector (nearest normal flows) caught 48.0%, Random Forest 51.3% and Gradient Boosting 40.3%. It beats their average (45.8%) but not the better one. This was noticed with the results in view, so the stricter reading was taken: C does not go to the test part.
- **Outcome of development:** A goes on with *cluster* (83.5% against 75.5% for random picks). B is dropped (17.9% at best, against 37.5% unchanged). The hidden-attack check applied only to B and C and is not needed.
