# Phase 7: does the cost of mistakes change which model is best?

25 December 2026. Status: **complete, with provisional costs.** The cost levels for brute force, Bot and Heartbleed still need the guide's approval.

Numbers come from `../results/phase7/analysis.json`; rules are in the [design](Phase7_Design.md). No model was trained and no test row was scored again. R17 and R18 are the repaired 2017 and 2018 datasets.

## 1. Main answers

| Question | Answer |
|---|---|
| Does severity cost change the model ranking? (T6, margin 10% of pairs) | **Inconclusive.** 31% of comparisons change order (37 of 120), but the 95% interval runs from below 0% to 86% |
| Which model is cheapest on its own network? | **Gradient Boosting** in 17 of 20 cost settings; Random Forest in the other 3, where attacks are rarest |
| Do the unapproved cost levels matter for T6? | Little: 29% to 32% in all six combinations tried |
| What does cost add in practice? | It shows **how strict the alarm should be**. When attacks are very rare, a 1% false-alarm level costs more than having no detector |

## 2. Test T6
Macro-F1 order on R17, split P3: RF 98.85%, GB 98.80%, LR 97.17%, DT 96.21%.

| Pair | Combinations that change order | Why |
|---|---|---|
| LR and DT | 100% | LR has the better macro-F1, but raises 1,966 false alarms against 726, and misses more port scans |
| RF and GB | 85% | Nearly equal macro-F1; GB misses fewer attacks in five families |
| The other four pairs | 0% | The better model is better on both measures |

- Shares in the single repeats: 13%, 27%, 18%, 1% and 32%. With only six pairs, one pair moves the result by up to 17 points.
- **Clear swaps**, where both differences are beyond their own uncertainty: **none**. The swaps happen between models that are close on at least one measure.
- Against plain accuracy instead of macro-F1, only 2.5% of comparisons change order.

| Setting | Severity cost changes the macro-F1 order | Clear swaps |
|---|---|---|
| 2017, main split | 31% | 0% |
| 2017, time split | 23% | 0% |
| 2017 original data | 8% | 0% |
| 2018 → 2018 | 14% | 0% |
| 2017 → 2018 | 30% | 0% |
| 2018 → 2017 | 41% | 6% |

**Other cost rules on the main setting:** 21% when every mistake costs the same, 29% with inverse frequency. So a good part of the change comes from using attack rates at all, not from severity.

**Checks on assumptions:** wrong-family cost 0 or 10: 31% both. Dataset's own attack mix: 23%. Infiltration as 1% of attacks: 47%, but that rests on 36 flows.

## 3. Cost on the home network
Cost per million flows at the middle severity, 2017 main split (1 = one false alarm):

| Attacks in traffic | LR | DT | RF | GB |
|---|---|---|---|---|
| 1 in 100,000 | 1,380 | 554 | **113** | 116 |
| 1 in 10,000 | 2,699 | 1,440 | 766 | **483** |
| 1 in 1,000 | 15,889 | 10,307 | 7,296 | **4,161** |
| 1 in 100 | 147,790 | 98,968 | 72,602 | **40,942** |

The gap between RF and GB rests on few mistakes: 14 against 8 missed web attacks, out of 104.

## 4. How strict should the alarm be?
Gradient Boosting at home, middle severity, only "caught or missed" priced:

| Attacks in traffic | No detector | Default decision | 0.1% false alarms | 1% false alarms |
|---|---|---|---|---|
| 1 in 100,000 | 7,431 | **116** | 969 | 10,251 |
| 1 in 10,000 | 74,314 | **483** | 1,061 | 10,250 |
| 1 in 1,000 | 743,135 | 4,160 | **1,980** | 10,241 |
| 1 in 100 | 7,431,352 | 40,926 | 11,168 | **10,150** |

- The best alarm level depends on how common attacks are. The system needs an adjustable level, not a fixed 1%.
- At 1 attack in 100,000 flows and 10 million flows a day, the default decision gives about 845 alerts a day, of which 12% are real. At the 1% level it is about 102,600 alerts, of which 0.1% are real.

## 5. On a new network
Cost per million flows, alarm level reset to 1% false alarms:

| Direction and model | Attacks | No labels | 200 smart labels | 2,000 smart labels | Trained at home |
|---|---|---|---|---|---|
| 2017 → 2018, RF | 1 in 1,000 | 111,687 | 14,173 | 10,725 | 8,903 |
| 2017 → 2018, GB | 1 in 1,000 | 325,747 | 24,936 | 13,747 | 10,069 |
| 2018 → 2017, RF | 1 in 1,000 | 672,598 | 358,471 | 10,297 | 9,509 |
| 2018 → 2017, GB | 1 in 1,000 | 608,732 | 546,132 | 10,087 | 10,241 |

- **200 labels are not always enough.** In 2018 → 2017 the cost stays high, mainly because Bot, one of the dearest families, had no labelled example. 2,000 labels bring the cost close to a home-trained model in both directions.
- With attacks at 1 in 100,000 flows, every column in this table's settings costs more than no detector (7,431), because of the 1% false alarms. This corrects the impression Phase 6B may give: high recall at 1% false alarms is not enough by itself.

## 6. Limits
- Costs and attack rates are assumptions, not data from a real operator. Only comparisons matter, not the amounts.
- Four models give six pairs, too few for a firm answer to T6.
- The confusion matrices were known before the plan was written.
- "Wrong family costs 1" is our own choice; the paper does not define it.
- Equal attack shares give weight to rare families with few test flows (104 web attacks).

## 7. What this changes in the final system
1. **Gradient Boosting is the first choice**, with Random Forest as a faster second.
2. **An adjustable alarm level**, with a guide based on the expected attack rate.
3. **Up to 2,000 labels at set-up**, and a warning for attack families without any local example.
4. **Severity page:** move the attack rate and cost, and watch the cheapest model and level change.

## 8. For the guide to confirm
| Attack | Provisional cost of missing one | Same level as |
|---|---|---|
| Brute force | 100 to 1,000 | DoS and web attacks |
| Bot | 1,000 to 10,000 | Between DoS and infiltration |
| Heartbleed | 1,000 to 10,000 | Between DoS and infiltration (not used in the main score) |

If these change: edit `configs/severity.json` and run `src/severity/analyse7.py`, which takes seconds. Tests: `tests/test_severity.py`; they reproduce the paper's worked example.
