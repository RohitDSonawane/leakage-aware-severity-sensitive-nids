# Phase 6: does the detector work on another network?

[← Phase 5](Phase_5.md) · [All documents](../README.md) · [Phase 6B →](Phase_6B.md)

## 1. In one minute

No. We trained four models on one network and tested them on another, in both directions. Every model lost between 46 and 73 points. One reason is that the models had learned details of the network they came from, such as the size of one web page. A small number of labelled flows from the new network brings back much of the loss.

## 2. The question

In [Phase 5](Phase_5.md) the best models scored almost 99%. But they were trained and tested on the same network. In real use, a detector is trained in one place and installed in another. Does it still work there?

We wrote down four questions and a prediction for each before testing:

| Test | Question | We expected |
|---|---|---|
| T7a | Is performance lost on another network? | A large loss |
| T7b | Does repaired training data transfer better than the original data? | Yes |
| T7c | Does it help to remove three measurements that describe the set-up (the port and two window sizes)? | Yes |
| T7d | Once a few new flows are labelled, is the old data still useful? | Yes with 200 labels, no with 10,000 |

**How to read the scores.** All scores are macro-F1: the plain average over seven groups, which are normal traffic and six attack families. The [overview](../01_Overview.md#two-ways-to-score) explains it with an example. A "point" is one percentage point.

## 3. What we did, and why this way

**Two networks.** We used the repaired 2017 data (code R17) and the repaired 2018 data (R18, 63,195,145 flows). The same researchers repaired both, with the same tool. So a loss cannot come from a change of tool.

**A fair comparison.** The 2018 attacks might simply be harder. So we never compare a 2017 test with a 2018 test. We take *the same 2018 test flows* and ask two models: one trained on 2018 ("at home") and one trained on 2017 ("away"). The loss is the difference.

**Five test rounds.** Each dataset is cut into five parts. Each part is the test once, and the five results are counted together. One round alone can mislead: for Gradient Boosting going from 2017 to 2018, the five rounds gave 14.8%, 29.1%, 31.5%, 29.2% and 32.4%. The website replays the first round, so it shows 14.8% beside the overall 28.3%.

**No help from the new network.** The settings of an away model were never adjusted on the other network, however poor the result.

**Plan before result.** The plan was written first. Its checksum, a fingerprint that changes if the file changes, was saved 12 seconds before the test part was opened. The times come from our own computer.

## 4. What we found

### The loss is large everywhere

| Model | On 2018: trained at home | On 2018: trained on 2017 | On 2017: trained at home | On 2017: trained on 2018 |
|---|---|---|---|---|
| Random Forest | 97.5% | **32.6%** | 98.9% | **25.6%** |
| Gradient Boosting | 95.9% | **28.3%** | 98.8% | **52.7%** |

*All five test rounds together. The [report](../../NIDS_Project/v2/reports/Phase6_Cross_Dataset_Report.md) has all four models.*

Random Forest is the best model at home on both networks, and the worst of the four from 2018 to 2017. **A good home score does not tell you how a model does elsewhere.**

### Only the first prediction was confirmed

| Test | What we saw | Verdict |
|---|---|---|
| T7a, loss | 46 to 73 points | **Supported** in all 8 tests |
| T7b, repaired data | Better on average for all four models, by 3 to 19 points | Inconclusive |
| T7c, three measurements removed | *Worse* on average in all four cases, by 2 to 24 points | Inconclusive |
| T7d, old data beside new labels | Better on average in all nine cases, by 0.2 to 21 points | Inconclusive |

"Inconclusive" means that the five rounds differ too much to decide.

### Why it fails: the example of Hulk

Hulk is an attack tool that requests a web page again and again until the server is overloaded. The server's reply is as large as that page.

- In 2017 a typical Hulk flow carried **11,595 bytes** back from the server. In 2018 it carried **935**. Same tool, different web page.
- Of 5,000 Hulk flows from 2018, the 2017 models flagged **0%**.
- Then we changed only the reply sizes in those flows to 2017 values. Random Forest now flagged **99.9% to 100%** of them, and Gradient Boosting **41% to 86%**, over three rounds.

Nothing else in the flows was changed. So the models had partly learned the size of the old page.

**But size is not the whole reason.** We also trained Gradient Boosting without the reply sizes. It still found **0%** of the 2018 Hulk flows, in all three rounds. So there are other reasons too.

These checks were made afterwards and did not use the test part. They are *exploratory*: they help to explain the result, but they were not planned tests.

### What helps

**A few labels from the new network.** Someone looks at some flows and marks each one as normal or as an attack. We add these to the 2017 data and train again:

| Labelled 2018 flows, picked at random | Random Forest | Gradient Boosting |
|---|---|---|
| 0 | 32.6% | 28.3% |
| 200 | 69.6% | 68.7% |
| 2,000 | 85.7% | 80.1% |
| 10,000 | 91.7% | 88.4% |

*Tested on 2018, all five rounds together. Exploratory.*

**Setting the alarm level again, but only for false alarms.** A model gives each flow a suspicion value. The alarm level decides how suspicious a flow must be. We aimed for false alarms on 1% of normal flows:

| Gradient Boosting from 2017, on 2018 traffic | False alarms | Caught, share of all attack flows | Caught, average of six families |
|---|---|---|---|
| Alarm level set on 2017 traffic | 11.3% | 24% | 70% |
| Alarm level set again on normal 2018 traffic | 0.9% | 5% | 26% |

The new level repairs the false alarms, not the detection. The last two columns differ because the largest attack families are caught least.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| The official download was too slow | Used a copy from Kaggle. Names, sizes and checksums of all ten files match the official ones |
| 63 million flows do not fit in the memory of our PC | Kept 2,960,641 flows. Each one counts for the number of flows it stands for, so the scores are estimates for all 63 million |
| The loss was so large that it looked like a fault in the data | Compared the same attacks in both years. Columns and units were right; the attacks really look different |
| A small rehearsal, without the test part, printed rough scores before the checksum was saved | Changed nothing afterwards, and wrote it down in the plan |
| Three of four predictions were not confirmed | Reported them as they are |

## 6. What changed because of it

- **A set-up step.** The final detector must get to know each new network: first some local labels, then a new alarm level.
- **[Phase 6B](Phase_6B.md)** was added to find out how to choose the labelled flows well.
- **The website** in [Phase 8](Phase_8.md) shows this result as its main story: it works, it breaks, it recovers.
- **A third network** (the optional NetFlow data) was left out, because the main answer was already clear.

## 7. What it does not show

- **Not every network.** Both recordings come from the same research group, with similar attack tools. A truly foreign network could be harder.
- **Not one single cause.** The 2018 data contains tools that 2017 does not have. One of them, HOIC, makes up 31% of the 2018 attack flows. So part of the loss is new attacks, not only a new set-up.
- **Not how many labels a real site needs.** In this data about 1 flow in 18 is an attack, so 200 random flows contain about 11. Real networks have far fewer attacks.
- **Not "no effect" for T7b, T7c and T7d.** Our data cannot decide.
- **Not a new discovery that transfer fails.** Cantone et al. (IEEE Access, 2024) tested transfer between these two networks before us. Our part is the matched comparison of original and repaired training data, the new alarm level and the number of labels.

## 8. Where the evidence is

| What | Where |
|---|---|
| Plan | [Phase6_Design.md](../../NIDS_Project/v2/reports/Phase6_Design.md) |
| Report with full tables | [Phase6_Cross_Dataset_Report.md](../../NIDS_Project/v2/reports/Phase6_Cross_Dataset_Report.md) |
| Scores, intervals and verdicts | [analysis.json](../../NIDS_Project/v2/results/phase6/analysis.json) |
| Size of the 2018 data and of the sample | [pool.json](../../NIDS_Project/v2/results/phase6/pool.json) |
| Checksums, and the time the test was opened | [freeze.json](../../NIDS_Project/v2/results/phase6/freeze.json), [test_openings.log](../../NIDS_Project/v2/results/phase6/test_openings.log) |
| Hulk example | [side_hist.json](../../Presentation/src/side_hist.json), [side_swap.json](../../Presentation/src/side_swap.json), made by [side_checks.py](../../Presentation/src/side_checks.py) |
| Code | [src/transfer](../../NIDS_Project/v2/src/transfer) |
