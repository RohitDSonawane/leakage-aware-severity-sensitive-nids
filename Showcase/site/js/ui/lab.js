import { h } from "./dom.js";
import { count, decimal, percent } from "./format.js";

const LOCAL = ["127.0.0.1", "localhost"];

/** True only on our own PC with the Python server running. Any other answer means: a normal website. */
async function labIsOpen() {
  if (!LOCAL.includes(location.hostname)) return false;
  try {
    const response = await fetch("./api/health", { signal: AbortSignal.timeout(1500) });
    return response.ok && (await response.json()).mode === "lab";
  } catch {
    return false;
  }
}

async function ask(options) {
  const response = await fetch("./api/setup", options);
  // 409 means a training is already running; then we simply follow that one.
  if (!response.ok && response.status !== 409) throw new Error(`the server answered ${response.status}`);
  return response.json();
}

function report({ labels, before, after, validation_flows: flows, seconds }) {
  const row = (name, a, b) => h("tr", null, h("th", { scope: "row" }, name), h("td", { class: "n" }, a), h("td", { class: "n" }, b));
  return h("table", null,
    h("caption", null, `Taught just now with ${count(labels)} examples in ${decimal(seconds, 0)} seconds`),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "On the new network"), h("th", { scope: "col", class: "n" }, "Before"), h("th", { scope: "col", class: "n" }, "After"))),
    h("tbody", null,
      row("Score", percent(before.macro_f1), percent(after.macro_f1)),
      row("Attacks noticed, average", percent(before.recall_avg), percent(after.recall_avg)),
      row("False alarms", percent(before.false_alarms, 2), percent(after.false_alarms, 2)),
      row("Flows checked", count(flows), count(flows))));
}

/** The control that really retrains, or null on a normal website. */
export async function lab() {
  if (!(await labIsOpen())) return null;
  // The table shows our worst test round, so the average over all rounds stands beside it.
  return (allRounds) => {
    const status = h("p", { role: "status", class: "small" });
    const bar = h("i");
    const progress = h("div", { class: "bar", hidden: true, "aria-hidden": "true" }, bar);
    const result = h("div");
    const start = async (labels) => {
      buttons.forEach((b) => (b.disabled = true));
      result.replaceChildren();
      progress.hidden = false;
      status.textContent = "Starting";
      try {
        await ask({ method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ labels }) });
        let job;
        do {
          await new Promise((go) => setTimeout(go, 1000));
          job = await ask();
          status.textContent = `${job.step ?? job.state}${job.seconds ? `, ${decimal(job.seconds, 0)} s` : ""}`;
          bar.style.transform = `scaleX(${job.progress ?? 0})`;
        } while (job.state === "running");
        if (job.state !== "done") throw new Error(job.error ?? "no result");
        result.replaceChildren(report(job.result));
        status.textContent = `Checked on another part of the recording than the scores on this page, so they can differ a little. This is one test round, our worst one. Over all five test rounds the score before the lesson was ${allRounds}.`;
      } catch (error) {
        status.textContent = `The training stopped: ${error.message}`;
      }
      progress.hidden = true;
      buttons.forEach((b) => (b.disabled = false));
    };
    const buttons = [200, 2000].map((n) => h("button", { class: "btn compact", type: "button", onclick: () => start(n) }, `Teach it ${count(n)} examples now`));
    return h("div", { class: "lab" },
      h("h4", null, "Lab mode: teach it for real"),
      h("p", { class: "small" }, "The Python server is running on this computer. It can repeat the lesson now, from the grouping to the new detector. That takes about two minutes."),
      h("div", { class: "go" }, buttons), progress, status, result);
  };
}
