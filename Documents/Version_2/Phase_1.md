# Phase 1: what had others already found?

[← Phase 0](Phase_0.md) · [All documents](../README.md) · [Phase 2 →](Phase_2.md)

## 1. In one minute

Before writing new code, we searched for studies close to our plan. Others had already measured how much a random split can raise scores on this dataset, and how badly detectors move to another network. We found no study that crosses both questions in one matched design. The search changed our plan in four places.

## 2. The question

Is the experiment we plan still useful, or has somebody already done it?

## 3. What we did, and why this way

On 23 December 2026 we looked for papers that cite the main studies about faults in CICIDS2017. That is a good way to find close work, because anyone who repairs this data cites them.

| Step | Papers |
|---|---|
| Found through citations | 967 |
| Left after a search for our key words | 101 |
| Summaries read | About 25 |
| Read in part or in full | The closest ones |

## 4. What we found

| Study | What it showed | What it meant for us |
|---|---|---|
| Moczkodan and Ragab (2026) | On the original data, a random and a conversation split gave Random Forest nearly the same score | The effect may be small |
| Campos (2026) | Holding out whole attack campaigns lowered scores strongly | Hiding whole attacks is a different test |
| Kotnis, RobustNIDS (2026) | On corrected data, tree models kept perfect detection until whole days were held out | The same |
| Cantone and others (2024) | Detectors did well on their own dataset and badly on another | We cannot claim to be the first to show this |
| Pietikäinen, flowlint (2026) | Faults of the recording follow the labels, even in repaired data | A model may learn the recording, not the attack |

**Why do studies disagree about splits?** They hide different things. If the test holds *other flows of the same attacks*, scores hardly move. If it holds *attacks the model has never seen*, scores collapse. The first tests memory. The second tests novelty. Our plan had to keep them apart.

**What we did not find:** a study that runs the same models, classes and sampling on original *and* repaired data, with random *and* conversation splits. "Not found" means not found by this search.

## 5. What went wrong, and how we handled it

| Problem | What we did |
|---|---|
| Three citation lists were incomplete, because one source needs an account | Used two other sources to fill part of the gap |
| 129 papers had no summary | Judged by title only |
| The key-word filter can miss papers with unusual words | Stated as a limit |
| Most 2026 studies are preprints, not yet checked by other scientists | We use them as hints, not as facts |

## 6. What changed because of it

1. **Split P7 was added.** It hides one complete attack tool, so novelty is tested apart from memory ([Phase 3](Phase_3.md)).
2. **A test without packet-size features was added**, because of the traces of the recording ([Phase 5](Phase_5.md)).
3. **Detection at a low false-alarm level was added**, because ordinary scores may all be close to 100%.
4. **We expected small effects of the split**, and agreed that "no important difference" is a valid result.

## 7. What it does not show

- It is not a complete review of the field. It took one day and had one purpose.
- It does not prove that our design is new.
- Two of the closest papers still have to be read in full: Aljaloud and Alshammari, and Berhili and others.

## 8. Where the evidence is

The evidence for this phase is a **private working note of the team. It is not in the repository**, and there is no result file. The counts above come from that note, so a reader cannot check them here. The studies themselves are public:

- A. Moczkodan and M. Ragab, arXiv [2606.11098](https://arxiv.org/abs/2606.11098), 2026.
- Campos, arXiv [2611.36399](https://arxiv.org/abs/2611.36399), 2026.
- Kotnis, *RobustNIDS*, Zenodo, 2026.
- Pietikäinen, *flowlint*, arXiv [2612.12931](https://arxiv.org/abs/2612.12931), 2026.
- Cantone and others, IEEE Access, 2024.
- Aljaloud and Alshammari, Heliyon.
- Berhili and others, Computers & Security.
