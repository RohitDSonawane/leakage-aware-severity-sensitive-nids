import { at } from "./bind.js";
import { $, h, reducedMotion } from "./dom.js";
import { count, inText, listed, percent } from "./format.js";
import { quiz, unlabelled } from "./quiz.js";

const LESSON = { labels200: "200 examples", labels2000: "2,000 examples" };
const DOS = 1;
const button = (text, onclick, cls = "btn main") => h("button", { class: cls, type: "button", onclick }, text);
const p = (...content) => h("p", null, ...content);
const go = (...content) => h("div", { class: "go" }, ...content);
/** The one number of a scene. */
const score = (value, ...words) => h("p", { class: "score" }, h("b", null, value), h("span", null, ...words));
/** Everything a hurried visitor can skip. */
const more = (...content) => h("details", { class: "more" }, h("summary", null, "See the details"), ...content);

/**
 * The guided visit. It only drives the recorder, and any step can be opened at any time.
 * Each step has one idea, one number and one next button.
 */
export class Scenes {
  constructor({ recorder, results, setup, families }) {
    Object.assign(this, { recorder, results, setup, families });
    this.root = $("#recorder");
    this.guide = $("#guide-text");
    this.quizBox = $("#quiz");
    this.reasons = $("#reasons");
    this.alerts = $("#alerts");
    this.steps = [...document.querySelectorAll(".steps button")];
    // The button keeps the keyboard focus, but the explanation has to come into view.
    for (const b of this.steps) b.addEventListener("click", () => this.go(b.dataset.scene, { show: true }));
    $("#move").addEventListener("click", () => this.go("breaks", { focus: true }));
    recorder.addEventListener("manual", ({ detail }) => this.go("explore", { open: detail }));
    recorder.addEventListener("tick", () => this.compareSample());
    // The Back button walks back through the steps.
    addEventListener("hashchange", () => {
      const wanted = this.fromHash();
      if (!wanted) return;
      if (this.key(wanted.name, wanted.open) === this.current) this.show();
      else this.go(wanted.name, { ...wanted, focus: true, record: false });
    });
  }

  key(name, open) {
    return `#${name}${open === "labels2000" ? "-2000" : ""}`;
  }

  /** The address names the step, so a reload or a shared link opens the same one. No name means the first step. */
  fromHash() {
    if (!location.hash) return { name: "works" };
    const [name, examples] = location.hash.slice(1).split("-");
    if (!this.steps.some((b) => b.dataset.scene === name)) return null;
    return { name, open: name === "recover" && examples === "2000" ? "labels2000" : undefined };
  }

  start() {
    const { name, open } = this.fromHash() ?? { name: "works" };
    this.go(name, { open, record: false });
    if (name !== "works" && scrollY < 1) this.root.scrollIntoView({ behavior: "auto" });
  }

  show() {
    this.root.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "start" });
  }

  value(path, digits = 1) {
    return percent(at(this.results, path), digits);
  }

  go(name, { focus = false, show = focus, open, record = true } = {}) {
    this.current = this.key(name, open);
    if (record && location.hash !== this.current) history.pushState(null, "", this.current);
    this.sample = null;
    for (const b of this.steps) {
      if (b.dataset.scene === name) {
        b.setAttribute("aria-current", "step");
        // On a phone the row of steps is wider than the screen.
        b.parentElement.scrollTo({ left: b.offsetLeft - 40 });
      } else b.removeAttribute("aria-current");
    }
    // Two steps need the room and have nothing to play. Only the last one hands over the settings.
    const still = name === "teach" || name === "why";
    this.root.classList.toggle("still", still);
    this.root.classList.toggle("exploring", name === "explore");
    this.root.classList.remove("blank");
    this.quizBox.hidden = name !== "teach";
    this.reasons.hidden = name !== "why";
    this.alerts.hidden = still;
    $("#kinds-box").hidden = still;
    this[name](open);
    if (focus) $("h2", this.guide).focus({ preventScroll: true });
    if (show) this.show();
  }

  write(title, ...content) {
    this.guide.replaceChildren(h("h2", { tabindex: "-1" }, title), ...content);
  }

  /** Stops the pens and leaves what they drew. */
  rest() {
    this.recorder.cancel();
    this.recorder.prefetch("net2018");
    this.root.classList.toggle("blank", !this.recorder.started);
  }

  works() {
    this.write("At home, it works",
      p("The dark line shows attacks that happened. The red line shows the ones the detector noticed. Small circles are false alarms. Here the two lines agree."),
      score(this.value("all5/home_2017/macro_f1", 0), "is its score on its home network, the one it was trained on."),
      go(button("Move it to a new network", () => this.go("breaks", { focus: true }))),
      more(
        p("The score is an average over seven kinds of traffic, so a rare attack counts as much as a common one. Researchers call it macro-F1."),
        p(`We tested the detector in five rounds, each time on traffic it had not studied. All five together give ${this.value("all5/home_2017/macro_f1")}. The round you are watching gives ${this.value("demo/home_2017/macro_f1")}.`),
        p("The harder a line shakes, the more of the passing traffic is an attack.")));
    this.recorder.open({ network: "net2017", model: "home" });
  }

  breaks() {
    this.sample = h("span");
    this.write("On a new network, it breaks",
      p("Same detector, same settings. The dark line shakes, but the red line stays almost flat: most attacks pass without an alarm. There are more false alarms too."),
      score(this.value("all5/home_2018/macro_f1", 0), `is its score here, down from ${this.value("all5/home_2017/macro_f1", 0)} at home. You are watching the worst of our five test rounds.`),
      go(button("See why", () => this.go("why", { focus: true }))),
      more(
        p(`All five test rounds together give ${this.value("all5/home_2018/macro_f1")}. The round you are watching gives ${this.value("demo/home_2018/macro_f1")}.`),
        p(`It still notices ${this.value("demo/home_2018/recall/Port Scan", 0)} of the port scans, but hardly anything else.`),
        p("Floods look better here than they were, because our sample cut the biggest floods most. ", this.sample, `In the complete test it noticed ${this.value("demo/home_2018/recall/DoS")} of the flood flows.`)));
    this.recorder.open({ network: "net2018", model: "home" });
    this.compareSample();
  }

  /** What the visitor sees in the sample, beside the number of the complete test. */
  compareSample() {
    if (!this.sample) return;
    const { seen, caught } = this.recorder.counts;
    this.sample.textContent = seen[DOS] ? `So far it has noticed ${percent((100 * caught[DOS]) / seen[DOS], 0)} of them on the paper above. ` : "";
  }

  why() {
    this.rest();
    const { size_swap: { demo } } = at(this.results, "story/transfer");
    this.write("It had learned the old network too",
      p("An attack tool called Hulk floods a web server by asking for the same page again and again. Every reply is as large as that page."),
      p("The page on the new network has another size. The detector had taken the size of the old page as a sign of the attack, so it missed the same tool."),
      p("We gave the attacks the old page size back. It noticed many of them again."),
      go(button("Teach it the new network", () => this.go("teach", { focus: true }))),
      more(
        p(`Page size is not the only reason. A detector trained without any reply sizes still noticed ${percent(demo.model_without_reply_sizes.hulk_2018)} of these attacks.`),
        p("The new network also saw attack tools that the old one never had."),
        p("This is not a fault of one model. We tried four kinds, and ", h("a", { href: "research.html" }, "all of them collapsed"), ".")));
  }

  teach() {
    this.rest();
    this.write("Could you teach it?",
      p("The detector needs examples from the new network, each with the right answer. Somebody has to look at flows like these and say what each one was."),
      p("These are real flows from the new network. A flow is a summary of one connection: how long it lasted, how many packets and how many bytes. Nobody sees the content."),
      go());
    quiz(this.quizBox, this.setup, (right, asked) => this.taught(right, asked));
  }

  taught(right, asked) {
    const { candidates, picked } = this.setup;
    const attacks = picked.labels200.slice(1).reduce((a, b) => a + b, 0);
    const missing = unlabelled(this.setup, "labels200", this.families);
    const title = h("h3", { tabindex: "-1" }, asked ? `You got ${right} of ${asked} right` : "How the detector is really taught");
    this.quizBox.replaceChildren(title,
      p(asked ? "Your answers do not teach the detector. They show what the job is like." : "Somebody has to say which flows were attacks. That takes a trained person and time."),
      p(`We sorted ${count(candidates)} flows from the new network into 200 groups of look-alikes and took one from each. The dataset supplied the right answers: ${count(attacks)} of the 200 were attacks. The detector you play next was taught with these 200 examples beforehand.`),
      missing ? p(`They held no example of: ${missing}. Expect the detector to stay weak there.`) : "",
      go(button("Play it again after 200 examples", () => this.go("recover", { focus: true }))),
      this.lab?.(this.value("all5/home_2018/macro_f1")) ?? "");
    title.focus({ preventScroll: true });
  }

  recover(model = "labels200") {
    const other = model === "labels200" ? "labels2000" : "labels200";
    this.write(`After ${LESSON[model]}, it notices again`,
      p("The same traffic, flow for flow. The upper red line is the detector before the lesson, the lower one after it. Compare the circles too: there are far fewer false alarms."),
      score(this.value(`all5/${model}_2018/macro_f1`, 0), `is its score after ${LESSON[model]}, up from ${this.value("all5/home_2018/macro_f1", 0)}.`),
      go(
        button("Explore on your own", () => this.go("explore", { focus: true })),
        button(`Compare with ${LESSON[other]}`, () => this.go("recover", { focus: true, open: other }), "link")),
      more(
        p(`All five test rounds together went from ${this.value("all5/home_2018/macro_f1")} to ${this.value(`all5/${model}_2018/macro_f1`)}. The round you are watching went from ${this.value("demo/home_2018/macro_f1")} to ${this.value(`demo/${model}_2018/macro_f1`)}.`),
        p(`A detector trained fully on the new network reaches ${percent(at(this.results, "story/labels_curve/trained_on_2018/GB"))}.`),
        this.stillMissed(model),
        p(h("a", { href: "#limits" }, "What it still cannot do"))));
    this.recorder.open({ network: "net2018", model, compare: true });
  }

  /** Kinds without a single example, as far as the recording of the new network has them. */
  stillMissed(model) {
    const recall = at(this.results, `demo/${model}_2018/recall`);
    const kinds = this.setup.missing[model].filter((name) => recall[name] !== null && recall[name] !== undefined);
    if (!kinds.length) return "";
    const parts = kinds.map((name) => `${percent(recall[name], 0)} of ${inText(this.families.indexOf(name))} flows`);
    return p(`In the complete test it still noticed ${listed(parts)}. No example showed ${kinds.length > 1 ? "these kinds" : "this kind"}.`);
  }

  explore(open) {
    this.write("Now you have the controls",
      p("Choose the network, the detector and the alarm level above. At home, a level that allows more false alarms also finds more attacks. You can change it while the recording runs."),
      p("The two taught detectors were made for the new network, so you cannot choose them at home."),
      go(h("a", { class: "btn main", href: "#run" }, "Try two experiments")));
    this.recorder.open(open ?? { network: "net2018", model: "labels2000" });
  }
}
