import { longDay, shortDay, SHORT } from "./format.js";

/** Flows in one swing of the pen while the recording runs. */
const SLICE = 12;
/** Swings that share one false alarm mark. */
const GROUP = 3;
const HEAD = 30;
const HOLES = 12;
/** Height kept free under each trace for its name. */
const NAME = 22;
/** Height of the thin line for false alarms under each red trace. */
const MARKS = 20;
/** Two rows above the first trace for the names of the attacks. */
const NOTES = 36;
/** The grid repeats after this many pixels, so one cached sheet can be shifted along. */
const REPEAT = 60;
const PEN = 88;
/** Milliseconds between two drawings: 30 a second look smooth for a slow strip of paper. */
const PAUSE = 1000 / 30 - 4;

/**
 * The chart recorder. The ink pen swings by the share of attack flows in one slice, the red pen by the share
 * of attack flows that were noticed. False alarms are no attacks, so they never move the red pen: they are
 * hollow marks on a thin line of their own. Running totals per flow make any slice width cheap to draw.
 */
export class Strip {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.sheet = document.createElement("canvas");
    const css = getComputedStyle(document.documentElement);
    const color = (name) => css.getPropertyValue(name).trim();
    this.colors = { sheet: color("--sheet"), page: color("--raised"), minor: color("--grid-minor"), major: color("--grid-major"), ink: color("--ink"), pencil: color("--ink-3"), red: color("--red") };
    this.widths = new Map();
    // Widths measured before the fonts arrived are wrong.
    document.fonts?.ready.then(() => this.widths.clear());
    this.whole = false;
    this.onresize = null;
    this.drawn = 0;
    this.clear(1, 2);
    new ResizeObserver(() => this.resize()).observe(canvas);
  }

  /** @param {number} n  flows in the recording @param {number} lanes  2, or 3 with a "before" pen */
  clear(n, lanes, days = []) {
    this.days = days;
    this.lanes = lanes;
    this.at = 0;
    const totals = () => new Uint32Array(n + 1);
    /** Running totals of attacks, and of noticed attacks and false alarms for the detector now and before. */
    this.attacks = totals();
    this.now = { noticed: totals(), wrong: totals() };
    this.before = { noticed: totals(), wrong: totals() };
    this.marks = [];
    this.notes = [];
    this.noted = new Map();
    this.day = -1;
    this.paperFor = null;
  }

  add(flow, alarm, alarmBefore) {
    const i = this.at++;
    const attack = flow.family > 0;
    this.attacks[i + 1] = this.attacks[i] + (attack ? 1 : 0);
    for (const [pen, raised] of [[this.now, alarm], [this.before, alarmBefore]]) {
      pen.noticed[i + 1] = pen.noticed[i] + (raised && attack ? 1 : 0);
      pen.wrong[i + 1] = pen.wrong[i] + (raised && !attack ? 1 : 0);
    }
    if (flow.day !== this.day) {
      this.day = flow.day;
      this.dayStart = flow.t;
      this.hour = 0;
      this.marks.push({ i, day: flow.day });
    } else if (flow.t - this.dayStart >= (this.hour + 1) * 3600) {
      this.hour = Math.floor((flow.t - this.dayStart) / 3600);
      this.marks.push({ i, hour: this.hour });
    }
    if (!attack) return;
    const key = `${flow.day}|${flow.family}`;
    const note = this.noted.get(key);
    if (note) note.flows++;
    else {
      const first = { i, text: SHORT[flow.family], lane: 0, flows: 1 };
      this.noted.set(key, first);
      this.notes.push(first);
    }
  }

  /** A remark on the paper at the current place. Lane 0 is the ink pen's. */
  note(text, lane = this.lanes - 1) {
    this.notes.push({ i: this.at, text, lane, flows: 0 });
  }

  resize() {
    const { clientWidth, clientHeight } = this.canvas;
    const ratio = Math.min(devicePixelRatio || 1, 2);
    if (!clientWidth || (clientWidth === this.w && clientHeight === this.h && ratio === this.ratio)) return;
    this.ratio = ratio;
    this.w = clientWidth;
    this.h = clientHeight;
    this.canvas.width = Math.round(clientWidth * this.ratio);
    this.canvas.height = Math.round(clientHeight * this.ratio);
    this.ctx.setTransform(this.ratio, 0, 0, this.ratio, 0, 0);
    this.paperFor = null;
    this.draw();
    this.onresize?.();
  }

  /** Where a pen rests, how far it swings, where its name goes and where its false alarms are marked. */
  lane(k) {
    const room = (this.h - HEAD - HOLES * 2 - NOTES - NAME * this.lanes - MARKS * (this.lanes - 1)) / this.lanes;
    const top = HEAD + HOLES + NOTES + k * (room + NAME) + Math.max(0, k - 1) * MARKS;
    return { top, y: top + room / 2, swing: room * 0.48, name: top + room, marks: k ? top + room + NAME + MARKS / 2 : null };
  }

  /** Draws unless the last drawing was a moment ago. The caller draws once more when the pens stop. */
  drawSoon() {
    if (performance.now() - this.drawn >= PAUSE) this.draw();
  }

  draw() {
    if (!this.w) return;
    this.drawn = performance.now();
    const { ctx, w, h, colors, whole } = this;
    const narrow = w < 760;
    const step = narrow ? 2 : 3;
    const start = narrow ? 20 : 64;
    const slice = whole ? Math.max(1, this.at / Math.floor((w - 2 * start) / step)) : SLICE;
    const head = whole ? this.at : Math.max(0, this.at - SLICE);
    const scale = step / slice;
    // The pens walk to the right until the sheet is full. Only then does the paper move.
    const tip = whole ? w - start : Math.min(w - (narrow ? 44 : 96), start + head * scale);
    const x = (i) => tip - (head - i) * scale;

    this.paper(whole ? 0 : x(0) - start);

    // Slices are counted from the start of the recording, so a swing never changes once drawn.
    const first = Math.max(0, Math.floor((head - tip / scale) / slice));
    const last = Math.ceil(head / slice);
    const view = { x, slice, first, last, head, step };
    const pens = this.lanes === 3 ? [null, this.before, this.now] : [null, this.now];
    const tips = pens.map((pen, k) => {
      if (pen) this.falseAlarms(pen.wrong, this.lane(k).marks, view);
      return this.trace(pen ? pen.noticed : this.attacks, this.lane(k), pen ? colors.red : colors.ink, view);
    });
    this.writeMarks(x, tip);
    if (!whole) this.pens(tips, tip);
  }

  trace(total, { y, swing }, color, { x, slice, first, last, head }) {
    const { ctx } = this;
    const peak = (j) => {
      if (j < 0) return y;
      const a = Math.floor(j * slice);
      const b = Math.min(this.at, Math.max(a + 1, Math.floor((j + 1) * slice)));
      return b > a ? y + ((j % 2 ? 1 : -1) * swing * (total[b] - total[a])) / (b - a) : y;
    };
    let from = peak(first - 1);
    let tip = y;
    ctx.beginPath();
    ctx.moveTo(x(first * slice), from);
    for (let j = first; j < last; j++) {
      const to = peak(j);
      const end = (j + 1) * slice;
      tip = end <= head ? to : from + ((to - from) * (head - j * slice)) / slice;
      ctx.lineTo(x(Math.min(end, head)), tip);
      from = to;
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = this.whole ? 1.2 : 1.4;
    ctx.lineJoin = "round";
    ctx.stroke();
    return { y: last ? tip : y, rest: y, color };
  }

  falseAlarms(total, y, { x, slice, first, last, head, step }) {
    const { ctx, colors } = this;
    ctx.beginPath();
    ctx.moveTo(Math.max(0, x(0)), Math.round(y) + 0.5);
    ctx.lineTo(x(head), Math.round(y) + 0.5);
    ctx.strokeStyle = colors.major;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.beginPath();
    const largest = (GROUP * step) / 2;
    for (let g = Math.floor(first / GROUP); g * GROUP < last; g++) {
      const a = Math.min(this.at, Math.floor(g * GROUP * slice));
      const b = Math.min(this.at, Math.floor((g + 1) * GROUP * slice));
      const n = total[b] - total[a];
      if (!n) continue;
      const r = Math.min(largest, 1.8 + 0.6 * Math.sqrt(n - 1));
      const cx = Math.min(x((g + 0.5) * GROUP * slice), x(head));
      ctx.moveTo(cx + r, y);
      ctx.arc(cx, y, r, 0, Math.PI * 2);
    }
    ctx.fillStyle = colors.sheet;
    ctx.fill();
    ctx.strokeStyle = colors.pencil;
    ctx.lineWidth = 1.2;
    ctx.stroke();
  }

  /** The printed paper, drawn once on a sheet of its own and then only moved. */
  paper(offset) {
    const { ctx, w, h, colors, ratio, sheet } = this;
    if (this.paperFor !== this.lanes) {
      this.paperFor = this.lanes;
      sheet.width = Math.round((w + REPEAT) * ratio);
      sheet.height = Math.round(h * ratio);
      this.print(sheet.getContext("2d"), w + REPEAT);
    }
    const phase = Math.round((((offset % REPEAT) + REPEAT) % REPEAT) * ratio) / ratio;
    ctx.fillStyle = colors.sheet;
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(sheet, phase - REPEAT, 0, sheet.width / ratio, sheet.height / ratio);
  }

  print(ctx, w) {
    const { h, colors, ratio } = this;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.fillStyle = colors.sheet;
    ctx.fillRect(0, 0, w, h);
    ctx.lineWidth = 1;
    for (const [gap, color] of [[12, colors.minor], [REPEAT, colors.major]]) {
      ctx.beginPath();
      for (let gx = 0; gx <= w; gx += gap) {
        ctx.moveTo(gx + 0.5, HEAD);
        ctx.lineTo(gx + 0.5, h);
      }
      for (let gy = HEAD; gy <= h; gy += gap) {
        ctx.moveTo(0, gy + 0.5);
        ctx.lineTo(w, gy + 0.5);
      }
      ctx.strokeStyle = color;
      ctx.stroke();
    }
    ctx.beginPath();
    for (let k = 1; k < this.lanes; k++) {
      const y = Math.round(this.lane(k).top) + 0.5;
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
    }
    ctx.strokeStyle = colors.pencil;
    ctx.stroke();
    // Feed holes make the paper's movement visible while both pens are still. Slits, because round marks are false alarms.
    ctx.beginPath();
    for (let hx = 15; hx < w + 15; hx += 30) {
      for (const hy of [HEAD + 6, h - 6]) ctx.rect(hx - 1, hy - 3, 3, 6);
    }
    ctx.fillStyle = colors.page;
    ctx.strokeStyle = colors.major;
    ctx.fill();
    ctx.stroke();
  }

  width(text) {
    const key = this.ctx.font + text;
    let width = this.widths.get(key);
    if (width === undefined) this.widths.set(key, (width = this.ctx.measureText(text).width));
    return width;
  }

  writeMarks(x, right) {
    const { ctx, w, h, colors, whole } = this;
    ctx.textBaseline = "middle";
    const taken = [];
    const write = (mark, text, weight, color) => {
      const at = x(mark.i);
      ctx.font = `${weight} 12px "Plex Mono", monospace`;
      const end = at + 6 + this.width(text);
      if (end > w || taken.some(([a, b]) => at < b && end + 8 > a)) return;
      taken.push([at, end + 8]);
      ctx.fillStyle = color;
      ctx.fillText(text, at + 6, HEAD / 2);
    };
    const rule = (mark, from, to, color) => {
      const at = Math.round(x(mark.i)) + 0.5;
      ctx.beginPath();
      ctx.moveTo(at, from);
      ctx.lineTo(at, to);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.stroke();
    };
    const seen = this.marks.filter((mark) => x(mark.i) > -160);
    // Days first: when room is short, the hours give way.
    for (const mark of seen.filter((m) => m.day !== undefined)) {
      rule(mark, 0, h, colors.pencil);
      const iso = this.days[mark.day];
      write(mark, whole ? shortDay(iso) : longDay(iso), 500, colors.ink);
    }
    for (const mark of whole ? [] : seen.filter((m) => m.hour)) {
      rule(mark, HEAD - 8, HEAD, colors.major);
      write(mark, `+${mark.hour} h`, 400, colors.pencil);
    }

    ctx.font = '500 13px "Archivo", sans-serif';
    const rows = [[], []];
    // On the whole recording the largest attacks are named first, because not every name fits.
    const notes = whole ? this.notes.filter((n) => n.flows || n.lane).sort((a, b) => b.flows - a.flows) : this.notes;
    for (const note of notes) {
      const at = x(note.i);
      const width = this.width(note.text);
      if (at + width < 0 || at > right) continue;
      const row = rows.findIndex((names) => names.every(([a, b]) => at > b || at + width + 16 < a));
      if (row < 0 || at + width + 8 > w) continue;
      rows[row].push([at, at + width + 16]);
      const y = HEAD + HOLES + 8 + row * 18;
      ctx.beginPath();
      ctx.moveTo(Math.round(at) + 0.5, y - 8);
      ctx.lineTo(Math.round(at) + 0.5, this.lane(note.lane).top);
      ctx.strokeStyle = colors.pencil;
      ctx.stroke();
      ctx.fillStyle = colors.sheet;
      ctx.fillRect(at + 1, y - 8, width + 9, 16);
      ctx.fillStyle = note.lane ? colors.red : colors.ink;
      ctx.fillText(note.text, at + 5, y);
    }
  }

  pens(tips, at) {
    const { ctx, w } = this;
    const end = Math.min(w + 4, at + PEN);
    for (const { y, rest, color } of tips) {
      ctx.beginPath();
      ctx.moveTo(end, rest);
      ctx.lineTo(at + 9, y);
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(at, y);
      ctx.lineTo(at + 11, y - 4.5);
      ctx.lineTo(at + 11, y + 4.5);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
    }
  }
}
