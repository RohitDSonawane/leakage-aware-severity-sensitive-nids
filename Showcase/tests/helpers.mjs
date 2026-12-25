import fs from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";
import { loadReel } from "../site/js/engine/index.js";

export const FAMILIES = ["Benign", "DoS", "DDoS", "Brute Force", "Web Attack", "Bot", "Port Scan", "Infiltration", "Heartbleed"];
export const SERIOUSNESS = [0, 2, 2, 2, 2, 3, 1, 4, 3];
export const here = (path) => fileURLToPath(new URL(path, import.meta.url));

/** A typed array from a file, with its own aligned memory. */
export async function readArray(path, Type) {
  const b = await fs.readFile(path);
  return new Type(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
}

/** The published data files. */
export const DATA = here("../site/data/");

/** `count` rows of a published reel, spread over all of it, row by row. */
export async function publishedRows(network, count) {
  const reel = await loadReel(DATA, network, { fetch: diskFetch });
  await reel.until(reel.n);
  const out = new Float32Array(count * 78);
  for (let i = 0; i < count; i++) {
    const at = Math.floor((i * reel.n) / count);
    out.set(reel.rows(at, at + 1), i * 78);
  }
  return out;
}

/** A fetch that reads from the disk. */
export const diskFetch = async (url) => {
  try {
    return new Response(await fs.readFile(url));
  } catch (error) {
    if (error.code === "ENOENT") return new Response("not found", { status: 404 });
    throw error;
  }
};

/** A fetch over an object of { url: string | ArrayBuffer }. `before(url, signal)` may delay or refuse an answer. */
export const memoryFetch = (files, before) => async (url, { signal } = {}) => {
  await before?.(url, signal);
  signal?.throwIfAborted();
  return url in files ? new Response(files[url]) : new Response("not found", { status: 404 });
};

/** Model file from nested trees: a number is a leaf, [feature, threshold, left, right] a split. */
export function packModel(trees, base = new Array(9).fill(0), levels = {}) {
  const nodes = [];
  const add = (tree) => {
    const at = nodes.push(null) - 1;
    nodes[at] = typeof tree === "number" ? [tree, 0, 0, 255] : [tree[1], add(tree[2]), add(tree[3]), tree[0]];
    return at;
  };
  const roots = trees.map(add);
  const n = nodes.length;
  const buffer = new ArrayBuffer(n * 17);
  new Float64Array(buffer, 0, n).set(nodes.map((x) => x[0]));
  new Uint32Array(buffer, 8 * n, n).set(nodes.map((x) => x[1]));
  new Uint32Array(buffer, 12 * n, n).set(nodes.map((x) => x[2]));
  new Uint8Array(buffer, 16 * n, n).set(nodes.map((x) => x[3]));
  return { info: { nodes: n, k: 9, base, roots, levels }, buffer };
}

/**
 * A model that answers with the family written in feature 0. Feature 1 above 0.5 adds doubt:
 * the attack probability is then about 0.27 when feature 0 says Benign.
 */
export const echoModel = (levels) =>
  packModel(
    FAMILIES.map((_, c) => (c === 1 ? [0, 0.5, [1, 0.5, -20, -1], [0, 1.5, 0, -20]] : c === 0 ? [0, 0.5, 0, -20] : [0, c - 0.5, -20, [0, c + 0.5, 0, -20]])),
    undefined,
    levels,
  );

/**
 * Reel files from rows { t, src, dst, family, weight, says, doubt }. `says` is what echoModel answers.
 * The parts hold `sizes` rows; the last size repeats.
 */
export function packReel(rows, { name = "net2017", sizes = [1000], hosts = ["a", "b", "c"] } = {}) {
  const n = rows.length;
  const col = (key, otherwise) => rows.map((r, i) => r[key] ?? (typeof otherwise === "function" ? otherwise(i) : otherwise));
  const parts = [];
  const buffers = [];
  for (let from = 0, k = 0; from < n; k++) {
    const to = Math.min(n, from + (sizes[k] ?? sizes.at(-1)));
    const x = new Float32Array((to - from) * 78);
    rows.slice(from, to).forEach((r, i) => {
      x[i] = r.says ?? r.family ?? 0;
      x[to - from + i] = r.doubt ? 1 : 0;
      x[77 * (to - from) + i] = from + i;
    });
    buffers.push(x.buffer);
    parts.push({ file: `${name}.${k}.bin.gz`, from, to, bytes: 0, raw_bytes: x.byteLength });
    from = to;
  }
  const info = {
    n, hosts, days: ["2017-07-03"], day: col("day", 0), t: col("t", (i) => i), duration: col("duration", 1), src: col("src", 0),
    dst: col("dst", 1), port: col("port", 80), family: col("family", 0), weight: col("weight", 1), parts,
  };
  return { info, buffers };
}

/** The same as { url: content }, as the site serves it. */
export function reelFiles(rows, options = {}) {
  const { info, buffers } = packReel(rows, options);
  const out = { [`data/reels/${options.name ?? "net2017"}.json`]: JSON.stringify(info) };
  buffers.forEach((b, k) => (out[`data/reels/${info.parts[k].file}`] = gzip(b)));
  return out;
}

export const modelFiles = (name, { info, buffer }) => ({ [`data/models/${name}.json`]: JSON.stringify(info), [`data/models/${name}.bin.gz`]: gzip(buffer) });

export const gzip = (buffer) => new Uint8Array(gzipSync(new Uint8Array(buffer)));

/** Lets pending promises, unpacking included, run until `condition` holds. */
export async function until(condition, what = "condition") {
  for (let i = 0; i < 2000; i++) {
    if (condition()) return;
    await new Promise((done) => setTimeout(done, 1));
  }
  throw new Error(`never happened: ${what}`);
}

export const manifest = (extra = {}) => ({
  families: FAMILIES, features: Array.from({ length: 78 }, (_, i) => `f${i}`), sure: 0.8, gap_seconds: 60, seriousness: SERIOUSNESS, ...extra,
});

/** A clock and frame queue moved by hand. */
export function fakeTime(ms = 16) {
  const time = { now: 0, queue: new Map(), id: 0 };
  return Object.assign(time, {
    options: { now: () => time.now, raf: (f) => (time.queue.set(++time.id, f), time.id), caf: (id) => time.queue.delete(id) },
    /** Runs up to `count` frames; returns how many had something to do. */
    frames(count, step = ms) {
      let ran = 0;
      while (ran < count && time.queue.size) {
        time.now += step;
        const [[id, f]] = time.queue;
        time.queue.delete(id);
        f();
        ran++;
      }
      return ran;
    },
  });
}
