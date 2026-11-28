"use strict";
// The small "download this file?" window (opened by Boltly for downloads from the browser).
const $ = (id) => document.getElementById(id);
const ICONS = {
  bolt: '<path fill="currentColor" stroke="none" d="M14.4 1.7 6 13.4h5L9 22.3l9.4-12.2h-5.3l3.4-8.4z"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  video: '<rect x="2" y="6" width="14" height="12" rx="2"/><path d="m22 8-6 4 6 4V8Z"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  document: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M16 13H8"/><path d="M16 17H8"/>',
  archive: '<rect width="20" height="5" x="2" y="3" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
  program: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 8h20"/><path d="M6 4v4"/><path d="M10 4v4"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  other: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
};
const COLOR = { video: "#8b5cf6", music: "#ec4899", document: "#3b82f6", archive: "#f59e0b", program: "#14b8a6", image: "#22c55e", other: "#64748b" };
let STR = { en: {} }, LANG = "en", cur = null, folder = "";
const t = (k, p = {}) => { let s = (STR[LANG] || {})[k] || STR.en[k] || k; for (const x in p) s = s.split("{" + x + "}").join(p[x]); return s; };
const svg = (n) => `<svg class="i" viewBox="0 0 24 24">${ICONS[n] || ""}</svg>`;
function fmtSize(n) {
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  const s = (i === 0 ? n.toFixed(0) : n.toFixed(n < 10 ? 2 : 1)) + " " + u[i];
  return LANG === "ar" ? "⁦" + s + "⁩" : s;
}

function apply() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("svg[data-i]").forEach((el) => { el.setAttribute("viewBox", "0 0 24 24"); el.innerHTML = ICONS[el.dataset.i]; el.removeAttribute("data-i"); });
}

function show(a) {
  const first = !cur || cur.token !== a.token;
  cur = a;
  if (first) {
    $("a-name").value = a.name; folder = a.folder;
    setTimeout(() => { const n = $("a-name"); n.focus(); const dot = n.value.lastIndexOf("."); n.setSelectionRange(0, dot > 0 ? dot : n.value.length); }, 30);
  }
  const cat = a.cat || "other";
  $("a-tile").innerHTML = svg(cat);
  $("a-tile").style.background = `color-mix(in srgb, ${COLOR[cat]} 17%, var(--panel-2))`;
  $("a-tile").style.color = COLOR[cat];
  $("a-site").textContent = a.url;
  $("a-size").innerHTML = a.probing ? '<span class="spin"></span>' : (a.size ? fmtSize(a.size) : t("v.nosize"));
  $("a-err").textContent = a.error ? t("ask.err") : "";
  $("a-folder").textContent = folder;
  $("a-more").textContent = a.left ? t("ask.more", { n: a.left }) : "";
}

async function answer(action) {
  if (!cur) return;
  const next = await api().ask_answer(cur.token, action, $("a-name").value.trim(), folder);
  if (next) show(next); else cur = null;
}
const api = () => window.pywebview.api;

async function poll() {
  if (cur && cur.probing) {
    const a = await api().ask_next();
    if (a && a.token === cur.token) show(a);
  }
  setTimeout(poll, 400);
}

async function start() {
  STR = await fetch("i18n.json").then((r) => r.json()).catch(() => ({ en: {} }));
  const a = await api().ask_next();
  if (!a) return;
  LANG = a.lang || "en";
  document.documentElement.dataset.theme = a.theme || "dark";
  apply();
  show(a);
  $("ask").classList.add("ready");
  $("a-start").addEventListener("click", () => answer("start"));
  $("a-later").addEventListener("click", () => answer("later"));
  $("a-cancel").addEventListener("click", () => answer("cancel"));
  $("a-never").addEventListener("click", () => answer("never"));
  $("a-pick").addEventListener("click", async () => { const d = await api().ask_pick_folder(folder); if (d) { folder = d; $("a-folder").textContent = d; } });
  document.addEventListener("keydown", (e) => { if (e.key === "Enter") answer("start"); if (e.key === "Escape") answer("cancel"); });
  poll();
}
if (window.pywebview && window.pywebview.api) start();
else window.addEventListener("pywebviewready", start);
