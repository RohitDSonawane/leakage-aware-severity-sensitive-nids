import { h } from "./dom.js";
import { count, inText, listed, longDay, PLAIN, plural, port, score, seconds, SERIOUS } from "./format.js";

const ROWS = 8;
const REFRESH = 500;

/** The ranked alert list. Rows are kept and moved, never rebuilt, so focus and an open row survive updates. */
export class AlertList {
  constructor({ list, empty, total }) {
    this.list = list;
    this.empty = empty;
    this.total = total;
    this.busy = false;
    // A list that re-sorts under the pointer cannot be clicked, so it holds still while in use.
    list.addEventListener("pointerenter", () => (this.busy = true));
    list.addEventListener("pointerleave", () => (this.busy = false));
  }

  /** @param {import("../engine/player.js").Player} player */
  open(player) {
    this.player = player;
    this.column = Object.fromEntries(player.manifest.features.map((name, i) => [name, i]));
    this.rows = new Map();
    this.known = new Map();
    this.selected = null;
    this.list.replaceChildren();
    this.list.hidden = true;
    this.empty.hidden = false;
    this.total.textContent = "";
    this.next = 0;
  }

  /** Remembers which flows an entry was made of. */
  add(entry, flow) {
    let known = this.known.get(entry.id);
    if (!known) this.known.set(entry.id, (known = { truth: new Map(), ports: new Set(), example: flow }));
    known.truth.set(flow.family, (known.truth.get(flow.family) ?? 0) + 1);
    if (known.ports.size < 50) known.ports.add(flow.port);
  }

  refresh(force = false) {
    const now = performance.now();
    if (!force && now < this.next) return;
    this.next = now + REFRESH;
    const { book } = this.player;
    this.empty.hidden = book.size > 0;
    this.list.hidden = book.size === 0;
    this.total.textContent = book.size ? `${plural(book.size, "alert")}, the most urgent first` : "";

    if (!this.busy && !this.list.contains(document.activeElement)) {
      const top = book.ranked(ROWS);
      const keep = new Set(top.map((e) => e.id));
      for (const [id, row] of this.rows) {
        if (keep.has(id)) continue;
        row.li.remove();
        this.rows.delete(id);
        if (this.selected === id) this.selected = null;
      }
      top.forEach((entry, i) => {
        const row = this.rows.get(entry.id) ?? this.make(entry);
        if (this.list.children[i] !== row.li) this.list.insertBefore(row.li, this.list.children[i] ?? null);
      });
    }
    for (const row of this.rows.values()) this.update(row);
  }

  make(entry) {
    const cell = (cls) => h("span", { class: cls });
    const row = { entry, level: cell(entry.seriousness > 2 ? "high" : null), type: cell(), route: cell("route"), flows: cell("n"), truth: cell("truth") };
    row.button = h("button", { class: "alert", type: "button", "aria-expanded": "false", onclick: () => this.toggle(entry.id) }, row.level, row.type, row.route, row.flows, row.truth);
    row.li = h("li", null, row.button);
    this.rows.set(entry.id, row);
    return row;
  }

  update(row) {
    const { entry } = row;
    if (row.seen === entry.flows) return;
    row.seen = entry.flows;
    row.level.textContent = SERIOUS[entry.seriousness];
    row.type.textContent = entry.sure ? PLAIN[entry.family] : "Attack, type unsure";
    row.type.className = entry.sure ? "" : "unsure";
    row.route.textContent = `${entry.srcHost} \u2192 ${entry.dstHost}`;
    row.flows.textContent = count(entry.flows);
    const { truth } = this.known.get(entry.id);
    const wrong = truth.get(0) ?? 0;
    const really = !wrong ? "Attack" : wrong === entry.flows ? "False alarm" : "Partly false";
    row.truth.textContent = really;
    row.truth.classList.toggle("false-mark", wrong > 0);
    row.button.setAttribute("aria-label", `${SERIOUS[entry.seriousness]}. ${row.type.textContent}. From ${entry.srcHost} to ${entry.dstHost}. ${plural(entry.flows, "flow")}. In truth: ${really}.`);
    if (row.detail) this.fillDetail(row);
  }

  toggle(id) {
    const open = this.selected !== id;
    const old = this.rows.get(this.selected);
    if (old) {
      old.detail.remove();
      old.detail = null;
      old.button.setAttribute("aria-expanded", "false");
    }
    this.selected = open ? id : null;
    if (!open) return;
    const row = this.rows.get(id);
    row.detail = h("div", { class: "detail" });
    row.li.append(row.detail);
    row.button.setAttribute("aria-expanded", "true");
    this.fillDetail(row);
  }

  fillDetail({ entry, detail }) {
    const { reel } = this.player;
    const { truth, ports, example } = this.known.get(entry.id);
    const values = reel.rows(example.i, example.i + 1);
    const value = (name) => (name in this.column ? values[this.column[name]] : null);
    const sent = [value("Total Fwd Packet"), value("Total Length of Fwd Packet")];
    const back = [value("Total Bwd packets"), value("Total Length of Bwd Packet")];
    const real = [...truth].sort((a, b) => b[1] - a[1]).map(([family, n]) => (family ? `${plural(n, "flow")} of ${inText(family)}` : plural(n, "normal flow")));
    const right = truth.get(entry.family) ?? 0;
    const one = entry.flows === 1;
    const span = entry.last - entry.first;
    const when = one ? "" : span < 0.001 ? " at the same moment" : ` within ${seconds(span)}`;
    const lasted = `${one ? "It" : "The first one"} lasted ${seconds(example.duration)}.`;
    const facts = sent.concat(back).every((v) => v !== null)
      ? `${lasted} The sender used ${plural(sent[0], "packet")} and ${plural(sent[1], "byte")}; ${plural(back[0], "packet")} and ${plural(back[1], "byte")} came back.`
      : lasted;
    detail.replaceChildren(
      h("p", null, `${longDay(example.date)}. ${plural(entry.flows, "flow")}${when}, to ${ports.size === 1 ? `port ${port(example.port)}` : `${ports.size >= 50 ? "50 or more" : count(ports.size)} different ports`}.`),
      h("p", null, facts),
      h("p", null, `The detector says: ${inText(entry.family)}${entry.sure ? "" : ", but it is not sure of the type"}. Suspicion ${score(entry.score)} out of 1.`),
      h("p", null, h("strong", null, right === entry.flows ? "It was right about every flow." : `In truth: ${listed(real)}.`)),
    );
  }
}
