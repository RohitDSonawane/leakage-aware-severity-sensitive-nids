# Tests of the browser engine

They need Node 22 or newer and the website's data in `Showcase/site/data/`. From the main folder:

```
node --test Showcase/tests/
node Showcase/tests/bench.mjs
```

| File | What it checks |
|---|---|
| `parity.test.mjs` | Every flow and alert entry on the website against Python. Says "NOT TESTED" and counts as skipped only while `fixtures/` lacks Python's answers |
| `model.test.mjs` | Missing, cut or damaged files are refused; gzip files, also when the server already unpacked them |
| `reel.test.mjs` | Parts of any size, late, out of order, missing or cancelled; reading the metadata never holds up the page |
| `decide.test.mjs` | Alarm rules, ties and limits; slowing an attack down gives the same numbers as `core6.slowed` |
| `grouping.test.mjs` | Alarms join up to exactly 60 seconds apart; ranking |
| `player.test.mjs` | No flow lost at any speed or on a slow download; pause, hidden tab, restart, level change, cancelled loads; weighted tally |
| `bench.mjs` | Speed in flows per second. Not a test |

- `local/` holds the answers of the real `core6.slowed` for 12 flows that are already on the website, listed by row number.
- `fixtures/` holds Python's answers for the website's data. The Python engine writes it.
