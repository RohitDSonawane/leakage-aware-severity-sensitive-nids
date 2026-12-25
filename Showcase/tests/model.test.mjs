import assert from "node:assert/strict";
import crypto from "node:crypto";
import test from "node:test";
import { Model, loadManifest, loadModel } from "../site/js/engine/index.js";
import { DATA, diskFetch, echoModel, gzip, memoryFetch, modelFiles, packModel, publishedRows } from "./helpers.mjs";

// That the probabilities equal Python's is checked on every published flow in parity.test.mjs.

test("batch size does not change a single bit", async () => {
  const model = await loadModel(DATA, "home", { fetch: diskFetch });
  const x = await publishedRows("net2017", 200);
  const whole = model.score(x, 200);
  for (const size of [1, 7, 65]) {
    const parts = [];
    for (let i = 0; i < 200; i += size) parts.push(...model.score(x.subarray(i * 78, Math.min(200, i + size) * 78)));
    assert.deepEqual(parts, [...whole]);
  }
});

test("a value equal to the threshold goes left", () => {
  const { info, buffer } = packModel([[0, 0.5, 1, 0], ...new Array(8).fill(0)]);
  const model = new Model(info, buffer);
  const rows = new Float32Array(156);
  rows[0] = 0.5;
  rows[78] = 0.5000001;
  const p = model.score(rows, 2);
  assert.ok(p[0] > p[1]);
  assert.equal(p[9], p[10]);
});

const home = echoModel();
const BIN = "data/models/home.bin.gz";
const good = modelFiles("home", home);
const load = (files, manifest, onProgress) => loadModel("data/", "home", { fetch: memoryFetch(files), manifest, onProgress });

test("missing, truncated and damaged files give clear errors", async () => {
  await load(good);
  await assert.rejects(load({ ...good, [BIN]: gzip(home.buffer.slice(0, -1)) }), /home: the model file is damaged or incomplete: \d+ bytes, expected \d+/);
  await assert.rejects(load({ ...good, [BIN]: good[BIN].slice(0, -20) }), /home\.bin\.gz is damaged or incomplete: it cannot be unpacked/);
  await assert.rejects(load({ "data/models/home.json": good["data/models/home.json"] }), /Could not load data\/models\/home\.bin\.gz: the server answered 404/);
  await assert.rejects(load({ ...good, "data/models/home.json": "<!doctype html>" }), /home\.json is not valid JSON/);
  await assert.rejects(load({ ...good, "data/models/home.json": '{"nodes": 3}' }), /description is incomplete/);
  const outside = home.buffer.slice(0);
  new Uint32Array(outside, 8 * home.info.nodes, 1)[0] = 1e6;
  await assert.rejects(load({ ...good, [BIN]: gzip(outside) }), /points outside the file/);
  await assert.rejects(loadModel("data/", "home", { fetch: async () => { throw new TypeError("Failed to fetch"); } }), /Could not load .*Failed to fetch/);
});

const record = (bytes) => ({ bytes: bytes.length, sha256: crypto.createHash("sha256").update(bytes).digest("hex") });
const listed = (r) => ({ files: { "models/home.bin.gz": r } });

test("size and checksum of the compressed file are checked, and progress is reported", async () => {
  const r = record(good[BIN]);
  const seen = [];
  await load(good, listed(r), (p) => p.file.endsWith(".gz") && seen.push(p));
  assert.deepEqual(seen.at(-1), { file: "models/home.bin.gz", loaded: r.bytes, total: r.bytes });
  await assert.rejects(load(good, listed({ ...r, bytes: r.bytes + 1 })), /damaged or incomplete/);
  await assert.rejects(load(good, listed({ ...r, sha256: "0".repeat(64) })), /does not match its checksum/);
});

test("a server that already unpacked the gzip file is accepted; a cut file from it is not", async () => {
  const r = record(good[BIN]);
  const model = await load({ ...good, [BIN]: home.buffer }, listed(r));
  assert.deepEqual(model.value, new Model(home.info, home.buffer).value);
  await assert.rejects(load({ ...good, [BIN]: home.buffer.slice(0, -9) }, listed(r)), /damaged or incomplete/);
});

test("the checksum is skipped where crypto.subtle is missing", async (t) => {
  t.mock.getter(globalThis, "crypto", () => ({}));
  await load(good, listed({ sha256: "0".repeat(64) }));
});

test("loadManifest", async () => {
  assert.deepEqual(await loadManifest("data", { fetch: memoryFetch({ "data/manifest.json": '{"split":0}' }) }), { split: 0 });
});
