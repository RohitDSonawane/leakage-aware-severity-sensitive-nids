import { h } from "./dom.js";
import { count, decimal, inText, listed, port } from "./format.js";

const show = (name, value) => (name === "Port" ? port(value) : Number.isInteger(value) ? count(value) : value < 0.01 ? "under 0.01" : decimal(value, 2));

/** What an analyst would look at first in such a flow. It asks a question and never gives the answer. */
function hint(facts) {
  const { Port: at, "Duration (s)": time, "Bytes sent": sent, "Bytes received": back, "Packets per second": rate } = facts;
  if (!sent && !back) return "Look at the bytes: none in either direction. Did somebody only try the door, or did a program look for a computer that has moved?";
  if (!back) return "Look at the bytes received: none. Was the visitor turned away, or is this just the end of an older connection?";
  if (time > 30 && sent + back < 2000) return "Look at the time against the bytes. Very little was said in a long time. Did a browser keep the line open, or does somebody hold it on purpose?";
  if (at === 21 || at === 22) return "Look at the port and the time. This is remote login. Is it a script doing its daily job, or a script trying passwords?";
  if (at === 3389) return "Look at the port and the time. This is remote desktop. Is it the start of a working session, or one quick try?";
  if (rate > 1000) return "Look at the packets per second. Is this one small page sent quickly, or a program that asks as fast as it can?";
  return "Compare bytes sent and received. Is somebody reading a page, or is a program asking for the same small thing again and again?";
}

/**
 * "Normal or attack?" with real flows. Calls `done` with the number of right answers.
 * @param {HTMLElement} box @param {any} setup @param {(right: number | null, asked: number) => void} done
 */
export function quiz(box, setup, done) {
  let right = 0;
  const ask = (at, focus) => {
    const { facts, group_size: group, family } = setup.quiz[at];
    const answer = h("div", { class: "answer", role: "status" });
    const buttons = h("div", { class: "go" });
    const title = h("h3", { tabindex: "-1" }, `Flow ${at + 1} of ${setup.quiz.length}: normal or attack?`);

    const reveal = (said) => {
      const correct = said === (family > 0);
      if (correct) right++;
      const truth = family ? `It was an attack: ${inText(family)}.` : "It was normal traffic.";
      answer.replaceChildren(
        h("p", null, h("strong", null, truth), ` You said ${said ? "attack" : "normal"}.`),
        h("p", { class: "small" }, group > 1 ? `This one flow stands for a group of ${count(group)} similar flows.` : "No other flow was similar enough to share its group."),
      );
      const last = at + 1 === setup.quiz.length;
      const next = h("button", { class: "btn", type: "button", onclick: () => (last ? done(right, setup.quiz.length) : ask(at + 1, true)) }, last ? "See what this means" : "Next flow");
      buttons.replaceChildren(next, skip());
      next.focus({ preventScroll: true });
    };
    const skip = () => h("button", { class: "link", type: "button", onclick: () => done(null, 0) }, "Skip the questions");
    buttons.append(
      h("button", { class: "btn", type: "button", onclick: () => reveal(false) }, "Normal"),
      h("button", { class: "btn", type: "button", onclick: () => reveal(true) }, "Attack"),
      skip(),
    );
    box.replaceChildren(title, h("p", { class: "hint" }, hint(facts)),
      h("dl", { class: "facts" }, Object.entries(facts).map(([name, value]) => h("div", null, h("dt", null, name), h("dd", null, show(name, value))))),
      buttons, answer);
    if (focus) title.focus({ preventScroll: true });
  };
  ask(0, false);
}

/** Families nobody labelled, in words. */
export const unlabelled = (setup, model, families) => listed(setup.missing[model].map((name) => inText(families.indexOf(name))));
