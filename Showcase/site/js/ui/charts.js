import { $, s } from "./dom.js";
import { count, percent } from "./format.js";
import { figure, spread } from "./figure.js";

const MODEL = { LR: "Logistic regression", DT: "Decision tree", RF: "Random forest", GB: "Gradient boosting" };
const ORDER = ["GB", "RF", "DT", "LR"];
const text = (x, y, words, cls = "", anchor = "start") => s("text", { x, y, class: cls, "text-anchor": anchor }, words);
const line = (x1, y1, x2, y2, cls) => s("line", { x1, y1, x2, y2, class: cls });
const svg = (w, height, ...parts) => s("svg", { width: w, height, viewBox: `0 0 ${w} ${height}` }, ...parts);

/** Each cross-site scripting attack in version 1's exam, as one stroke. Red and tall: noticed under its right name. */
function missed(box, { worst_class: worst }) {
  figure(box, {
    label: `${worst.total} script attacks in the test of the first detector. ${worst.caught} were named correctly.`,
    draw(w) {
      const rows = w < 520 ? 2 : 1;
      const each = Math.ceil(worst.total / rows);
      const gap = w / each;
      const strokes = Array.from({ length: worst.total }, (_, i) => {
        const x = ((i % each) + 0.5) * gap;
        const y = Math.floor(i / each) * 72 + 32;
        return i < worst.caught ? line(x, y - 28, x, y + 28, "found") : line(x, y - 6, x, y + 6, "lost");
      });
      return svg(w, rows * 72 - 8, strokes);
    },
    head: ["Script attacks (XSS)", "Flows"],
    rows: [["Named correctly", count(worst.caught)], ["Named wrongly or missed", count(worst.total - worst.caught)]],
  });
}

/** One bar: the same calls to the same server, with two different answers in the labels. */
function contradiction(box, { server_flows_original: flows }) {
  const total = flows.called_bot + flows.called_benign;
  figure(box, {
    label: `Connections to the attackers' server in the original files: ${count(flows.called_bot)} marked as an attack, ${count(flows.called_benign)} marked as normal.`,
    draw(w) {
      const cut = (w * flows.called_bot) / total;
      return svg(w, 96,
        text(0, 16, `${count(flows.called_bot)} marked "attack"`, "strong"),
        s("rect", { x: 0, y: 28, width: cut - 2, height: 36, class: "bar-ink" }),
        s("rect", { x: cut + 2, y: 28.5, width: w - cut - 3, height: 35, class: "bar-open" }),
        text(w, 88, `${count(flows.called_benign)} marked "normal"`, "strong", "end"));
    },
    head: ["Mark in the original files", "Flows"],
    rows: [["Attack", count(flows.called_bot)], ["Normal", count(flows.called_benign)]],
  });
}

/** Score at home against score on the second network. The five small marks are the five test rounds. */
function collapse(box, { scores, gb_each_split: splits }) {
  const home = scores["2017_on_2017"];
  const away = scores["2017_on_2018"];
  figure(box, {
    label: `Score of four models trained on the home network. At home: ${ORDER.map((m) => `${MODEL[m]} ${percent(home[m])}`).join(", ")}. On the new network: ${ORDER.map((m) => `${MODEL[m]} ${percent(away[m])}`).join(", ")}.`,
    draw(w) {
      const narrow = w < 560;
      const height = narrow ? 400 : 460;
      const [top, bottom] = [48, height - 32];
      const y = (v) => bottom - ((bottom - top) * v) / 100;
      const x1 = narrow ? 44 : 56;
      const x2 = narrow ? w - 152 : w - 232;
      const grid = [0, 25, 50, 75, 100].flatMap((v) => [line(x1, y(v), x2, y(v), "grid"), text(x1 - 10, y(v) + 4, `${v}%`, "axis", "end")]);
      const slopes = ORDER.toReversed().map((m) => line(x1, y(home[m]), x2, y(away[m]), m === "GB" ? "lead" : "rest"));
      const names = spread(ORDER.map((m) => ({ m, y: y(away[m]) })), 20).map(({ m, y: at }) =>
        text(x2 + 30, at + 5, narrow ? `${m === "GB" ? "Boosting" : MODEL[m].split(" ").at(-1).replace(/^./, (c) => c.toUpperCase())} ${percent(away[m])}` : `${MODEL[m]} ${percent(away[m])}`, m === "GB" ? "strong" : "side"));
      const marks = splits["2018"].map((v, i) => s("circle", { cx: x2 + 14, cy: y(v), r: i ? 3 : 4.5, class: i ? "split" : "split now" }));
      const demo = splits["2018"][0];
      return svg(w, height, grid, slopes, marks, names,
        text(x1, 20, narrow ? "Home" : "Home network", "strong"), text(x2, 20, narrow ? "New" : "New network", "strong"),
        text(x2 + 30, y(demo) + 5, narrow ? `Demo: ${percent(demo)}` : `Round in the demo ${percent(demo)}`, "side"));
    },
    head: ["Model", "Home network", "New network"],
    rows: [...ORDER.map((m) => [MODEL[m], percent(home[m]), percent(away[m])]), ...splits["2018"].map((v, i) => [`Gradient boosting, round ${i + 1}${i ? "" : " (demo)"}`, percent(splits["2017"][i]), percent(v)])],
  });
}

/** Two replies to the same attack, drawn to scale. */
function replies(box, { typical_flow: { "DoS Hulk": hulk } }) {
  figure(box, {
    label: `Typical reply of the attacked web server to the flood tool Hulk: ${count(hulk.reply_bytes_2017)} bytes on the home network, ${count(hulk.reply_bytes_2018)} bytes on the new network.`,
    draw(w) {
      const row = (network, bytes, y) => [
        text(0, y, `${network}: ${count(bytes)} bytes`, "strong"),
        s("rect", { x: 0, y: y + 10, width: Math.max(2, (w * bytes) / hulk.reply_bytes_2017), height: 14, class: "bar-ink" })];
      return svg(w, 120, row("Home network", hulk.reply_bytes_2017, 16), row("New network", hulk.reply_bytes_2018, 80));
    },
    head: ["Network", "Bytes sent back"],
    rows: [["Home", count(hulk.reply_bytes_2017)], ["New", count(hulk.reply_bytes_2018)]],
  });
}

/** The same attacks with the reply sizes swapped, in each round tried. Red, because it is what the detector noticed. */
function swap(box, { size_swap: { each_split_run: rounds } }) {
  const pairs = rounds.map((r) => [r.hulk_2018, r.hulk_2018_with_2017_reply_sizes]);
  figure(box, {
    label: `Hulk attacks noticed on the new network. ${pairs.map(([a, b], i) => `Round ${i + 1}: ${percent(a)} as recorded, ${percent(b)} with the reply sizes of the home network`).join(". ")}.`,
    draw(w) {
      const [left, right] = [w < 420 ? 72 : 96, w - 64];
      const row = 26;
      const bars = pairs.flatMap(([a, b], i) => {
        const y = 62 + i * (2 * row + 22);
        const bar = (v, at, cls) => [
          s("rect", { x: left, y: at, width: Math.max(2, ((right - left) * v) / 100), height: 14, class: cls }),
          text(left + Math.max(2, ((right - left) * v) / 100) + 8, at + 12, percent(v), "side")];
        return [text(0, y + row - 2, `Round ${i + 1}`, "side"), ...bar(a, y, "bar-red"), ...bar(b, y + row, "bar-red soft")];
      });
      const key = (x, y, cls, words) => [s("rect", { x, y: y - 10, width: 14, height: 14, class: cls }), text(x + 22, y + 2, words, "side")];
      return svg(w, 62 + pairs.length * (2 * row + 22) - 8,
        key(0, 12, "bar-red", "as recorded"), key(0, 36, "bar-red soft", "with the reply sizes of the home network"),
        line(left, 52, left, 62 + pairs.length * (2 * row + 22) - 22, "base"), bars);
    },
    head: ["Test round", "As recorded", "Home reply sizes"],
    rows: pairs.map(([a, b], i) => [`Round ${i + 1}${i ? "" : " (demo)"}`, percent(a), percent(b)]),
  });
}

/** What examples from the new network bring back. */
function labels(box, curve) {
  const { labels: xs, trained_on_2018: ceiling } = curve;
  const lines = [
    { key: "smart", name: "One per group", cls: "lead" },
    { key: "random", name: "Random flows", cls: "dash" },
    { key: "without_old_data", name: "Random, no old data", cls: "rest" },
  ].map((l) => ({ ...l, ys: curve[l.key].GB }));
  figure(box, {
    label: `Score on the new network by number of examples, gradient boosting. ${lines.map((l) => `${l.name}: ${xs.map((x, i) => (l.ys[i] === null ? null : `${count(x)} examples ${percent(l.ys[i])}`)).filter(Boolean).join(", ")}`).join(". ")}. Fully trained on the new network: ${percent(ceiling.GB)}.`,
    draw(w) {
      const narrow = w < 560;
      const height = narrow ? 360 : 400;
      const [top, bottom, left] = [32, height - 56, 44];
      const right = narrow ? w - 12 : w - 180;
      const x = (i) => left + 12 + ((right - left - 24) * i) / (xs.length - 1);
      const y = (v) => bottom - ((bottom - top) * v) / 100;
      const parts = [0, 25, 50, 75, 100].flatMap((v) => [line(left, y(v), right, y(v), "grid"), text(left - 8, y(v) + 4, `${v}%`, "axis", "end")]);
      xs.forEach((n, i) => parts.push(text(x(i), bottom + 22, count(n), "axis", "middle")));
      parts.push(text((left + right) / 2, bottom + 46, "Examples from the new network", "side", "middle"));
      parts.push(line(left, y(ceiling.GB), right, y(ceiling.GB), "limit"));
      parts.push(text(left + 12, y(ceiling.GB) + 20, `Trained fully there: ${percent(ceiling.GB)}`, "side"));
      const ends = [];
      for (const { ys, cls, name } of lines) {
        const dots = ys.map((v, i) => (v === null ? null : [x(i), y(v)])).filter(Boolean);
        parts.push(s("polyline", { points: dots.map((d) => d.join()).join(" "), class: cls }));
        if (cls === "lead") dots.forEach(([cx, cy]) => parts.push(s("circle", { cx, cy, r: 4, class: "dot" })));
        ends.push({ name, cls, x: dots.at(-1)[0], y: dots.at(-1)[1] });
      }
      if (narrow) {
        // No room beside the lines: a key in the empty lower right corner.
        const key = w - 200;
        ends.forEach(({ name, cls }, i) => parts.push(line(key, bottom - 66 + i * 22, key + 28, bottom - 66 + i * 22, cls), text(key + 36, bottom - 61 + i * 22, name, "side")));
      } else {
        const [smart, ...others] = ends;
        parts.push(text(smart.x, smart.y - 12, smart.name, "strong", "middle"));
        spread(others, 20).forEach((o) => parts.push(text(right + 4, o.y + 5, o.name, "side")));
      }
      return svg(w, height, parts);
    },
    head: ["Examples", ...lines.map((l) => l.name)],
    rows: xs.map((n, i) => [count(n), ...lines.map((l) => (l.ys[i] === null ? "not run" : percent(l.ys[i])))]),
  });
}

/** For the "Why" step of the demo. */
export function reasonCharts(transfer) {
  replies($("#fig-replies"), transfer);
  swap($("#fig-swap"), transfer);
}

/** For the research page. */
export function researchCharts(story) {
  missed($("#fig-missed"), story.v1);
  contradiction($("#fig-labels"), story.bot_labels);
  collapse($("#fig-collapse"), story.transfer);
  labels($("#fig-curve"), story.labels_curve);
}
