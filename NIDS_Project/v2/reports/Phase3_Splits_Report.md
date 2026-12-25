# Phase 3: splits and leakage tests

23 December 2026. Status: **complete, gate passed.** No models trained.

Every number comes from the JSON files in `../results/phase3/`. O17-L is the original data, R17 the CNS-2022 repaired release, W17 the WTMC-2021 middle step.

## 1. The splits

| Code | Rule | How it is built |
|---|---|---|
| P1 | Random rows | Balanced by attack tool |
| P2 | Remove repeated rows, then random | Identical feature vectors with different labels stay on one side |
| P3 | Whole conversations | Same assignment in O17-L, W17 and R17 |
| P4 | Earlier part trains, later part tests | 14 attack windows; same cut minutes in O17-L and R17; one-minute gap |
| P5 | One bot-infected host held out | Friday only, Benign and Bot; five hosts |
| P6 | Identical features ignoring port stay together | Our addition |
| P7 | One attack tool held out | Four DoS tools, two brute-force tools; built on P3 repeat 0 |

**P1, P2, P3 and P6 use five folds.** In each repeat one fold tests, one validates and three train (60/20/20). The five test parts do not overlap, so every flow is tested exactly once (in P2, every flow kept). Rare classes can then be scored over all their flows.

**Warning for later phases:** the validation part of one repeat is the test part of another. Every choice must be made inside its own repeat, from that repeat's training and validation parts. A choice made in one repeat must not be carried to the others.

W17 has P2 and P3 only. Always read splits through `src/splits/roles.py`.

## 2. Do the splits do their job?

| Dataset | Checks | Failed |
|---|---|---|
| O17-L | 57 | 0 |
| R17 | 57 | 0 |
| W17 | 24 | 0 |

- Each protocol shows zero of the overlap it is meant to prevent, between test, validation and training.
- The checker rebuilds conversations from the raw columns instead of trusting the index.
- All 1,343,465 conversations have one fold across the three releases. Training on O17-L and testing on R17 under P3 shares no conversation.
- Building the splits twice gives identical checksums.

## 3. How much overlap each split leaves

Share of test flows with a match in training or validation, averaged over repeats.

### Same conversation

| Family | O17-L, P1 | R17, P1 | O17-L, P4 | R17, P4 |
|---|---|---|---|---|
| All | 69.4% | 43.6% | 30.8% | 36.0% |
| DoS | 100% | 100% | 100% | 100% |
| DDoS | 92.1% | 69.3% | 57.0% | 67.9% |
| Brute Force | 84.0% | 0.3% | 0.0% | 0.0% |
| Web Attack | 81.3% | 3.9% | 1.0% | 4.3% |
| Bot | 60.1% | 1.0% | 1.0% | 2.0% |
| Port Scan | 0.5% | 5.3% | 0.2% | 0.3% |

P3 reduces all of these to zero.

### Identical features, ignoring port

| Family | O17-L, P1 | R17, P1 | O17-L, P2 | R17, P2 | O17-L, P3 | R17, P3 |
|---|---|---|---|---|---|---|
| All | 23.5% | 20.6% | 12.6% | 7.0% | 23.5% | 20.6% |
| Port Scan | 99.0% | 97.7% | 98.2% | 95.9% | 99.0% | 97.7% |
| Brute Force | 37.1% | 0% | 0% | 0% | 37.0% | 0% |
| DoS | 23.8% | 0% | 0.0% | 0% | 23.8% | 0% |

P6 reduces all of these to zero.

## 4. What this means

1. **Repair already removes much of the conversation overlap.** For Brute Force, Web Attack and Bot it falls from 60-84% to 4% or less. Expect P3 to matter more on original data than on repaired data. This is a prediction for Phase 5, not a result.
2. **Removing duplicates does not fix port scans.** After P2, 96-98% of port-scan test flows still match a training flow except for the port. Stages A to E used P2.
3. **No single split stops everything.** P3 leaves feature twins; P6 and P4 leave shared conversations. DoS reuses the same source ports throughout, so P4 cannot separate them.
4. **P3 and P6 cannot be merged on O17-L.** Linking both kinds of match joins 99.6% of DoS flows into one block, which cannot be divided. They stay separate.
5. **The original labels miss a port scan.** R17 labels 71,767 flows "Infiltration - Portscan". O17-L has 66,272 flows in the same conversations, all labelled benign. This will affect any comparison between the versions, so port-scan results must be explained with it.

## 5. Independent groups in the test part

The unit is the conversation, or the feature twin for P6. The rule from the plan: fewer than 30 groups means description only.

| Family | R17 P3, smallest fold | R17 P3, all folds | R17 P4, smallest test part | Use |
|---|---|---|---|---|
| Benign, DoS, DDoS, Brute Force, Port Scan | 1,386 or more | 6,932 or more | 2,095 or more | Full scoring |
| Bot | 147 | 736 | 203 | Full scoring |
| Web Attack | 20 | 104 | 30 | **Only pooled over folds**; P4 borderline |
| Infiltration | 1 | 6 | 1 | Description only |
| Heartbleed | 0 | 1 | 1 | Description only |

**Consequence for macro-F1:** averaging over all nine families would let 47 flows drive two ninths of the score. The main macro-F1 should cover the seven scorable families, with Infiltration and Heartbleed listed separately. The nine-family figure can go in an appendix. **This choice is ours and must be fixed before Phase 5.**

Under P3, Heartbleed is a single conversation, so it is tested in one repeat and trained on in the others. In P7 it has no test flows.

## 6. Feature names

`configs/feature_map.json` maps 78 O17-L features to R17 names. `Fwd Header Length.1` is dropped as an exact copy. Five R17 features have no counterpart.

The map was checked on 88,025 single-flow Wednesday conversations with equal packet counts in both releases.
- **UDP:** 61 of 78 features agree in at least 99% of flows. **TCP:** 27 of 78.
- The rest differ because the repaired tool calculates them differently, for example flag counts, packet-length averages and subflow counts. This is the repair itself, not a naming error.
- **Hidden trap:** flows without a TCP window store -1 in O17-L and 0 in R17. The map records a rule to change -1 to 0 before training on one and testing on the other.

## 7. Limits

- **P4 repeats are not independent.** The five cuts are nested. Port Scan has only one cut (14:55), because about 44,000 scans fall in that minute.
- **P4 orders time inside each attack window, not across the whole week.** Each attack occurs on one day, so a full chronological split would leave classes out of training.
- P4 leaves out nine attack rows outside their window: seven in O17-L, two in R17.
- P4's first SQL-injection cut has no training flows of that type. Web attacks are scored as one family.
- P7 does not remove shared ports between DoS tools: about 15% of its DoS test flows share a conversation with training.

## 8. How to repeat

From `NIDS_Project/v2`, with `../.venv/Scripts/python.exe`, in `src/splits/`:
1. `build_index.py O17L` (then `W17`, `R17`)
2. `make_splits.py`
3. `check_splits.py O17L` (then `W17`, `R17`), `check_shared.py`
4. `check_feature_map.py`, `check_combined.py O17L` (then `R17`)
5. `../../tests/test_splits.py`
