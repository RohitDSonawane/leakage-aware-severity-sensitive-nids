import { count, decimal, percent, word } from "./format.js";

const FORMATS = {
  p0: (v) => percent(v, 0),
  p1: (v) => percent(v, 1),
  p2: (v) => percent(v, 2),
  // For values saved with one decimal, where 0.0 may stand for a very small number.
  p1z: (v) => `${decimal(v)}%`,
  i: count,
  w: word,
};

const find = (data, path) => path.split("/").reduce((value, key) => value?.[key], data);

/** Reads "all5/home_2017/macro_f1" from an object. Slashes, because some keys contain dots. */
export function at(data, path) {
  const value = find(data, path);
  if (value === undefined) throw new Error(`results.json has no "${path}"`);
  return value;
}

/**
 * Fills every element that carries data-n with the saved result it names.
 * A sentence (class "s", or else the whole paragraph) whose number was never saved is hidden.
 */
export function bindNumbers(root, results) {
  for (const el of root.querySelectorAll("[data-n]")) {
    const value = find(results, el.dataset.n);
    if (value === undefined || value === null) {
      if (el.textContent) continue;
      (el.closest(".s") ?? el.closest("p, dd, figcaption") ?? el).hidden = true;
      continue;
    }
    const text = FORMATS[el.dataset.f ?? "p1"](value);
    // The headline is also in the HTML, for visitors without scripts. It must never differ from the data.
    if (el.textContent && el.textContent !== text) console.error(`the page says ${el.textContent}, results.json says ${text}`);
    el.textContent = text;
  }
}

/** Small sums over saved results that the text needs. */
export function derived({ story }) {
  const range = (values) => {
    const real = values.filter((v) => typeof v === "number");
    return real.length ? { min: Math.min(...real), max: Math.max(...real) } : null;
  };
  const { repair, transfer, verdicts } = story;
  return {
    repaired: { better: repair.models.filter((m) => m.verdict === "supported").length, models: repair.models.length },
    questions: { all: verdicts.length, answered: verdicts.filter((v) => v.verdict !== "inconclusive").length },
    loss_on_2017: range(transfer.loss.filter((l) => l.tested_on === 2017).map((l) => l.points)),
  };
}
