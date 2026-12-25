/**
 * Browser against Python on every flow of the published data: acceptance tests 2 and 4.
 * Skipped only while Python's answers are missing. Once they are there, missing site data is a failure.
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { AlertBook, decide, loadManifest, loadModel, loadReel } from "../site/js/engine/index.js";
import { DATA, diskFetch, here, readArray } from "./helpers.mjs";

const FIXTURES = here("fixtures/");
const EXPECTED = ["home_net2017", "home_net2018", "labels200_net2018", "labels2000_net2018"];
const BATCH = 1000;

const found = fs.existsSync(FIXTURES) ? fs.readdirSync(FIXTURES) : [];
const pairOf = (file) => /^([a-z0-9]+)_(net\d+)/.exec(file);
const probabilities = found.filter((f) => f.endsWith(".p.bin"));
const alertFiles = found.filter((f) => f.endsWith(".alerts.json"));

/** Why a pair cannot be tested yet, or false. */
function missing(pair, files, what) {
  return files.some((f) => pairOf(f)?.[0] === pair) ? false : `NOT TESTED: no ${what} for ${pair} in Showcase/tests/fixtures/`;
}

const pairs = (files) => [...new Set([...EXPECTED, ...files.map((f) => pairOf(f)?.[0] ?? f)])];

const loaded = new Map();
/** Model, reel and probabilities of one pair, with sizes and checksums verified. */
function get(pair) {
  if (!loaded.has(pair)) {
    loaded.set(pair, (async () => {
      const [name, network] = pair.split("_");
      const manifest = await loadManifest(DATA, { fetch: diskFetch });
      const options = { fetch: diskFetch, manifest };
      const [model, reel] = await Promise.all([loadModel(DATA, name, options), loadReel(DATA, network, options)]);
      await reel.until(reel.n);
      const p = new Float64Array(reel.n * 9);
      for (let from = 0; from < reel.n; from += BATCH) p.set(model.score(reel.rows(from, Math.min(reel.n, from + BATCH))), from * 9);
      return { manifest, model, reel, p, levels: model.levels[network] ?? {} };
    })());
  }
  return loaded.get(pair);
}

for (const pair of pairs(probabilities)) {
  test(`same probabilities and decisions as Python: ${pair}`, { skip: missing(pair, probabilities, "probabilities (.p.bin)") }, async (t) => {
    const { manifest, reel, p, levels } = await get(pair);
    const expected = await readArray(`${FIXTURES}${pair}.p.bin`, Float64Array);
    assert.equal(expected.length, reel.n * 9, "number of probabilities");
    let largest = 0;
    for (let i = 0; i < p.length; i++) {
      const d = Math.abs(p[i] - expected[i]);
      if (d > largest || Number.isNaN(d)) largest = Number.isNaN(d) ? Infinity : d;
    }
    assert.ok(largest < 1e-12, `largest difference ${largest}`);
    assert.deepEqual(Object.keys(levels).sort(), ["0.001", "0.01"], "alarm levels");
    for (const [key, level] of [["normal", null], ...Object.entries(levels)]) {
      let different = 0;
      for (let i = 0; i < reel.n; i++) {
        const a = decide(p, i * 9, level, manifest.sure);
        const b = decide(expected, i * 9, level, manifest.sure);
        different += a.alarm !== b.alarm || a.family !== b.family || a.sure !== b.sure;
      }
      assert.equal(different, 0, `different decisions at level ${key}`);
    }
    t.diagnostic(`${pair}: ${reel.n} flows, largest difference ${largest}, 0 different decisions at ${1 + Object.keys(levels).length} levels`);
  });
}

/** Expected entries by level: one file per level holding a list, or one file holding { level: list }. */
function expectedAlerts(pair) {
  const out = {};
  for (const file of alertFiles.filter((f) => pairOf(f)?.[0] === pair)) {
    const content = JSON.parse(fs.readFileSync(FIXTURES + file, "utf8"));
    const rest = file.slice(pair.length, -".alerts.json".length).replace(/^[._-]+/, "");
    assert.ok(!Array.isArray(content) || rest, `${file}: a list needs its level in the file name, e.g. ${pair}.normal.alerts.json`);
    for (const [key, list] of Array.isArray(content) ? [[rest, content]] : Object.entries(content)) {
      assert.ok(Array.isArray(list), `${file}: "${key}" is not a list`);
      assert.ok(!(key in out), `${file}: level ${key} is given twice`);
      out[key] = list;
    }
  }
  return out;
}

const byContent = (a, b) => a.first - b.first || a.src - b.src || a.dst - b.dst || a.family - b.family;

for (const pair of pairs(alertFiles)) {
  test(`same alert entries as Python: ${pair}`, { skip: missing(pair, alertFiles, "alert entries (.alerts.json)") }, async (t) => {
    const { manifest, reel, p, levels } = await get(pair);
    const expected = expectedAlerts(pair);
    assert.ok("normal" in expected && "0.01" in expected, `levels found: ${Object.keys(expected)}`);
    // Hosts and families may be written as names or as positions.
    const position = (value, list) => (typeof value === "string" ? list.indexOf(value) : value);
    for (const [key, list] of Object.entries(expected)) {
      assert.ok(key === "normal" || key in levels, `unknown level "${key}"`);
      const book = new AlertBook({ gap: manifest.gap_seconds, seriousness: manifest.seriousness });
      for (let i = 0; i < reel.n; i++) book.add(reel.meta(i), decide(p, i * 9, key === "normal" ? null : levels[key], manifest.sure));
      const ours = book.entries.slice().sort(byContent);
      const theirs = list
        .map((e) => ({ ...e, src: position(e.src, reel.hosts), dst: position(e.dst, reel.hosts), family: position(e.family, manifest.families) }))
        .sort(byContent);
      assert.equal(ours.length, theirs.length, `number of entries at level ${key}`);
      ours.forEach((a, i) => {
        const b = theirs[i];
        const where = `level ${key}, entry ${i}`;
        for (const f of ["src", "dst", "family", "flows", "sure"]) assert.equal(a[f], b[f], `${where}: ${f}`);
        for (const f of ["first", "last"]) assert.ok(Math.abs(a[f] - b[f]) < 1e-9, `${where}: ${f} ${a[f]} and ${b[f]}`);
        assert.ok(Math.abs(a.score - b.score) < 1e-12, `${where}: score ${a.score} and ${b.score}`);
      });
      t.diagnostic(`${pair} at ${key}: ${ours.length} entries, all equal`);
    }
  });
}
