"use strict";
// The small "Choose quality" window. Boltly opens it for the Download button on a video in the
// browser, on top of the browser, so the main window doesn't have to come up. It shows the
// sizes of each quality, MP4 / WebM / MP3 / M4A and subtitles, then closes after Download.
const $ = (id) => document.getElementById(id);
window.__errs = [];
addEventListener("error", (e) => window.__errs.push(String(e.message)));
addEventListener("unhandledrejection", (e) => window.__errs.push(String(e.reason && (e.reason.message || e.reason))));
const ICONS = {
  bolt: '<path fill="currentColor" stroke="none" d="M14.4 1.7 6 13.4h5L9 22.3l9.4-12.2h-5.3l3.4-8.4z"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  chev: '<path d="m6 9 6 6 6-6"/>',
  done: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
};
let STR = { en: {} }, LANG = "en", cur = null, info = null, sel = { type: "mp4", q: "" };
const api = () => window.pywebview.api;
const t = (k, p = {}) => { let s = (STR[LANG] || {})[k] || STR.en[k] || k; for (const x in p) s = s.split("{" + x + "}").join(p[x]); return s; };
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const iso = (s) => (LANG === "ar" ? "⁦" + s + "⁩" : s);
function fmtSizeRaw(n) {
  if (!n) return "0 B";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return (i === 0 ? n.toFixed(0) : n.toFixed(n < 10 ? 2 : 1)) + " " + u[i];
}
const fmtDur = (s) => { s = Math.round(s || 0); const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };

function apply() {
  document.documentElement.lang = LANG;
  document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
  document.querySelectorAll("svg[data-i]").forEach((el) => { el.setAttribute("viewBox", "0 0 24 24"); el.innerHTML = ICONS[el.dataset.i]; el.removeAttribute("data-i"); });
}

function head(title, thumb, meta) {
  if (!title && !thumb) return "";
  return `<div class="v-head">${thumb ? `<img src="${esc(thumb)}" alt="" onerror="this.remove()">` : ""}
    <div><div class="v-name">${esc(title || "")}</div>${meta ? `<div class="v-meta">${esc(meta)}</div>` : ""}</div></div>`;
}

async function load(c) {
  cur = c; info = null;
  schedNote();
  $("c-site").textContent = c.site || "";
  $("v-note").textContent = "";
  $("v-go").disabled = true;
  $("v-body").innerHTML = `${head(c.title, c.thumb)}<div class="v-loading"><span class="spin"></span>${t("v.loading")}</div>`;
  const r = await api().video_info(c.url);
  if (!cur || cur.url !== c.url) return;          // another video was asked for meanwhile
  if (!r || !r.ok) {
    const msg = r && r.code === "novideo" ? t("m.novideo") : r && r.code === "login" ? t("m.login")
      : r && r.code === "playfirst" ? t("m.playfirst") : t("v.err", { e: (r && r.msg) || "?" });
    $("v-body").innerHTML = `${head(c.title, c.thumb)}<div class="v-loading err">${esc(msg)}</div>`;
    return;
  }
  info = r;
  info.__for = c.url;
  const def = (r.options.mp4.find((o) => o.h <= 1080) || r.options.mp4[0] || r.options.webm[0]);
  sel = { type: r.options.mp4.length ? "mp4" : "webm", q: def ? def.q : "" };
  render();
}

function render() {
  const r = info;
  const types = r.direct ? [["mp4", "v.video"]] : [["mp4", "v.video"], ["webm", "v.video"], ["mp3", "v.audio"], ["m4a", "v.audio"]];
  const tabs = types.map(([k, g]) => `<button data-v="${k}" class="${sel.type === k ? "on" : ""}"><b>${t("v." + k)}</b><small>${t(g)} · ${t("v." + k + ".h")}</small></button>`).join("");
  const video = sel.type === "mp4" || sel.type === "webm";
  let rows;
  if (video) {
    rows = (r.options[sel.type] || []).map((o) => `<label class="v-opt${sel.q === o.q ? " on" : ""}" data-q="${o.q}">
      <span class="radio"></span><b>${o.q === "Best" ? t("q.Best") : o.q}</b><span class="v-tag">${o.h >= 2160 ? "4K" : o.h >= 1440 ? "2K" : o.h >= 720 ? "HD" : ""}</span>
      <span class="v-size">${o.size ? iso("≈ " + fmtSizeRaw(o.size)) : t("v.nosize")}</span></label>`).join("");
  } else {
    const sz = r.audio[sel.type];
    rows = `<label class="v-opt on"><span class="radio"></span><b>${t("v." + sel.type)}</b><span class="v-tag">${sel.type === "mp3" ? "192 kbps" : "AAC"}</span>
      <span class="v-size">${sz ? iso("≈ " + fmtSizeRaw(sz)) : t("v.nosize")}</span></label>`;
  }
  const subs = r.subs.map((x) => `<option value="${esc(x.code)}">${esc(x.name)}${x.auto ? " " + t("v.subs.auto") : ""}</option>`).join("");
  const meta = [r.channel, r.duration ? fmtDur(r.duration) : ""].filter(Boolean).join(" · ");
  $("v-body").innerHTML = `${head(r.title, r.thumb, meta)}
    <div class="v-tabs">${tabs}</div>
    <div class="v-list">${rows}</div>
    ${video && r.subs.length ? `<div class="v-subs"><b>${t("v.subs")}</b>
      <div class="select sm"><select id="v-subs"><option value="">${t("v.subs.none")}</option>${subs}</select><svg class="i" viewBox="0 0 24 24">${ICONS.chev}</svg></div>
      <label class="check small"><input type="checkbox" id="v-embed" checked><i></i><span>${t("v.subs.embed")}</span></label></div>` : ""}`;
  const want = cur.subs_lang;
  if (want && $("v-subs")) { const m = r.subs.find((x) => x.code === want || x.code.startsWith(want + "-")); if (m) $("v-subs").value = m.code; }
  $("v-note").textContent = r.direct ? t("v.direct") : r.ffmpeg ? "" : t("v.noffmpeg");
  $("v-go").disabled = video && !sel.q;
}

async function download() {
  if (!cur || !info || info.__for !== cur.url) return;      // still loading the new video
  const video = sel.type === "mp4" || sel.type === "webm";
  const quality = video ? sel.q : sel.type === "mp3" ? "Audio (MP3)" : "Audio (M4A)";
  const startAt = when === "at" ? nextAt(pickedTime()) : 0;
  $("v-go").disabled = true;
  await api().card_download(cur.url, quality, {
    container: sel.type, subs_lang: video && $("v-subs") ? $("v-subs").value : "",
    subs_embed: $("v-embed") ? $("v-embed").checked : true, queue: "main", start_at: startAt });
  const done = startAt ? t("card.added.at", { t: whenText(startAt) }) : t("card.added");
  $("v-body").innerHTML = `<div class="c-done"><svg class="i" viewBox="0 0 24 24">${ICONS.done}</svg>${esc(done)}</div>`;
  cur = null;
}

// "At a time": the next time the clock shows the hour and minute picked (today, else tomorrow)
let when = "now";
function nextAt(hhmm) {
  const [h, m] = (hhmm || "").split(":").map(Number);
  if (isNaN(h) || isNaN(m)) return 0;
  const d = new Date(); d.setHours(h, m, 0, 0);
  // a time still to come (or this very minute) is today; one already gone is tomorrow
  if (d.getTime() < Date.now() - 59000) d.setDate(d.getDate() + 1);
  return d.getTime() / 1000;
}
const hm = (ts) => new Date(ts * 1000).toLocaleTimeString(LANG === "ar" ? "ar-EG-u-nu-latn" : undefined, { hour: "2-digit", minute: "2-digit" });
function whenText(ts) {
  const d = new Date(ts * 1000), today = new Date();
  return t(d.toDateString() === today.toDateString() ? "card.at.today" : "card.at.tomorrow", { t: hm(ts) });
}
// The clock: hour 1–12, minute 00–59, AM / PM. pickedTime() gives "HH:MM" (0–23 h).
let ampm = "am";
function buildClock() {
  $("c-h").innerHTML = Array.from({ length: 12 }, (_, i) => `<option value="${i + 1}">${i + 1}</option>`).join("");
  $("c-m").innerHTML = Array.from({ length: 60 }, (_, i) => `<option value="${i}">${String(i).padStart(2, "0")}</option>`).join("");
  document.querySelectorAll("#c-ap button").forEach((b) => b.addEventListener("click", () => { setAmPm(b.dataset.v); schedNote(); }));
  $("c-h").addEventListener("change", schedNote);
  $("c-m").addEventListener("change", schedNote);
}
function setAmPm(v) {
  ampm = v;
  document.querySelectorAll("#c-ap button").forEach((b) => b.classList.toggle("on", b.dataset.v === v));
}
function setClock(h24, m) {                       // shows a 0–23 hour as 1–12 + AM/PM
  $("c-h").value = String(h24 % 12 === 0 ? 12 : h24 % 12);
  $("c-m").value = String(m);
  setAmPm(h24 < 12 ? "am" : "pm");
}
function pickedTime() {
  let h = +$("c-h").value % 12;                   // 12 AM = 0, 12 PM = 12
  if (ampm === "pm") h += 12;
  return String(h).padStart(2, "0") + ":" + String(+$("c-m").value).padStart(2, "0");
}
let clockSet = false;
function setWhen(v) {
  when = v;
  document.querySelectorAll("#c-when button").forEach((b) => b.classList.toggle("on", b.dataset.v === v));
  $("c-time").hidden = v !== "at";
  if (v === "at" && !clockSet) {                  // start at the next full hour
    clockSet = true;
    const d = new Date(Date.now() + 3600 * 1000);
    setClock(d.getHours(), 0);
  }
  schedNote();
}
function schedNote() {
  const el = $("c-sched");
  const ts = when === "at" ? nextAt(pickedTime()) : 0;
  el.textContent = ts ? t("card.at.note", { t: whenText(ts) }) : "";
}

// another Download click while this window is open: show that video instead (Python calls
// __next() at once; the timer is only a safety net)
let shown = "";
window.__next = async () => {
  try {
    const c = await api().card_next();
    if (c && c.token !== shown) { shown = c.token; load(c); }
  } catch (e) { /* closing */ }
};
async function watch() {
  await window.__next();
  setTimeout(watch, 1000);
}

async function start() {
  STR = await fetch("i18n.json").then((r) => r.json()).catch(() => ({ en: {} }));
  const c = await api().card_next();
  LANG = (c && c.lang) || "en";
  document.documentElement.dataset.theme = (c && c.theme) || "dark";
  apply();
  $("card").classList.add("ready");
  if (c) { shown = c.token; load(c); }
  $("v-body").addEventListener("click", (e) => {
    if (!info) return;
    const tab = e.target.closest(".v-tabs button");
    if (tab) {
      sel.type = tab.dataset.v;
      if (sel.type === "mp4" || sel.type === "webm") {
        const list = info.options[sel.type];
        if (!list.some((o) => o.q === sel.q)) sel.q = (list.find((o) => o.h <= 1080) || list[0] || {}).q || "";
      }
      render(); return;
    }
    const opt = e.target.closest(".v-opt[data-q]");
    if (opt) { sel.q = opt.dataset.q; render(); }
  });
  $("v-go").addEventListener("click", download);
  document.querySelectorAll("#c-when button").forEach((b) => b.addEventListener("click", () => setWhen(b.dataset.v)));
  buildClock();
  $("c-cancel").addEventListener("click", () => api().card_close());
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") api().card_close();
    if (e.key === "Enter" && !$("v-go").disabled) download();
  });
  setTimeout(watch, 400);
}
if (window.pywebview && window.pywebview.api) start();
else window.addEventListener("pywebviewready", start);
