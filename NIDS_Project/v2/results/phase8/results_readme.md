# What is inside `site/data/results.json`

For the author of the page. Written by `python export_site.py results`, which reads saved results only. Percentages run from 0 to 100 with full precision. `null` means the value was never saved, or that no such flow exists. Model names: LR Logistic Regression, DT Decision Tree, RF Random Forest, GB Gradient Boosting (the demo uses GB).

## `demo` and `all5`

`demo` is split 0, the one that plays on the page. `all5` adds up the five splits, which is the figure in our reports. Show both together.

| Key | Meaning |
|---|---|
| `macro_f1` | Score over seven families (Benign and the six scored attacks) |
| `recall` | For each attack family, % of flows flagged as *any* attack at the normal setting. Infiltration in `demo.home_2017` is one single flow |
| `recall_avg` | Average of the six scored families (DoS, DDoS, Brute Force, Web Attack, Bot, Port Scan) at the normal setting |
| `false_alarms` | % of normal flows flagged at the normal setting |
| `flows` | Flows in the test part. For 2018 these are weighted to the full network |
| `alarm["0.01"]`, `alarm["0.001"]` | The same at a level aimed at 1% or 0.1% false alarms, **set again on the tested network**. `false_alarms` is what really happened on the test part. `null` for the label models at 0.1%: Phase 6B did not save it |
| `alarm_carried` | Home model only: the level set on 2017 and used unchanged on 2018 |
| `source` | Files the numbers come from |

Watch out: `home_2018` with the carried level notices more attacks (70% on average) but raises 11% false alarms. That is not a success.

## `story.v1` (first version of the project)

| Key | Meaning |
|---|---|
| `accuracy`, `macro_f1` | 99.85 and 89.84 (macro-F1 0.898, over 15 labels) |
| `test_flows`, `right`, `wrong` | Plain counts behind the accuracy |
| `critical_caught`, `critical_total` | 5 of 6: Heartbleed 1 of 1, Infiltration 4 of 5 found under the right name. Six flows are too few to be a detection rate |
| `worst_class` | Name, flows caught, flows in total, recall |

Do not compare 89.84 directly with later scores: version 1 used 15 labels, version 2 seven families.

## `story.bot_labels` (wrong labels in the original data)

| Key | Meaning |
|---|---|
| `server_flows_original` | Friday flows with the attackers' own server in the original files: how many were called benign, how many Bot |
| `server_flows_repaired` | The same in the repaired files. "Attempted" means the attack got no result; our main rule counts it as normal |
| `bot_f1` | F1 for the Bot family by model, original and repaired data |
| `unseen_pc` | Bot flows found on an infected PC the model had never seen: `caught` of `total` |

## `story.repair`

| Key | Meaning |
|---|---|
| `models` | Macro-F1 on original and repaired data, difference in points, 95% interval, verdict |
| `flows` | Flows per family in each dataset. The original and repaired 2017 files are different cuts of the same recording |
| `without_bot` | The difference in points when Bot is left out: nearly nothing remains |
| `old_model_on_repaired` | Trained on the original, tested on the repaired files |
| `splits_gb` | GB score by way of splitting the data |

## `story.transfer` (another network)

| Key | Meaning |
|---|---|
| `scores` | `2017_on_2018` means trained on 2017, tested on 2018 |
| `loss` | Points lost against a model trained on the tested network, with 95% interval and verdict |
| `gb_each_split` | GB score in each of the five splits; the first is the demo |
| `typical_flow` | Median bytes sent back by the victim in a DoS Hulk flow: the same tool, another victim page. Measured over all rows of each dataset |
| `slowed_5x_at_home` | Score at home when attack flows are stretched five times |

## `story.tools_unseen`
Per attack tool that was left out of the training: `flows`, and % flagged at the normal setting and at the 1% level, for GB and RF.

## `story.labels_curve`

| Key | Meaning |
|---|---|
| `labels` | X values: 0, 200, 2,000, 10,000 labelled 2018 flows |
| `random` | Score with randomly picked labels plus the 2017 data |
| `smart` | Labels picked one per group of similar flows, plus the 2017 data. This is what the demo uses. 10,000 was not run |
| `without_old_data` | Random labels alone |
| `smart_against_random` | Difference in points with 95% interval. **Every interval includes zero**, so smart is not proven better |
| `trained_on_2018` | The ceiling: a full 2018 training sample |

## `story.alarm_cost`

GB at home, middle prices, only "caught or missed" priced.

| Key | Meaning |
|---|---|
| `attack_rates` | Share of flows that are attacks: 1 in 100,000 up to 1 in 100. All lists below follow this order |
| `settings` | `normal`, `0.001`, `0.01`: false alarms, average recall, cost per million flows, alerts per day at `flows_per_day`, and % of alerts that are real |
| `no_detector` | Cost per million flows if nothing is ever flagged |
| `cheapest` | The cheapest choice for each attack rate |
| `miss_cost` | Price of missing one flow, by family; one false alarm costs 1 |
| `status` | The prices are provisional. Say so on the page |

## `story.verdicts`
One entry per planned test, T1 to T7d. `counts` are the saved verdicts of its `comparisons`. `verdict` is "supported" only if more than half of them are supported. `effect_min` and `effect_max` give the range in `unit`; `margin` is the smallest difference we cared about, fixed beforehand. "Inconclusive" means the data cannot decide; it does not mean "no".

## Added after the first review (`python package_site.py pack`)

`export_site.py results` alone writes the file without these keys. Run `package_site.py pack` after it.

| Key | Meaning |
|---|---|
| `story.repair.supported` | `models` of `tested` whose gain on repaired data was supported (T1) |
| `story.bot_labels.attempted` | R17 flows labelled "Botnet - Attempted" (`counted_as_normal`), "Botnet" (`counted_as_bot`) and both together (`all`) |
| `story.transfer.size_swap` | % of 2018 DoS Hulk flows flagged by the 2017 GB model as they are, with the victim's 2017 reply sizes, and with 2017 times. `demo` is split 0. **Only splits 0, 1 and 2 were run**: with 2017 sizes they give 86.1, 40.9 and 52.1, so do not show 86 alone. `all5` is `null`. Validation rows |
| `story.transfer.size_swap.*.model_without_reply_sizes` | The same test for a model trained without the reply-size features: it still finds 0% of 2018 Hulk |
| `story.transfer.without_size_features` | Macro-F1 **at home on 2017** without any packet-size feature, for the demo split and all five. `on_2018` is `null`: never measured |

## Other files in this folder

| File | Contents |
|---|---|
| `opening.json` | The one scoring of the test part: proof, live against batch. Its `sample_against_full` uses the **old** weights; the corrected comparison is in `package.json` |
| `package.json` | Weight correction, sample against saved results, checksums of the unpacked files |
| `soak.json`, `soak_run.txt` | The 30-minute run and the burst, with a note on how the run ended |
| `acceptance.json` | Acceptance tests 1, 3, 5, 6 and 7 |
