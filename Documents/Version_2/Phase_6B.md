# Phase 6B: can the detector learn a new network from a few examples?

[← Phase 6](Phase_6.md) · [All documents](../README.md) · [Phase 7 →](Phase_7.md)

## 1. In one minute

Yes, to a large degree. With 200 labelled flows from the new network, the score rises from 28% to 79% for Gradient Boosting and from 33% to 79% for Random Forest. Choosing *which* flows to label by grouping similar ones gave higher averages than picking at random, but we could not confirm this difference. Two other ideas failed.

*All five test rounds together, from 2017 to 2018.*

## 2. The question

[Phase 6](Phase_6.md) showed that a detector fails on another network. How can it be adapted with as little work as possible?

**Everything in this phase is exploratory.** We already knew the 2018 results when we had these ideas. A firm claim would need a third network.

## 3. What we did, and why this way

| Idea | In plain words | Needs from the new network |
|---|---|---|
| **A. Smart labelling** | Sort 50,000 flows into groups of similar flows. A person labels one flow from each group | 200 or 2,000 labels |
| **B. Local normal** | Describe each flow by how unusual it is *for this network* | Normal traffic only |
| **C. Anomaly detector** | Learn only what is normal and report everything else | Normal traffic only |

**Why grouping may help.** Suppose you may look at 200 of 50,000 letters. Picked at random, most are the same advertisement. If you first sort them into 200 piles and open one of each, you see every kind.

Each idea was first tried on practice data. Only an idea that beat its rival by at least 1 point was allowed to use the test part.

## 4. What we found

**Idea A.** Macro-F1 over seven families, all five test rounds together:

| Direction | Model | No labels | 200 random | 200 smart | 2,000 smart | Trained at home |
|---|---|---|---|---|---|---|
| 2017 → 2018 | Random Forest | 32.6% | 65.8% | **78.6%** | 85.7% | 97.5% |
| 2017 → 2018 | Gradient Boosting | 28.3% | 68.9% | **78.7%** | 82.3% | 95.9% |
| 2018 → 2017 | Random Forest | 25.6% | 64.6% | **75.6%** | 93.7% | 98.9% |
| 2018 → 2017 | Gradient Boosting | 52.7% | 76.6% | **77.7%** | 93.8% | 98.8% |

- **Labels help a lot.** This is the main result.
- **Smart picks were ahead on average in all eight comparisons**, by 1 to 13 points. But every 95% interval includes zero, so chance is not ruled out.
- **A family without any labelled example usually stays weak.** From 2018 to 2017, the 200 smart labels never included a Bot flow, and Bot was not recognised.

**Noticing an attack is easier than naming it.** Here the alarm level was set so that about 1% of normal flows raise a false alarm. The table shows the share of attacks noticed, as the average over six families:

| Direction | Model | No labels | 200 smart labels |
|---|---|---|---|
| 2017 → 2018 | Random Forest | 66% | **98%** |
| 2017 → 2018 | Gradient Boosting | 26% | **94%** |
| 2018 → 2017 | Random Forest | 28% | **88%** |
| 2018 → 2017 | Gradient Boosting | 43% | **80%** |

**But 1% is not a small number.** The 2018 network has about 6 million normal flows a day. One percent is about 60,000 false alarms every day. [Phase 7](Phase_7.md) looks at what that costs.

**Ideas B and C.** On practice data, idea B scored 18% against 38% without it. Idea C noticed 48% of attacks against 51% for the better old model. Neither went on to the test part.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| The plan did not say *which* old model idea C had to beat. It beat the average of the two, but not the better one | Chose the stricter reading and dropped it. We had already seen the practice scores, so this is written down in the plan |
| The analysis script did not start. Two import lines were swapped after its checksum had been saved | No calculation changed. The file no longer matches its checksum, and the report says so |
| 200 random labels give different scores in Phase 6 (69.6%) and here (65.8%) for the same model | Both are right. Here the labels come from 50,000 pre-selected flows, so it is another random draw |

## 6. What changed because of it

The final system got three new parts:

1. A **set-up step** for each network: collect, group, label, train again, set the alarm level.
2. **Two answers** for each flow: first "attack or not", then "probably this kind", shown as less certain.
3. A **warning** when a family has no local example.

## 7. What it does not show

- **That smart labelling is better.** It was ahead on average, no more.
- **That 200 labels are enough in real life.** Here about 6% (2018) and 24% (2017) of the flows to choose from were attacks. Real networks have far fewer, so 200 labels would find fewer.
- **How long a person needs, or how many mistakes they make.** Our labels came from the dataset.
- **That new attacks would be found.** Labels and test flows come from the same days and attacks.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan. It was written first, and its checksum was saved before the test part was opened | [Phase6B_Design.md](../../NIDS_Project/v2/reports/Phase6B_Design.md), [phase6b/freeze.json](../../NIDS_Project/v2/results/phase6b/freeze.json) |
| Report | [Phase6B_Adaptation_Report.md](../../NIDS_Project/v2/reports/Phase6B_Adaptation_Report.md) |
| Test results | [phase6b/analysis.json](../../NIDS_Project/v2/results/phase6b/analysis.json) |
| Practice results for all ideas | [phase6b/choice.json](../../NIDS_Project/v2/results/phase6b/choice.json) |
| Code | `run6b.py`, `choose6b.py`, `final6b.py`, `analyse6b.py` in [src/transfer](../../NIDS_Project/v2/src/transfer) |
| Tests | [test_adapt.py](../../NIDS_Project/v2/tests/test_adapt.py) |
