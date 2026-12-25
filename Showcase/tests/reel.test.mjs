import assert from "node:assert/strict";
import fs from "node:fs/promises";
import test from "node:test";
import { Reel, attackRows, loadReel } from "../site/js/engine/index.js";
import { parseInfo } from "../site/js/engine/reel.js";
import { DATA, memoryFetch, packReel, reelFiles, until } from "./helpers.mjs";

const many = (n) => Array.from({ length: n }, (_, i) => ({ family: i % 9, t: i / 7, weight: 1 + i / 3 }));
const load = (files, before, options) => loadReel("data", "net2017", { fetch: memoryFetch(files, before), ...options });
/** Feature 77 of every row is its row number. */
const numbers = (rows) => Array.from({ length: rows.length / 78 }, (_, i) => rows[i * 78 + 77]);
const range = (from, to) => Array.from({ length: to - from }, (_, i) => from + i);

test("columns become rows, meta gives positions and names", async () => {
  const reel = await load(reelFiles([{ family: 0 }, { family: 4, src: 2, weight: 2.5, t: 9 }, { family: 1 }]));
  const rows = reel.rows(1, 3);
  assert.deepEqual([rows.length, rows[0], rows[77], rows[78], rows[155]], [156, 4, 1, 1, 2]);
  assert.deepEqual(reel.meta(1), {
    i: 1, t: 9, duration: 1, src: 2, dst: 1, srcHost: "c", dstHost: "b", port: 80, day: 0, date: "2017-07-03", family: 4, weight: 2.5,
  });
  assert.throws(() => reel.rows(0, 4), RangeError);
});

test("parts of odd sizes: every range of rows is right, also across parts", async () => {
  const reel = await load(reelFiles(many(60), { sizes: [1, 7, 13, 2, 19] }));
  assert.equal(await reel.until(reel.n), true);
  assert.equal(reel.loaded, 60);
  for (let from = 0; from <= 60; from++) for (let to = from; to <= 60; to++) assert.deepEqual(numbers(reel.rows(from, to)), range(from, to));
});

test("ready with the first part alone; later parts may arrive slowly and out of order", async () => {
  const gates = {};
  const reel = await load(reelFiles(many(50), { sizes: [10] }), (url) => {
    const k = /\.(\d+)\.bin/.exec(url)?.[1];
    if (k > 0) return new Promise((open) => (gates[k] = open));
  });
  assert.equal(reel.loaded, 10);
  assert.throws(() => reel.rows(5, 11), /not loaded yet, only 10/);
  await until(() => gates[3], "three parts requested");
  assert.equal(gates[4], undefined, "at most three at a time");
  let there = false;
  const waiting = reel.until(25).then((v) => (there = v));
  gates[3]();
  gates[2]();
  await until(() => gates[4]);
  assert.deepEqual([reel.loaded, there], [10, false], "a gap keeps later parts out of reach");
  gates[1]();
  assert.equal(await waiting, true);
  assert.equal(reel.loaded, 40);
  gates[4]();
  await reel.until(49);
  assert.deepEqual(numbers(reel.rows(0, 50)), range(0, 50));
});

test("a missing part rejects until(); calling it again fetches only what is missing", async () => {
  const files = reelFiles(many(50), { sizes: [10] });
  const asked = [];
  const lost = files["data/reels/net2017.2.bin.gz"];
  delete files["data/reels/net2017.2.bin.gz"];
  const reel = await load(files, (url) => void asked.push(url));
  await assert.rejects(reel.until(50), /net2017\.2\.bin\.gz.*404/);
  assert.equal(reel.loaded, 20);
  files["data/reels/net2017.2.bin.gz"] = lost;
  asked.length = 0;
  assert.equal(await reel.until(50), true);
  assert.ok(asked.length && !asked.some((url) => url.includes(".0.bin") || url.includes(".1.bin")), asked.join());
  assert.deepEqual(numbers(reel.rows(0, 50)), range(0, 50));
});

test("stop() cancels the downloads and until() continues them", async () => {
  let hold = true;
  const signals = [];
  const reel = await load(reelFiles(many(50), { sizes: [10] }), (url, signal) => {
    if (!hold || !/\.[1-9]\.bin/.test(url)) return;
    signals.push(signal);
    return new Promise((_, refuse) => signal.addEventListener("abort", () => refuse(signal.reason)));
  });
  await until(() => signals.length === 3);
  const waiting = reel.until(30);
  reel.stop();
  assert.equal(await waiting, false);
  assert.ok(signals.every((s) => s.aborted));
  hold = false;
  assert.equal(await reel.until(50), true);
});

test("a wrong list of parts or a cut part is refused", async () => {
  const { info, buffers } = packReel(many(30), { sizes: [10] });
  const parts = info.parts;
  assert.throws(() => new Reel({ ...info, parts: undefined }, "net2017"), /the parts hold 0 flows, expected 30/);
  assert.throws(() => new Reel({ ...info, parts: [parts[0], parts[2]] }, "net2017"), /gap at flow 10/);
  assert.throws(() => new Reel({ ...info, t: [1] }, "net2017"), /column "t" has 1 values, expected 30/);
  assert.throws(() => new Reel(info, "net2017").addPart(1, buffers[1].slice(4)), /net2017\.1\.bin\.gz is damaged or incomplete/);
});

test("metadata read in pieces equals JSON.parse, whatever the spacing", async () => {
  const { info } = packReel(many(40000));
  for (const text of [JSON.stringify(info), JSON.stringify(info, null, 1)]) {
    const ours = await parseInfo(text);
    const theirs = JSON.parse(text);
    assert.deepEqual(Object.keys(ours).sort(), Object.keys(theirs).sort());
    for (const key of Object.keys(theirs)) assert.deepEqual(ArrayBuffer.isView(ours[key]) ? [...ours[key]] : ours[key], theirs[key], key);
  }
  const text = JSON.stringify(info);
  await assert.rejects(parseInfo(text.slice(0, text.length / 2)), SyntaxError);
  await assert.rejects(parseInfo(text.replace('"duration":[1,', '"duration":[null,')), /"duration" holds something else/);
  await assert.rejects(load({ ...reelFiles(many(3)), "data/reels/net2017.json": "<!doctype html>" }), /not valid JSON/);
});

test("published metadata: no step blocks for long", async (t) => {
  const text = await fs.readFile(`${DATA}reels/net2018.json`, "utf8");
  await parseInfo(text); // warm up
  let longest = 0;
  let last = performance.now();
  let on = true;
  const beat = () => {
    longest = Math.max(longest, performance.now() - last);
    last = performance.now();
    if (on) setImmediate(beat);
  };
  setImmediate(beat);
  const info = await parseInfo(text);
  on = false;
  assert.deepEqual([...info.family], JSON.parse(text).family);
  t.diagnostic(`longest block while reading ${Math.round(text.length / 1000)} kB: ${longest.toFixed(1)} ms`);
  assert.ok(longest < 60, `${longest} ms`); // generous: other programs may be running
});

test("attackRows lists the attack flows from the metadata alone", async () => {
  const reel = await load(reelFiles([{ family: 0 }, { family: 0 }, { family: 3 }, { family: 0 }, { family: 8 }], { sizes: [1] }));
  assert.deepEqual([...attackRows(reel)], [2, 4]);
});
