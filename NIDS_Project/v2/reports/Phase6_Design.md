# Phase 6 design: does the detector work on another network?

Written 24 December 2026, **before any 2018 score was computed.** Only labels and row counts of the 2018 data had been seen. Later changes are listed at the end.

## Data
- **R17:** repaired CICIDS2017. **R18:** repaired CSE-CIC-IDS2018, 63,195,145 flows on ten days. Both are CNS-2022 releases made with the same flow tool and have the same columns. **O17-L:** original CICIDS2017.
- R18 came from a Kaggle copy because the official server was too slow. File names, sizes and CRC-32 equal the official zip.
- **Families:** the same seven as in Phase 5. "Infiltration - NMAP Portscan" counts as Port Scan, as in 2017. "Attempted" flows count as benign, as in Phase 5. This includes 298,874 failed FTP attempts, so R18 has no successful FTP attack.
- **Heartbleed** does not occur in R18. Infiltration (289 flows) is reported as counts only.
- The two datasets come from the same research group and use similar tools. This is a **near** transfer test, not proof for any network.

### Fold and sample for R18
- A conversation keeps one of five folds. Repeat r tests on fold r and validates on fold r+1, as in P3.
- Each fold keeps at most 400,000 benign flows and 40,000 flows per attack tool, drawn at random. Every kept flow has a weight equal to the number it stands for, so all counts and scores are estimates for the full 63 million flows.

## Questions, predictions and verdicts

Main score: macro-F1 over seven families, pooled over five test folds, with the Phase 5 interval, margin rule and Holm correction. Margin: 1 point.

| Test | Effect measured | Prediction |
|---|---|---|
| **T7a** loss | Home-trained minus away-trained model, on the same test flows, both directions, 4 models | Large loss |
| **T7b** repair | R17-trained minus O17-L-trained, tested on R18. Tested both ways | Repaired training transfers better |
| **T7c** setup details | Without destination port and initial windows, minus all 78, away test. Tested both ways | Improves transfer |
| **T7d** few labels | 2017 data plus n labelled R18 flows, minus those n flows alone. n = 200, 2,000, 10,000. Tested both ways | 2017 data helps at 200, not at 10,000 |

T7b mixes better labels with a different flow tool, because R18 was made with the repaired tool. Phase 5 showed that the tool alone matters. It therefore answers "which 2017 release should one train on", not "why".

**Transfer retention** follows the paper: cross-dataset F1 divided by in-dataset F1. Because the two test sets differ in difficulty, a second ratio uses the home-trained model on the same test flows. Both raw scores are always shown.

## Runs, for each of five repeats
| Part | Content |
|---|---|
| Transfer | R17, R18 and O17-L training × 4 models, each tested on R17 and R18 |
| Alarm level | Set for 1% and 0.1% false alarms on the training network's validation part ("carried"), then on benign validation flows of the test network ("reset") |
| Setup details | RF and GB without three features |
| Few labels | LR, RF, GB. Labelled flows are drawn at random, so rare attacks may be missing. In the mixed set both halves carry equal total weight |
| Slower attacker | R17-trained RF and GB. Durations and gaps of attack flows × 2 and × 5, rates divided to match |
| Rare attacks | Share of alarms that are real if 10%, 1% or 0.1% of flows are attacks, calculated from the alarm results |

## Fixed choices
- All 78 features, no imbalance treatment, 200,000 training rows with a floor of 2,000 per family where available: as in Phase 5.
- Models trained on 2017 data keep their Phase 5 P3 settings. Models trained on R18 are tuned the same way, on R18 validation data only. Few-label models use the 2017 settings, because a new site could not tune.
- Transfer models are never tuned on the other network, however poor the result.

## Opening the test part
`run6.py freeze` records checksums of code, data, settings and this file. `run6.py final` refuses to start if any differs, and logs every start.

## Known limits
- The slower-attacker test changes recorded numbers, not real traffic. Very slow flows would also be cut differently by the flow tool.
- The paper's other stress test, later traffic, was covered inside 2017 by split P4 in Phase 5. In R18 each attack runs on its own day or days, so a time split would mostly test unseen attacks.
- Web attacks number 104 in R17 and 283 in R18. Macro-F1 is sensitive to them, above all in R18, where a handful of false alarms per million flows outnumbers them. Macro recall and binary scores are therefore reported beside it.
- The NetFlow track (N18, NU) is not part of this run. It needs another download.

## Changes after writing
- **Rehearsal, before the freeze:** the code was tried once on 40,000 validation rows with 6,000 training rows, which printed rough cross-network scores. No question, prediction, setting or margin was changed after seeing them.
