import { Player, attackRows, decide, loadModel } from "../engine/index.js";
import { AlertList } from "./alerts.js";
import { $, h, reducedMotion } from "./dom.js";
import { count, PLAIN, plural } from "./format.js";
import { Strip } from "./strip.js";

const DATA = "data/";
/** Flows per second. */
const PACE = { slow: 150, normal: 400, fast: 1000 };
/** Quiet stretches run faster, or most of the visit would be spent watching flat lines. The page says so. */
const QUIET = 4;
const LOOK_AHEAD = 120;
/** Of the quiet start, only this many flows are played at a visible speed. Those before are scored as fast as possible. */
const LEAD_IN = 400;
const FEW = 3;
const NETWORK = { net2017: "home network", net2018: "new network" };
const falseWord = (n) => (n === 1 ? " false alarm" : " false alarms");
export const DETECTOR = { home: "trained at home", labels200: "taught with 200 examples", labels2000: "taught with 2,000 examples" };
const LESSON = { labels200: "200 examples", labels2000: "2,000 examples" };

/** Connects one strip, one alert list and the controls to the engine. */
export class Recorder extends EventTarget {
  constructor(root, manifest) {
    super();
    this.root = root;
    this.manifest = manifest;
    this.box = $(".strip", root);
    this.strip = new Strip($("canvas", root));
    this.strip.onresize = () => this.state && this.labels();
    this.alerts = new AlertList({ list: $("#alert-list"), empty: $("#alert-empty"), total: $("#alert-total") });
    this.pace = "normal";
    this.players = {};
    this.pending = {};
    this.state = null;
    this.visible = true;
    this.stepped = reducedMotion();
    this.connectControls();
    // Off screen nobody sees the pens, so the engine rests.
    new IntersectionObserver(([entry]) => {
      this.visible = entry.isIntersecting;
      if (!this.visible && this.player?.playing) {
        this.player.pause();
        this.resting = true;
      } else if (this.visible && this.resting) {
        this.resting = false;
        this.run();
      }
      this.showPlaying();
    }).observe(root);
  }

  connectControls() {
    const { root } = this;
    this.playButton = $("#play");
    this.playButton.addEventListener("click", () => this.toggle());
    $("#again").addEventListener("click", () => this.again());
    $("#to-end").addEventListener("click", () => this.finish());
    $("#pace").addEventListener("change", (e) => (this.pace = e.target.value));
    this.fields = { network: $("#network"), model: $("#model"), level: $("#level") };
    const manual = () => {
      const [network, level] = [this.fields.network.value, this.fields.level.value];
      const model = network === "net2017" ? "home" : this.fields.model.value;
      this.dispatchEvent(new CustomEvent("manual", { detail: { network, model, level } }));
    };
    this.fields.network.addEventListener("change", manual);
    this.fields.model.addEventListener("change", manual);
    this.fields.level.addEventListener("change", () => this.setLevel(this.fields.level.value));
    this.say = $("#say", root);
    this.spoken = $("#spoken", root);
    this.kinds = $("#kinds tbody");
  }

  /** One player per network, so the second recording can be fetched while the first one runs. */
  playerFor(network) {
    if (this.players[network]) return this.players[network];
    const player = new Player({ manifest: this.manifest, base: DATA, speed: PACE.normal });
    let queue = [];
    player.on("alert", ({ entry }) => queue.push(entry));
    player.on("tick", (tick) => {
      const entries = queue;
      queue = [];
      if (player === this.player) this.tick(tick, entries);
    });
    // The engine falls back to the normal setting if a detector has no saved level.
    player.on("level", ({ key }) => {
      if (player !== this.player || !this.state) return;
      this.state.level = key ?? "normal";
      this.fields.level.value = this.state.level;
    });
    player.on("end", () => player === this.player && this.end());
    player.on("error", ({ error, canRetry }) => player === this.player && !this.opening && this.fail(error, canRetry));
    player.on("buffering", ({ waiting }) => player === this.player && ($("#waiting").hidden = !waiting));
    return (this.players[network] = player);
  }

  fetch(network, model) {
    const waiting = this.pending[network];
    if (waiting?.model === model) return waiting.promise;
    const job = { model, onProgress: null };
    this.pending[network] = job;
    job.promise = this.playerFor(network)
      .load(network, model, { onProgress: (p) => job.onProgress?.(p) })
      .finally(() => this.pending[network] === job && delete this.pending[network]);
    return job.promise;
  }

  prefetch(network) {
    if (!this.players[network]) this.fetch(network, "home").catch(() => {});
  }

  /** The player that has the 2017 recording and the detector trained there. Loads them if a visit started elsewhere. */
  async homePlayer() {
    const player = this.playerFor("net2017");
    if (!player.reel) await this.fetch("net2017", "home");
    return player;
  }

  /** @param {{ network: string, model: string, level?: string, compare?: boolean, play?: boolean }} wanted */
  async open(wanted) {
    const state = { level: "normal", compare: false, play: true, ...wanted };
    const turn = (this.turn = (this.turn ?? 0) + 1);
    this.player?.pause();
    this.resting = false;
    this.finishing = false;
    $("#waiting").hidden = true;
    this.state = state;
    this.opening = true;
    this.showState();
    this.box.classList.toggle("three", state.compare);
    this.strip.whole = false;
    this.strip.clear(1, state.compare ? 3 : 2);
    this.strip.resize();
    this.strip.draw();
    this.resetCounts();
    this.labels();
    this.cover(state.network === "net2017" ? "Loading the detector and the recording of its home network" : "Loading the recording of the new network");
    const player = this.playerFor(state.network);
    this.player = player;
    this.alerts.open(player);
    try {
      const job = this.fetch(state.network, state.model);
      this.pending[state.network].onProgress = (p) => turn === this.turn && this.progress(p);
      // While the files load, the engine remembers the level and falls back to normal if the detector has no such level.
      player.setLevel(state.level);
      this.showPlaying();
      const [loaded, old] = await Promise.all([job, state.compare ? this.oldModel() : null]);
      if (turn !== this.turn || !loaded) return;
      this.old = old;
    } catch (error) {
      if (turn === this.turn) this.fail(error);
      return;
    }
    this.opening = false;
    for (const option of this.fields.level.options) option.disabled = option.value !== "normal" && !player.levels.includes(option.value);
    this.begin();
    this.dispatchEvent(new Event("open"));
    if (state.play && !this.stepped) this.play();
    else this.cover(null, true);
  }

  /** Gives up what is being opened. Files on their way still arrive and are kept. */
  cancel() {
    if (!this.opening) return this.pause();
    this.turn++;
    this.opening = false;
    this.cover(null);
    this.showPlaying();
  }

  /** True once at least one flow has been drawn. */
  get started() {
    return Boolean(this.strip.at);
  }

  /** The detector before the set-up. Usually one of the players has it already. */
  async oldModel() {
    const loaded = Object.values(this.players).find((player) => player.model?.name === "home");
    if (loaded) return loaded.model;
    this.home ??= loadModel(DATA, "home", { manifest: this.manifest }).catch((error) => {
      this.home = null;
      throw error;
    });
    return this.home;
  }

  /** Clears the paper for a new run of what is loaded. */
  begin() {
    const { player, state } = this;
    const { reel } = player;
    this.strip.whole = false;
    this.strip.clear(reel.n, state.compare ? 3 : 2, reel.days);
    this.strip.draw();
    this.alerts.open(player);
    this.resetCounts();
    this.finishing = false;
    const attacks = (this.ahead = new Uint32Array(reel.n + 1));
    reel.info.family.forEach((f, i) => (attacks[i + 1] = attacks[i] + (f ? 1 : 0)));
    this.quick = Math.max(0, (attackRows(reel)[0] ?? 0) - LEAD_IN);
    if (this.quick) this.strip.note("Quiet start, played fast", 0);
    this.cover(null);
    this.write();
    this.showPlaying();
  }

  resetCounts() {
    this.counts = { attacks: 0, noticed: 0, normal: 0, falseAlarms: 0, before: 0, beforeFalse: 0, seen: Array(9).fill(0), caught: Array(9).fill(0) };
    // All rows are there from the start, so nothing below them moves while the recording runs.
    this.kindRows = new Map(PLAIN.slice(1, 8).map((name, k) => {
      const [fill, seen, caught] = [h("i"), h("td", { class: "n" }, "0"), h("td", { class: "n" }, "0")];
      const line = h("tr", null, h("th", { scope: "row" }, name), seen, caught, h("td", { class: "meter", "aria-hidden": "true" }, h("i", null, fill)));
      return [k + 1, { line, fill, seen, caught }];
    }));
    this.kinds.replaceChildren(...[...this.kindRows.values()].map((row) => row.line));
    this.nextWrite = 0;
    this.nextSpoken = performance.now() + 4000;
    this.nextDraw = 0;
  }

  tick({ from, to, flows, decisions, paused }, entries) {
    const { counts, strip, old } = this;
    if (paused) return this.settle();
    let oldAnswer = null;
    if (this.state.compare) {
      const p = old.score(this.player.reel.rows(from, to), to - from);
      // Both detectors get the same alarm setting, or the comparison would not be fair.
      const level = old.levels[this.state.network]?.[this.state.level] ?? null;
      oldAnswer = (j) => decide(p, j * 9, level, this.manifest.sure).alarm;
    }
    let next = 0;
    flows.forEach((flow, j) => {
      const { alarm } = decisions[j];
      const before = oldAnswer?.(j) ?? false;
      strip.add(flow, alarm, before);
      counts.seen[flow.family]++;
      if (alarm) {
        counts.caught[flow.family]++;
        this.alerts.add(entries[next++], flow);
      }
      if (flow.family) {
        counts.attacks++;
        if (alarm) counts.noticed++;
        if (before) counts.before++;
      } else {
        counts.normal++;
        if (alarm) counts.falseAlarms++;
        if (before) counts.beforeFalse++;
      }
    });
    const near = Math.min(this.player.length, to + LOOK_AHEAD);
    const quiet = this.ahead[near] - this.ahead[Math.max(0, to - 48)] < FEW;
    this.player.setSpeed(PACE[this.pace] * (quiet ? QUIET : 1));

    const now = performance.now();
    if (!this.stepped) strip.drawSoon();
    else if (now >= this.nextDraw) {
      this.nextDraw = now + 1000;
      strip.draw();
    }
    this.alerts.refresh();
    if (now >= this.nextWrite) {
      this.nextWrite = now + 150;
      this.write();
      this.dispatchEvent(new Event("tick"));
    }
    if (now >= this.nextSpoken) {
      this.nextSpoken = now + 15000;
      this.spoken.textContent = this.sentence();
    }
  }

  /** Brings the paper, the numbers and the alerts to the last flow played. */
  settle() {
    this.strip.draw();
    this.write();
    this.alerts.refresh(true);
    this.dispatchEvent(new Event("tick"));
  }

  end() {
    this.finishing = false;
    this.strip.whole = true;
    this.settle();
    this.showPlaying();
    this.spoken.textContent = `End of the recording. ${this.sentence()}`;
  }

  write() {
    const { attacks, noticed, normal, falseAlarms, before, beforeFalse, seen, caught } = this.counts;
    const red = (n) => h("b", { class: "red" }, count(n));
    const ink = (n) => h("b", null, count(n));
    this.say.replaceChildren(
      ...(this.state.compare
        ? ["Before: ", red(before), " attack flows noticed, ", ink(beforeFalse), falseWord(beforeFalse), ". After: ", red(noticed), " noticed, ", ink(falseAlarms), falseWord(falseAlarms), ". That is out of ", ink(attacks), " attack flows and ", ink(normal), " normal ones."]
        : [ink(attacks), " attack flows passed, ", red(noticed), " noticed. ", ink(falseAlarms), falseWord(falseAlarms), " in ", ink(normal), " normal flows."]),
    );
    for (const [f, row] of this.kindRows) {
      if (row.shown === seen[f]) continue;
      row.shown = seen[f];
      row.seen.textContent = count(seen[f]);
      row.caught.textContent = count(caught[f]);
      row.fill.style.transform = `scaleX(${seen[f] ? caught[f] / seen[f] : 0})`;
    }
  }

  sentence() {
    const { attacks, noticed, before, beforeFalse, falseAlarms, normal } = this.counts;
    const compared = this.state.compare ? ` Before the lesson the detector noticed ${count(before)} and raised ${plural(beforeFalse, "false alarm")}.` : "";
    return `${count(attacks)} attack flows passed, ${count(noticed)} noticed.${compared} ${plural(falseAlarms, "false alarm")} in ${count(normal)} normal flows.`;
  }

  labels() {
    const { compare, model } = this.state;
    const narrow = this.strip.w < 760;
    const names = ["Attacks that happened"];
    if (compare) names.push(narrow ? "Noticed before" : "Attacks noticed before the lesson", `${narrow ? "Noticed after" : "Attacks noticed after"} ${LESSON[model]}`);
    else names.push(model === "home" ? "Attacks noticed" : `${narrow ? "Noticed after" : "Attacks noticed after"} ${LESSON[model]}`);
    this.box.querySelectorAll(".lane").forEach((el) => el.remove());
    names.forEach((name, k) => {
      const labels = [h("p", { class: k ? "lane red" : "lane" }, name)];
      if (k) labels.push(h("p", { class: "lane false" }, "False alarms"));
      for (const label of labels) label.style.top = `${Math.round(this.strip.lane(k).name)}px`;
      this.box.append(...labels);
    });
  }

  showState() {
    const { network, model, level } = this.state;
    this.fields.network.value = network;
    this.fields.model.value = model;
    this.fields.level.value = level;
    for (const option of this.fields.model.options) option.disabled = network === "net2017" && option.value !== "home";
    this.strip.canvas.setAttribute("aria-label", `Chart recorder, ${NETWORK[network]}, detector ${DETECTOR[model]}. The numbers below it say the same in words.`);
  }

  showPlaying() {
    const { player } = this;
    const running = Boolean(player?.playing || this.resting);
    this.playButton.textContent = running ? "Pause" : player?.ended ? "Play again" : "Play";
    const idle = !player?.reel || this.opening;
    this.playButton.disabled = idle;
    $("#again").disabled = idle || player.ended;
    $("#to-end").disabled = idle || player.ended;
  }

  /** Message on the paper: loading, or a start button when the recorder does not start by itself. */
  cover(text, startButton = false) {
    // The button that starts the recording goes away, so the keyboard moves on to the one that pauses it.
    const start = () => {
      this.play();
      this.playButton.focus({ preventScroll: true });
    };
    const cover = $(".cover", this.root);
    cover.hidden = !text && !startButton;
    if (cover.hidden) return cover.replaceChildren();
    this.fill = h("i");
    cover.replaceChildren(h("div", null, startButton
      ? h("button", { class: "btn", type: "button", onclick: start }, "Start the recording")
      : [h("p", { role: "status" }, text), h("div", { class: "bar", "aria-hidden": "true" }, this.fill)]));
  }

  progress({ loaded, total }) {
    if (total && this.fill) this.fill.style.transform = `scaleX(${Math.min(1, loaded / total)})`;
  }

  /** @param {boolean} [canRetry]  true if the recording can go on from where it stopped */
  fail(error, canRetry = false) {
    console.error(error);
    this.opening = false;
    this.resting = false;
    const again = () => {
      if (!canRetry) return this.open({ ...this.state, level: this.fields.level.value });
      this.cover(null);
      this.run();
      this.playButton.focus({ preventScroll: true });
    };
    const cover = $(".cover", this.root);
    cover.hidden = false;
    cover.replaceChildren(h("div", { role: "alert" },
      h("p", null, navigator.onLine ? "Part of the recording could not be loaded." : "You seem to be offline, so the recording could not be loaded."),
      h("button", { class: "btn compact", type: "button", onclick: again }, "Try again")));
    this.showPlaying();
  }

  setLevel(level) {
    if (!this.state) return;
    this.state.level = level;
    this.player.setLevel(level);
    if (this.opening) return;
    if (this.player.ended) return this.again();
    if (this.player.position) this.strip.note({ normal: "Standard level", 0.001: "0.1% level", 0.01: "1% level" }[level]);
    this.strip.draw();
  }

  play() {
    this.cover(null);
    this.resting = !this.visible;
    if (this.visible) this.run();
    this.showPlaying();
  }

  /** Lets the engine go on in the way it was going before it rested. */
  run() {
    if (this.finishing) this.player.finish();
    else this.player.play({ quickUntil: this.quick });
    this.showPlaying();
  }

  pause() {
    this.resting = false;
    this.finishing = false;
    this.player?.pause();
    this.showPlaying();
  }

  toggle() {
    if (this.player.ended) return this.again();
    if (this.player.playing || this.resting) {
      this.pause();
      this.spoken.textContent = this.sentence();
    } else this.play();
  }

  again() {
    this.player.pause();
    this.player.restart();
    this.begin();
    this.play();
  }

  finish() {
    this.finishing = true;
    this.play();
  }

  /** Flows per second this device can score, measured on the loaded recording. */
  measure() {
    const { model, reel } = this.player ?? {};
    if (!model || !reel) return null;
    const n = Math.min(2000, reel.loaded);
    const rows = reel.rows(0, n);
    const start = performance.now();
    model.score(rows, n);
    return n / ((performance.now() - start) / 1000);
  }
}
