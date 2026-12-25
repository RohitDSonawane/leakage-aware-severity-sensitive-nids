import { decide } from "./detector.js";
import { AlertBook } from "./grouping.js";
import { FEATURES, loadModel } from "./model.js";
import { Reel, loadReel } from "./reel.js";

/** Longest scoring time in one frame, in milliseconds. */
const SLICE = 8;
/** Largest batch sent to the model at once. */
const BATCH = 256;
/** A frame never makes up for more than this many seconds, so a stalled page does not jump ahead. */
const CATCH_UP = 0.1;
const FAMILIES = 9;
/** Families counted in recallAvg: DoS, DDoS, Brute Force, Web Attack, Bot, Port Scan. */
const SCORED = [1, 2, 3, 4, 5, 6];

/**
 * Weighted counts so far. Rates are fractions from 0 to 1, or null while nothing has been seen to divide by.
 * @typedef {object} Tally
 * @property {number[]} seen  by true family
 * @property {number[]} caught  attacks flagged as any attack, by true family (position 0 stays 0)
 * @property {number[]} named  attacks flagged with the right family (position 0 stays 0)
 * @property {number} falseAlarms @property {number | null} falseAlarmRate @property {number | null} recallAvg
 */

class Counter {
  constructor() {
    this.seen = new Array(FAMILIES).fill(0);
    this.caught = new Array(FAMILIES).fill(0);
    this.named = new Array(FAMILIES).fill(0);
    this.falseAlarms = 0;
  }

  add({ family, weight }, decision) {
    this.seen[family] += weight;
    if (!decision.alarm) return;
    if (family === 0) {
      this.falseAlarms += weight;
      return;
    }
    this.caught[family] += weight;
    if (decision.family === family) this.named[family] += weight;
  }

  /** @returns {Tally} */
  snapshot() {
    const { seen, caught, named, falseAlarms } = this;
    const present = SCORED.filter((f) => seen[f] > 0);
    return {
      seen: seen.slice(), caught: caught.slice(), named: named.slice(), falseAlarms,
      falseAlarmRate: seen[0] > 0 ? falseAlarms / seen[0] : null,
      recallAvg: present.length ? present.reduce((sum, f) => sum + caught[f] / seen[f], 0) / present.length : null,
    };
  }
}

/**
 * Plays a reel through a model. Every flow is scored at the moment it is played, never before.
 *
 * Events, received with `on(type, handler)`:
 * - "tick"  { from, to, flows, decisions, tally, caught, falseAlarms, paused }  once per frame; `to` is not included.
 *   `caught` and `falseAlarms` are positions in `flows`: attacks flagged, and normal flows flagged.
 *   When the player pauses, a last tick follows with no flows and `paused` true. Its tally is the final word.
 * - "alert" { entry, isNew }  once per alarm, before the tick of the same frame
 * - "level" { key, level, from }  the level in force from flow `from` on: after a change, and after every load()
 * - "buffering" { waiting }  true when playback has caught up with the download, false when it goes on or gives up
 * - "end"   { tally }
 * - "error" { error, canRetry }  if canRetry, the position is kept and play() or finish() tries again
 */
export class Player {
  /**
   * @param {object} options
   * @param {any} options.manifest  content of manifest.json
   * @param {string} [options.base]  folder of the data files
   * @param {number} [options.speed]  flows per second
   * @param {typeof fetch} [options.fetch]
   * @param {(frame: () => void) => any} [options.raf]  replacement for requestAnimationFrame
   * @param {(id: any) => void} [options.caf]  replacement for cancelAnimationFrame
   * @param {() => number} [options.now]  clock in milliseconds
   * @param {Document | null} [options.document]  watched for the tab being hidden
   */
  constructor({ manifest, base = "data/", speed = 200, fetch, raf, caf, now, document = globalThis.document ?? null }) {
    if (manifest?.features?.length !== FEATURES) throw new Error("Player: the manifest is missing or incomplete");
    const browser = typeof globalThis.requestAnimationFrame === "function";
    this.manifest = manifest;
    this.base = base;
    this._fetch = fetch;
    this._raf = raf ?? (browser ? (f) => globalThis.requestAnimationFrame(f) : (f) => setTimeout(f, 16));
    this._caf = caf ?? (browser ? (id) => globalThis.cancelAnimationFrame(id) : (id) => clearTimeout(id));
    this._now = now ?? (() => performance.now());
    this._document = document;
    this._handlers = new Map();
    this._files = new Map();
    this._model = null;
    this._reel = null;
    this._loading = null;
    this._playing = false;
    this._finish = null;
    this._frame = null;
    /** The wait for the next part, if playback has caught up with the download. */
    this._waiting = null;
    /** True while a frame's events are being sent. */
    this._sending = false;
    this._pauseTick = false;
    this._key = null;
    /** Rises whenever the current run is replaced, so a frame in progress knows it must stop. */
    this._run = 0;
    /** Recent scoring time and flows, for choosing batch sizes. Starts from a cautious 10,000 flows per second. */
    this._cost = { ms: 1, flows: 10 };
    this._book = new AlertBook({ gap: manifest.gap_seconds, seriousness: manifest.seriousness });
    this._onVisibility = () => this._schedule();
    document?.addEventListener("visibilitychange", this._onVisibility);
    this.setSpeed(speed);
    this._reset();
  }

  get model() { return this._model; }
  get reel() { return this._reel; }
  get book() { return this._book; }
  get tally() { return this._counter.snapshot(); }
  /** Number of flows played so far. */
  get position() { return this._position; }
  /** Number of flows in the reel; 0 before loading. */
  get length() { return this._reel?.n ?? 0; }
  get playing() { return this._playing; }
  get loading() { return this._loading !== null; }
  /** True while playback waits for the next part of the reel. */
  get waiting() { return this._waiting !== null; }
  get ended() { return this._reel !== null && this._position >= this._reel.n; }
  get speed() { return this._speed; }
  /** Alarm level in force, or chosen for the load in progress: null for the normal setting, otherwise "0.01" or "0.001". */
  get level() { return this._key; }
  /** Alarm levels available for this model on this network, besides normal. */
  get levels() { return this._model ? Object.keys(this._levels()) : []; }

  /** @param {string} type @param {(data: any) => void} handler @returns {() => void} stops listening */
  on(type, handler) {
    if (!this._handlers.has(type)) this._handlers.set(type, new Set());
    this._handlers.get(type).add(handler);
    return () => this._handlers.get(type).delete(handler);
  }

  /**
   * Loads a model and the first part of a reel, and goes back to the start, paused. The other parts follow by
   * themselves. Files already loaded are reused. A newer load() replaces an older one and cancels its downloads.
   * play(), finish() and setLevel() may be called at once; they then apply when the files are there.
   * @param {string} network @param {string} model
   * @param {{ onProgress?: (p: { loaded: number, total: number | null }) => void }} [options]  bytes needed before it can start
   * @returns {Promise<boolean>}  false if a newer load() took over; rejects if a file is missing or damaged
   */
  async load(network, model, { onProgress } = {}) {
    this._loading?.abort();
    const mine = (this._loading = new AbortController());
    this._stop();
    this._reel = null;
    this._model = null;
    this._reset();
    this._stopReels(network);
    const paths = [`reels/${network}.json`, `reels/${network}.0.bin.gz`, `models/${model}.json`, `models/${model}.bin.gz`]
      .filter((path) => !this._files.has(path.startsWith("reels") ? `reels/${network}` : `models/${model}`));
    const sizes = paths.map((path) => this.manifest.files?.[path]?.bytes);
    const total = sizes.every(Number.isInteger) ? sizes.reduce((a, b) => a + b, 0) : null;
    const loaded = {};
    const options = {
      fetch: this._fetch, manifest: this.manifest, signal: mine.signal,
      onProgress: (p) => {
        loaded[p.file] = p.loaded;
        if (this._loading === mine) onProgress?.({ loaded: Object.values(loaded).reduce((a, b) => a + b, 0), total });
      },
    };
    try {
      const [r, m] = await Promise.all([
        this._cached(`reels/${network}`, mine.signal, () => loadReel(this.base, network, options)),
        this._cached(`models/${model}`, mine.signal, () => loadModel(this.base, model, options)),
      ]);
      if (this._loading !== mine) return false;
      this._reel = r;
      this._model = m;
    } catch (error) {
      if (this._loading !== mine) return false;
      mine.abort();
      this._loading = null;
      this._stop();
      this._stopReels();
      this._emit("error", { error, canRetry: false });
      throw error;
    }
    this._loading = null;
    this._reel.fetchRest();
    if (this._key !== null && !(this._key in this._levels())) this._key = null;
    this._sendLevel();
    this._schedule();
    return true;
  }

  /**
   * Starts or continues. Does nothing at the end of the reel; call restart() first.
   * @param {{ quickUntil?: number }} [options]  flows before this row are played as fast as the device can score them.
   *   It stays in force through pauses until that row is reached, or restart() or load() is called.
   */
  play({ quickUntil } = {}) {
    if (this.ended || (!this._reel && !this._loading)) return;
    if (quickUntil !== undefined) this._quick = quickUntil;
    this._pauseTick = false;
    this._playing = true;
    this._schedule();
  }

  /**
   * Stops; play() continues with the next flow. Also ends a finish() in progress.
   * One last "tick" without flows, marked `paused`, carries the totals of everything scored.
   */
  pause() {
    if (!this._playing) return;
    this._stop();
    if (!this._reel || this.ended) return;
    if (this._sending) this._pauseTick = true;
    else this._sendPause();
  }

  /** Back to the first flow with an empty tally and alert book. Keeps playing if it was playing. */
  restart() {
    this._endFinish(null);
    this._endWait();
    this._reset();
    this._schedule();
  }

  /** @param {number} flowsPerSecond */
  setSpeed(flowsPerSecond) {
    if (!(flowsPerSecond > 0 && flowsPerSecond < Infinity)) throw new RangeError("setSpeed: flows per second must be a positive number");
    this._speed = flowsPerSecond;
  }

  /**
   * Changes the alarm level for the flows still to come. Earlier alerts stay as they were.
   * Before or during a load() the choice is remembered. If the loaded model has no such level, the normal setting
   * is used. The "level" event after each load() says what is in force.
   * @param {string | number | null} key  "0.01", "0.001", or null (also "normal") for the normal setting
   */
  setLevel(key) {
    const next = key === null || key === "normal" ? null : String(key);
    if (next !== null && this._model && !(next in this._levels())) {
      throw new RangeError(`setLevel: ${this._model.name} has no level "${next}" for ${this._reel.name}`);
    }
    if (next === this._key) return;
    this._key = next;
    if (this._model) this._sendLevel();
  }

  /**
   * Scores all remaining flows as fast as possible, still in short slices with a tick for each. Waits for all parts.
   * @returns {Promise<Tally | null>}  the final tally, or null if pause(), restart(), load() or an error came first
   */
  finish() {
    if (this.ended) return Promise.resolve(this.tally);
    if (!this._reel && !this._loading) return Promise.resolve(null);
    this._finish ??= withResolvers();
    this._playing = true;
    this._schedule();
    return this._finish.promise;
  }

  /** Stops everything, downloads included, and lets go of the page. */
  destroy() {
    this._loading?.abort();
    this._loading = null;
    this._handlers.clear();
    this._stop();
    this._stopReels();
    this._document?.removeEventListener("visibilitychange", this._onVisibility);
  }

  _levels() {
    return this._model.levels[this._reel.name] ?? {};
  }

  _sendLevel() {
    this._emit("level", { key: this._key, level: this._levelValue(), from: this._position });
  }

  _sendPause() {
    this._pauseTick = false;
    const at = this._position;
    this._emit("tick", { from: at, to: at, flows: [], decisions: [], tally: this.tally, caught: [], falseAlarms: [], paused: true });
  }

  /** Cancels the downloads of all reels but `keep`. */
  _stopReels(keep) {
    for (const file of this._files.values()) if (file instanceof Reel && file.name !== keep) file.stop();
  }

  /** The level as a number; null at the normal setting or while no model is loaded. */
  _levelValue() {
    return this._key === null || !this._model ? null : this._levels()[this._key];
  }

  async _cached(path, signal, get) {
    if (this._files.has(path)) return this._files.get(path);
    const file = await get();
    if (signal.aborted) file.stop?.();
    else this._files.set(path, file);
    return file;
  }

  _reset() {
    this._run++;
    this._position = 0;
    this._owed = 0;
    this._quick = 0;
    this._pauseTick = false;
    this._counter = new Counter();
    this._book.clear();
  }

  _stop() {
    this._playing = false;
    this._endFinish(null);
    this._endWait();
    this._schedule();
  }

  _endWait() {
    if (!this._waiting) return;
    this._waiting = null;
    this._emit("buffering", { waiting: false });
  }

  /** Playback has caught up with the download: rest until the next flow is there. */
  _wait() {
    const mine = (this._waiting = {});
    this._owed = 0;
    this._emit("buffering", { waiting: true });
    if (this._waiting !== mine) return;
    const go = () => {
      if (this._waiting !== mine) return;
      this._endWait();
      this._schedule();
    };
    this._reel.until(this._position).then(go, (error) => this._waiting === mine && this._fail(error, true));
  }

  /** Stops where it is and reports the error. */
  _fail(error, canRetry) {
    this.pause();
    this._emit("error", { error, canRetry });
  }

  _endFinish(result) {
    this._finish?.resolve(result);
    this._finish = null;
  }

  /** Requests the next frame if there is something to do and the tab is visible; otherwise cancels it. */
  _schedule() {
    const run = this._playing && this._reel && this._model && !this._waiting && !this._document?.hidden;
    if (run && this._frame === null) {
      this._last = this._now();
      this._frame = this._raf(() => this._step());
    } else if (!run && this._frame !== null) {
      this._caf(this._frame);
      this._frame = null;
    }
  }

  _step() {
    this._frame = null;
    if (!this._playing || !this._reel) return;
    const start = this._now();
    this._owed += Math.min(Math.max(0, start - this._last) / 1000, CATCH_UP) * this._speed;
    this._playDue(start);
    if (this._playing && !this._waiting && this._reel && this._position === this._reel.loaded && !this.ended) this._wait();
    this._schedule();
    this._last = start;
  }

  _playDue(start) {
    const { _reel: reel, _run: run } = this;
    const from = this._position;
    const quick = from < this._quick;
    const due = this._finish ? Infinity : quick ? this._quick - from : Math.floor(this._owed);
    const cost = this._cost;
    const target = Math.min(reel.loaded, from + due, from + Math.max(1, Math.floor((SLICE * cost.flows) / cost.ms)));
    const level = this._levelValue();
    const flows = [];
    const decisions = [];
    const alerts = [];
    const caught = [];
    const falseAlarms = [];
    let failure = null;
    while (this._position < target && (flows.length === 0 || this._now() - start < SLICE)) {
      const before = this._now();
      // Batches of about 2 ms, so a slow device can still stop in time.
      const size = Math.min(target - this._position, BATCH, Math.max(1, Math.ceil((2 * cost.flows) / cost.ms)));
      let p;
      try {
        p = this._model.score(reel.rows(this._position, this._position + size), size);
      } catch (error) {
        failure = error;
        break;
      }
      for (let j = 0; j < size; j++) {
        const flow = reel.meta(this._position + j);
        const decision = decide(p, j * FAMILIES, level, this.manifest.sure);
        this._counter.add(flow, decision);
        const entry = this._book.add(flow, decision);
        if (entry) {
          alerts.push({ entry, isNew: entry.flows === 1 });
          (flow.family ? caught : falseAlarms).push(flows.length);
        }
        flows.push(flow);
        decisions.push(decision);
      }
      this._position += size;
      cost.ms = Math.max(1e-3, cost.ms * 0.9 + (this._now() - before));
      cost.flows = cost.flows * 0.9 + size;
    }
    if (flows.length) {
      this._owed = this._finish || quick ? 0 : Math.min(this._owed - flows.length, this._speed * CATCH_UP);
      this._sending = true;
      this._send(run, alerts, { from, to: this._position, flows, decisions, tally: this.tally, caught, falseAlarms, paused: false });
      this._sending = false;
      if (this._pauseTick && !this.ended) this._sendPause();
    }
    if (failure && this._run === run) this._fail(failure, true);
  }

  /** Sends the events of one frame. Stops if a handler starts another run. */
  _send(run, alerts, tick) {
    for (const alert of alerts) {
      this._emit("alert", alert);
      if (this._run !== run) return;
    }
    this._emit("tick", tick);
    if (this._run !== run || !this.ended) return;
    this._playing = false;
    this._endFinish(tick.tally);
    this._emit("end", { tally: tick.tally });
  }

  /** A handler that fails is reported in the console and does not stop the player. */
  _emit(type, data) {
    for (const handler of [...(this._handlers.get(type) ?? [])]) {
      try {
        handler(data);
      } catch (error) {
        console.error(`Player: a "${type}" handler failed`, error);
      }
    }
  }
}

/** Promise.withResolvers, for browsers that lack it. */
function withResolvers() {
  let resolve;
  const promise = new Promise((r) => (resolve = r));
  return { promise, resolve };
}
