# Data contract between the engine and the website

The Python engine writes these files into `Showcase/site/data/`. The website only reads them. Both sides are built at the same time, so neither may change this file alone.

Family order everywhere: `Benign, DoS, DDoS, Brute Force, Web Attack, Bot, Port Scan, Infiltration, Heartbleed` (0 to 8). Networks: `net2017`, `net2018`. Models: `home`, `labels200`, `labels2000`. All binary files are little-endian.

## `manifest.json`
```json
{ "built": "2026-12-25", "split": 0, "families": ["Benign", "..."], "features": ["78 names in model order"],
  "sure": 0.8, "gap_seconds": 60, "seriousness": [0, 2, 2, 2, 2, 3, 1, 4, 3],
  "models": { "home": { "trained_on": "...", "labels": 0 }, "labels200": {}, "labels2000": {} },
  "files": { "models/home.bin": { "sha256": "...", "bytes": 0 } } }
```
`seriousness`: 1 low, 2 medium, 3 high, 4 critical. Provisional.

## `models/<model>.json` and `models/<model>.bin`
```json
{ "nodes": 0, "k": 9, "base": [9], "roots": [900],
  "levels": { "net2017": { "0.01": 0.0, "0.001": 0.0 }, "net2018": { "0.01": 0.0, "0.001": 0.0 } } }
```
Binary, in this order, `n = nodes`: `value` float64[n], `left` uint32[n], `right` uint32[n], `feature` uint8[n].
- `feature` = 255 marks a leaf, and `value` is then its score. Otherwise go left if `x[feature] <= value`.
- Tree `r` adds its leaf score to family `r % 9`, starting from `base`. Probabilities are the softmax.
- `levels`: alarm if `1 - P(Benign) > level`. Each is set on the validation part of that network.
- `labels200` and `labels2000` have levels for `net2018` only.

## `reels/<network>.json` and `reels/<network>.bin`
Binary: float32, column by column: all `n` values of feature 0, then feature 1, up to 77.
```json
{ "n": 0, "days": ["2017-07-03"], "hosts": ["192.168.10.5", "outside host 1"],
  "day": [], "t": [], "duration": [], "src": [], "dst": [], "port": [], "family": [], "weight": [] }
```
Rows are ordered by the time the flow ended. `t` is that time in seconds since the first flow of the reel. `src` and `dst` are positions in `hosts`. `family` is the true answer. `weight` is how many test-part flows the row stands for.

**Sample rule, fixed before opening the test part.** For each day and family, a random sample without replacement, seed 20261227. Caps: 2,000 benign (2017) or 1,500 (2018) per day; 1,500 per attack family per day. Groups below the cap are kept whole. Weight = group size ÷ rows taken. For 2018 benign flows, multiply by the pool weight as well.

## `setup.json`
```json
{ "candidates": 50000,
  "picked": { "labels200": [9 counts], "labels2000": [9 counts] },
  "missing": { "labels200": ["Web Attack"], "labels2000": ["Web Attack"] },
  "quiz": [ { "facts": { "Port": 80, "Duration (s)": 1.2, "Packets sent": 4, "Packets received": 3, "Bytes sent": 300, "Bytes received": 1200, "Packets per second": 5.8 },
              "group_size": 41, "family": 0 } ] }
```
`quiz`: 8 flows from the 200 labelled picks (training part, never the test part). Four normal and four attacks of different families, or as close to that as the picks allow.

## `results.json`
Built only from saved result files. Percentages are numbers from 0 to 100, with full precision; the page rounds them.
```json
{ "demo":  { "home_2017": {}, "home_2018": {}, "labels200_2018": {}, "labels2000_2018": {} },
  "all5":  { "same four keys": {} },
  "story": { "v1": {}, "bot_labels": {}, "repair": {}, "transfer": {}, "tools_unseen": {}, "labels_curve": {}, "alarm_cost": {}, "verdicts": [] } }
```
Each of the four entries: `{ "macro_f1", "recall": {family: %}, "false_alarms", "alarm": { "0.01": { "recall_avg", "false_alarms" }, "0.001": {} } }`. `recall` here means *flagged as any attack* at the normal setting. A value that was never saved is `null`, never a guess.

`story` reuses the values in `Presentation/src/data.py`, which already reads them from the saved results. Every block carries a `source` path.

## Browser engine (`js/engine/`)
```js
loadModel(base, name)      -> Model;  model.score(rows /* Float32Array, n*78, row by row */, n) -> Float64Array(n*9)
loadReel(base, network)    -> Reel;   reel.rows(from, to) -> Float32Array;  reel.meta(i)
decide(p, at, level, sure) -> { alarm, score, family, sure }        // level null = normal setting
new AlertBook({ gap, seriousness })   .add(flow, decision) -> entry   .ranked(limit)
new Player({ manifest })   .load(network, model)  .play()  .pause()  .restart()  .setSpeed(flowsPerSecond)  .setLevel(key)
      events: "tick" { from, to, flows, decisions, tally }, "alert" { entry, isNew }, "end" { tally }
slowed(row, features, k)   -> row with durations and gaps × k, rates ÷ k   // same rule as core6.slowed
```
`tally` is weighted: `{ seen[9], caught[9], named[9], falseAlarms, falseAlarmRate, recallAvg }`. `recallAvg` averages the six scored attack families present so far.

---

## Amendment 1, 25 December 2026, after the first review

**Why:** the page needed 6.7 MB before the first movement, and GitHub Pages does not compress `.bin` files. Also, the weight of 2018 attack flows left out the pool weight.

This section replaces the older text where they differ.

**Compressed models.** `models/<model>.bin.gz`: the same bytes as before, gzipped. The `.bin` files are removed from the site. The manifest checksum is that of the compressed file.

**Reels in parts.** `reels/<network>.bin` is replaced by `reels/<network>.<k>.bin.gz`, k = 0, 1, 2 and so on. Each part holds up to 1,000 consecutive rows, column by column, gzipped. `reels/<network>.json` gains:
```json
"parts": [ { "file": "net2017.0.bin.gz", "from": 0, "to": 1000, "bytes": 0, "raw_bytes": 312000 } ]
```

**Reading gzip.** Use `DecompressionStream`. If the first two bytes are not `1f 8b`, the server has already unpacked the file; use it as it is.

**Weights.** `weight` = (group size ÷ rows taken) × the row's pool weight, for **every** 2018 family. Weighted 2018 totals then estimate the numbers in the reports. 2017 has no pool weight.

**Engine API.**
- `loadReel` resolves when the metadata and the first part are ready, and then fetches the rest in order. New: `reel.loaded` (rows available), `reel.until(row)` (a promise), `reel.stop()`.
- `Player` starts with the first part. If it catches up with the download it waits and never skips a flow. Events: `"buffering" { waiting }`. `finish()` waits for all parts.
- `play({ quickUntil })`: rows before `quickUntil` are scored at the highest speed, still at the moment of play. The page uses it to pass the quiet first day.
- "tick" separates `caught` attack flows from `falseAlarms` in that tick, so the page can draw them differently.
