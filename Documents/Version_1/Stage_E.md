# Stage E: how bad is each mistake?

[← Stage D](Stage_D.md) · [All documents](../README.md) · [Phase 0 →](../Version_2/Phase_0.md)

## 1. In one minute

Missing a break-in is worse than missing a port scan, but ordinary scores treat both the same. We sorted the attacks into four levels of danger and gave each kind of mistake a price. Three quarters of the total cost came from false alarms. The prices were our own judgement, and with other prices the total changed by up to 3.53 times.

## 2. The question

How well does the model do if serious mistakes count more than harmless ones?

## 3. What we did, and why this way

We used the finished test answers from [Stage D](Stage_D.md). Nothing was trained or tested again.

**Four levels of danger**, by the harm an unnoticed attack can do to secrecy, correctness and availability:

| Level | Attacks | Test flows | Price if missed |
|---|---|---|---|
| Critical | Heartbleed, Infiltration | 6 | 24 |
| High | DoS, DDoS, Bot | 48,556 | 12 |
| Moderate | Password guessing, web attacks | 1,693 | 6 |
| Low | Port scan | 13,604 | 3 |

A false alarm costs 1 to 4, depending on how serious the alarm sounds. The wrong name within the same level costs 1. A missed attack costs more than an attack with the wrong level, because in the second case somebody at least looks.

**Example.** An Infiltration flow called "normal" costs 24. Called "port scan", it costs 16: there is an alarm, but it looks harmless.

Because we chose the prices ourselves, we also tried four other sets of assumptions.

## 4. What we found

| Level | Given the right level | Passed as normal |
|---|---|---|
| Critical | 5 of 6 (83.3%) | 1 |
| High | 99.97% | 9 |
| Moderate | 99.59% | 7 |
| Low | 99.96% | 1 |

- **Total cost: 1,344 points**, or 0.003555 per flow.
- **74.8% of the cost came from false alarms.** They are cheap, but there were 433 of them against 18 missed attacks.
- **The total depends on the prices:**

| Assumption | Total cost |
|---|---|
| Missed attacks cheaper | 1,235 |
| Our prices | 1,344 |
| SQL injection counted as Critical | 1,344 |
| Missed attacks more expensive | 1,556 |
| False alarms four times as expensive | 4,359 |

The highest total is 3.53 times the lowest.

## 5. What went wrong, and how we handled it

**Three sentences in the reports are stronger than the evidence.** The numbers in them are right. The reports stay as they are, because their checksums are part of the record. Please read them like this:

| The report says | A careful reading |
|---|---|
| The model catches "the vast majority" of critical attacks | It caught 5 of 6. With so few, the true rate could be anywhere between 36% and 99.6% |
| The cost is "per incoming network packet" | It is per **flow** |
| The model is "real-time capable" | Only the calculation in one batch was timed. The first live-style test came in [Phase 8](../Version_2/Phase_8.md), and there the delay limit was missed |

**One saved checksum no longer matches.** The Stage E record lists ten files. Nine are unchanged. The tenth, `stage_d_decision_record.json`, was changed on 10 December 2026, when paths from our own computer were removed. No result in it changed.

## 6. What changed because of it

[Phase 7](../Version_2/Phase_7.md) asks the question again in a better way: four models instead of one, ranges of prices instead of one list, and different shares of attacks in the traffic.

## 7. What it does not show

- **Whether prices change which model is best.** Only one model was priced.
- **Real money.** The points are a ranking we made, not measured damage. No security professional has checked them.
- **A reliable rate for critical attacks.** Six flows are too few.

## 8. Where the evidence is

| What | Where |
|---|---|
| Levels and detection rates | [E1 report](../../NIDS_Project/data/stage_e/E1_tier_recall_report.md) |
| Prices and total | [E2 report](../../NIDS_Project/data/stage_e/E2_cost_matrix_report.md) |
| Side by side with ordinary scores | [E3 report](../../NIDS_Project/data/stage_e/E3_dual_stream_report.md) |
| Other prices | [E4 report](../../NIDS_Project/data/stage_e/E4_sensitivity_report.md) |
| Decisions and checksums | [Stage E record](../../NIDS_Project/data/stage_e/stage_e_decision_record.md) |
| Code | `stage_e1` to `stage_e5` in [scripts](../../NIDS_Project/scripts) |
