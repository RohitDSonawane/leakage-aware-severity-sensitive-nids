import { slowedScores } from "../engine/index.js";
import { $, h, s } from "./dom.js";
import { count, decimal, oneIn, percent, PLAIN, plural, score, seconds } from "./format.js";
import { figure } from "./figure.js";

const SETTINGS = [["no_detector", "No detector at all"], ["normal", "Standard"], ["0.001", "Aimed at 0.1% false alarms"], ["0.01", "Aimed at 1% false alarms"]];

/** The alarm level priced at four attack rates. The saved numbers assume that all kinds of attack are equally common. */
export function alarmCost(cost) {
  const slider = $("#rate");
  const body = $("#cost tbody");
  slider.max = cost.attack_rates.length - 1;
  const rows = SETTINGS.map(([key, name]) => {
    const fill = h("i");
    const price = h("span");
    const row = { key, fill, price, name: h("th", { scope: "row" }, name), cells: [0, 1, 2].map(() => h("td", { class: "n" })) };
    row.tr = h("tr", null, row.name, row.cells[0], row.cells[1], row.cells[2], h("td", { class: "n price", "data-label": "Cost per million flows" }, price, fill));
    row.cells.forEach((c, i) => c.setAttribute("data-label", ["Attacks noticed", "Alarms a day", "Of those, real attacks"][i]));
    body.append(row.tr);
    return row;
  });
  const update = () => {
    const at = Number(slider.value);
    const rate = oneIn(cost.attack_rates[at]);
    slider.setAttribute("aria-valuetext", `${rate} flows is an attack`);
    $("#rate-now").textContent = rate;
    const price = (key) => (key === "no_detector" ? cost.no_detector[at] : cost.settings[key].cost[at]);
    const dearest = Math.max(...SETTINGS.map(([key]) => price(key)));
    for (const { key, tr, fill, price: cell, cells } of rows) {
      const set = cost.settings[key];
      tr.classList.toggle("best", key === cost.cheapest[at]);
      cells[0].textContent = set ? percent(set.recall_avg) : percent(0, 0);
      cells[1].textContent = set ? count(set.alerts_per_day[at]) : "0";
      cells[2].textContent = set ? percent(set.real_share[at]) : "none";
      cell.textContent = count(price(key));
      fill.style.transform = `scaleX(${price(key) / dearest})`;
    }
    const best = cost.cheapest[at];
    const { real_share: real } = cost.settings[best];
    const wasteful = SETTINGS.slice(1).filter(([key]) => price(key) > price("no_detector"));
    $("#cost-say").textContent = `When ${rate} flows is an attack, the cheapest choice is ${best === "normal" ? "the standard level" : `the level aimed at ${best === "0.01" ? "1%" : "0.1%"} false alarms`}. ${percent(real[at], 0)} of its alarms are real attacks.`
      + (wasteful.length ? ` The level aimed at ${wasteful[0][0] === "0.01" ? "1%" : "0.1%"} false alarms costs more than having no detector.` : "");
  };
  slider.addEventListener("input", update);
  slider.value = 0;
  update();
}

const SLOWER = [1, 2, 5, 10, 20, 50, 100];
const GROUP = 200;

/** Stretches recorded attack flows in time and asks the running model again. */
export class SlowDown {
  /** @param {any} manifest @param {() => Promise<import("../engine/player.js").Player>} home  loads the 2017 recording */
  constructor({ features, sure }, home) {
    Object.assign(this, { features, sure });
    this.turn = 0;
    this.slider = $("#slower");
    this.select = $("#slow-kind");
    this.slider.max = SLOWER.length - 1;
    this.slider.value = 0;
    this.slider.addEventListener("input", () => this.show());
    this.select.addEventListener("change", () => this.run());
    this.say = $("#slow-say");
    this.say.textContent = "Waiting for the recording.";
    this.slider.disabled = true;
    // The work is done when the visitor comes near, not while the recorder is starting.
    const near = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      near.disconnect();
      home().then((player) => this.start(player)).catch((error) => {
        console.error(error);
        this.say.textContent = "The recording could not be loaded. Reload the page to try again.";
      });
    }, { rootMargin: "200px" });
    near.observe($("#slow"));
  }

  start({ reel, model }) {
    Object.assign(this, { reel, model });
    const kinds = [6, 1, 3, 2, 5].filter((f) => reel.info.family.includes(f));
    this.select.replaceChildren(...kinds.map((f) => h("option", { value: f }, PLAIN[f])));
    this.run();
  }

  async run() {
    const { reel, model, features, sure } = this;
    const turn = ++this.turn;
    const family = Number(this.select.value);
    const picks = [];
    for (let i = 0; i < reel.n && picks.length < GROUP; i++) if (reel.info.family[i] === family) picks.push(i);
    this.slider.disabled = true;
    try {
      if (!(await reel.until(picks.at(-1)))) throw new Error("the download was stopped");
    } catch (error) {
      console.error(error);
      if (turn === this.turn) this.say.textContent = "This part of the recording could not be loaded. Choose an attack to try again.";
      return;
    }
    if (turn !== this.turn) return;
    this.slider.disabled = false;
    this.row = reel.rows(picks[0], picks[0] + 1);
    this.size = picks.length;
    this.noticed = SLOWER.map(() => 0);
    this.scores = [];
    picks.forEach((i, at) => {
      const answers = slowedScores(model, reel.rows(i, i + 1), features, SLOWER, { sure });
      answers.forEach((a, k) => (this.noticed[k] += a.alarm ? 1 : 0));
      if (!at) this.scores = answers;
    });
    const box = $("#fig-slow");
    box.replaceChildren($("figcaption", box));
    figure(box, {
      label: `Flows still noticed out of ${this.size}, by how much the attack is slowed. ${SLOWER.map((k, i) => `${k} times: ${this.noticed[i]}`).join(", ")}.`,
      draw: (w) => this.draw(w),
      head: ["Slowed down", "Flows noticed", "Out of"],
      rows: SLOWER.map((k, i) => [k === 1 ? "as recorded" : `${k} times`, count(this.noticed[i]), count(this.size)]),
    });
    this.show();
  }

  draw(w) {
    const height = 240;
    const [left, right, top, bottom] = [44, w - 16, 16, height - 48];
    const x = (i) => left + 16 + ((right - left - 32) * i) / (SLOWER.length - 1);
    const y = (n) => bottom - ((bottom - top) * n) / this.size;
    const label = (px, py, words, anchor, cls = "axis") => s("text", { x: px, y: py, class: cls, "text-anchor": anchor }, words);
    this.cursor = s("line", { y1: top, y2: bottom, class: "cursor" });
    this.x = x;
    this.show();
    return s("svg", { width: w, height, viewBox: `0 0 ${w} ${height}` },
      [0, 0.5, 1].flatMap((v) => [
        s("line", { x1: left, x2: right, y1: y(v * this.size), y2: y(v * this.size), class: "grid" }),
        label(left - 8, y(v * this.size) + 4, `${v * 100}%`, "end")]),
      this.cursor,
      s("polyline", { points: this.noticed.map((n, i) => `${x(i)},${y(n)}`).join(" "), class: "red-line" }),
      this.noticed.map((n, i) => s("circle", { cx: x(i), cy: y(n), r: 4, class: "red-dot" })),
      SLOWER.map((k, i) => label(x(i), bottom + 22, `${k}\u00d7`, "middle")),
      label((left + right) / 2, bottom + 44, "Slowed down by", "middle", "side"));
  }

  show() {
    const at = Number(this.slider.value);
    const k = SLOWER[at];
    this.slider.setAttribute("aria-valuetext", k === 1 ? "as recorded" : `${k} times slower`);
    $("#slower-now").textContent = k === 1 ? "as recorded" : `${k} times slower`;
    if (!this.scores) return;
    if (this.cursor) for (const end of ["x1", "x2"]) this.cursor.setAttribute(end, this.x(at));
    this.say.textContent = `${k === 1 ? "As recorded" : `Slowed down ${k} times`}, the detector notices ${count(this.noticed[at])} of ${plural(this.size, "flow")}.`;
    const value = (name) => this.row[this.features.indexOf(name)];
    const duration = value("Flow Duration") / 1e6;
    const silence = value("Flow IAT Max") / 1e6;
    const rate = value("Flow Packets/s");
    $("#slow-flow tbody").replaceChildren(...[
      ["Duration", seconds(duration), seconds(duration * k)],
      ["Longest silence", seconds(silence), seconds(silence * k)],
      ["Packets per second", decimal(rate), decimal(rate / k, rate / k < 1 ? 2 : 1)],
      ["Suspicion, 0 to 1", score(this.scores[0].score), score(this.scores[at].score)],
    ].map(([name, a, b]) => h("tr", null, h("th", { scope: "row" }, name), h("td", { class: "n" }, a), h("td", { class: "n" }, b))));
  }
}
