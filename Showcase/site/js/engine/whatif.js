import { decide } from "./detector.js";

/** The same column rules as SLOWER and FASTER in core6.py. */
const isSlower = (name) => name.includes("IAT") || name === "Flow Duration" || name.startsWith("Active") || name.startsWith("Idle");
const isFaster = (name) => name.endsWith("/s") || name.includes("Bulk Rate");

/**
 * One flow stretched `k` times in time: durations and gaps grow, rates shrink, sizes and counts stay.
 * Same result as core6.slowed for an attack flow, in 32-bit numbers as there. Only meant for attack flows.
 * @param {ArrayLike<number>} row  78 measurements
 * @param {string[]} features  their names, from the manifest
 * @param {number} k @returns {Float32Array} a new row
 */
export function slowed(row, features, k) {
  if (row.length !== features.length) throw new Error(`slowed: ${row.length} values but ${features.length} names`);
  if (!(k > 0 && k < Infinity)) throw new RangeError("slowed: k must be a positive number");
  const out = Float32Array.from(row);
  const by = Math.fround(k);
  features.forEach((name, i) => {
    if (isSlower(name)) out[i] *= by;
    if (isFaster(name)) out[i] /= by;
  });
  return out;
}

/**
 * Scores one attack flow at several speeds. `score` is the attack probability.
 * @param {import("./model.js").Model} model @param {ArrayLike<number>} row @param {string[]} features
 * @param {number[]} ks @param {{ level?: number | null, sure?: number }} [options]
 * @returns {({ k: number } & import("./detector.js").Decision)[]}
 */
export function slowedScores(model, row, features, ks, { level = null, sure = 0.8 } = {}) {
  const rows = new Float32Array(ks.length * row.length);
  ks.forEach((k, i) => rows.set(slowed(row, features, k), i * row.length));
  const p = model.score(rows, ks.length);
  return ks.map((k, i) => ({ k, ...decide(p, i * model.k, level, sure) }));
}
