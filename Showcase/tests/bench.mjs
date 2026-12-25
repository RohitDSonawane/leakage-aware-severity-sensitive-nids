/** Flows per second on this machine. Run: node Showcase/tests/bench.mjs */
import { AlertBook, decide, loadModel } from "../site/js/engine/index.js";
import { DATA, SERIOUSNESS, diskFetch, publishedRows } from "./helpers.mjs";

const model = await loadModel(DATA, "home", { fetch: diskFetch });
const x = await publishedRows("net2017", 2000);
const n = x.length / 78;

for (const batch of [16, 64, 256, 2000]) {
  const speeds = [];
  for (let round = 0; round < 12; round++) {
    const book = new AlertBook({ gap: 60, seriousness: SERIOUSNESS });
    const start = performance.now();
    for (let from = 0; from < n; from += batch) {
      const to = Math.min(n, from + batch);
      const p = model.score(x.subarray(from * 78, to * 78), to - from);
      for (let i = from; i < to; i++) book.add({ src: i % 50, dst: i % 7, t: i }, decide(p, (i - from) * 9, null, 0.8));
    }
    speeds.push((n / (performance.now() - start)) * 1000);
  }
  speeds.sort((a, b) => a - b);
  console.log(`batches of ${String(batch).padStart(4)}: ${Math.round(speeds[6]).toLocaleString("en")} flows per second (score, decide and group; median of 12)`);
}
