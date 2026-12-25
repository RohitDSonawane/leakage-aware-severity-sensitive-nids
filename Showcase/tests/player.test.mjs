import assert from "node:assert/strict";
import test from "node:test";
import { Player } from "../site/js/engine/index.js";
import { echoModel, fakeTime, manifest, memoryFetch, modelFiles, reelFiles, until } from "./helpers.mjs";

const LEVELS = { net2017: { "0.01": 0.2, "0.001": 0.5 }, net2018: { "0.01": 0.2, "0.001": 0.5 } };

/** The whole site in memory: two models, and the same rows as both networks. */
const files = (rows, { rows2018 = rows, sizes } = {}) => ({
  ...modelFiles("home", echoModel(LEVELS)),
  ...modelFiles("labels200", echoModel({ net2018: LEVELS.net2018 })),
  ...reelFiles(rows, { name: "net2017", sizes }),
  ...reelFiles(rows2018, { name: "net2018", sizes }),
});

const many = (n) => Array.from({ length: n }, (_, i) => ({ family: i % 9, t: i }));

/** `all`: wait for every part, so that the fake clock alone decides what happens. */
async function setup(rows, { sizes, before, site = files(rows, { sizes }), all = true, ...options } = {}) {
  const time = fakeTime();
  const player = new Player({ manifest: manifest(), fetch: memoryFetch(site, before), document: null, ...time.options, ...options });
  const log = { tick: [], alert: [], level: [], buffering: [], end: [], error: [] };
  for (const type of Object.keys(log)) player.on(type, (e) => log[type].push(e));
  await player.load("net2017", "home");
  if (all) await player.reel.until(player.length);
  log.level.length = 0;
  return { player, time, log, site };
}

/** Fails unless the ticks cover every flow once, in order. */
function complete(ticks, n, from = 0) {
  const seen = ticks.flatMap((t) => {
    assert.equal(t.flows.length, t.to - t.from);
    assert.equal(t.decisions.length, t.flows.length);
    return t.flows.map((f) => f.i);
  });
  assert.deepEqual(seen, Array.from({ length: n - from }, (_, i) => from + i));
}

test("tally: weighted, by the contract", async () => {
  const { player, time, log } = await setup([
    { family: 0, weight: 10 }, // normal, quiet
    { family: 0, weight: 30, says: 1 }, // false alarm
    { family: 1, weight: 2 }, // DoS, named
    { family: 1, weight: 6, says: 2 }, // DoS, caught but called DDoS
    { family: 4, weight: 5, says: 0 }, // web attack, missed
    { family: 8, weight: 1 }, // Heartbleed: counted, but not part of recallAvg
  ]);
  assert.deepEqual([player.tally.recallAvg, player.tally.falseAlarmRate], [null, null]);
  const finished = player.finish();
  time.frames(1000);
  const tally = await finished;
  assert.deepEqual(tally, {
    seen: [40, 8, 0, 0, 5, 0, 0, 0, 1], caught: [0, 8, 0, 0, 0, 0, 0, 0, 1], named: [0, 2, 0, 0, 0, 0, 0, 0, 1],
    falseAlarms: 30, falseAlarmRate: 0.75, recallAvg: 0.5,
  });
  assert.deepEqual(log.end, [{ tally }]);
  assert.deepEqual(player.tally, tally);
});


for (const speed of [0.5, 7, 60, 999, 50000, 1e9]) {
  test(`no flow is lost at ${speed} flows per second`, async () => {
    const n = speed < 1 ? 5 : 1500;
    const { player, time, log } = await setup(many(n), { speed });
    player.play();
    time.frames(1e5);
    complete(log.tick, n);
    assert.equal(log.end.length, 1);
    assert.equal(player.playing, false);
    assert.ok(player.ended);
    assert.equal(log.tick.at(-1).tally.seen.reduce((a, b) => a + b), n);
  });
}

test("the speed is kept, and a change applies at once", async () => {
  const { player, time } = await setup(many(3000), { speed: 100 });
  player.play();
  time.frames(125); // 2 seconds
  assert.ok(Math.abs(player.position - 200) <= 1, `${player.position}`);
  player.setSpeed(500);
  time.frames(125);
  assert.ok(Math.abs(player.position - 1200) <= 2, `${player.position}`);
  assert.throws(() => player.setSpeed(0), RangeError);
});

test("flows are scored when they are played, never before", async () => {
  const { player, time } = await setup(many(2000), { speed: 1000 });
  let scored = 0;
  const score = player.model.score;
  player.model.score = function (rows, n) {
    scored += n;
    return score.call(this, rows, n);
  };
  assert.equal(scored, 0);
  player.play();
  for (let i = 0; i < 50; i++) {
    time.frames(1);
    assert.equal(scored, player.position);
  }
  assert.ok(scored > 0 && scored < 2000);
});

test("a frame stops scoring after about 8 ms, and no flow is lost on a slow device", async () => {
  const { player, time, log } = await setup(many(3000), { speed: 1e6 });
  const score = player.model.score;
  player.model.score = function (rows, n) {
    time.now += n * 0.2; // 5,000 flows per second
    return score.call(this, rows, n);
  };
  player.play();
  const spent = [];
  for (;;) {
    const before = time.now;
    if (!time.frames(1)) break;
    spent.push(time.now - before - 16);
  }
  complete(log.tick, 3000);
  assert.ok(Math.max(...spent.slice(1)) <= 11, `longest frame ${Math.max(...spent)} ms`);
});

test("pause and play continue without a jump", async () => {
  const { player, time, log } = await setup(many(500), { speed: 100 });
  player.play();
  time.frames(50);
  player.pause();
  const at = player.position;
  time.now += 60000;
  assert.equal(time.frames(10), 0);
  player.play();
  time.frames(1);
  assert.ok(player.position - at <= 3);
  time.frames(1e5);
  complete(log.tick, 500);
});

test("a hidden tab stops the clock; showing it again does not jump", async () => {
  const page = Object.assign(new EventTarget(), { hidden: false });
  const show = (visible) => {
    page.hidden = !visible;
    page.dispatchEvent(new Event("visibilitychange"));
  };
  const { player, time, log } = await setup(many(500), { speed: 100, document: page });
  player.play();
  time.frames(50);
  const at = player.position;
  show(false);
  assert.equal(time.frames(10), 0);
  assert.equal(player.playing, true, "still counts as playing");
  time.now += 3600000;
  show(true);
  time.frames(1);
  assert.ok(player.position - at <= 3);
  time.frames(1e5);
  complete(log.tick, 500);
  player.destroy();
});

test("a stalled page catches up by a tenth of a second at most", async () => {
  const { player, time } = await setup(many(5000), { speed: 1000 });
  player.play();
  time.frames(10);
  const at = player.position;
  time.frames(1, 30000);
  assert.ok(player.position - at <= 101);
});

test("a new alarm level applies to later flows only", async () => {
  // Every flow has an attack probability of about 0.27.
  const { player, time, log } = await setup(new Array(400).fill({ family: 1, says: 0, doubt: true }), { speed: 1000 });
  player.play();
  time.frames(10);
  assert.equal(player.book.size, 0);
  const at = player.position;
  player.setLevel(0.01);
  player.setLevel("0.01");
  assert.deepEqual(log.level, [{ key: "0.01", level: 0.2, from: at }], "one event per change");
  time.frames(5);
  const second = player.position;
  player.setLevel("0.001");
  time.frames(5);
  player.setLevel("normal");
  assert.equal(player.level, null);
  time.frames(1e5);
  const alarms = log.tick.flatMap((t) => t.decisions.map((d) => d.alarm));
  assert.deepEqual(alarms, Array.from({ length: 400 }, (_, i) => i >= at && i < second));
  assert.equal(player.tally.caught[1], second - at);
  assert.throws(() => player.setLevel("0.5"), RangeError);
});

test("a level the model does not have falls back to normal, with an event", async () => {
  const { player, log } = await setup(many(20));
  assert.deepEqual(player.levels, ["0.01", "0.001"]);
  player.setLevel("0.01");
  await player.load("net2017", "labels200");
  assert.equal(player.level, null);
  assert.deepEqual(log.level.at(-1), { key: null, level: null, from: 0 });
});

test("alerts: new once, then updated, before the tick of their frame", async () => {
  const { player, time } = await setup([{ family: 1, t: 0 }, { family: 1, t: 60 }, { family: 1, t: 121 }], { speed: 1000 });
  const order = [];
  player.on("alert", ({ entry, isNew }) => order.push([entry.id, isNew]));
  player.on("tick", () => order.push("tick"));
  player.play();
  time.frames(1);
  assert.deepEqual(order, [[1, true], [1, false], [2, true], "tick"]);
  assert.equal(player.book.ranked(5).length, 2);
  assert.equal(player.book.entries[0].srcHost, "a");
});

test("restart clears the tally and the book, and keeps playing", async () => {
  const { player, time, log } = await setup(many(300), { speed: 1000 });
  player.play();
  time.frames(10);
  player.restart();
  assert.deepEqual([player.position, player.book.size, player.playing], [0, 0, true]);
  assert.ok(player.tally.seen.every((v) => v === 0));
  log.tick.length = 0;
  time.frames(1e5);
  complete(log.tick, 300);
  player.play();
  assert.equal(player.playing, false, "play does nothing at the end");
  player.restart();
  player.play();
  time.frames(1e5);
  assert.equal(log.end.length, 2);
});

test("restart from inside a handler ends the old run cleanly", async () => {
  const { player, time, log } = await setup(many(100), { speed: 1e6 });
  const stop = player.on("alert", () => {
    stop();
    log.tick.length = 0;
    player.restart();
  });
  player.play();
  time.frames(1e5);
  complete(log.tick, 100);
  assert.equal(log.end.length, 1);
});

test("a newer load wins, even if the older one answers last", async () => {
  let release;
  const held = new Promise((r) => (release = r));
  const time = fakeTime();
  const all = files(many(50), { rows2018: many(70) });
  const player = new Player({
    manifest: manifest(), document: null, ...time.options,
    // This fetch ignores the abort signal, as a slow cache might.
    fetch: async (url) => {
      if (url.includes("net2017")) await held;
      return new Response(all[url]);
    },
  });
  const ends = [];
  player.on("end", (e) => ends.push(e));
  const old = player.load("net2017", "home");
  const fresh = player.load("net2018", "labels200");
  player.play();
  assert.equal(await fresh, true);
  release();
  assert.equal(await old, false);
  assert.deepEqual([player.reel.name, player.model.name, player.length], ["net2018", "labels200", 70]);
  time.frames(1e5);
  assert.equal(ends[0].tally.seen.reduce((a, b) => a + b), 70);
});

test("load while playing stops the old reel and starts from zero", async () => {
  const { player, time, log } = await setup(many(300), { speed: 1000 });
  player.play();
  time.frames(5);
  log.tick.length = 0;
  const loading = player.load("net2018", "home");
  assert.equal(time.frames(5), 0);
  assert.deepEqual([player.playing, player.loading, player.position], [false, true, 0]);
  await loading;
  player.play();
  time.frames(1e5);
  complete(log.tick, 300);
});

test("a failed load rejects, reports once and can be tried again", async () => {
  const { player, log } = await setup(many(10));
  await assert.rejects(player.load("net2099", "home"), /net2099.*404/);
  assert.equal(log.error.length, 1);
  assert.deepEqual([player.playing, player.loading, player.length], [false, false, 0]);
  assert.equal(log.error[0].canRetry, false);
  assert.equal(await player.load("net2018", "home"), true);
});

test("an error while scoring stops the player and is reported", async () => {
  const { player, time, log } = await setup(many(10));
  player.model.score = () => { throw new Error("broken"); };
  player.play();
  time.frames(10);
  assert.equal(log.error[0].error.message, "broken");
  assert.equal(player.playing, false);
});

test("a failing handler does not stop the player", async (t) => {
  const errors = t.mock.method(console, "error", () => {});
  const { player, time, log } = await setup(many(50), { speed: 1000 });
  player.on("tick", () => { throw new Error("page bug"); });
  player.play();
  time.frames(1e5);
  assert.ok(errors.mock.callCount() > 0);
  assert.equal(log.end.length, 1);
});

test("finish plays the rest with the same result as normal play; pause cancels it", async () => {
  const a = await setup(many(2000), { speed: 500 });
  a.player.play();
  a.time.frames(1e5);
  const b = await setup(many(2000), { speed: 1 });
  const first = b.player.finish();
  b.player.pause();
  assert.equal(await first, null);
  const second = b.player.finish();
  assert.ok(b.time.frames(1e5) < 100);
  assert.deepEqual(await second, a.player.tally);
  complete(b.log.tick, 2000);
  assert.deepEqual(b.player.book.entries, a.player.book.entries);
  assert.deepEqual(await b.player.finish(), a.player.tally, "at the end it answers at once");
});

test("real timers: runs in Node without a browser", async () => {
  const player = new Player({ manifest: manifest(), fetch: memoryFetch(files(many(1000))) });
  const totals = [];
  await player.load("net2017", "home", { onProgress: (p) => totals.push(p.loaded) });
  assert.ok(totals.length >= 4 && totals.every((v, i) => !i || v >= totals[i - 1]));
  const tally = await player.finish();
  assert.equal(tally.seen.reduce((a, b) => a + b), 1000);
});

// Amendment 1

test("parts of odd sizes: no flow lost, and the same result as in one part", async () => {
  const rows = many(700);
  const one = await setup(rows, { speed: 5000 });
  const odd = await setup(rows, { speed: 5000, sizes: [3, 1, 250, 17, 64] });
  for (const { player, time } of [one, odd]) {
    player.play();
    time.frames(1e5);
  }
  complete(odd.log.tick, 700);
  assert.deepEqual(odd.player.tally, one.player.tally);
  assert.deepEqual(odd.player.book.entries, one.player.book.entries);
});

test("playback overtakes a slow download: it waits, says so, and loses no flow", async () => {
  const gates = [];
  const { player, time, log } = await setup(many(300), {
    speed: 1e6, sizes: [40], all: false,
    before: (url) => (/\.[1-9]\d*\.bin/.test(url) ? new Promise((open) => gates.push(open)) : null),
  });
  player.play();
  let rounds = 0;
  while (!player.ended) {
    time.frames(1e5);
    if (player.ended) break;
    assert.deepEqual([player.waiting, player.playing, log.buffering.at(-1)], [true, true, { waiting: true }]);
    assert.equal(player.position, player.reel.loaded);
    time.now += 60000; // a long wait must not turn into a jump
    await until(() => gates.length);
    gates.pop()(); // the newest request first: out of order
    await until(() => gates.length || player.reel.loaded === 300 || !player.waiting);
    rounds++;
  }
  assert.ok(rounds >= 3);
  complete(log.tick, 300);
  assert.equal(log.buffering.at(-1).waiting, false);
  assert.equal(log.buffering.filter((b) => b.waiting).length, log.buffering.filter((b) => !b.waiting).length);
  assert.equal(log.end.length, 1);
});

test("after a wait the speed is kept, without a jump", async () => {
  let open;
  const gate = new Promise((r) => (open = r));
  const { player, time } = await setup(many(400), { speed: 100, sizes: [50, 350], all: false, before: (url) => (url.includes(".1.bin") ? gate : null) });
  player.play();
  time.frames(1e4);
  assert.deepEqual([player.position, player.waiting], [50, true]);
  time.now += 600000;
  open();
  await until(() => !player.waiting);
  time.frames(1);
  assert.ok(player.position <= 52, `${player.position}`);
});

test("a missing part raises an error when it is needed; play() tries again from the same flow", async () => {
  const site = files(many(100), { sizes: [30] });
  const lost = site["data/reels/net2017.2.bin.gz"];
  delete site["data/reels/net2017.2.bin.gz"];
  const { player, time, log } = await setup([], { site, speed: 1e6, all: false });
  player.play();
  for (let i = 0; !log.error.length && i < 100; i++) {
    time.frames(1e3);
    await new Promise((done) => setTimeout(done, 1));
  }
  assert.equal(log.error.length, 1);
  assert.equal(log.error[0].canRetry, true);
  assert.match(log.error[0].error.message, /net2017\.2\.bin\.gz.*404/);
  assert.deepEqual([player.position, player.playing, player.waiting], [60, false, false]);
  const { tally } = log.tick.at(-1);
  assert.deepEqual(tally, player.tally);

  player.play();
  time.frames(10);
  await until(() => log.error.length === 2, "second failure");
  site["data/reels/net2017.2.bin.gz"] = lost;
  const result = player.finish();
  while (!player.ended) {
    time.frames(1e3);
    await new Promise((done) => setTimeout(done, 1));
  }
  assert.equal((await result).seen.reduce((a, b) => a + b), 100);
  complete(log.tick, 100);
  assert.equal(log.error.length, 2);
});

test("finish waits for all parts; after a failure it gives null", async () => {
  const { player, time, site } = await setup(many(90), { sizes: [20], all: false, before: () => new Promise((r) => setTimeout(r, 5)) });
  const done = player.finish();
  while (!player.ended) {
    time.frames(100);
    await new Promise((r) => setTimeout(r, 1));
  }
  assert.equal((await done).seen.reduce((a, b) => a + b), 90);

  delete site["data/reels/net2018.3.bin.gz"];
  await player.load("net2018", "home");
  const failed = player.finish();
  let answer;
  failed.then((v) => (answer = v));
  await until(() => (time.frames(100), answer !== undefined));
  assert.deepEqual([answer, player.position], [null, 60]);
});

test("quickUntil: fast up to that row, then the normal speed", async () => {
  const { player, time, log } = await setup(many(3000), { speed: 60 });
  player.play({ quickUntil: 2000 });
  while (player.position < 2000) assert.equal(time.frames(1), 1);
  assert.ok(log.tick.length < 40, `${log.tick.length} frames`);
  assert.equal(player.position, 2000, "stops exactly there");
  time.frames(125); // 2 seconds
  assert.ok(Math.abs(player.position - 2120) <= 2, `${player.position}`);
  time.frames(1e5);
  complete(log.tick, 3000);
});

test("quickUntil survives a pause, works before loading ends, and is cleared by restart", async () => {
  const time = fakeTime();
  const player = new Player({ manifest: manifest(), fetch: memoryFetch(files(many(500))), document: null, speed: 10, ...time.options });
  const loading = player.load("net2017", "home");
  player.play({ quickUntil: 400 });
  await loading;
  time.frames(1);
  player.pause();
  assert.ok(player.position > 10 && player.position < 400);
  player.play();
  time.frames(20);
  assert.ok(player.position >= 400 && player.position < 410);
  player.restart();
  time.frames(20);
  assert.ok(player.position < 10);
});

test("tick separates attacks caught from false alarms", async () => {
  const { player, time, log } = await setup([{ family: 0 }, { family: 1 }, { family: 0, says: 2 }, { family: 3, says: 0 }, { family: 5, says: 1 }], { speed: 1e6 });
  player.play();
  time.frames(1);
  const [tick] = log.tick;
  assert.deepEqual([tick.caught, tick.falseAlarms, tick.paused], [[1, 4], [2], false]);
});

test("pause sends one last tick with the final totals", async () => {
  const { player, time, log } = await setup(many(500), { speed: 1000 });
  player.pause();
  assert.equal(log.tick.length, 0, "nothing while not playing");
  player.play();
  time.frames(5);
  const before = log.tick.length;
  player.pause();
  player.pause();
  assert.equal(log.tick.length, before + 1);
  const last = log.tick.at(-1);
  assert.deepEqual([last.from, last.to, last.flows, last.paused], [player.position, player.position, [], true]);
  assert.equal(last.tally.seen.reduce((a, b) => a + b), player.position);
});

test("pause from inside an alert: the flows of that frame come first, then the last tick", async () => {
  const { player, time, log } = await setup(many(100), { speed: 1000 });
  const stop = player.on("alert", () => (stop(), player.pause()));
  player.play();
  time.frames(50);
  const [flows, last] = log.tick.slice(-2);
  assert.deepEqual([flows.paused, last.paused, last.from], [false, true, flows.to]);
  assert.deepEqual(last.tally, flows.tally);
  assert.equal(last.tally.seen.reduce((a, b) => a + b), player.position);
});

for (const when of ["before", "during"]) {
  test(`a level set ${when} load() applies from the first flow`, async () => {
    const time = fakeTime();
    // Every flow has an attack probability of about 0.27: an alarm at "0.01" only.
    const site = files(new Array(50).fill({ family: 1, says: 0, doubt: true }));
    const player = new Player({ manifest: manifest(), fetch: memoryFetch(site), document: null, speed: 1e6, ...time.options });
    const levels = [];
    player.on("level", (e) => levels.push(e));
    if (when === "before") player.setLevel("0.01");
    const loading = player.load("net2017", "home");
    if (when === "during") player.setLevel("0.01");
    assert.deepEqual([player.level, levels], ["0.01", []]);
    await loading;
    assert.deepEqual(levels, [{ key: "0.01", level: 0.2, from: 0 }]);
    player.play();
    time.frames(1e3);
    assert.equal(player.tally.caught[1], 50);
  });
}

/** A fetch for the site that never answers the held files, and records which requests were cancelled. */
function holding(site, held) {
  const requests = [];
  const fetch = memoryFetch(site, (url, signal) => {
    if (!held.test(url)) return;
    requests.push({ url, signal });
    return new Promise((_, refuse) => signal.addEventListener("abort", () => refuse(signal.reason)));
  });
  return { requests, fetch };
}

test("a newer load or destroy() cancels all downloads of the old one", async () => {
  const site = files(many(100), { sizes: [10] });
  for (const held of [/net2017/, /home\.bin/, /net2017\.[1-9]\.bin/]) {
    for (const end of ["load", "destroy"]) {
      const { requests, fetch } = holding(site, held);
      const player = new Player({ manifest: manifest(), fetch, document: null, ...fakeTime().options });
      const errors = [];
      player.on("error", (e) => errors.push(e));
      const old = player.load("net2017", "home");
      await until(() => requests.length);
      if (held.source.includes("[1-9]")) {
        assert.equal(await old, true);
        await until(() => requests.length === 3);
      }
      if (end === "load") assert.equal(await player.load("net2018", "labels200"), true);
      else player.destroy();
      assert.ok(requests.every((r) => r.signal.aborted), `${held} ${end}`);
      await old;
      const count = requests.length;
      await new Promise((done) => setTimeout(done, 20));
      assert.equal(requests.length, count, "nothing requested afterwards");
      assert.deepEqual(errors, []);
    }
  }
});

test("another model on the same network keeps the parts already there", async () => {
  const asked = [];
  const { player, time, log } = await setup(many(100), { sizes: [10], before: (url) => void asked.push(url) });
  asked.length = 0;
  await player.load("net2018", "home");
  await player.reel.until(100);
  asked.length = 0;
  await player.load("net2018", "labels200");
  assert.deepEqual(asked.sort(), ["data/models/labels200.bin.gz", "data/models/labels200.json"]);
  log.tick.length = 0;
  player.finish();
  time.frames(1e4);
  complete(log.tick, 100);
});

test("the four files needed at the start are requested at once", async () => {
  const asked = [];
  const fetch = memoryFetch(files(many(20)), (url) => void asked.push(url));
  const player = new Player({ manifest: manifest(), fetch, document: null, ...fakeTime().options });
  const loading = player.load("net2017", "home");
  assert.deepEqual(asked.map((u) => u.slice(5)).sort(), ["models/home.bin.gz", "models/home.json", "reels/net2017.0.bin.gz", "reels/net2017.json"]);
  await loading;
});
