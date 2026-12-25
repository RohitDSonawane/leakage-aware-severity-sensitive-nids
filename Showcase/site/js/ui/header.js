import { $ } from "./dom.js";

/** The menu button on small screens, and a mark under the section the visitor is reading. */
export function header() {
  const button = $(".menu");
  const nav = $("#nav");
  const set = (open) => {
    nav.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
  };
  button.addEventListener("click", () => set(!nav.classList.contains("open")));
  nav.addEventListener("click", (e) => e.target.closest("a") && set(false));
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !nav.classList.contains("open")) return;
    set(false);
    button.focus();
  });

  const links = new Map([...nav.querySelectorAll('a[href^="#"]')].map((a) => [$(a.getAttribute("href")), a]));
  // Only the section that crosses a line a third down the screen counts.
  const seen = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting) links.get(target).setAttribute("aria-current", "true");
      else links.get(target).removeAttribute("aria-current");
    }
  }, { rootMargin: "-33% 0px -66% 0px" });
  for (const section of links.keys()) seen.observe(section);
}
