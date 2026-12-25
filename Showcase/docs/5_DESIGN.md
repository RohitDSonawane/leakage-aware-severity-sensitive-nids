# Design direction

Chosen by the project owner on 25 December 2026: **Seismograph**. The method follows the [unslop](https://github.com/heydamir/unslop) skill by Damir Sokolovsky (CC BY 4.0).

## The five lines

- **Product.** A research demo that lets anyone watch an intrusion detector work, fail on a new network and recover.
- **Character.** Exact, candid, a little tense.
- **World.** The recording room of an observatory: a pen drawing on a paper drum, printed chart paper, instrument labels, a scientist's pencil notes.
- **Moment.** The recorder. It is the only place that moves by itself.
- **Signature.** Two pens on one strip of paper. The **ink pen** draws what really happened. The **red pen** draws what the detector noticed.

## Why two pens

The whole project can be read from them:

| Scene | Ink pen (the truth) | Red pen (the detector) |
|---|---|---|
| Home network | Shakes during attacks | Shakes at the same moments |
| New network | Shakes | **Stays almost flat** |
| After the lesson | Shakes | Shakes again |

Nobody needs to know what macro-F1 means to see the failure in the second row.

The red pen is drawn from the model's real decisions, at the moment it makes them.

## Look

| Element | Decision |
|---|---|
| Page | Chart paper: nearly white, only slightly warm. **Not** beige or cream |
| Ink | Blue-black, for text and the truth |
| Accent | One recorder red, for what the detector noticed and the one main action. Nothing else is red |
| Grid | Fine printed chart lines, in the recorder and under every chart |
| Layout | One grid for every section and both pages: words on the left (5 parts), evidence on the right (7 parts) |
| Evidence | Every chart and evidence table lies on a sheet of recorder paper, with the feed holes along its edges |
| Type | Archivo, slightly condensed at large sizes, like an instrument plate. IBM Plex Mono for readings |
| Shapes | Mostly ruled lines and open space. Few boxes, small corners, no floating cards |
| Icons | Hardly any |
| Motion | The pens move because data arrives. Nothing else moves without a reason |

**To avoid:** the dark hacker look, padlocks, shields, globes, glowing maps, cream paper with a book serif and terracotta, rows of identical cards, oversized statistics without context.

## Accessibility

- The recorder also has a text reading: "1,204 attack flows passed, 31 noticed".
- Red and ink also differ by position and line style, not only by colour.
- With reduced motion, the strip advances in steps and does not start by itself.
- Everything works by keyboard. Text contrast is at least 4.5 to 1.
