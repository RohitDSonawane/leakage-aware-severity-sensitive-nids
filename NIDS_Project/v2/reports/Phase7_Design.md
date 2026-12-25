# Phase 7 design: does the cost of mistakes change which model is best?

Written 25 December 2026, before any cost was computed. The confusion matrices of Phases 5 and 6 were already known, so the plan is not blind to the error counts. No model is trained and no test row is scored again.

## Question
Test T6 of the paper: what share of model pairs changes rank when mistakes are priced by severity? Margin: 0.10 of pairs.

## Cost per flow
Expected cost = sum over true and predicted families of (share of that family in traffic) x (chance of that prediction) x (cost), as in Eq. (2) of the paper.

| Outcome | Cost | Source |
|---|---|---|
| Correct | 0 | Paper |
| False alarm | 1 | Paper |
| Missed port scan | 10 to 100 | Paper |
| Missed DoS, DDoS or web attack | 100 to 1,000 | Paper (DDoS placed with DoS) |
| Missed infiltration | 10,000 to 100,000 | Paper |
| Missed brute force | 100 to 1,000 | **Provisional** |
| Missed Bot or Heartbleed | 1,000 to 10,000 | **Provisional** |
| Attack flagged under the wrong family | 1 | **Our choice**: the alarm was raised, so the cost is wasted checking |

## Grid
- **Cost rules (3):** every mistake costs 1; inverse frequency (a mistake on a family costs benign flows / that family's flows in the test data); severity as above.
- **Attack rates (4):** 1 in 100,000, 10,000, 1,000 and 100 flows.
- **Severity levels (5):** all bands move together from their low to their high end on a log scale.
- **Attack mix:** the six scored attack families in equal shares.

## Primary test
- Models LR, DT, RF, GB: six pairs. Data: R17 with split P3, five repeats added together.
- Reference order: macro-F1 over seven families, the project's main score.
- Primary quantity: share of (pair, attack rate, severity) combinations, 6 x 4 x 5 = 120, in which the severity cost reverses the macro-F1 order.
- Verdict against 0.10 with the Phase 5 rule (jackknife over repeats, widened interval). One test, so no Holm correction.
- A share can move in jumps, so a second count is given: **clear swaps**, where the 95% intervals of both the macro-F1 difference and the cost difference exclude zero, in opposite directions.

## Other results (no verdict)
1. The same share with accuracy as the reference, and for the two other cost rules.
2. Other settings: O17-L P3; R17 with the time split P4; 2017 to 2018, 2018 to 2018, 2018 to 2017.
3. Infiltration added as 1% of attacks. Its recall rests on 36 flows, so it is separate.
4. Open bands: Brute Force in 2 bands and Bot in 3 (six combinations); wrong-family cost 0 and 10; the dataset's own attack mix.
5. Alarm levels: default decision, 1% and 0.1% false alarms. Which is cheapest at each attack rate? Here only "missed or caught" is priced.
6. After adaptation (Phase 6B): cost before and after 200 and 2,000 smart labels.
7. Alerts per day and the share of alerts that are real, at 10 million flows a day (the paper's example).

## Limits known in advance
- Costs and attack rates are not from a real operator. The guide has not approved the provisional bands. The result is a range, not a price.
- With four models there are only six pairs.
