const whole = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });
const fixed = [0, 1, 2].map((d) => new Intl.NumberFormat("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d }));

export const count = (n) => whole.format(n);
export const decimal = (n, digits = 1) => fixed[digits].format(n);
/** For values that are already percentages, 0 to 100. Almost all is never shown as all. */
export function percent(n, digits = 1) {
  if (n === null || n === undefined) return "not measured";
  if (n === 0 || n === 100) return `${n}%`;
  const text = fixed[digits].format(n);
  return n < 100 && Number(text) === 100 ? `over 99.${"9".repeat(Math.max(1, digits))}%` : `${text}%`;
}
export const oneIn = (rate) => `1 in ${count(1 / rate)}`;
const WORDS = ["none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
export const word = (n) => WORDS[n] ?? count(n);
export const listed = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);
export const plural = (n, word, words = `${word}s`) => `${count(n)} ${n === 1 ? word : words}`;

/** Attack scores near 1 are cut, not rounded, so 0.9996 does not read as certain. */
export const score = (p) => (p >= 0.995 && p < 1 ? "0.99" : p.toFixed(2));

export function seconds(value) {
  if (value < 0.001) return "under 1 ms";
  if (value < 1) return `${count(value * 1000)} ms`;
  if (value < 120) return `${decimal(value)} s`;
  if (value < 7200) return `${count(value / 60)} min`;
  return `${decimal(value / 3600)} h`;
}

const day = (options) => new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", ...options });
const long = day({ weekday: "short", day: "numeric", month: "short", year: "numeric" });
const short = day({ day: "numeric", month: "short" });
const date = (iso) => new Date(`${iso}T00:00:00Z`);
export const longDay = (iso) => long.format(date(iso)).replace(",", "");
export const shortDay = (iso) => short.format(date(iso));

/** Everyday names, in the family order of the data files. */
export const PLAIN = ["Normal traffic", "Flood (DoS)", "Flood from many (DDoS)", "Password guessing", "Web attack", "Infected computer (bot)", "Port scan", "Break-in (infiltration)", "Heartbleed"];
export const SHORT = ["Normal", "Flood", "Flood from many", "Password guessing", "Web attack", "Bot", "Port scan", "Break-in", "Heartbleed"];
/** The same names inside a sentence. */
export const inText = (family) => (family === 8 ? PLAIN[8] : PLAIN[family][0].toLowerCase() + PLAIN[family].slice(1));
export const SERIOUS = ["", "Low", "Medium", "High", "Critical"];

const SERVICES = { 21: "file transfer", 22: "remote login", 25: "mail", 53: "name lookup", 80: "web", 88: "sign-in service", 123: "clock", 137: "Windows names", 139: "file sharing", 389: "directory", 443: "secure web", 445: "file sharing", 3389: "remote desktop", 8080: "web, second port" };
export const port = (n) => (SERVICES[n] ? `${n} (${SERVICES[n]})` : String(n));
