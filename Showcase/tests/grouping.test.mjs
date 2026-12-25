import assert from "node:assert/strict";
import test from "node:test";
import { AlertBook } from "../site/js/engine/index.js";
import { SERIOUSNESS } from "./helpers.mjs";

const book = () => new AlertBook({ gap: 60, seriousness: SERIOUSNESS });
const flow = (t, src = 0, dst = 1) => ({ t, src, dst });
const alarm = (family = 1, score = 0.9, sure = true) => ({ alarm: true, family, score, sure });

test("alarms exactly 60 seconds apart join; 60.001 seconds apart do not", () => {
  const b = book();
  const e = b.add(flow(0), alarm());
  assert.equal(b.add(flow(60), alarm()), e);
  assert.equal(b.add(flow(120), alarm()), e, "the gap counts from the last flow, not the first");
  const next = b.add(flow(180.001), alarm());
  assert.notEqual(next, e);
  assert.deepEqual([e.first, e.last, e.flows, next.first, next.flows, next.id], [0, 120, 3, 180.001, 1, 2]);
});

test("another source, target or named family is another entry", () => {
  const b = book();
  b.add(flow(0), alarm(1));
  b.add(flow(1, 1, 0), alarm(1));
  b.add(flow(1, 0, 2), alarm(1));
  b.add(flow(1), alarm(2));
  b.add(flow(2), alarm(1));
  assert.deepEqual(b.entries.map((e) => e.flows), [2, 1, 1, 1]);
});

test("an entry keeps the highest score and is sure if any flow was; no alarm adds nothing", () => {
  const b = book();
  const e = b.add(flow(0), alarm(5, 0.6, false));
  assert.equal(e.sure, false);
  b.add(flow(1), alarm(5, 0.95, true));
  b.add(flow(2), alarm(5, 0.7, false));
  assert.deepEqual([e.score, e.sure, e.seriousness, e.flows], [0.95, true, 3, 3]);
  assert.equal(b.add(flow(3), { ...alarm(), alarm: false }), null);
  assert.equal(b.size, 1);
});

test("ranking: seriousness, score, flows, newest", () => {
  const b = book();
  b.add(flow(0, 0), alarm(6, 1)); // 1: low seriousness
  b.add(flow(1, 1), alarm(1, 0.8)); // 2
  b.add(flow(2, 2), alarm(1, 0.9)); // 3
  b.add(flow(3, 3), alarm(1, 0.9)); // 4: newer than 3
  b.add(flow(4, 4), alarm(1, 0.9)); // 5: two flows
  b.add(flow(5, 4), alarm(1, 0.9));
  b.add(flow(6, 5), alarm(7, 0.1)); // 6: critical
  assert.deepEqual(b.ranked().map((e) => e.id), [6, 5, 4, 3, 2, 1]);
  assert.deepEqual(b.ranked(2).map((e) => e.id), [6, 5]);
  b.add(flow(7, 1), alarm(1, 0.99));
  assert.deepEqual(b.ranked(2).map((e) => e.id), [6, 2], "updated after a new alarm");
  assert.deepEqual(b.ranked(0), []);
});

test("ranked(limit) equals the start of the full ranking, and is quick with 20,000 entries", () => {
  const b = book();
  let seed = 1;
  const random = (n) => (seed = (seed * 48271) % 2147483647) % n;
  for (let i = 0; i < 20000; i++) b.add(flow(i, i), alarm(1 + random(8), random(20) / 20));
  const all = b.ranked();
  for (const limit of [1, 50, 19999]) assert.deepEqual(b.ranked(limit), all.slice(0, limit));
  const start = performance.now();
  for (let i = 0; i < 20; i++) {
    b.add(flow(20001 + i, i), alarm());
    b.ranked(50);
  }
  const each = (performance.now() - start) / 20;
  assert.ok(each < 20, `${each} ms for one ranking`);
});
