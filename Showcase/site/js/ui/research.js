import { bindNumbers, derived } from "./bind.js";
import { researchCharts } from "./charts.js";
import { $, h } from "./dom.js";
import { header } from "./header.js";

const ANSWER = { supported: "Yes", inconclusive: "Cannot say", negligible: "No" };

/** The questions in everyday words, by their number in the reports. */
const PLAIN = {
  T1: ["Does repairing the data change the score?"],
  T2a: ["Does dividing the data at random make scores too high?"],
  T2b: ["Is that effect larger on the original data?"],
  T2c: ["Do other ways of dividing the data change the score?"],
  T3: ["Does repair change which measurements are chosen?"],
  T4: ["Does a slow search for the best measurements beat a quick ranking?", "Genetic algorithm against Information Gain, on unseen data"],
  T5: ["Does repair change how well methods for rare attacks work?", "Such methods add or weight rare examples during training"],
  T6: ["Does the price of mistakes change which model is best?"],
  T7a: ["Is performance lost on another network?"],
  T7b: ["Does training on repaired data help on another network?"],
  T7c: ["Does it help to hide the port numbers and window sizes?", "They can give away the network instead of the attack"],
  T7d: ["Do the old recordings help beside a few new examples?"],
};

function questions(list) {
  $("#verdicts tbody").append(...list.map((v) => {
    const [question, note] = PLAIN[v.id] ?? [v.question];
    return h("tr", null,
      h("th", { scope: "row" }, question, note ? h("span", { class: "small" }, note) : ""),
      h("td", { class: v.verdict === "supported" ? "yes" : null }, ANSWER[v.verdict] ?? v.verdict),
      h("td", { class: "n" }, `${v.counts.supported} of ${v.comparisons}`));
  }));
}

header();
try {
  const response = await fetch("data/results.json");
  if (!response.ok) throw new Error(`the server answered ${response.status}`);
  const results = await response.json();
  results.derived = derived(results);
  bindNumbers(document, results);
  researchCharts(results.story);
  questions(results.story.verdicts);
} catch (error) {
  console.error(error);
  bindNumbers(document, {});
  $("#main").prepend(h("p", { class: "noscript", role: "alert" }, "The measured numbers could not be loaded. Reload the page to try again."));
}
