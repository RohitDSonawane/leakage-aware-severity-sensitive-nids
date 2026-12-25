import { loadManifest } from "../engine/index.js";
import { bindNumbers } from "./bind.js";
import { reasonCharts } from "./charts.js";
import { $, h } from "./dom.js";
import { count } from "./format.js";
import { header } from "./header.js";
import { lab } from "./lab.js";
import { Recorder } from "./recorder.js";
import { alarmCost, SlowDown } from "./run.js";
import { Scenes } from "./scenes.js";

const json = async (path) => {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: the server answered ${response.status}`);
  return response.json();
};
const idle = (work) => (globalThis.requestIdleCallback ? requestIdleCallback(work, { timeout: 4000 }) : setTimeout(work, 1500));

async function story() {
  const results = await json("data/results.json");
  bindNumbers(document, results);
  reasonCharts(results.story.transfer);
  alarmCost(results.story.alarm_cost);
  return results;
}

function underTheHood(recorder, manifest) {
  const { model } = recorder.player;
  const file = manifest.files[`models/${model.name}.bin.gz`];
  $("#trees").textContent = count(model.roots.length);
  $("#measurements").textContent = count(manifest.features.length);
  $("#model-size").textContent = `${count(file.bytes / 1000)} kB`;
  $("#under").addEventListener("toggle", () => {
    const speed = recorder.measure();
    if (speed) $("#device-speed").textContent = `about ${count(Math.round(speed / 1000) * 1000)}`;
  });
  $("#under").hidden = false;
}

async function start() {
  header();
  const loading = story();
  const cover = $(".cover");
  try {
    const [manifest, setup, results] = await Promise.all([loadManifest("data/"), json("data/setup.json"), loading]);
    const recorder = new Recorder($("#recorder"), manifest);
    const scenes = new Scenes({ recorder, results, setup, families: manifest.families });
    new SlowDown(manifest, () => recorder.homePlayer());
    recorder.addEventListener("open", async () => {
      underTheHood(recorder, manifest);
      // The second recording waits until the first one is completely here.
      const { reel } = recorder.player;
      if (navigator.connection?.saveData || !(await reel.until(reel.n).catch(() => false))) return;
      idle(() => recorder.prefetch("net2018"));
    }, { once: true });
    scenes.start();
    lab().then((offer) => (scenes.lab = offer));
  } catch (error) {
    console.error(error);
    loading.catch(() => bindNumbers(document, {}));
    cover.replaceChildren(h("div", { role: "alert" },
      h("p", null, "The detector could not be loaded."),
      h("button", { class: "btn compact", type: "button", onclick: () => location.reload() }, "Try again")));
  }
}

start();
