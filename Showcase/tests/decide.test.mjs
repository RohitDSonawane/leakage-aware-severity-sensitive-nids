import assert from "node:assert/strict";
import test from "node:test";
import { Model, decide, loadReel, slowed, slowedScores } from "../site/js/engine/index.js";
import { DATA, diskFetch, here, packModel, readArray } from "./helpers.mjs";
import fs from "node:fs/promises";

test("normal setting: the most probable family wins", () => {
  assert.deepEqual(decide([0.1, 0.8, 0.1, 0, 0, 0, 0, 0, 0], 0, null, 0.8), { alarm: true, score: 0.9, family: 1, sure: true });
  // 0.6 attack in total, but Benign is still the most probable single family.
  const p = [0.4, 0.3, 0.3, 0, 0, 0, 0, 0, 0];
  assert.equal(decide(p, 0, null, 0.8).alarm, false);
  assert.equal(decide(p, 0, 0.5, 0.8).alarm, true);
});

test("ties go to the lower position, as in numpy", () => {
  assert.equal(decide([0.5, 0.5, 0, 0, 0, 0, 0, 0, 0], 0, null, 0.8).alarm, false);
  const p = [0.2, 0, 0, 0.4, 0, 0.4, 0, 0, 0];
  assert.equal(decide(p, 0, null, 0.8).family, 3);
  assert.equal(decide(p, 0, null, 0.8).sure, false);
});

test("a level is a strict limit on 1 - P(Benign)", () => {
  const p = [0.75, 0.25, 0, 0, 0, 0, 0, 0, 0];
  assert.equal(decide(p, 0, 0.25, 0.8).alarm, false);
  assert.equal(decide(p, 0, 0.2499999, 0.8).alarm, true);
  assert.equal(decide(p, 0, 0, 0.8).alarm, true);
});

test("the sure limit is reached at exactly 80%", () => {
  assert.equal(decide([0, 0.8, 0.2, 0, 0, 0, 0, 0, 0], 0, null, 0.8).sure, true);
  assert.equal(decide([0, 0.79, 0.21, 0, 0, 0, 0, 0, 0], 0, null, 0.8).sure, false);
});

test("no division by zero for a certainly benign flow", () => {
  assert.deepEqual(decide([1, 0, 0, 0, 0, 0, 0, 0, 0], 0, 0, 0.8), { alarm: false, score: 0, family: 1, sure: false });
});

test("`at` is where the flow's probabilities start", () => {
  const p = new Float64Array(18);
  p[0] = 1;
  p[9 + 8] = 1;
  assert.equal(decide(p, 9, null, 0.8).family, 8);
});

test("slowed gives the same 32-bit numbers as core6.slowed", async () => {
  const { network, rows, ks, features } = JSON.parse(await fs.readFile(here("local/slowed.json"), "utf8"));
  const reel = await loadReel(DATA, network, { fetch: diskFetch });
  await reel.until(reel.n);
  const expected = await readArray(here("local/slowed.bin"), Float32Array);
  assert.equal(expected.length, ks.length * rows.length * 78);
  ks.forEach((k, a) => {
    rows.forEach((row, i) => {
      const at = (a * rows.length + i) * 78;
      assert.deepEqual(slowed(reel.rows(row, row + 1), features, k), expected.slice(at, at + 78), `k ${k}, published flow ${row}`);
    });
  });
});

test("slowed leaves its input alone and refuses bad values", () => {
  const row = [1, 10, 100];
  const names = ["Flow Duration", "Flow Bytes/s", "Dst Port"];
  assert.deepEqual([...slowed(row, names, 2)], [2, 5, 100]);
  assert.deepEqual(row, [1, 10, 100]);
  assert.throws(() => slowed(row, names, 0), RangeError);
  assert.throws(() => slowed([1], names, 2), /1 values but 3 names/);
});

test("slowedScores: one decision for each k", () => {
  // DoS while the flow lasts at most 10 seconds, otherwise Benign.
  const { info, buffer } = packModel([0, [0, 10, 5, -5], ...new Array(7).fill(-20)]);
  const features = Array.from({ length: 78 }, (_, i) => (i ? `f${i}` : "Flow Duration"));
  const row = new Float32Array(78);
  row[0] = 4;
  const out = slowedScores(new Model(info, buffer), row, features, [1, 2, 5]);
  assert.deepEqual(out.map((o) => [o.k, o.alarm, o.score > 0.5]), [[1, true, true], [2, true, true], [5, false, false]]);
});
