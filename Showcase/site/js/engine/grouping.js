/**
 * One line in the alert list: alarms with the same source, target and named family, close together in time.
 * @typedef {object} Entry
 * @property {number} id  1, 2, 3 ... in order of appearance
 * @property {number} src @property {number} dst  positions in the reel's host list
 * @property {string} [srcHost] @property {string} [dstHost]
 * @property {number} family  the family the detector named
 * @property {number} first @property {number} last  seconds since the reel's first flow
 * @property {number} flows @property {number} score  highest attack probability
 * @property {boolean} sure  true if the type was sure for at least one flow
 * @property {number} seriousness  1 low to 4 critical
 */

/** Most urgent first: seriousness, attack probability, size, newest. */
const urgency = (a, b) => b.seriousness - a.seriousness || b.score - a.score || b.flows - a.flows || b.last - a.last || b.id - a.id;

export class AlertBook {
  /** @param {{ gap: number, seriousness: number[] }} options  gap in seconds */
  constructor({ gap, seriousness }) {
    this.gap = gap;
    this.seriousness = seriousness;
    this.clear();
  }

  clear() {
    /** @type {Entry[]} all entries in order of appearance */
    this.entries = [];
    this._newest = new Map();
    this._cache = null;
  }

  get size() {
    return this.entries.length;
  }

  /**
   * Adds one alarm. Flows must come in time order. The entry is new if its `flows` is 1.
   * @param {{ src: number, dst: number, t: number, srcHost?: string, dstHost?: string }} flow
   * @param {import("./detector.js").Decision} decision
   * @returns {Entry | null}  null if the decision is not an alarm
   */
  add(flow, decision) {
    if (!decision.alarm) return null;
    this._cache = null;
    const { family, score, sure } = decision;
    const key = `${flow.src}|${flow.dst}|${family}`;
    let entry = this._newest.get(key);
    if (entry && flow.t - entry.last <= this.gap) {
      entry.last = Math.max(entry.last, flow.t);
      entry.flows++;
      entry.score = Math.max(entry.score, score);
      entry.sure ||= sure;
      return entry;
    }
    entry = {
      id: this.entries.length + 1, src: flow.src, dst: flow.dst, srcHost: flow.srcHost, dstHost: flow.dstHost,
      family, first: flow.t, last: flow.t, flows: 1, score, sure, seriousness: this.seriousness[family],
    };
    this.entries.push(entry);
    this._newest.set(key, entry);
    return entry;
  }

  /**
   * The most urgent entries. The entries are the live ones, so they keep changing as alarms arrive.
   * @param {number} [limit] @returns {Entry[]}
   */
  ranked(limit = Infinity) {
    if (this._cache?.limit === limit) return this._cache.list.slice();
    let list;
    if (limit >= this.entries.length) {
      list = this.entries.slice().sort(urgency);
    } else {
      // Keep only the best `limit` while passing over the entries once; no full sort.
      list = [];
      for (const entry of limit > 0 ? this.entries : []) {
        if (list.length >= limit) {
          if (urgency(entry, list[list.length - 1]) > 0) continue;
          list.pop();
        }
        let lo = 0;
        let hi = list.length;
        while (lo < hi) {
          const mid = (lo + hi) >> 1;
          if (urgency(entry, list[mid]) < 0) hi = mid;
          else lo = mid + 1;
        }
        list.splice(lo, 0, entry);
      }
    }
    this._cache = { limit, list };
    return list.slice();
  }
}
