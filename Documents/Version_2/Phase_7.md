# Phase 7: does the price of mistakes change which model is best?

[← Phase 6B](Phase_6B.md) · [All documents](../README.md) · [Phase 8 →](Phase_8.md)

## 1. In one minute

We cannot say. When mistakes have a price, 31% of our model comparisons change their order, but with only four models the uncertainty is very large. The more useful result is a different one: how strict the alarm should be depends on how common attacks are. Some prices are provisional and are waiting for the guide's approval.

## 2. The question

**T6:** If we rank models by the *cost* of their mistakes instead of by macro-F1, how often does the order of two models change? We agreed in advance that more than 10% would be important.

## 3. What we did, and why this way

We took the saved test answers of Phases 5 and 6 and gave each mistake a price. Nothing was trained or tested again.

**The price of missing one attack flow** (one false alarm = 1):

| Attack | Price | Status |
|---|---|---|
| Port scan | 10 to 100 | Fixed in the plan |
| DoS, DDoS, web attack | 100 to 1,000 | Fixed in the plan |
| Infiltration (separate check only) | 10,000 to 100,000 | Fixed in the plan |
| **Brute force** | 100 to 1,000 | **Waiting for the guide's approval** |
| **Bot, Heartbleed** | 1,000 to 10,000 | **Waiting for the guide's approval** |

**Why ranges and not one price?** In [version 1](../Version_1/Stage_E.md) the prices went from 1 to 24, and we had chosen them ourselves. Nobody knows the exact price of a missed attack. So we tried five levels from the low to the high end, and looked at which conclusions hold for all of them.

**Why the share of attacks matters.** Suppose a model misses 1 in 100 attacks and raises 1 false alarm per 1,000 normal flows. With many attacks, the misses are expensive. With almost no attacks, nearly the whole cost is false alarms. So we tried four shares, from 1 attack in 100 flows to 1 in 100,000.

Six pairs of models × 4 shares × 5 price levels = **120 comparisons**.

## 4. What we found

**T6: inconclusive.** The order changes in 37 of 120 comparisons (31%). The 95% interval runs from below 0% to 86%. With four models there are only six pairs, so one pair moves the result by up to 17 points. The three provisional prices matter little here: other choices for brute force and Bot gave 29% to 32%.

**Gradient Boosting was cheapest in 17 of 20 settings** on its home network, Random Forest in the other 3, where attacks are rarest. Why, when both have nearly the same macro-F1?

| At home, all five test rounds | Gradient Boosting | Random Forest |
|---|---|---|
| Attack flows missed completely (called normal) | 226 | 431 |
| Missed or given the wrong name | 247 | 440 |
| Web attacks missed, of 104 | 8 | 14 |

The difference in web attacks is only six flows, so this is a preference, not a proven win.

**How strict should the alarm be?** Cost per million flows, Gradient Boosting at home, middle prices. The cheapest choice in each row is bold:

| Attacks in the traffic | No detector | Normal decision | 0.1% false alarms | 1% false alarms |
|---|---|---|---|---|
| 1 in 100,000 | 7,431 | **116** | 969 | 10,251 |
| 1 in 10,000 | 74,314 | **483** | 1,061 | 10,250 |
| 1 in 1,000 | 743,135 | 4,160 | **1,980** | 10,241 |
| 1 in 100 | 7,431,352 | 40,926 | 11,168 | **10,150** |

**Look at the first row.** When attacks are very rare, an alarm level with 1% false alarms costs more than having *no detector at all*. With 10 million flows a day it gives about 102,600 alerts, of which 0.1% are real.

This puts Phase 6B in a new light. "98% of attacks noticed at 1% false alarms" sounds excellent, but it is only useful where attacks are common enough.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| Three prices have no approved value | Used provisional ones, tried the alternatives, and marked them everywhere |
| We knew how many mistakes each model makes before writing the plan | Said so in the plan. It is not a blind test |
| The checksum of the plan was saved **together with** the result, not before it | Stated here openly. The plan says it was written first, but the evidence for this is weaker than for Phases 6 and 6B |
| 200 labels did not lower the cost much from 2018 to 2017, mainly because Bot had no labelled example | Reported. 2,000 labels brought the cost close to a model trained at home |

## 6. What changed because of it

- **Gradient Boosting is the default model** of the final system.
- The alarm level is **adjustable**, with a guide based on the expected share of attacks.
- The start setting is the normal decision, not 1%.

## 7. What it does not show

- **Real money.** Prices and attack shares are assumptions, not data from a company. Only the comparisons mean something.
- **That price never matters, or always matters.** T6 is open.
- **That Gradient Boosting is the best model.** On the new network, other models were cheapest in some settings.
- "Wrong name costs 1" is our own choice. Prices of 0 and 10 gave the same 31%.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan | [Phase7_Design.md](../../NIDS_Project/v2/reports/Phase7_Design.md) |
| Report | [Phase7_Severity_Report.md](../../NIDS_Project/v2/reports/Phase7_Severity_Report.md) |
| All numbers | [phase7/analysis.json](../../NIDS_Project/v2/results/phase7/analysis.json) |
| Missed flows (226 and 431) | Added up from [phase5/final](../../NIDS_Project/v2/results/phase5/final) |
| Prices | [severity.json](../../NIDS_Project/v2/configs/severity.json) |
| Code | [src/severity](../../NIDS_Project/v2/src/severity) |
| Tests | [test_severity.py](../../NIDS_Project/v2/tests/test_severity.py) |
