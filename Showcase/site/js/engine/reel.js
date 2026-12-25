import { breather, getFile } from "./files.js";
import { FEATURES } from "./model.js";

const COLUMNS = { day: Uint16Array, t: Float64Array, duration: Float64Array, src: Uint32Array, dst: Uint32Array, port: Uint32Array, family: Uint8Array, weight: Float64Array };
/** Parts downloaded at the same time. */
const PARALLEL = 3;
/** Characters of a number column parsed at once; a millisecond or two on a PC. */
const PIECE = 1 << 16;

/**
 * One recorded flow, without its 78 measurements. `src`, `dst` and `day` are positions, as in the data file;
 * `srcHost`, `dstHost` and `date` are the texts to show. `family` is the true answer.
 * @typedef {{ i: number, t: number, duration: number, src: number, dst: number, srcHost: string, dstHost: string,
 *             port: number, day: number, date: string, family: number, weight: number }} Flow
 */

/** A recorded sample of one network, in the order the flows ended. Its measurements arrive in parts. */
export class Reel {
  /**
   * @param {any} info  the reel's metadata, with number columns as arrays or typed arrays
   * @param {string} name
   * @param {(file: string, signal: AbortSignal) => Promise<ArrayBuffer>} getPart  fetches and unpacks one part
   */
  constructor(info, name, getPart) {
    const n = info?.n;
    if (!Number.isInteger(n) || n < 1 || !Array.isArray(info.hosts) || !Array.isArray(info.days)) throw new Error(`${name}: the reel description is incomplete`);
    for (const c of Object.keys(COLUMNS)) {
      if (info[c]?.length !== n) throw new Error(`${name}: column "${c}" has ${info[c]?.length ?? 0} values, expected ${n}`);
    }
    let end = 0;
    for (const p of info.parts ?? []) {
      if (p.from !== end || !(p.to > p.from)) throw new Error(`${name}: the list of parts has a gap at flow ${end}`);
      end = p.to;
    }
    if (end !== n) throw new Error(`${name}: the parts hold ${end} flows, expected ${n}`);
    this.name = name;
    this.n = n;
    this.hosts = info.hosts;
    this.days = info.days;
    this.info = info;
    this.parts = info.parts;
    /** Flows available from the start of the reel without a gap. */
    this.loaded = 0;
    this._getPart = getPart;
    this._data = new Array(this.parts.length).fill(null);
    this._waiting = new Set();
    this._download = null;
  }

  /** Stores the unpacked bytes of part `k`. Parts may arrive in any order. */
  addPart(k, buffer) {
    const { from, to, file } = this.parts[k];
    const expected = (to - from) * FEATURES * 4;
    if (buffer.byteLength !== expected) throw new Error(`${file} is damaged or incomplete: ${buffer.byteLength} bytes unpacked, expected ${expected}`);
    this._data[k] = new Float32Array(buffer);
    const gap = this._data.indexOf(null);
    this.loaded = gap < 0 ? this.n : this.parts[gap].from;
    for (const w of this._waiting) if (w.count <= this.loaded) this._settle(w, w.resolve, true);
  }

  /**
   * Downloads the parts still missing, in order. Does nothing if a download is already running.
   * After a failure no new part is started, but parts on their way still arrive.
   */
  fetchRest() {
    if (this._download || this.loaded === this.n) return;
    const mine = (this._download = new AbortController());
    let next = 0;
    let failure = null;
    const worker = async () => {
      while (!failure && !mine.signal.aborted) {
        while (this._data[next]) next++;
        if (next >= this.parts.length) return;
        const k = next++;
        try {
          const buffer = await this._getPart(this.parts[k].file, mine.signal);
          if (!mine.signal.aborted) this.addPart(k, buffer);
        } catch (error) {
          failure ??= error;
        }
      }
    };
    Promise.all(Array.from({ length: PARALLEL }, worker)).then(() => {
      if (this._download !== mine) return;
      this._download = null;
      if (failure) for (const w of this._waiting) this._settle(w, w.reject, failure);
    });
  }

  /**
   * Waits until flow number `row` and all before it are there; `until(reel.n)` waits for the whole reel.
   * Restarts the download if it had failed or was stopped, so calling it again is also the way to retry.
   * @param {number} row
   * @returns {Promise<boolean>}  false if stop() came first; rejects if a part could not be loaded
   */
  until(row) {
    const count = Math.min(row + 1, this.n);
    if (count <= this.loaded) return Promise.resolve(true);
    return new Promise((resolve, reject) => {
      this._waiting.add({ count, resolve, reject });
      this.fetchRest();
    });
  }

  /** Cancels the downloads. Parts already here are kept; until() or fetchRest() continues. */
  stop() {
    const download = this._download;
    this._download = null;
    download?.abort();
    for (const w of this._waiting) this._settle(w, w.resolve, false);
  }

  _settle(waiter, how, value) {
    this._waiting.delete(waiter);
    how(value);
  }

  /**
   * Measurements of flows `from` up to, not including, `to`. They must be loaded.
   * @param {number} from @param {number} to @returns {Float32Array} row by row
   */
  rows(from, to) {
    if (!(from >= 0 && from <= to && to <= this.n)) throw new RangeError(`rows ${from} to ${to} are outside the reel of ${this.n}`);
    if (to > this.loaded) throw new RangeError(`rows ${from} to ${to} are not loaded yet, only ${this.loaded}; wait for until(${to - 1})`);
    const out = new Float32Array((to - from) * FEATURES);
    this.parts.forEach((part, k) => {
      const first = Math.max(from, part.from);
      const end = Math.min(to, part.to);
      if (first >= end) return;
      const columns = this._data[k];
      const height = part.to - part.from;
      for (let f = 0; f < FEATURES; f++) {
        let at = (first - from) * FEATURES + f;
        for (let i = f * height + first - part.from, stop = f * height + end - part.from; i < stop; i++, at += FEATURES) out[at] = columns[i];
      }
    });
    return out;
  }

  /** Available for every flow at once, also before its measurements arrive. @param {number} i @returns {Flow} */
  meta(i) {
    const r = this.info;
    const src = r.src[i];
    const dst = r.dst[i];
    return {
      i, t: r.t[i], duration: r.duration[i], src, dst, srcHost: this.hosts[src], dstHost: this.hosts[dst],
      port: r.port[i], day: r.day[i], date: this.days[r.day[i]], family: r.family[i], weight: r.weight[i],
    };
  }
}

/** Row numbers of all attack flows, in order. The first one is `attackRows(reel)[0]`. @param {Reel} reel */
export function attackRows(reel) {
  const out = [];
  for (let i = 0; i < reel.n; i++) if (reel.info.family[i] !== 0) out.push(i);
  return Uint32Array.from(out);
}

/**
 * Parses the metadata without holding up the page: the long number columns are cut out and read piece by piece.
 * @param {string} text @returns {Promise<any>}
 */
export async function parseInfo(text) {
  const breathe = breather();
  const columns = {};
  const small = [];
  let done = 0;
  const found = Object.keys(COLUMNS)
    .map((name) => ({ name, match: new RegExp(`"${name}"\\s*:\\s*\\[`).exec(text) }))
    .filter((c) => c.match)
    .sort((a, b) => a.match.index - b.match.index);
  for (const { name, match } of found) {
    await breathe();
    const start = match.index + match[0].length;
    const end = text.indexOf("]", start);
    if (end < 0) throw new SyntaxError(`column "${name}" has no end`);
    small.push(text.slice(done, start));
    done = end;
    const pieces = [];
    for (let at = start; at < end; ) {
      const comma = at + PIECE < end ? text.indexOf(",", at + PIECE) : -1;
      const stop = comma < 0 || comma > end ? end : comma;
      const values = JSON.parse(`[${text.slice(at, stop)}]`);
      if (values.some((v) => typeof v !== "number")) throw new SyntaxError(`column "${name}" holds something else than numbers`);
      pieces.push(values);
      at = stop + 1;
      await breathe();
    }
    const column = new COLUMNS[name](pieces.reduce((sum, p) => sum + p.length, 0));
    let at = 0;
    for (const p of pieces) {
      column.set(p, at);
      at += p.length;
    }
    columns[name] = column;
  }
  await breathe();
  return { ...JSON.parse(small.join("") + text.slice(done)), ...columns };
}

/**
 * Ready as soon as the metadata and the first part are there; the other parts follow by themselves.
 * @param {string} base  folder of the data files, e.g. "data/"
 * @param {string} network  "net2017" or "net2018"
 * @param {import("./files.js").LoadOptions} [options]  `signal` and `onProgress` cover the time until it is ready
 * @returns {Promise<Reel>}
 */
export async function loadReel(base, network, options = {}) {
  const firstFile = `${network}.0.bin.gz`;
  const file = `reels/${network}.json`;
  const readInfo = async () => {
    const buffer = await getFile(base, file, options);
    try {
      return await parseInfo(new TextDecoder().decode(buffer));
    } catch (cause) {
      throw new Error(`${file} is not valid JSON; it may be incomplete`, { cause });
    }
  };
  const [info, first] = await Promise.all([readInfo(), getFile(base, `reels/${firstFile}`, options)]);
  const { fetch, manifest } = options;
  const reel = new Reel(info, network, (part, signal) => getFile(base, `reels/${part}`, { fetch, manifest, signal }));
  if (reel.parts[0].file !== firstFile) throw new Error(`${network}: the first part should be called ${firstFile}`);
  reel.addPart(0, first);
  options.signal?.throwIfAborted();
  reel.fetchRest();
  return reel;
}
