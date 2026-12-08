window.addEventListener("error", (e) => {
  (window.__errs = window.__errs || []).push(String(e.message));
  try { window.pywebview.api.log_js(`${e.message} @ ${e.filename}:${e.lineno}`); } catch (x) { /* not ready */ }
});
window.addEventListener("unhandledrejection", (e) => {
  try { window.pywebview.api.log_js("promise: " + String(e.reason)); } catch (x) { /* not ready */ }
});
"use strict";
// Boltly — interface. Talks to Python through window.pywebview.api.

/* ---------------- icons ---------------- */
const ICONS = {
  bolt: '<path class="fill" d="M14.4 1.7 6 13.4h5L9 22.3l9.4-12.2h-5.3l3.4-8.4z"/>',
  all: '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
  active: '<circle cx="12" cy="12" r="10"/><path d="M12 8v8"/><path d="m8 12 4 4 4-4"/>',
  paused: '<circle cx="12" cy="12" r="10"/><path d="M10 15V9"/><path d="M14 15V9"/>',
  done: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
  failed: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
  video: '<rect x="2" y="6" width="14" height="12" rx="2"/><path d="m22 8-6 4 6 4V8Z"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  document: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  archive: '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
  program: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 8h20"/><path d="M6 4v4"/><path d="M10 4v4"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  other: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
  play: '<path class="fill" d="M7 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L8.5 3.64A1 1 0 0 0 7 4.5Z"/>',
  pause: '<rect class="fill" x="6" y="4" width="4" height="16" rx="1.2"/><rect class="fill" x="14" y="4" width="4" height="16" rx="1.2"/>',
  retry: '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
  open: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  settings: '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
  chev: '<path d="m6 9 6 6 6-6"/>',
  copy: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2"/>',
  eraser: '<path d="m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21"/><path d="M22 21H7"/><path d="m5 11 9 9"/>',
  ext: '<path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
  chart: '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  scheduled: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  power: '<path d="M12 2v10"/><path d="M18.4 6.6a9 9 0 1 1-12.77.04"/>',
  shield: '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  up: '<path d="m18 15-6-6-6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  gauge: '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
  paste: '<rect width="8" height="4" x="8" y="2" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>',
  disk: '<path d="M22 12H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01"/><path d="M10 16h.01"/>',
  sliders: '<path d="M20 7h-9"/><path d="M14 17H5"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/>',
  globe: '<circle cx="12" cy="12" r="10"/><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"/><path d="M2 12h20"/>',
};
const svg = (name) => `<svg class="i" viewBox="0 0 24 24">${ICONS[name] || ""}</svg>`;
function hydrate(root = document) {
  root.querySelectorAll("svg[data-i]").forEach((el) => {
    el.setAttribute("viewBox", "0 0 24 24");
    el.innerHTML = ICONS[el.dataset.i] || "";
    el.removeAttribute("data-i");
  });
}

/* ---------------- language ---------------- */
let STR = { en: {} };
let LANG = "en";
function t(key, p = {}) {
  let s = (STR[LANG] && STR[LANG][key]) || STR.en[key] || key;
  for (const k in p) s = s.split("{" + k + "}").join(p[k]);
  return s;
}
const LOCALE = () => (LANG === "ar" ? "ar-EG-u-nu-latn" : undefined);   // Arabic text, Latin digits
// Numbers + units like "5.04 MB/s" inside Arabic text: keep them together as one
// left-to-right piece (Unicode isolate), otherwise the browser reorders the parts.
const iso = (s) => (LANG === "ar" ? "⁦" + s + "⁩" : s);
const perSec = (n) => iso(`${fmtSizeRaw(n)}/${LANG === "ar" ? "ث" : "s"}`);
const LIMITS = [0, 256 * 1024, 512 * 1024, 1 << 20, 2 << 20, 5 << 20, 10 << 20, 20 << 20, 50 << 20];

function applyI18n() {
  const html = document.documentElement;
  html.lang = LANG;
  html.dir = LANG === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => { el.innerHTML = t(el.dataset.i18nHtml); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
  if (boot.platform === "mac") {
    document.querySelector(".search kbd").textContent = "⌘F";
    $("s-autostart-lbl").textContent = t("s.autostart.mac");
  }
  $("ver").textContent = t("version", { v: boot.version || "" });
  buildNav();
  if (boot.qualities) {
    const q = $("quality").value || settings.quality;
    $("quality").innerHTML = [...boot.qualities, "__choose"].map((x) => `<option value="${esc(x)}">${esc(t("q." + x))}</option>`).join("");
    $("quality").value = q;
  }
  const lim = (sel) => { const v = String(settings.speed_limit || 0);
    sel.innerHTML = LIMITS.map((b) => `<option value="${b}">${b ? perSec(b) : t("limit.off")}</option>`).join("");
    if (![...sel.options].some((o) => o.value === v)) sel.insertAdjacentHTML("beforeend", `<option value="${v}">${perSec(+v)}</option>`);
    sel.value = v; };
  lim($("limit-quick")); lim($("s-limit"));
  $("s-lr-rate").innerHTML = LIMITS.filter(Boolean).map((b) => `<option value="${b}">${perSec(b)}</option>`).join("");
  if (settings.limit_rule_rate) $("s-lr-rate").value = String(settings.limit_rule_rate);
  document.querySelectorAll("#s-lang button").forEach((b) => b.classList.toggle("on", b.dataset.v === LANG));
  rows.forEach((r) => r.el.remove()); rows.clear();       // rebuild rows in the new language
  render();
}

/* ---------------- helpers ---------------- */
// Ctrl on Windows, Cmd on macOS
const mod = (e) => e.ctrlKey || e.metaKey;
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function fmtSize(n) { return iso(fmtSizeRaw(n)); }
function fmtSizeRaw(n) {
  if (!n) return "0 B";
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return (i === 0 ? n.toFixed(0) : n.toFixed(n < 10 ? 2 : 1)) + " " + u[i];
}
function fmtEta(s) {
  if (!isFinite(s) || s <= 0 || s > 360000) return "";
  s = Math.round(s);
  const p2 = (n) => String(n).padStart(2, "0");
  if (s < 60) return t("eta.s", { s });
  if (s < 3600) return t("eta.m", { m: Math.floor(s / 60), s: p2(s % 60) });
  return t("eta.h", { h: Math.floor(s / 3600), m: p2(Math.floor((s % 3600) / 60)) });
}
function fmtWhen(ts) {
  if (!ts) return "";
  const d = new Date(ts * 1000), now = new Date();
  const hm = d.toLocaleTimeString(LOCALE(), { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === now.toDateString()) return t("today", { t: hm });
  const y = new Date(now); y.setDate(now.getDate() - 1);
  if (d.toDateString() === y.toDateString()) return t("yesterday", { t: hm });
  return d.toLocaleDateString(LOCALE(), { day: "numeric", month: "short", year: "numeric" });
}

const STATUS = ["all", "active", "scheduled", "paused", "done", "failed"];          // label: t("f.<key>")
const CATS = ["video", "music", "document", "archive", "program"];    // label: t("c.<key>")
const CAT_COLOR = { video: "#8b5cf6", music: "#ec4899", document: "#3b82f6", archive: "#f59e0b",
                    program: "#14b8a6", image: "#22c55e", other: "#64748b" };

/* ---------------- state ---------------- */
let API = null;
let tasks = [];
let byId = new Map();
let filter = "all";
let query = "";
let selected = new Set();
let anchor = null;
let settings = {};
let boot = {};
let speedHist = new Array(60).fill(0);
const rows = new Map();   // id -> {el, sig}

/* ---------------- API (pywebview, or demo data when opened in a normal browser) ---------------- */
function demoApi() {
  const now = Date.now() / 1000;
  const mk = (o) => Object.assign({ id: Math.random().toString(36).slice(2), kind: "http", quality: "Best", size: 0,
    downloaded: 0, speed: 0, error: "", thumb: "", resumable: true, finished: 0, cat: "other" }, o);
  const demo = [
    mk({ title: "ubuntu-24.04.2-desktop-amd64.iso", status: "done", size: 6.1e9, downloaded: 6.1e9, cat: "archive", finished: now - 3600 }),
    mk({ title: "Lecture 3 — Neural networks explained", kind: "yt", status: "error", error: "Video unavailable", cat: "video" }),
    mk({ title: "Project_Report_Final.pdf", status: "paused", size: 48e6, downloaded: 21e6, cat: "document" }),
    mk({ title: "Rick Astley - Never Gonna Give You Up (Official Video)", kind: "yt", quality: "Audio (MP3)", status: "queued", cat: "music", thumb: "https://i.ytimg.com/vi/dQw4w9WgXcQ/mqdefault.jpg" }),
    mk({ title: "Blender-4.3-windows-x64.msi", status: "downloading", size: 352e6, downloaded: 120e6, speed: 8.4e6, cat: "program" }),
    mk({ title: "Luis Fonsi - Despacito ft. Daddy Yankee", kind: "yt", status: "downloading", size: 232e6, downloaded: 151e6, speed: 5.2e6, cat: "video", thumb: "https://i.ytimg.com/vi/kJQP7kiw5Fk/mqdefault.jpg" }),
  ];
  const s = { download_dir: "C:\\Users\\you\\Downloads\\Boltly", max_parallel: 3, connections: 8, quality: "Best",
              close_to_tray: true, notifications: true, clipboard: false, theme: "Dark", autostart: false,
              language: "en", speed_limit: 0 };
  return {
    boot: async () => ({ version: "1.1.0", qualities: ["Best", "1080p", "720p", "480p", "360p", "Audio (MP3)"],
                         chromium: "C:\\...\\extension\\chromium", firefox: "C:\\...\\extension\\firefox", open: "",
                         settings: s, state: { tasks: demo, speed: 0, ext: true, toasts: [], clip: "" } }),
    state: async () => {
      demo.forEach((t) => { if (t.status === "downloading") t.downloaded = Math.min(t.size, t.downloaded + t.speed / 2); });
      return { tasks: demo, speed: 13.6e6 * (0.8 + Math.random() * 0.4), ext: true, toasts: [], clip: "", disk: 214e9 };
    },
    paste: async () => "",
    get_settings: async () => ({ ...s, ytdlp: "2026.11.23", tools: { ffmpeg: true, js: "node" } }),
    update_ytdlp: async () => ({ status: "uptodate", version: "2026.11.23", msg: "" }),
    video_info: async () => ({ ok: false, msg: "demo" }), resolve_dup: async () => true, reorder: async () => true,
    move: async () => true, set_queue: async () => true, refresh_link: async () => "", open_source: async () => true,
    hashes: async () => null, set_expected_hash: async () => true, cancel_power: async () => true,
    set_setting: async (k, v) => { s[k] = v; return k === "language" ? v : true; },
    add: async () => true, action: async () => true, remove: async () => true, bulk: async () => true,
    pick_folder: async () => null, open_path: async () => true, open_browser: async () => true,
    install_tool: async () => [true, ""], copy: async () => true, window_ready: async () => true,
  };
}

/* ---------------- sidebar ---------------- */
function buildNav() {
  $("nav-status").innerHTML = STATUS.map((k) =>
    `<button data-f="${k}">${svg(k)}<span>${t("f." + k)}</span><em class="count" data-c="${k}"></em></button>`).join("");
  $("nav-cats").innerHTML = CATS.map((k) =>
    `<button data-f="${k}">${svg(k)}<span>${t("c." + k)}</span><em class="count" data-c="${k}"></em></button>`).join("");
  document.querySelectorAll("[data-f]").forEach((b) => b.addEventListener("click", () => setFilter(b.dataset.f)));
  setFilter(filter);
}
function setFilter(f) {
  filter = f;
  document.querySelectorAll("[data-f]").forEach((b) => b.classList.toggle("on", b.dataset.f === f));
  $("view-title").textContent = t((STATUS.includes(f) ? "f." : "c.") + f);
  $("list").scrollTop = 0;
  render();
}

/* ---------------- list ---------------- */
function matches(t) {
  if (filter === "active" && !["downloading", "queued"].includes(t.status)) return false;
  if (filter === "paused" && t.status !== "paused") return false;
  if (filter === "done" && t.status !== "done") return false;
  if (filter === "failed" && t.status !== "error") return false;
  if (filter === "scheduled" && !(t.queue === "scheduled" && t.status !== "done")) return false;
  if (CAT_COLOR[filter] && t.cat !== filter) return false;
  if (query && !(t.title || "").toLowerCase().includes(query)) return false;
  return true;
}

const t_ = (k, p) => t(k, p);
// a download with its own start time (picked on the card's clock) that hasn't come yet
const waitsUntil = (t) => t.status === "queued" && t.start_at && t.start_at * 1000 > Date.now();
function atText(ts) {
  const d = new Date(ts * 1000), now = new Date();
  const hm = d.toLocaleTimeString(LOCALE(), { hour: "2-digit", minute: "2-digit" });
  const tomorrow = new Date(now); tomorrow.setDate(now.getDate() + 1);
  return d.toDateString() === now.toDateString() ? t("card.at.today", { t: hm })
    : d.toDateString() === tomorrow.toDateString() ? t("card.at.tomorrow", { t: hm }) : fmtWhen(ts);
}
function rowParts(task) {
  const t = task;
  const pct = t.size ? Math.min(100, (t.downloaded / t.size) * 100) : 0;
  let meta = "";
  const of = () => t_("of", { a: fmtSize(t.downloaded), b: fmtSize(t.size) });
  if (t.status === "done") meta = [fmtSize(t.size || t.downloaded), fmtWhen(t.finished)].filter(Boolean).join(" · ");
  else if (t.status === "error") meta = t.code === "expired" ? t_("m.expired") : t.code === "novideo" ? t_("m.novideo")
    : t.code === "login" ? t_("m.login") : (t.error || t_("m.failed"));
  else if (t.status === "paused") meta = t.size ? of() : t_("m.paused");
  else if (t.status === "downloading" && t.phase) meta = t_("m.phase." + t.phase);   // ffmpeg's turn
  else if (t.status === "queued" && waitsUntil(t)) meta = t_("chip.at", { t: atText(t.start_at) });
  else if (t.status === "queued") meta = t.size ? of() : t_("m.queue");
  else if (!t.size && !t.downloaded) meta = t.kind === "yt" ? t_("m.info") : t_("m.connecting");
  else {
    const p = [t.size ? of() : fmtSize(t.downloaded)];
    if (t.kind === "http" && !t.resumable) p.push(t_("m.noresume"));
    meta = p.filter(Boolean).join(" · ");
  }
  const primary = waitsUntil(t) ? ["play", t_("a.startnow")]           // waiting for its time
    : ["downloading", "queued"].includes(t.status) ? ["pause", t_("a.pause")]
    : t.status === "done" ? ["open", t_("a.open")]
    : t.status === "error" ? (t.code === "expired" ? ["link", t_("a.relink")] : ["retry", t_("a.retry")]) : ["play", t_("a.resume")];
  // columns: size, speed + time left
  const sizeText = t.size ? fmtSize(t.size) : (t.status === "done" && t.downloaded ? fmtSize(t.downloaded) : "—");
  const running = t.status === "downloading" && t.speed && !t.phase;
  const speedText = running ? perSec(t.speed) : "";
  const etaText = running && t.size ? fmtEta((t.size - t.downloaded) / t.speed) : "";
  return { pct, meta, primary, sizeText, speedText, etaText,
           pctText: t.status === "done" || t.phase ? "" : (t.size ? `${Math.floor(pct)}%` : "") };
}

function makeRow(task) {
  const t = task;
  const el = document.createElement("div");
  el.className = "row enter";
  el.dataset.id = t.id;
  el.innerHTML = `
    <div class="thumb"><img alt="" draggable="false">${svg(t.cat)}<div class="badge" hidden>${svg("music")}MP3</div></div>
    <div class="info"><div class="title"></div>
      <div class="meta"><span class="status"></span><span class="xchip" hidden></span><span class="m"></span><span class="m-speed"></span></div></div>
    <div class="c-size"></div>
    <div class="c-prog"><div class="bar"><i></i></div><div class="pct"></div></div>
    <div class="c-speed"></div>
    <div class="actions">
      <button class="icon-btn primary" data-a="primary"></button>
      <button class="icon-btn" data-a="folder" title="${esc(t_("a.folder"))}">${svg("folder")}</button>
      <button class="icon-btn danger" data-a="remove" title="${esc(t_("a.remove"))}">${svg("x")}</button>
    </div>`;
  const img = el.querySelector("img");
  img.addEventListener("load", () => img.classList.add("ok"));
  img.addEventListener("error", () => img.removeAttribute("src"));
  setTimeout(() => el.classList.remove("enter"), 400);
  return el;
}

function updateRow(rec, task) {
  const t = task;
  const p = rowParts(t);
  const sig = [t.status, t.title, p.meta, p.pctText, Math.round(p.pct * 10), t.thumb, t.cat, selected.has(t.id),
               t.queue, t.hash_ok, t.code, p.sizeText, p.speedText, p.etaText, t.start_at, waitsUntil(t), t.phase].join("|");
  if (rec.sig === sig) return;
  rec.sig = sig;
  const el = rec.el;
  // size not known yet, or ffmpeg putting the video together after the download: moving bar
  const indet = t.status === "downloading" && (!t.size || !!t.phase);
  const nobar = (t.status === "error" || t.status === "queued") && !p.pct;   // nothing downloaded yet: no empty bar
  el.className = `row st-${t.status}${indet ? " indet" : ""}${nobar ? " nobar" : ""}${selected.has(t.id) ? " sel" : ""}`;
  const thumb = el.querySelector(".thumb");
  thumb.style.setProperty("--tile", `color-mix(in srgb, ${CAT_COLOR[t.cat]} 17%, var(--panel-2))`);
  thumb.style.setProperty("--tile-fg", CAT_COLOR[t.cat]);
  const img = thumb.querySelector("img");
  if (t.thumb && img.dataset.src !== t.thumb) { img.dataset.src = t.thumb; img.src = t.thumb; }
  thumb.querySelector(".badge").hidden = !(t.kind === "yt" && t.quality === "Audio (MP3)");
  const title = el.querySelector(".title");
  title.textContent = t.title; title.title = t.title;
  el.querySelector(".status").textContent = t_("st." + t.status);
  const chip = el.querySelector(".xchip");
  const ck = t.hash_ok === true ? "ok" : t.hash_ok === false ? "bad" : waitsUntil(t) ? "at"
    : (t.queue === "scheduled" && t.status !== "done") ? "scheduled"
    : (t.status === "done" && t.code === "nosubs") ? "nosubs" : "";
  chip.hidden = !ck;
  if (ck) { chip.className = "xchip " + (ck === "at" ? "scheduled" : ck);
    chip.innerHTML = svg(ck === "scheduled" || ck === "at" ? "clock" : ck === "ok" ? "shield" : ck === "nosubs" ? "info" : "failed")
      + (ck === "at" ? esc(new Date(t.start_at * 1000).toLocaleTimeString(LOCALE(), { hour: "2-digit", minute: "2-digit" })) : t_("chip." + ck));
    if (ck === "nosubs") chip.title = t_("chip.nosubs.h"); }
  el.draggable = !sortBy.key;          // your own order can be changed only when the list isn't sorted
  const m = el.querySelector(".m"); m.textContent = p.meta; m.title = p.meta;
  el.querySelector(".m-speed").textContent = p.speedText ? "· " + [p.speedText, p.etaText].filter(Boolean).join(" · ") : "";
  el.querySelector(".c-size").textContent = p.sizeText;
  el.querySelector(".c-speed").innerHTML = p.speedText
    ? `<b>${esc(p.speedText)}</b>${p.etaText ? `<small>${esc(p.etaText)}</small>` : ""}` : '<span class="dash">—</span>';
  el.querySelector(".bar i").style.width = `${p.pct}%`;
  el.querySelector(".pct").innerHTML = t.status === "done" ? svg("done") : p.pctText;
  const pb = el.querySelector('[data-a="primary"]');
  if (pb.dataset.k !== p.primary[0]) { pb.dataset.k = p.primary[0]; pb.innerHTML = svg(p.primary[0]); }
  pb.title = p.primary[1];
}

/* ---------------- columns: drag the edge to resize, click the name to sort ---------------- */
const COLS = { size: [92, 64, 220], prog: [190, 110, 460], speed: [104, 72, 220] };   // default, min, max (px)
let colW = {};
let sortBy = { key: "", dir: 1 };
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
};
function applyCols() {
  const w = $("list").parentElement;
  for (const k in COLS) w.style.setProperty(`--w-${k}`, (colW[k] || COLS[k][0]) + "px");
}
function sortValue(t, key) {
  if (key === "name") return (t.title || "").toLowerCase();
  if (key === "size") return t.size || t.downloaded || 0;
  if (key === "prog") return t.status === "done" ? 101 : t.size ? t.downloaded / t.size * 100 : 0;
  if (key === "speed") return t.status === "downloading" ? t.speed || 0 : -1;
  return 0;
}
function sorted(list) {
  if (!sortBy.key) return list;
  const k = sortBy.key, d = sortBy.dir;
  return list.slice().sort((a, b) => {
    const x = sortValue(a, k), y = sortValue(b, k);
    return (typeof x === "string" ? x.localeCompare(y, LOCALE()) : x - y) * d;
  });
}
function showSort() {
  document.querySelectorAll(".list-head [data-sort]").forEach((h) => {
    const on = h.dataset.sort === sortBy.key;
    h.classList.toggle("sorted", on);
    h.dataset.dir = on ? (sortBy.dir > 0 ? "asc" : "desc") : "";
  });
}
function bindCols() {
  colW = store.get("boltly.cols") || {};
  const s = store.get("boltly.sort");
  if (s && s.key) sortBy = s;
  applyCols(); showSort();
  const head = document.querySelector(".list-head");
  head.addEventListener("click", (e) => {
    if (e.target.closest(".rz")) return;
    const h = e.target.closest("[data-sort]");
    if (!h) return;
    const k = h.dataset.sort;
    // first click: A→Z / small→big (name) or big→small (numbers); second: the other way; third: your own order
    const first = k === "name" ? 1 : -1;
    if (sortBy.key !== k) sortBy = { key: k, dir: first };
    else if (sortBy.dir === first) sortBy.dir = -first;
    else sortBy = { key: "", dir: 1 };
    store.set("boltly.sort", sortBy);
    showSort(); rows.forEach((r) => { r.sig = ""; }); render();
  });
  head.addEventListener("pointerdown", (e) => {
    const rz = e.target.closest(".rz");
    if (!rz) return;
    e.preventDefault();
    const k = rz.dataset.col, start = e.clientX, w0 = colW[k] || COLS[k][0];
    const rtl = document.documentElement.dir === "rtl";
    try { rz.setPointerCapture(e.pointerId); } catch { /* not a real pointer */ }
    document.body.classList.add("resizing");
    const move = (ev) => {
      // the handle sits on the column's start edge: dragging it away from the column makes it wider
      const dx = (ev.clientX - start) * (rtl ? 1 : -1);
      // never squeeze the name below ~220 px: take the room the other visible columns leave
      const others = Object.keys(COLS).filter((c) => c !== k && head.querySelector(`.h-${c}`).offsetParent)
        .reduce((s, c) => s + (colW[c] || COLS[c][0]), 0);
      const room = head.clientWidth - 36 - 72 - 112 - 16 * 5 - 220 - others;
      colW[k] = Math.round(Math.min(COLS[k][2], room, Math.max(COLS[k][1], w0 + dx)));
      colW[k] = Math.max(COLS[k][1], colW[k]);
      applyCols();
    };
    const up = () => {
      rz.removeEventListener("pointermove", move); rz.removeEventListener("pointerup", up);
      document.body.classList.remove("resizing");
      store.set("boltly.cols", colW);
    };
    rz.addEventListener("pointermove", move); rz.addEventListener("pointerup", up);
  });
  head.addEventListener("dblclick", (e) => {
    const rz = e.target.closest(".rz");
    if (!rz) return;
    delete colW[rz.dataset.col]; applyCols(); store.set("boltly.cols", colW);
  });
}

function render() {
  const list = $("list");
  const visible = sorted(tasks.filter(matches));
  const ids = new Set(visible.map((t) => t.id));
  for (const [id, rec] of rows) if (!ids.has(id)) { rec.el.remove(); rows.delete(id); }
  let prev = null;
  for (const t of visible) {
    let rec = rows.get(t.id);
    if (!rec) { rec = { el: makeRow(t), sig: "" }; rows.set(t.id, rec); }
    updateRow(rec, t);
    const want = prev ? prev.nextSibling : list.firstChild;
    if (rec.el !== want) list.insertBefore(rec.el, want);
    prev = rec.el;
  }
  let empty = list.querySelector(".empty");
  if (!visible.length) {
    if (!empty) { empty = document.createElement("div"); empty.className = "empty"; list.appendChild(empty); }
    const first = !tasks.length;
    const k = first ? "empty.first" : query ? "empty.search" : "empty.group";
    empty.innerHTML = `<div><div class="art">${svg("bolt")}</div><h3>${t(k + ".h")}</h3><p>${t(k + ".p")}</p></div>`;
  } else if (empty) empty.remove();
  if (scrollToEnd && visible.length) { scrollToEnd = false; list.scrollTop = list.scrollHeight; }
  updateFades();
  const sel = [...selected].filter((id) => byId.has(id)).length;
  $("list-info").textContent = sel > 1 ? t("selected", { n: sel })
    : visible.length === 1 ? t("items.one") : t("items", { n: visible.length });
}

function updateFades() {
  const l = $("list"), w = l.parentElement;
  w.classList.toggle("more-above", l.scrollTop > 2);
  w.classList.toggle("more-below", l.scrollTop + l.clientHeight < l.scrollHeight - 2);
}

/* ---------------- counts, header, sparkline ---------------- */
function updateChrome(st) {
  const c = { all: 0, active: 0, paused: 0, done: 0, failed: 0, video: 0, music: 0, document: 0, archive: 0, program: 0 };
  let active = 0;
  for (const t of tasks) {
    c.all++;
    if (t.status === "downloading" || t.status === "queued") c.active++;
    if (t.status === "downloading") active++;
    if (t.status === "paused") c.paused++;
    if (t.status === "done") c.done++;
    if (t.status === "error") c.failed++;
    if (t.cat in c) c[t.cat]++;
  }
  document.querySelectorAll("[data-c]").forEach((e) => { e.textContent = c[e.dataset.c] || ""; });
  $("view-sub").textContent = (active
    ? t("sub.active", { n: active, speed: fmtSize(st.speed) })
    : t("sub.idle", { done: c.done, all: c.all })) +
    (st.limit ? " · " + t("sub.limited", { limit: fmtSize(st.limit) }) : "") +
    (st.hold && settings.schedule_on ? " · " + t("sub.hold", { t: settings.schedule_start }) : "");
  // status bar
  $("sb-speed").textContent = perSec(st.speed || 0);
  $("sb-active").textContent = t("sb.active", { n: active, q: c.active - active });
  const tw = $("sb-tools");
  tw.hidden = !st.tools;
  if (st.tools) $("sb-tools-t").textContent = t("sb.tools", { tool: st.tools.tool, pct: iso(st.tools.pct + "%") });
  const dw = $("sb-disk-w");
  dw.hidden = st.disk == null;
  if (st.disk != null) {
    $("sb-disk").textContent = t("sb.disk", { size: fmtSize(st.disk) });
    dw.classList.toggle("low", st.disk < 2e9);
  }
  speedHist.push(st.speed || 0); speedHist.shift();
  const max = Math.max(...speedHist, 1), W = 150, H = 36;
  const pts = speedHist.map((v, i) => [(i / (speedHist.length - 1)) * W, H - 3 - (v / max) * (H - 8)]);
  const line = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
  const spark = $("spark");
  spark.querySelector(".l").setAttribute("d", line);
  spark.querySelector(".a").setAttribute("d", `${line} L${W} ${H} L0 ${H} Z`);
  spark.style.opacity = active ? 1 : 0.35;
  const card = $("ext-card");
  card.classList.toggle("on", !!st.ext);
  $("ext-t1").textContent = t(st.ext ? "ext.on" : "ext.off");
  $("ext-t2").textContent = t(st.ext ? "ext.on2" : "ext.off2");
  $("conn").classList.toggle("on", !!st.ext);
  $("conn-t").textContent = t(st.ext ? "conn.on" : "conn.off");
}

// The window asks Python what changed twice a second. While it's hidden next to the clock the
// browser engine slows timers down (up to once a minute), so when Boltly is brought up (the
// Download button in a browser) Python calls __pollNow() to look at once instead.
let pollTimer = 0, polling = false;
window.__pollNow = () => { if (!polling) poll(); };
document.addEventListener("visibilitychange", () => { if (!document.hidden) window.__pollNow(); });
async function poll() {
  polling = true;
  clearTimeout(pollTimer);
  try {
    const st = await API.state();
    tasks = st.tasks.slice();
    byId = new Map(tasks.map((t) => [t.id, t]));
    for (const id of [...selected]) if (!byId.has(id)) selected.delete(id);
    render();
    updateChrome(st);
    (st.toasts || []).forEach(([kind, key, params]) => toast(t(key, params || {}), kind));
    if (st.clip && document.activeElement !== $("url")) { $("url").value = st.clip; $("url").dispatchEvent(new Event("input")); toast(t("toast.clip"), "info"); }
    if (st.open) openSheet(st.open);
    if (st.choose) { closeSheets(); openChooser(st.choose.url || st.choose, st.choose); }
    handleExtras(st);
  } catch (e) { /* app is shutting down */ }
  polling = false;
  pollTimer = setTimeout(poll, document.hidden ? 1500 : 500);
}

/* ---------------- toasts ---------------- */
function toast(msg, kind = "info") {
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `${svg(kind === "ok" ? "done" : kind === "err" ? "failed" : "info")}<span>${esc(msg)}</span>`;
  $("toasts").appendChild(el);
  while ($("toasts").children.length > 4) $("toasts").firstChild.remove();
  setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 220); }, 3600);
}

/* ---------------- actions ---------------- */
async function addUrl(url) {
  url = (url ?? $("url").value).trim();
  if (!url) { $("url").focus(); return; }
  if (!/^https?:\/\//i.test(url)) { toast(t("toast.badurl"), "err"); return; }
  $("url").value = ""; $("url").dispatchEvent(new Event("input"));
  const q = $("quality").value;
  if (isChannel(url)) { openChannel(url, q === "__choose" ? "Best" : q); return; }
  // a playlist link with "Download whole playlist" switched off: pick the videos
  const isList = /[?&]list=|\/playlist\b/i.test(url);
  if (isList && !$("playlist").checked) { openPlaylistPicker(url, q); return; }
  // the whole playlist: one quality for every video ("Choose quality" is for a single video)
  if (isList && q === "__choose") { await API.add(url, "Best", true, { queue: $("queue").value }); scrollToEnd = true; return; }
  if (q === "__choose") { openChooser(url); return; }
  await API.add(url, q, $("playlist").checked, { queue: $("queue").value });
  scrollToEnd = true;
}
function selectedTasks() { return [...selected].map((id) => byId.get(id)).filter(Boolean); }
async function rowAction(action, t) {
  if (action === "primary") {
    const k = rowParts(t).primary[0];
    if (k === "link") { openRelink(t); return; }
    await API.action(t.id, k === "pause" ? "pause" : k === "open" ? "open" : "resume");
  } else if (action === "folder") await API.action(t.id, "folder");
  else if (action === "remove") { await API.remove([t.id], false); selected.delete(t.id); }
  else if (action === "delete") openDelete(selected.has(t.id) ? [...selected] : [t.id], true);
  window.__pollNow();
}

/* ---------------- list mouse / keyboard ---------------- */
function bindList() {
  const list = $("list");
  list.addEventListener("scroll", updateFades, { passive: true });
  window.addEventListener("resize", updateFades);
  list.addEventListener("click", (e) => {
    const row = e.target.closest(".row");
    const btn = e.target.closest("[data-a]");
    if (row && btn) { rowAction(btn.dataset.a, byId.get(row.dataset.id)); return; }
    if (!row) { selected.clear(); render(); return; }
    const id = row.dataset.id;
    const visible = tasks.filter(matches).map((t) => t.id);
    if (mod(e)) { selected.has(id) ? selected.delete(id) : selected.add(id); anchor = id; }
    else if (e.shiftKey && anchor) {
      const [a, b] = [visible.indexOf(anchor), visible.indexOf(id)].sort((x, y) => x - y);
      selected = new Set(visible.slice(a, b + 1));
    } else { selected = new Set([id]); anchor = id; }
    rows.forEach((r) => (r.sig = ""));
    render();
  });
  list.addEventListener("dblclick", (e) => {
    const row = e.target.closest(".row");
    if (!row || e.target.closest("[data-a]")) return;
    const t = byId.get(row.dataset.id);
    API.action(t.id, t.status === "done" ? "open" : "folder");
  });
  list.addEventListener("contextmenu", (e) => {
    e.preventDefault();
    const row = e.target.closest(".row");
    if (!row) return;
    if (!selected.has(row.dataset.id)) { selected = new Set([row.dataset.id]); anchor = row.dataset.id; rows.forEach((r) => (r.sig = "")); render(); }
    showMenu(e.clientX, e.clientY, selectedTasks());
  });
}

function showMenu(x, y, ts) {
  const m = $("menu");
  const one = ts.length === 1 ? ts[0] : null;
  const items = [];
  if (one && one.status === "done") items.push(["open", t("a.open"), () => API.action(one.id, "open")]);
  if (one) items.push(["folder", t("a.folder"), () => API.action(one.id, "folder")]);
  if (one) items.push(["copy", t("a.copy"), () => API.copy(one.url)]);
  if (one && one.kind_http && one.status !== "done") items.push(["link", t("a.relink"), () => openRelink(one)]);
  if (one && (one.status === "done" || one.kind_http)) items.push(["shield", t("a.hash"), () => openHash(one)]);
  items.push("-");
  const ids = ts.map((x) => x.id);
  items.push(["up", t("a.top"), () => API.move(ids, "top")]);
  items.push(["down", t("a.bottom"), () => API.move(ids, "bottom")]);
  if (ts.some((x) => x.status !== "done")) {
    if (ts.some((x) => x.queue !== "scheduled")) items.push(["clock", t("a.toSched"), () => API.set_queue(ids, "scheduled")]);
    if (ts.some((x) => x.queue === "scheduled")) items.push(["play", t("a.toMain"), () => API.set_queue(ids, "main")]);
  }
  items.push("-");
  if (ts.some((t) => ["downloading", "queued"].includes(t.status)))
    items.push(["pause", t("a.pause"), () => API.bulk(ts.map((x) => x.id), "pause")]);
  if (ts.some((t) => ["paused", "error"].includes(t.status)))
    items.push(["play", t("a.resume"), () => API.bulk(ts.map((x) => x.id), "resume")]);
  items.push("-");
  items.push(["x", ts.length > 1 ? t("a.removeN", { n: ts.length }) : t("a.remove"),
              () => API.remove(ts.map((x) => x.id), false)]);
  items.push(["trash", t("a.delete"), () => rowAction("delete", ts[0]), "danger"]);
  const clean = items.filter((it, i, a) => !(it === "-" && (i === 0 || a[i - 1] === "-" || i === a.length - 1)));
  m.innerHTML = "";
  clean.forEach((it) => {
    if (it === "-") { m.appendChild(document.createElement("hr")); return; }
    const b = document.createElement("button");
    if (it[3]) b.className = it[3];
    b.innerHTML = `${svg(it[0])}${it[1]}`;
    b.addEventListener("click", () => { hideMenu(); it[2](); });
    m.appendChild(b);
  });
  m.classList.add("open");
  const r = m.getBoundingClientRect();
  m.style.left = Math.min(x, innerWidth - r.width - 8) + "px";
  m.style.top = Math.min(y, innerHeight - r.height - 8) + "px";
}
const hideMenu = () => $("menu").classList.remove("open");

/* ---------------- small helpers for the new dialogs ---------------- */
let scrollToEnd = false;
function setSeg(id, v) { document.querySelectorAll(`#${id} button`).forEach((b) => b.classList.toggle("on", b.dataset.v === v)); }
const isChannel = (u) => /^https?:\/\/(www\.|m\.)?youtube\.com\/(@[^/?#]+|channel\/[^/?#]+|c\/[^/?#]+|user\/[^/?#]+)(\/(videos|shorts|streams|featured)?)?\/?(\?.*)?$/i.test(u);
const fmtDur = (s) => { s = Math.round(s || 0); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
const open_ = (id) => { hideMenu(); $(id).classList.add("open"); };
const close_ = (id) => $(id).classList.remove("open");

/* ---------------- "Choose quality": sizes per quality, file type, subtitles ---------------- */
let vInfo = null, vSel = { type: "mp4", q: "" }, vUrl = "";
async function openChooser(url, preview) {
  vUrl = url; vInfo = null;
  $("v-sub").textContent = url; $("v-note").textContent = "";
  // show what we already know (picture, title) at once; the sizes come from the site
  const p = preview || {};
  const head = (p.thumb || p.title) ? `<div class="v-head">${p.thumb ? `<img src="${esc(p.thumb)}" alt="" onerror="this.remove()">` : ""}
      <div><div class="v-name">${esc(p.title || "")}</div></div></div>` : "";
  $("v-body").innerHTML = `${head}<div class="v-loading"><span class="spin"></span>${t("v.loading")}</div>`;
  $("v-go").disabled = true;
  open_("vinfo");
  const r = await API.video_info(url);
  if (vUrl !== url) return;
  if (!r || !r.ok) {
    const msg = r && r.code === "novideo" ? t("m.novideo") : r && r.code === "login" ? t("m.login")
      : r && r.code === "playfirst" ? t("m.playfirst") : t("v.err", { e: (r && r.msg) || "?" });
    $("v-body").innerHTML = `${head}<div class="v-loading err">${esc(msg)}</div>`;
    return;
  }
  vInfo = r;
  const def = (r.options.mp4.find((o) => o.h <= 1080) || r.options.mp4[0] || r.options.webm[0]);
  vSel = { type: r.options.mp4.length ? "mp4" : "webm", q: def ? def.q : "" };
  renderChooser();
}
function renderChooser() {
  const r = vInfo;
  // r.direct: the file the page plays (yt-dlp couldn't read the post): one choice, as it is
  const types = r.direct ? [["mp4", "v.video"]] : [["mp4", "v.video"], ["webm", "v.video"], ["mp3", "v.audio"], ["m4a", "v.audio"]];
  const tabs = types.map(([k, g]) => `<button data-v="${k}" class="${vSel.type === k ? "on" : ""}"><b>${t("v." + k)}</b><small>${t(g)} · ${t("v." + k + ".h")}</small></button>`).join("");
  let rows = "";
  if (vSel.type === "mp4" || vSel.type === "webm") {
    rows = (r.options[vSel.type] || []).map((o) => `<label class="v-opt${vSel.q === o.q ? " on" : ""}" data-q="${o.q}">
      <span class="radio"></span><b>${o.q === "Best" ? t("q.Best") : o.q}</b><span class="v-tag">${o.h >= 2160 ? "4K" : o.h >= 1440 ? "2K" : o.h >= 720 ? "HD" : ""}</span>
      <span class="v-size">${o.size ? iso("≈ " + fmtSizeRaw(o.size)) : t("v.nosize")}</span></label>`).join("");
  } else {
    const sz = r.audio[vSel.type];
    rows = `<label class="v-opt on"><span class="radio"></span><b>${t("v." + vSel.type)}</b><span class="v-tag">${vSel.type === "mp3" ? "192 kbps" : "AAC"}</span>
      <span class="v-size">${sz ? iso("≈ " + fmtSizeRaw(sz)) : t("v.nosize")}</span></label>`;
  }
  const subs = r.subs.map((x) => `<option value="${esc(x.code)}">${esc(x.name)}${x.auto ? " " + t("v.subs.auto") : ""}</option>`).join("");
  const video = vSel.type === "mp4" || vSel.type === "webm";
  $("v-body").innerHTML = `
    <div class="v-head">${r.thumb ? `<img src="${esc(r.thumb)}" alt="" onerror="this.remove()">` : ""}
      <div><div class="v-name">${esc(r.title)}</div><div class="v-meta">${esc([r.channel, r.duration ? fmtDur(r.duration) : ""].filter(Boolean).join(" · "))}</div></div></div>
    <div class="v-tabs">${tabs}</div>
    <div class="v-list">${rows}</div>
    ${video && r.subs.length ? `<div class="v-subs"><b>${t("v.subs")}</b>
      <div class="select sm"><select id="v-subs"><option value="">${t("v.subs.none")}</option>${subs}</select><svg class="i" viewBox="0 0 24 24">${ICONS.chev}</svg></div>
      <label class="check small"><input type="checkbox" id="v-embed" checked><i></i><span>${t("v.subs.embed")}</span></label></div>` : ""}`;
  const want = settings.subs_lang;
  if (want && $("v-subs")) { const m = r.subs.find((x) => x.code === want || x.code.startsWith(want + "-")); if (m) $("v-subs").value = m.code; }
  $("v-note").textContent = r.direct ? t("v.direct") : r.ffmpeg ? "" : t("v.noffmpeg");
  $("v-go").disabled = video && !vSel.q;
}
function bindChooser() {
  $("v-body").addEventListener("click", (e) => {
    const tab = e.target.closest(".v-tabs button");
    if (tab) {
      vSel.type = tab.dataset.v;
      if (vSel.type === "mp4" || vSel.type === "webm") {
        const list = vInfo.options[vSel.type];
        if (!list.some((o) => o.q === vSel.q)) vSel.q = (list.find((o) => o.h <= 1080) || list[0] || {}).q || "";
      }
      renderChooser(); return;
    }
    const opt = e.target.closest(".v-opt[data-q]");
    if (opt) { vSel.q = opt.dataset.q; renderChooser(); }
  });
  $("v-go").addEventListener("click", async () => {
    const video = vSel.type === "mp4" || vSel.type === "webm";
    const quality = video ? vSel.q : vSel.type === "mp3" ? "Audio (MP3)" : "Audio (M4A)";
    const subs = video && $("v-subs") ? $("v-subs").value : "";
    await API.add(vUrl, quality, false, { container: vSel.type, subs_lang: subs,
      subs_embed: $("v-embed") ? $("v-embed").checked : true, queue: $("queue").value });
    scrollToEnd = true;
    close_("vinfo");
  });
}

/* ---------------- channel ---------------- */
let chUrl = "", chQ = "Best", chN = 25;
function openChannel(url, quality) {
  chUrl = url; chQ = quality;
  const m = url.match(/youtube\.com\/(@[^/?#]+|channel\/[^/?#]+|c\/[^/?#]+|user\/[^/?#]+)/i);
  $("c-sub").textContent = t("c.sub", { name: decodeURIComponent(m ? m[1] : url) });
  $("c-opts").innerHTML = [10, 25, 50, 100, 0].map((n) => `<label class="v-opt${n === chN ? " on" : ""}" data-n="${n}">
    <span class="radio"></span><b>${n ? t("c.latest", { n }) : t("c.all")}</b></label>`).join("");
  open_("chan");
}

/* ---------------- already downloaded ---------------- */
let dupNow = null;
const dupSeen = new Set();
function openDup(d) {
  dupNow = d; dupSeen.add(d.token);
  $("dup-sub").textContent = t("dup.sub", { title: d.title });
  $("dup-status").textContent = t("dup.status", { s: t("st." + ({ downloading: "downloading", queued: "queued" }[d.status] || d.status)) });
  open_("dup");
}
async function answerDup(choice) {
  if (!dupNow) return;
  const d = dupNow; dupNow = null;
  close_("dup");
  await API.resolve_dup(d.token, choice);
}

/* ---------------- refresh an expired link ---------------- */
let relinkId = null;
function openRelink(task) {
  relinkId = task.id;
  const pct = task.size ? Math.floor((task.downloaded / task.size) * 100) + "%" : "0%";
  $("r-sub").textContent = t("r.sub", { p: pct });
  $("r-url").value = ""; $("r-msg").textContent = ""; $("r-msg").className = "r-msg";
  open_("relink");
  setTimeout(() => $("r-url").focus(), 50);
}
function relinkMsg(text, kind) { $("r-msg").textContent = text; $("r-msg").className = "r-msg " + (kind || ""); }

/* ---------------- checksum ---------------- */
let hashTask = null, hashVals = null;
async function openHash(task) {
  hashTask = task; hashVals = null;
  $("h-in").value = ""; $("h-msg").textContent = ""; $("h-msg").className = "r-msg";
  $("h-sub").textContent = task.title;
  open_("hash");
  if (task.status !== "done") { $("h-list").innerHTML = `<div class="setting"><div class="lbl"><small>${t("h.later")}</small></div></div>`; return; }
  $("h-list").innerHTML = `<div class="setting"><div class="lbl"><small><span class="spin"></span> ${t("h.computing")}</small></div></div>`;
  const h = await API.hashes(task.id);
  if (!h || hashTask !== task) return;
  hashVals = h;
  $("h-list").innerHTML = ["md5", "sha1", "sha256"].map((k) => `<div class="setting"><div class="lbl"><b>${k.toUpperCase().replace("SHA", "SHA-")}</b>
    <small class="mono" dir="ltr">${h[k]}</small></div><button class="btn" data-hcopy="${k}">${svg("copy")}${t("h.copy")}</button></div>`).join("");
  checkHash();
}
function checkHash() {
  const v = $("h-in").value.trim().toLowerCase();
  if (!v) { $("h-msg").textContent = ""; return; }
  if (!hashVals) {                     // not finished yet: check automatically later
    API.set_expected_hash(hashTask.id, v);
    $("h-msg").textContent = t("h.saved"); $("h-msg").className = "r-msg ok"; return;
  }
  const ok = Object.values(hashVals).includes(v);
  $("h-msg").textContent = t(ok ? "h.match" : "h.nomatch"); $("h-msg").className = "r-msg " + (ok ? "ok" : "err");
}

/* ---------------- extras from the backend: duplicates, sleep/shutdown countdown ---------------- */
let updLater = false;
function handleExtras(st) {
  const u = st.update;
  $("upd").hidden = !u || updLater || !$("power").hidden;
  if (u) $("upd-t").textContent = t("up.banner", { v: u.version });
  const d = (st.dups || []).find((x) => !dupSeen.has(x.token));
  if (d && !dupNow) openDup(d);
  const pw = st.power;
  $("power").hidden = !pw;
  if (pw) $("power-t").textContent = t(pw.action === "sleep" ? "pw.sleep" : "pw.shutdown", { s: pw.left });
  if (relinkId && $("relink").classList.contains("open")) {
    const x = byId.get(relinkId);
    if (x && x.status !== "error" && x.status !== "paused") { close_("relink"); toast(t("r.ok"), "ok"); relinkId = null; }
  }
}

/* ---------------- drag rows to change the order ---------------- */
let dragIds = null;
function bindDrag() {
  const list = $("list");
  list.addEventListener("dragstart", (e) => {
    const row = e.target.closest(".row");
    if (!row || e.target.closest("button")) { e.preventDefault(); return; }
    dragIds = selected.has(row.dataset.id) ? tasks.filter((x) => selected.has(x.id)).map((x) => x.id) : [row.dataset.id];
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/x-boltly", dragIds.join(","));
    const ids = dragIds;     // dragend can come before the next frame (very quick drags)
    requestAnimationFrame(() => { if (dragIds === ids) ids.forEach((id) => rows.get(id)?.el.classList.add("dragging")); });
  });
  const clear = () => list.querySelectorAll(".drop-before, .drop-after").forEach((r) => r.classList.remove("drop-before", "drop-after"));
  list.addEventListener("dragover", (e) => {
    if (!dragIds) return;
    e.preventDefault(); e.stopPropagation();
    clear();
    const row = e.target.closest(".row");
    if (!row || dragIds.includes(row.dataset.id)) return;
    const r = row.getBoundingClientRect();
    row.classList.add(e.clientY < r.top + r.height / 2 ? "drop-before" : "drop-after");
  });
  list.addEventListener("drop", (e) => {
    if (!dragIds) return;
    e.preventDefault(); e.stopPropagation();
    const row = list.querySelector(".drop-before, .drop-after");
    if (row) {
      const after = row.classList.contains("drop-after");
      const order = tasks.map((x) => x.id).filter((id) => !dragIds.includes(id));
      let at = order.indexOf(row.dataset.id) + (after ? 1 : 0);
      order.splice(at, 0, ...dragIds);
      tasks = order.map((id) => byId.get(id)).filter(Boolean);
      render();
      API.reorder(order);
    }
    clear();
  });
  list.addEventListener("dragend", () => {
    clear(); rows.forEach((r) => r.el.classList.remove("dragging")); dragIds = null;
  });
}

function bindNewDialogs() {
  bindChooser(); bindDrag(); bindCols(); bindPicker();
  $("c-opts").addEventListener("click", (e) => {
    const o = e.target.closest("[data-n]"); if (!o) return;
    chN = +o.dataset.n; $("c-opts").querySelectorAll(".v-opt").forEach((x) => x.classList.toggle("on", x === o));
  });
  $("c-go").addEventListener("click", async () => {
    await API.add(chUrl, chQ, true, { limit: chN, queue: $("queue").value });
    close_("chan"); scrollToEnd = true;
  });
  $("dup-again").addEventListener("click", () => answerDup("again"));
  $("dup-open").addEventListener("click", () => answerDup("open"));
  $("dup-cancel").addEventListener("click", () => answerDup("cancel"));
  $("r-open").addEventListener("click", async () => { if (relinkId) { await API.open_source(relinkId); relinkMsg(t("r.waiting")); } });
  const useLink = async () => {
    const code = await API.refresh_link(relinkId, $("r-url").value);
    if (code === "") { close_("relink"); toast(t("r.ok"), "ok"); relinkId = null; return; }
    relinkMsg(code === "size" ? t("r.err.size") : code === "html" ? t("r.err.html") : code === "url" ? t("r.err.url")
      : t("r.err", { e: code }), "err");
  };
  $("r-use").addEventListener("click", useLink);
  $("r-url").addEventListener("keydown", (e) => { if (e.key === "Enter") useLink(); });
  $("h-in").addEventListener("input", checkHash);
  $("h-list").addEventListener("click", (e) => {
    const b = e.target.closest("[data-hcopy]"); if (b && hashVals) { API.copy(hashVals[b.dataset.hcopy]); toast(t("toast.copied"), "ok"); }
  });
  $("power-cancel").addEventListener("click", () => { API.cancel_power(); $("power").hidden = true; });
}

/* ---------------- statistics ---------------- */
async function openStats() {
  open_("stats");
  const s = await API.stats();
  const d = new Date(s.since * 1000).toLocaleDateString(LOCALE(), { day: "numeric", month: "short", year: "numeric" });
  $("st-sub").textContent = t("st.since", { d });
  const card = (k, v) => `<div class="st-card"><small>${t(k)}</small><b>${fmtSize(v.bytes)}</b><span>${t("st.files", { n: v.files })}</span></div>`;
  const max = Math.max(1, ...s.days.map((x) => x.bytes));
  const W = 680, H = 150, bw = W / s.days.length;
  const bars = s.days.map((x, i) => {
    const h = Math.max(x.bytes ? 3 : 0, (x.bytes / max) * (H - 24));
    const label = `${x.day}: ${fmtSizeRaw(x.bytes)} · ${x.files}`;
    return `<rect x="${(i * bw + 2).toFixed(1)}" y="${(H - 18 - h).toFixed(1)}" width="${(bw - 4).toFixed(1)}" height="${h.toFixed(1)}" rx="3"><title>${esc(label)}</title></rect>`;
  }).join("");
  const ticks = [0, 10, 20, 29].map((i) => `<text x="${(i * bw + bw / 2).toFixed(1)}" y="${H - 3}">${s.days[i].day.slice(5)}</text>`).join("");
  const cats = Object.entries(s.cats).sort((a, b) => b[1].bytes - a[1].bytes);
  const cmax = Math.max(1, ...cats.map(([, v]) => v.bytes));
  const catRows = cats.map(([k, v]) => `<div class="st-row"><span class="st-dot" style="background:${CAT_COLOR[k] || "#64748b"}"></span>
    <b>${t("c." + k) !== "c." + k ? t("c." + k) : k}</b><i style="--w:${(v.bytes / cmax) * 100}%;--c:${CAT_COLOR[k] || "#64748b"}"></i>
    <span>${fmtSize(v.bytes)} · ${t("st.files", { n: v.files })}</span></div>`).join("");
  const smax = Math.max(1, ...s.sites.map((x) => x.bytes));
  const siteRows = s.sites.map((x) => `<div class="st-row"><b dir="ltr">${esc(x.site)}</b><i style="--w:${(x.bytes / smax) * 100}%;--c:var(--accent)"></i>
    <span>${fmtSize(x.bytes)} · ${t("st.files", { n: x.files })}</span></div>`).join("");
  $("st-body").innerHTML = `
    <div class="st-cards">${card("st.today", s.today)}${card("st.week", s.week)}${card("st.month", s.month)}${card("st.all", s.all)}
      <div class="st-card"><small>${t("st.peak")}</small><b>${s.peak ? perSec(s.peak) : "—"}</b><span>&nbsp;</span></div></div>
    <h4 class="r-or">${t("st.days")}</h4>
    <svg class="st-chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${bars}${ticks}</svg>
    ${s.all.bytes ? "" : `<p class="r-msg">${t("st.none")}</p>`}
    <div class="st-cols"><div><h4 class="r-or">${t("st.cats")}</h4>${catRows || "<p class='r-msg'>—</p>"}</div>
      <div><h4 class="r-or">${t("st.sites")}</h4>${siteRows || "<p class='r-msg'>—</p>"}</div></div>`;
}

/* ---------------- welcome (first start) ---------------- */
function openWelcome() {
  setSeg("w-lang", LANG);
  $("w-dir").textContent = settings.download_dir;
  if (boot.platform === "mac") $("w-start-l").textContent = t("w.start.mac");
  open_("welcome");
}
async function finishWelcome(start) {
  if (start) await API.set_setting("autostart", $("w-start").checked);
  await API.welcome_done();
  close_("welcome");
}

/* ---------------- report a problem ---------------- */
async function openReport() {
  $("rp-text").value = ""; $("rp-msg").textContent = ""; $("rp-msg").className = "r-msg";
  $("rp-issue").hidden = !boot.update_repo;
  $("rp-log").textContent = "…";
  closeSheets(); open_("report");
  $("rp-log").textContent = (await API.log_tail()) || "—";
  $("rp-log").scrollTop = $("rp-log").scrollHeight;
}

function bindExtras2() {
  $("open-stats").addEventListener("click", openStats);
  $("w-lang").addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    settings.language = b.dataset.v;
    LANG = await API.set_setting("language", b.dataset.v) || b.dataset.v;
    applyI18n(); setSeg("w-lang", LANG);
    if (boot.platform === "mac") $("w-start-l").textContent = t("w.start.mac");
  });
  $("w-pick").addEventListener("click", async () => { const d = await API.pick_folder(); if (d) { await setSetting("download_dir", d); $("w-dir").textContent = d; } });
  $("w-browser").addEventListener("click", async () => { await finishWelcome(true); openSheet("browser"); });
  $("w-go").addEventListener("click", () => finishWelcome(true));
  $("w-skip").addEventListener("click", () => finishWelcome(false));
  $("s-report").addEventListener("click", openReport);
  $("rp-make").addEventListener("click", async () => {
    const path = await API.make_report($("rp-text").value);
    $("rp-msg").textContent = t("rp.done", { path }); $("rp-msg").className = "r-msg ok";
  });
  $("rp-issue").addEventListener("click", () => API.open_issue($("rp-text").value));
  $("s-app-check").addEventListener("click", async () => {
    const btn = $("s-app-check");
    btn.disabled = true; btn.innerHTML = `<span class="spin"></span>${t("s.ytdlp.checking")}`;
    const r = await API.app_update_check();
    btn.disabled = false;
    const msg = r.status === "off" ? t("s.app.off") : r.status === "ready" ? t("s.app.ready", { v: r.version })
      : r.status === "error" ? t("s.app.err", { e: r.msg }) : t("s.app.uptodate");
    btn.innerHTML = `${svg(r.status === "error" ? "failed" : r.status === "ready" ? "bolt" : "check")}<span>${esc(msg)}</span>`;
    if (r.status === "ready") {
      btn.onclick = () => API.app_update_install();
      btn.innerHTML = `${svg("bolt")}<span>${esc(t("s.app.install"))}</span>`;
    }
  });
  $("upd-go").addEventListener("click", () => API.app_update_install());
  $("upd-later").addEventListener("click", () => { updLater = true; $("upd").hidden = true; });
  $("s-export").addEventListener("click", async () => {
    const path = await API.export_data();
    if (path) toast(t("toast.exported", { path }), "ok");
  });
  $("s-import").addEventListener("click", async () => {
    const r = await API.import_data();
    if (!r) return;
    if (!r.ok) { toast(t("toast.import.err", { e: r.msg }), "err"); return; }
    settings = await API.get_settings();
    LANG = r.lang || LANG;
    applyI18n(); await loadSettings();
    toast(t("toast.imported", { n: r.added, s: r.skipped }), "ok");
  });
}

/* ---------------- delete window: tick several downloads ---------------- */
let delPick = new Set();
let delItems = [];
function openDelete(preIds, disk) {
  hideMenu();
  delItems = tasks.filter(matches);                       // what you see in the list now
  if (preIds.some((id) => !delItems.some((x) => x.id === id))) delItems = tasks.slice();
  delPick = new Set(preIds.filter((id) => byId.has(id)));
  $("d-search").value = "";
  $("d-disk").checked = !!disk;
  renderDelete();
  $("delete").classList.add("open");
  setTimeout(() => { const first = $("d-list").querySelector(".del-row.on"); if (first) first.scrollIntoView({ block: "nearest" }); }, 30);
}
function delVisible() {
  const q = $("d-search").value.trim().toLowerCase();
  return q ? delItems.filter((x) => (x.title || "").toLowerCase().includes(q)) : delItems;
}
/* ---------------- playlist: pick the videos (whole playlist switched off) ---------------- */
let plItems = [], plPick = new Set(), plTitle = "", plQuery = "";
const plVisible = () => plItems.filter((x) => !plQuery || x.title.toLowerCase().includes(plQuery));
async function openPlaylistPicker(url, quality) {
  plItems = []; plPick = new Set(); plQuery = ""; plTitle = "";
  $("pl-search").value = "";
  $("pl-sub").textContent = url;
  $("pl-q").innerHTML = (boot.qualities || []).map((q) => `<option value="${esc(q)}">${esc(t("q." + q))}</option>`).join("");
  $("pl-q").value = quality && quality !== "__choose" ? quality : "Best";
  $("pl-list").innerHTML = `<div class="v-loading"><span class="spin"></span>${t("pl.loading")}</div>`;
  $("pl-go").disabled = true; $("pl-go-t").textContent = t("pl.go0"); $("pl-count").textContent = "";
  open_("plpick");
  const r = await API.playlist_items(url);
  if (!$("plpick").classList.contains("open")) return;
  if (!r || !r.ok) { $("pl-list").innerHTML = `<div class="v-loading err">${esc(t("v.err", { e: (r && r.msg) || "?" }))}</div>`; return; }
  plTitle = r.title || "";
  plItems = r.items.map((x, i) => ({ ...x, key: String(i) }));
  // the video in the link (…watch?v=ID&list=…) is ticked; a playlist page ticks them all
  const vid = (url.match(/[?&]v=([\w-]{11})/) || [])[1];
  plItems.forEach((x) => { if (!vid || x.id === vid) plPick.add(x.key); });
  $("pl-sub").textContent = t("pl.sub", { title: plTitle, n: plItems.length });
  renderPicker();
  const first = $("pl-list").querySelector(".del-row.on");
  if (first && vid) first.scrollIntoView({ block: "center" });
}
function renderPicker() {
  const vis = plVisible();
  $("pl-list").innerHTML = vis.length ? vis.map((x, i) => `<div class="del-row${plPick.has(x.key) ? " on" : ""}" data-k="${x.key}">
      <label class="check pick"><input type="checkbox"${plPick.has(x.key) ? " checked" : ""}><i></i></label>
      <div class="thumb">${x.thumb ? `<img src="${esc(x.thumb)}" alt="" class="ok" loading="lazy" onerror="this.remove()">` : ""}${svg("video")}</div>
      <div class="info"><div class="title" title="${esc(x.title)}">${esc(x.title)}</div>
        <div class="sub">${iso("#" + (plItems.indexOf(x) + 1))}${x.duration ? " · " + iso(fmtDur(x.duration)) : ""}</div></div>
      <div class="size"></div></div>`).join("") : `<div class="del-empty">${t("d.empty")}</div>`;
  updatePicker();
}
function updatePicker() {
  const vis = plVisible(), on = vis.filter((x) => plPick.has(x.key)).length;
  $("pl-all").checked = vis.length > 0 && on === vis.length;
  $("pl-all").indeterminate = on > 0 && on < vis.length;
  $("pl-count").textContent = t("pl.count", { n: plPick.size, all: plItems.length });
  $("pl-go").disabled = !plPick.size;
  $("pl-go-t").textContent = plPick.size ? t("pl.go", { n: plPick.size }) : t("pl.go0");
}
function bindPicker() {
  $("pl-list").addEventListener("click", (e) => {
    const row = e.target.closest(".del-row");
    if (!row) return;
    e.preventDefault();
    const k = row.dataset.k;
    if (plPick.has(k)) plPick.delete(k); else plPick.add(k);
    row.classList.toggle("on", plPick.has(k));
    row.querySelector("input").checked = plPick.has(k);
    updatePicker();
  });
  $("pl-all").addEventListener("change", (e) => {
    plVisible().forEach((x) => (e.target.checked ? plPick.add(x.key) : plPick.delete(x.key)));
    renderPicker();
  });
  $("pl-search").addEventListener("input", (e) => { plQuery = e.target.value.trim().toLowerCase(); renderPicker(); });
  $("pl-go").addEventListener("click", async () => {
    const picked = plItems.filter((x) => plPick.has(x.key)).map((x) => ({ url: x.url, title: x.title }));
    if (!picked.length) return;
    $("pl-go").disabled = true;
    await API.add_picked(picked, $("pl-q").value, plTitle, { queue: $("queue").value });
    close_("plpick"); scrollToEnd = true;
  });
}

function renderDelete() {
  const vis = delVisible();
  const list = $("d-list");
  list.innerHTML = vis.length ? vis.map((x) => {
    const tile = `color-mix(in srgb, ${CAT_COLOR[x.cat]} 17%, var(--panel-2))`;
    const img = x.thumb ? `<img src="${esc(x.thumb)}" alt="" class="ok" onerror="this.remove()">` : "";
    return `<div class="del-row${delPick.has(x.id) ? " on" : ""} st-${x.status}" data-id="${x.id}">
      <label class="check"><input type="checkbox"${delPick.has(x.id) ? " checked" : ""}><i></i></label>
      <div class="thumb" style="--tile:${tile};--tile-fg:${CAT_COLOR[x.cat]}">${img}${svg(x.cat)}</div>
      <div class="info"><div class="title" title="${esc(x.title)}">${esc(x.title)}</div>
        <div class="sub"><span class="status">${t("st." + x.status)}</span></div></div>
      <div class="size">${x.size || x.downloaded ? fmtSize(x.size || x.downloaded) : ""}</div></div>`;
  }).join("") : `<div class="del-empty">${t("d.empty")}</div>`;
  updateDeleteBar();
}
function updateDeleteBar() {
  const vis = delVisible();
  const picked = delItems.filter((x) => delPick.has(x.id));
  const size = picked.reduce((a, x) => a + (x.size || x.downloaded || 0), 0);
  const all = $("d-all"), on = vis.filter((x) => delPick.has(x.id)).length;
  all.checked = vis.length > 0 && on === vis.length;
  all.indeterminate = on > 0 && on < vis.length;
  $("d-count").textContent = picked.length ? t("d.count", { n: picked.length, size: fmtSize(size) }) : t("d.none");
  const disk = $("d-disk").checked;
  $("d-disk-h").textContent = t(disk ? "d.disk.on" : "d.disk.off");
  $("d-disk-h").parentElement.parentElement.classList.toggle("danger", disk);
  const go = $("d-go");
  go.disabled = !picked.length;
  go.classList.toggle("list", !disk);
  go.innerHTML = `${svg(disk ? "trash" : "x")}${picked.length ? t(disk ? "d.go" : "d.go.list", { n: picked.length }) : t("d.go0")}`;
}
function bindDelete() {
  $("d-list").addEventListener("click", (e) => {
    const row = e.target.closest(".del-row");
    if (!row) return;
    e.preventDefault();                       // one handler for the row and its checkbox
    const id = row.dataset.id;
    delPick.has(id) ? delPick.delete(id) : delPick.add(id);
    row.classList.toggle("on", delPick.has(id));
    row.querySelector("input").checked = delPick.has(id);
    updateDeleteBar();
  });
  $("d-all").addEventListener("change", (e) => {
    delVisible().forEach((x) => (e.target.checked ? delPick.add(x.id) : delPick.delete(x.id)));
    renderDelete();
  });
  $("d-search").addEventListener("input", renderDelete);
  $("d-disk").addEventListener("change", updateDeleteBar);
  $("d-go").addEventListener("click", async () => {
    const ids = delItems.filter((x) => delPick.has(x.id)).map((x) => x.id);
    if (!ids.length) return;
    const disk = $("d-disk").checked;
    await API.remove(ids, disk);
    ids.forEach((id) => selected.delete(id));
    closeSheets();
    toast(t(disk ? "d.done" : "d.done.list", { n: ids.length }), "ok");
  });
}

/* ---------------- sheets (settings / browser) ---------------- */
async function openSheet(id) {
  hideMenu();
  if (id === "settings") await loadSettings();
  $(id).classList.add("open");
}
// settings: one page at a time, picked on the side
function setTab(tab) {
  document.querySelectorAll("#set-nav button").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
  document.querySelectorAll(".set-tab").forEach((s) => s.classList.toggle("on", s.dataset.tab === tab));
  $("set-body").scrollTop = 0;
}
function closeSheets() { document.querySelectorAll(".scrim.open").forEach((s) => s.classList.remove("open")); }

function applyTheme(theme) {
  const dark = theme === "System" ? matchMedia("(prefers-color-scheme: dark)").matches : theme !== "Light";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

async function loadSettings() {
  settings = await API.get_settings();
  $("s-dir").textContent = settings.download_dir;
  $("s-par").value = String(settings.max_parallel);
  $("s-conn").value = String(settings.connections);
  $("s-autostart").checked = !!settings.autostart;
  $("s-tray").checked = !!settings.close_to_tray;
  $("s-notif").checked = !!settings.notifications;
  $("s-clip").checked = !!settings.clipboard;
  document.querySelectorAll("#s-theme button").forEach((b) => b.classList.toggle("on", b.dataset.v === settings.theme));
  $("s-limit").value = String(settings.speed_limit || 0);
  setSeg("s-queue", settings.default_queue); setSeg("s-proxy", settings.proxy_mode);
  $("s-ask").checked = !!settings.ask_browser; $("s-app-auto").checked = !!settings.app_auto_update;
  $("s-app-h").textContent = t("s.app.h", { v: boot.version });
  $("s-sched").checked = !!settings.schedule_on; $("s-sched-a").value = settings.schedule_start; $("s-sched-b").value = settings.schedule_end;
  $("s-whendone").value = settings.when_done;
  $("s-lr").checked = !!settings.limit_rule_on; $("s-lr-a").value = settings.limit_rule_start; $("s-lr-b").value = settings.limit_rule_end;
  $("s-lr-rate").value = String(settings.limit_rule_rate);
  $("s-sort").checked = !!settings.sort_folders; $("s-meta").checked = !!settings.embed_meta;
  $("s-subs").value = settings.subs_lang || ""; $("s-subs-embed").checked = !!settings.subs_embed;
  $("s-proxy-url").value = settings.proxy_url || ""; $("s-proxy-url").hidden = settings.proxy_mode !== "custom";
  $("s-ytdlp-h").textContent = t("s.ytdlp.h", { v: settings.ytdlp || "?" });
  toolCell("t-ffmpeg", "ffmpeg", settings.tools.ffmpeg);
  toolCell("t-deno", "deno", settings.tools.js);
}
function toolCell(cell, tool, found) {
  const el = $(cell);
  if (found) { el.innerHTML = `<span class="ok-chip">${svg("check")}${t("installed")}</span>`; return; }
  el.innerHTML = `<button class="btn">${t("install")}</button>`;
  el.firstChild.addEventListener("click", async () => {
    el.innerHTML = `<button class="btn" disabled><span class="spin"></span>${t("installing")}</button>`;
    const [ok, msg] = await API.install_tool(tool);
    if (ok) toolCell(cell, tool, true);
    else { toast(t("install.err", { tool, msg }), "err"); toolCell(cell, tool, false); }
  });
}
async function setSetting(k, v) {
  settings[k] = v;
  await API.set_setting(k, v);
  if (k === "theme") applyTheme(v);
  if (k === "speed_limit") { $("limit-quick").value = String(v); $("s-limit").value = String(v); }
  if (k === "download_dir") { $("dir").textContent = v; $("s-dir").textContent = v; }
}

function bindSheets() {
  document.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", closeSheets));
  document.querySelectorAll(".scrim").forEach((s) => s.addEventListener("mousedown", (e) => { if (e.target === s) closeSheets(); }));
  $("open-settings").addEventListener("click", () => openSheet("settings"));
  $("ext-card").addEventListener("click", () => openSheet("browser"));
  document.querySelectorAll("#set-nav button").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));
  $("s-par").innerHTML = [1, 2, 3, 4, 5, 6, 8, 10].map((n) => `<option>${n}</option>`).join("");
  $("s-conn").innerHTML = [1, 2, 4, 8, 12, 16].map((n) => `<option>${n}</option>`).join("");
  $("s-par").addEventListener("change", (e) => setSetting("max_parallel", +e.target.value));
  $("s-conn").addEventListener("change", (e) => setSetting("connections", +e.target.value));
  $("s-autostart").addEventListener("change", (e) => setSetting("autostart", e.target.checked));
  $("s-tray").addEventListener("change", (e) => setSetting("close_to_tray", e.target.checked));
  $("s-notif").addEventListener("change", (e) => setSetting("notifications", e.target.checked));
  $("s-clip").addEventListener("change", (e) => setSetting("clipboard", e.target.checked));
  $("s-limit").addEventListener("change", (e) => setSetting("speed_limit", +e.target.value));
  const bindSeg = (id, key, after) => document.querySelectorAll(`#${id} button`).forEach((b) => b.addEventListener("click", () => {
    setSeg(id, b.dataset.v); setSetting(key, b.dataset.v); if (after) after(b.dataset.v); }));
  bindSeg("s-queue", "default_queue", (v) => { $("queue").value = v; });
  bindSeg("s-proxy", "proxy_mode", (v) => { $("s-proxy-url").hidden = v !== "custom"; if (v === "custom") $("s-proxy-url").focus(); });
  const on = (id, key, f = (e) => e.target.checked) => $(id).addEventListener("change", (e) => setSetting(key, f(e)));
  on("s-sched", "schedule_on"); on("s-sched-a", "schedule_start", (e) => e.target.value); on("s-sched-b", "schedule_end", (e) => e.target.value);
  on("s-whendone", "when_done", (e) => e.target.value);
  on("s-lr", "limit_rule_on"); on("s-lr-a", "limit_rule_start", (e) => e.target.value); on("s-lr-b", "limit_rule_end", (e) => e.target.value);
  on("s-lr-rate", "limit_rule_rate", (e) => +e.target.value);
  on("s-sort", "sort_folders"); on("s-meta", "embed_meta"); on("s-subs", "subs_lang", (e) => e.target.value);
  on("s-subs-embed", "subs_embed"); on("s-proxy-url", "proxy_url", (e) => e.target.value.trim());
  on("s-ask", "ask_browser"); on("s-app-auto", "app_auto_update");
  bindExtras2();
  $("limit-quick").addEventListener("change", (e) => setSetting("speed_limit", +e.target.value));
  document.querySelectorAll("#s-lang button").forEach((b) => b.addEventListener("click", async () => {
    settings.language = b.dataset.v;
    LANG = await API.set_setting("language", b.dataset.v) || b.dataset.v;
    applyI18n();
  }));
  $("s-ytdlp-check").addEventListener("click", async () => {
    const cell = $("t-ytdlp"), btn = $("s-ytdlp-check");
    btn.disabled = true;
    btn.innerHTML = `<span class="spin"></span>${t("s.ytdlp.checking")}`;
    const r = await API.update_ytdlp();
    const msg = r.status === "updated" ? t("s.ytdlp.updated", { v: r.version })
      : r.status === "error" ? t("s.ytdlp.err", { e: r.msg }) : t("s.ytdlp.uptodate");
    btn.innerHTML = `${svg(r.status === "error" ? "failed" : "check")}<span>${esc(msg)}</span>`;
    if (r.status === "error") { btn.disabled = false; toast(msg, "err"); }
    $("s-ytdlp-h").textContent = t("s.ytdlp.h", { v: r.version });
    void cell;
  });
  document.querySelectorAll("#s-theme button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("#s-theme button").forEach((x) => x.classList.toggle("on", x === b));
    setSetting("theme", b.dataset.v);
  }));
  const pick = async () => { const d = await API.pick_folder(); if (d) setSetting("download_dir", d); };
  $("s-pick").addEventListener("click", pick);
  $("pick-dir").addEventListener("click", pick);
  document.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", () => {
    API.copy($(b.dataset.copy).textContent); toast(t("toast.copied"), "ok");
  }));
  document.querySelectorAll("[data-open]").forEach((b) => b.addEventListener("click", () => API.open_path($(b.dataset.open).textContent)));
  document.querySelectorAll("[data-browser]").forEach((b) => b.addEventListener("click", () => API.open_browser(b.dataset.browser)));
}

/* ---------------- composer, toolbar, keyboard, drag & drop ---------------- */
function bindMain() {
  $("add").addEventListener("click", () => addUrl());
  $("paste").addEventListener("click", async (e) => {
    e.preventDefault();
    const text = API.paste ? await API.paste() : "";
    if (text) { $("url").value = text; $("url").focus(); $("url").dispatchEvent(new Event("input")); }
    else toast(t("paste.empty"), "info");
  });
  $("url").addEventListener("keydown", (e) => { if (e.key === "Enter") addUrl(); });
  // "Download whole playlist" only means something for a playlist link: show it only then
  const listToggle = $("playlist").closest("label");
  const showListToggle = () => {
    const u = $("url").value.trim();
    listToggle.hidden = !/^https?:\/\/\S*([?&]list=|\/playlist\b)/i.test(u);
  };
  showListToggle();
  $("url").addEventListener("input", showListToggle);
  // a video link pasted with "Choose quality" selected: start reading it before Download is pressed
  let pre = 0;
  $("url").addEventListener("input", () => {
    clearTimeout(pre);
    pre = setTimeout(() => {
      const u = $("url").value.trim();
      if ($("quality").value === "__choose" && /^https?:\/\/\S+$/i.test(u) && API.prefetch) API.prefetch(u);
    }, 400);
  });
  $("quality").addEventListener("change", (e) => API.set_setting("quality", e.target.value));
  $("search").addEventListener("input", (e) => { query = e.target.value.trim().toLowerCase(); render(); });
  $("resume-all").addEventListener("click", () => API.bulk(null, "resume"));
  $("pause-all").addEventListener("click", () => API.bulk(null, "pause"));
  $("clear-done").addEventListener("click", () => API.bulk(null, "clear"));
  // "Delete" = from the disk too; removing from the list only is the ✕ on each row
  $("delete-many").addEventListener("click", () => openDelete([...selected], true));
  bindDelete(); bindNewDialogs();
  document.addEventListener("mousedown", (e) => { if (!e.target.closest("#menu")) hideMenu(); });
  window.addEventListener("blur", hideMenu);
  document.addEventListener("keydown", (e) => {
    const typing = /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName);
    if (e.key === "Escape") { hideMenu(); closeSheets(); }
    else if (mod(e) && e.key.toLowerCase() === "f") { e.preventDefault(); $("search").focus(); $("search").select(); }
    else if (mod(e) && e.key.toLowerCase() === "l") { e.preventDefault(); $("url").focus(); }
    else if (!typing && mod(e) && e.key.toLowerCase() === "a") {
      e.preventDefault(); selected = new Set(tasks.filter(matches).map((t) => t.id)); rows.forEach((r) => (r.sig = "")); render();
    } else if (!typing && e.key === "Delete" && selected.size && !document.querySelector(".scrim.open")) {
      openDelete([...selected], true);
    }
    else if (!typing && mod(e) && e.key.toLowerCase() === "v") {
      navigator.clipboard.readText().then((t) => { if (/^https?:\/\//i.test(t.trim())) { $("url").value = t.trim(); $("url").focus(); } }).catch(() => {});
    }
  });
  const comp = $("composer");
  ["dragenter", "dragover"].forEach((ev) => document.addEventListener(ev, (e) => { e.preventDefault(); if (!dragIds) comp.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((ev) => document.addEventListener(ev, (e) => { e.preventDefault(); if (ev === "drop" || !e.relatedTarget) comp.classList.remove("drag"); }));
  document.addEventListener("drop", (e) => {
    if (dragIds) return;
    const url = (e.dataTransfer.getData("text/uri-list") || e.dataTransfer.getData("text/plain") || "").split("\n")[0].trim();
    if (/^https?:\/\//i.test(url)) addUrl(url);
  });
  document.addEventListener("contextmenu", (e) => { if (!e.target.closest("input, .row")) e.preventDefault(); });
}

/* ---------------- start ---------------- */
async function start(api) {
  API = api;
  hydrate();
  bindList(); bindSheets(); bindMain();
  const [b, strings] = await Promise.all([API.boot(),           // app info + settings + first list
                                          fetch("i18n.json").then((r) => r.json()).catch(() => ({ en: {} }))]);
  boot = b; STR = strings; LANG = boot.lang || "en";
  document.documentElement.dataset.platform = boot.platform || "win";
  $("p-chromium").textContent = boot.chromium;
  $("p-firefox").textContent = boot.firefox;
  settings = boot.settings;
  applyI18n();
  applyTheme(settings.theme);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => applyTheme(settings.theme));
  $("quality").value = settings.quality;
  $("queue").value = settings.default_queue || "main";
  $("dir").textContent = settings.download_dir;
  const st = boot.state;
  tasks = st.tasks.slice(); byId = new Map(tasks.map((t) => [t.id, t]));
  render(); updateChrome(st);
  rows.forEach((r) => r.el.classList.remove("enter"));
  // Show the window as soon as everything above is laid out. Don't wait on a timer or a
  // frame here: the window is still hidden, and hidden pages get their timers slowed down
  // (a 60 ms timeout took ~600 ms) and paint no frames.
  $("app").classList.add("ready");
  void document.body.offsetHeight;   // force layout now
  API.window_ready();
  if (boot.open) openSheet(boot.open);
  else if (boot.welcome) openWelcome();
  pollTimer = setTimeout(poll, 500);
}

if (window.pywebview && window.pywebview.api) start(window.pywebview.api);
else {
  let started = false;
  window.addEventListener("pywebviewready", () => { if (!started) { started = true; start(window.pywebview.api); } });
  setTimeout(() => { if (!started && !window.pywebview) { started = true; start(demoApi()); } }, 400);
}
