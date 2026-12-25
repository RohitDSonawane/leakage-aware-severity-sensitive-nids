import { h } from "./dom.js";

/**
 * Draws a chart at the width it really has, so its text never shrinks, and adds the numbers as a table.
 * @param {HTMLElement} box @param {{ label: string, draw: (width: number) => SVGElement, head: string[], rows: any[][] }} chart
 */
export function figure(box, { label, draw, head, rows }) {
  const stage = h("div", { class: "stage" });
  const table = h("details", null, h("summary", null, "The numbers as a table"),
    h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": label }, h("table", null,
      h("thead", null, h("tr", null, head.map((text, i) => h("th", { scope: "col", class: i ? "n" : null }, text)))),
      h("tbody", null, rows.map((row) => h("tr", null, row.map((v, i) => (i ? h("td", { class: "n" }, v) : h("th", { scope: "row" }, v)))))))));
  box.prepend(stage);
  box.append(table);
  let width = 0;
  new ResizeObserver(([entry]) => {
    const now = Math.floor(entry.contentRect.width);
    if (!now || now === width) return;
    width = now;
    const svg = draw(now);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
    stage.replaceChildren(svg);
  }).observe(stage);
}

/** Moves labels apart that would overlap. @param {{ y: number }[]} items */
export function spread(items, gap) {
  items.sort((a, b) => a.y - b.y);
  for (let pass = 0; pass < 20; pass++) {
    for (let i = 1; i < items.length; i++) {
      const miss = gap - (items[i].y - items[i - 1].y);
      if (miss <= 0) continue;
      items[i - 1].y -= miss / 2;
      items[i].y += miss / 2;
    }
  }
  return items;
}
