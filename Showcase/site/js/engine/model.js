import { getFile, getJson } from "./files.js";

export const FEATURES = 78;
const LEAF = 255;
const BYTES_PER_NODE = 8 + 4 + 4 + 1;
/** Rows scored together. Going tree by tree over a small block keeps the trees in the processor's cache. */
const BLOCK = 64;

/**
 * Gradient-boosted trees, evaluated exactly as scikit-learn does.
 * Missing values (NaN) are not supported: the exported data has none.
 */
export class Model {
  /**
   * @param {{ nodes: number, k: number, base: number[], roots: number[], levels?: Record<string, Record<string, number>> }} info
   * @param {ArrayBuffer} buffer @param {string} [name]
   */
  constructor(info, buffer, name = "model") {
    const n = info?.nodes;
    if (!Number.isInteger(n) || n < 1 || !Number.isInteger(info.k) || info.base?.length !== info.k || !info.roots?.length || info.roots.length % info.k) {
      throw new Error(`${name}: the model description is incomplete`);
    }
    if (buffer.byteLength !== n * BYTES_PER_NODE) {
      throw new Error(`${name}: the model file is damaged or incomplete: ${buffer.byteLength} bytes, expected ${n * BYTES_PER_NODE}`);
    }
    this.name = name;
    this.k = info.k;
    this.levels = info.levels ?? {};
    this.base = Float64Array.from(info.base);
    this.roots = Uint32Array.from(info.roots);
    this.value = new Float64Array(buffer, 0, n);
    this.left = new Uint32Array(buffer, 8 * n, n);
    this.right = new Uint32Array(buffer, 12 * n, n);
    this.feature = new Uint8Array(buffer, 16 * n, n);
    const bad = this.feature.some((f, i) => f !== LEAF && (f >= FEATURES || this.left[i] >= n || this.right[i] >= n));
    if (bad || this.roots.some((r) => r >= n)) throw new Error(`${name}: the model file is damaged: a tree points outside the file`);
  }

  /**
   * Probabilities of all families for `n` flows.
   * @param {Float32Array} rows  n * 78 values, row by row
   * @param {number} [n]
   * @returns {Float64Array}  n * 9 values, row by row
   */
  score(rows, n = rows.length / FEATURES) {
    if (!Number.isInteger(n) || rows.length < n * FEATURES) throw new Error(`score: ${rows.length} values are not ${n} rows of ${FEATURES}`);
    const { k, base, roots, value, left, right, feature } = this;
    const out = new Float64Array(n * k);
    for (let i = 0; i < n; i++) out.set(base, i * k);
    for (let start = 0; start < n; start += BLOCK) {
      const end = Math.min(n, start + BLOCK);
      for (let r = 0; r < roots.length; r++) {
        const root = roots[r];
        const family = r % k;
        for (let i = start; i < end; i++) {
          const row = i * FEATURES;
          let node = root;
          let f = feature[node];
          while (f !== LEAF) {
            node = rows[row + f] <= value[node] ? left[node] : right[node];
            f = feature[node];
          }
          out[i * k + family] += value[node];
        }
      }
    }
    for (let at = 0; at < out.length; at += k) {
      let top = -Infinity;
      for (let c = 0; c < k; c++) if (out[at + c] > top) top = out[at + c];
      let sum = 0;
      for (let c = 0; c < k; c++) sum += out[at + c] = Math.exp(out[at + c] - top);
      for (let c = 0; c < k; c++) out[at + c] /= sum;
    }
    return out;
  }
}

/**
 * @param {string} base  folder of the data files, e.g. "data/"
 * @param {string} name  "home", "labels200" or "labels2000"
 * @param {import("./files.js").LoadOptions} [options]
 * @returns {Promise<Model>}
 */
export async function loadModel(base, name, options) {
  const [info, buffer] = await Promise.all([getJson(base, `models/${name}.json`, options), getFile(base, `models/${name}.bin.gz`, options)]);
  return new Model(info, buffer, name);
}
