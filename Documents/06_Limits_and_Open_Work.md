# Limits and open work

[← Results and answers](05_Results_and_Answers.md) · [All documents](README.md) · Next: [How to run](07_How_to_Run.md)

**This is a tested prototype and a careful measurement, not a product.** Below: what the results do not show, what was not built, and what still needs a decision.

## What we do not claim

| Not claimed | Why |
|---|---|
| The detector stops attacks | It only reports. It blocks nothing |
| It works in a real company | It has only seen recordings of two test networks |
| It catches unknown attacks | With one tool hidden from training, it found no password guessing by that tool at the normal setting |
| It answers at once | A flow is judged when it ends. In the busiest ten seconds one waited 1.31 seconds, over our limit of 1 second |
| 200 labels are enough for any network | Our data has many attacks. Real networks have far fewer, so 200 labels would show fewer of them |
| One model is the best | Two models are nearly equal, and the cost test was inconclusive |

## Limits of the evidence

**The data**
- Two networks, both recorded in test set-ups by the same research group: one week in 2017 and ten days in 2018.
- "Repaired" does not mean perfect. Traces of the recording remain.
- Some attacks are very rare: 104 web attacks, 36 Infiltration flows and 11 Heartbleed flows in the repaired 2017 data. The last two are never part of the main score.

**The method**
- Five test rounds that share training data give wide intervals. That is one reason why nine questions stayed open.
- One round's practice part is another round's test part. Choices were made inside each round, but a few general decisions, such as dropping the genetic algorithm, used all of them.
- Phase 6B is exploratory. A firm claim needs a third network.

**"The plan came first"**

| Phase | What we can show |
|---|---|
| 6 and 6B | The plan was written first. Its checksum was saved 12 and 10 seconds before the test part was opened |
| 7 | The plan says it was written before the costs were computed. Its checksum was saved together with the result, so the evidence is weaker |
| 4, 5 and 8 | The plans say they were written first. No checksum of these plans was saved |

All times come from our own computer, and plans and reports reached Git together. This is good practice, but an outsider cannot fully check it.

**The costs**
- Prices and shares of attacks are assumptions, not data from a company.

## Waiting for the guide's approval

| Question | What we used for now | If the answer changes |
|---|---|---|
| Price of missing brute force, Bot and Heartbleed | 100 to 1,000 for brute force; 1,000 to 10,000 for Bot and Heartbleed | Change one settings file and run Phase 7 again; it takes seconds |
| Main score over seven families, without Infiltration and Heartbleed | Seven | Scores over nine are already saved for Phases 4 and 5 |
| No deep learning | Left out | A new experiment would be needed |

## Planned, but not done

| What | Why not | Effect |
|---|---|---|
| Reading real packets, and checking that the flow tool gives the same values | Needs an 8.8 GB recording and another tool; left for later | We do not know whether live packets would work |
| A lab with our own attacks between isolated computers | It would be a third network that needs its own set-up | No live attack was shown |
| NetFlow data as a third kind of network | The main answer was already clear | Phase 6B stays exploratory |
| Our own repair of the original recordings | Large effort; the main causes were already found | We depend on the repaired releases of others |
| Methods that create new attack examples with a trained generator | Simple methods brought no gain | Not tested |

## Open work

1. **Reduce the delay** and repeat the test with the same limit.
2. **Check the packet step** on a part of the 2017 recording.
3. **Find web attacks on a new network.** So far they are missed when no label shows one.
4. **Test on a third network** to confirm or reject what Phase 6B suggests.
5. **Ask practitioners** about realistic prices and shares of attacks.
6. **Publish the website.** It is built. The terms of the repaired releases are not stated, so their authors must be asked first.
7. **The final demonstration and the project report** (Phases 9 and 10 of our plan) have not started.

## Where the evidence is

Each phase page has a section "What it does not show". The main sources are the limits in the reports of [Phase 5](../NIDS_Project/v2/reports/Phase5_Main_Experiment_Report.md), [Phase 6](../NIDS_Project/v2/reports/Phase6_Cross_Dataset_Report.md), [Phase 6B](../NIDS_Project/v2/reports/Phase6B_Adaptation_Report.md), [Phase 7](../NIDS_Project/v2/reports/Phase7_Severity_Report.md) and [Phase 8](../NIDS_Project/v2/reports/Phase8_System_Report.md).
