# What a visitor experiences

This file says what the website is for, who it is for, and what happens on screen. The technical side is in [2_ARCHITECTURE.md](2_ARCHITECTURE.md).

## The idea in one sentence

**You watch an intrusion detector work, watch it fail on a new network, and then help it recover, all in your own browser.**

Most student projects show a table that says 99%. A visitor cannot check it and forgets it. Here the 99% is only the first scene. What people remember is the moment it breaks, and that we found out why.

## What "simulation" means here

- The **traffic is recorded**: real flows from two public research networks, captured in 2017 and 2018.
- The **detection is real**. The trained model runs in the visitor's browser and judges each flow as it arrives. No answer is stored in advance.
- **Nothing is attacked.** There is no live hacking, and no visitor data is collected.

The page says this openly, in one line beside the player.

## Who comes, and what they need

| Visitor | Time | What they want to know | What we give them |
|---|---|---|---|
| **HR, recruiter** | 1 minute | Can this person build and explain something real? | A demo that starts at once, in plain words |
| **Founder** | 3 minutes | Do they see the real problem, or only the score? | The failure on a new network, the reason, the fix, the cost of mistakes |
| **Engineer** | 10 minutes | Is it genuine? | The model running locally, the method, the tests, the code |
| **Guide, examiner** | 15 minutes | Is every claim supported? | Limits, verdicts and links to the saved results |

## The journey

There is one path: works, breaks, why, teach, recovers, limits. Each step has **one idea, one main number and one red button** that leads to the next. Other numbers wait behind "See the details". The Back button walks back through the steps.

| Step | What the visitor sees | Main number |
|---|---|---|
| **It works** | The detector is already reading its home network. Both lines agree | 99% |
| **It breaks** | The same detector on a new network. The red line stays almost flat | 28% |
| **Why** | The detector had learned the size of the old web page. Give the attacks that size back and it notices many again | None. Three test rounds are shown |
| **You teach it** | A few real flows: *normal or attack?* | None |
| **It recovers** | The same traffic again. Before and after stand on one strip | 79%, or 82% |
| **Explore** | The visitor gets the settings | None |

The page says clearly that the visitor's own answers do not teach the model. The two taught detectors were trained beforehand. On our own PC, the training can be run for real.

Below the demo:

- **Try it yourself:** slow an attack down, and choose how easily the detector raises an alarm. Both use the home network.
- **What it cannot do:** the limits, in plain words.
- **About this project:** the team, the data and the code. No personal names.

**Research** is a page of its own, `research.html`: the first version, the seven problems, the collapse of all four models, the twelve questions and links to the reports.

## One set of words

| We say | We do not say |
|---|---|
| Home network, new network | 2017 network, 2018 network (years only in the menu and dates) |
| Noticed | Caught, detected, recognised, flagged |
| Example | Label (explained only in the reports) |
| Test round | Split, seed, fold |
| Complete test | Full test set |
| Alarm: one flow. Alert: alarms joined together | Alarm and alert as the same thing |
| Standard alarm level | Normal setting. "Normal" is only for traffic |
| Score: only for macro-F1 | Score for a single alert. That is "suspicion" |

## Rules for words and numbers

1. Every measured number comes from a saved result file. The only one typed by hand is the 99% in the headline and in the text for browsers without JavaScript.
2. The demo plays one of our five test rounds. On the new network it scores **14.8%**, while all five together score **28.3%**. The page leads with all five, says that the visitor is watching the worst round, and gives both numbers in the details of the same step.
3. Say "recorded traffic", never "live traffic".
4. No claim that it catches unknown attacks, works in a real company or is better than other products.
5. Technical words are explained at first use.
6. No hype words, no fake testimonials, no invented users.
7. In the alert list, "In truth" is the dataset's answer. The page says that a detector at work would not have it.

## How we know it works for visitors

- Something real is moving within 3 seconds on a normal connection.
- The first screen makes sense without scrolling.
- The steps from "It works" to "It recovers" take a few minutes.
- It works on a phone, with a keyboard, and with reduced motion switched on.
- Someone who has never heard of a NIDS can say afterwards what went wrong, and what fixed it.
