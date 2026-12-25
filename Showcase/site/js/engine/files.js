/**
 * Fetching, checking and unpacking data files. Internal to the engine.
 *
 * @typedef {{ sha256?: string, bytes?: number }} FileRecord
 * @typedef {{ files?: Record<string, FileRecord> }} FileList
 * @typedef {{ file: string, loaded: number, total: number | null }} Progress
 * @typedef {object} LoadOptions
 * @property {typeof fetch} [fetch]  replacement for the browser's fetch (used by the tests)
 * @property {FileList} [manifest]  if given, sizes and SHA-256 sums listed in it are checked
 * @property {(p: Progress) => void} [onProgress]  called while a file arrives
 * @property {AbortSignal} [signal]
 */

/** Joins a folder and a file name; `data` and `data/` both work. */
const join = (base, path) => (base === "" || base.endsWith("/") ? base : base + "/") + path;

/**
 * Returns a function to await between heavy steps. It lets the page draw if `ms` have passed since the last time.
 * @param {number} [ms]
 */
export function breather(ms = 8) {
  let last = performance.now();
  return async () => {
    if (performance.now() - last < ms) return;
    await (globalThis.scheduler?.yield ? globalThis.scheduler.yield() : new Promise((done) => setTimeout(done)));
    last = performance.now();
  };
}

/** Reads the whole body, reporting progress where the browser supports streams. */
async function body(response, report) {
  if (!response.body?.getReader) {
    const buffer = await response.arrayBuffer();
    report(buffer.byteLength);
    return buffer;
  }
  const reader = response.body.getReader();
  const parts = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    size += value.byteLength;
    report(size);
  }
  const all = new Uint8Array(size);
  let at = 0;
  for (const part of parts) {
    all.set(part, at);
    at += part.byteLength;
  }
  return all.buffer;
}

async function sha256(buffer) {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
  return Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function gunzip(buffer, url) {
  if (!globalThis.DecompressionStream) throw new Error("This browser is too old to unpack the recording (it has no DecompressionStream)");
  try {
    return await new Response(new Blob([buffer]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  } catch (cause) {
    throw new Error(`${url} is damaged or incomplete: it cannot be unpacked`, { cause });
  }
}

/**
 * Downloads one file, checks it against the manifest and unpacks it if its name ends in .gz.
 * The SHA-256 check needs a secure context (https or localhost); elsewhere it is skipped.
 * Some servers unpack .gz files themselves. The manifest does not describe that form, so then only
 * the size check of Model and Reel remains.
 * @param {string} base @param {string} path @param {LoadOptions} [options] @returns {Promise<ArrayBuffer>}
 */
export async function getFile(base, path, { fetch = globalThis.fetch, manifest, onProgress, signal } = {}) {
  const url = join(base, path);
  const record = manifest?.files?.[path];
  const total = record?.bytes ?? null;
  let buffer;
  try {
    const response = await fetch.call(globalThis, url, { signal });
    if (!response.ok) throw new Error(`the server answered ${response.status}`);
    buffer = await body(response, (loaded) => onProgress?.({ file: path, loaded, total }));
  } catch (cause) {
    if (signal?.aborted) throw cause;
    throw new Error(`Could not load ${url}: ${cause.message}`, { cause });
  }
  const zipped = path.endsWith(".gz");
  const [first, second] = new Uint8Array(buffer, 0, Math.min(2, buffer.byteLength));
  if (zipped && !(first === 0x1f && second === 0x8b)) return buffer;
  if (total !== null && buffer.byteLength !== total) {
    throw new Error(`${url} is damaged or incomplete: ${buffer.byteLength} bytes, expected ${total}`);
  }
  if (record?.sha256 && globalThis.crypto?.subtle && (await sha256(buffer)) !== record.sha256.toLowerCase()) {
    throw new Error(`${url} does not match its checksum`);
  }
  return zipped ? gunzip(buffer, url) : buffer;
}

/** @param {string} base @param {string} path @param {LoadOptions} [options] @returns {Promise<any>} */
export async function getJson(base, path, options) {
  const text = new TextDecoder().decode(await getFile(base, path, options));
  try {
    return JSON.parse(text);
  } catch (cause) {
    throw new Error(`${join(base, path)} is not valid JSON; it may be incomplete`, { cause });
  }
}

/** Reads `manifest.json`. @param {string} base @param {LoadOptions} [options] */
export const loadManifest = (base, options) => getJson(base, "manifest.json", options);
