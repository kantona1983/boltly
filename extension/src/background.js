// Boltly browser integration (Chrome, Edge, Firefox).
const API = "http://127.0.0.1:47321";
const B = globalThis.browser ?? globalThis.chrome;

async function api(path, body, timeout = 1500) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    const res = await fetch(API + path, {
      method: body === undefined ? "GET" : "POST",
      headers: { "Content-Type": "application/json", "X-LiteDM": "1" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: ctl.signal,
    });
    return res.ok ? await res.json() : null;
  } catch (e) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

// Last known Boltly state, so downloads can be cancelled instantly (before a fast download
// finishes). null = unknown (e.g. the service worker was just restarted).
let alive = null;
const isAlive = async () => (alive = (await api("/ping")) !== null);

let catchDownloads = null;
B.storage.onChanged.addListener((ch) => { if (ch.catchDownloads) catchDownloads = ch.catchDownloads.newValue; });

async function getSettings() {
  const s = await B.storage.local.get({ catchDownloads: true, quality: "Best" });
  return s;
}

function notify(title, message) {
  try {
    B.notifications.create({
      type: "basic",
      iconUrl: B.runtime.getURL("icons/icon128.png"),
      title,
      message,
    });
  } catch (e) { /* notifications are optional */ }
}

async function cookieHeader(url) {
  try {
    const cookies = await B.cookies.getAll({ url });
    return cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  } catch (e) {
    return "";
  }
}

async function sendFile(url, { referrer = "", filename = "" } = {}) {
  const ok = await api("/add", {
    url,
    kind: "file",
    referrer,
    filename,
    cookies: await cookieHeader(url),
    user_agent: navigator.userAgent,
  });
  if (!ok) alive = false;
  return !!ok;
}

// Videos on other sites (LinkedIn, Facebook, Vimeo...) often only play when you're signed in:
// hand Boltly this site's cookies (only this site's) and the browser's name, so yt-dlp sees the
// page the way you do. Boltly keeps them on this computer and drops them when the download ends.
async function siteAuth(url) {
  if (isYouTube(url)) return {};
  return { cookies: await cookieHeader(url), user_agent: navigator.userAgent, referrer: url };
}

async function sendVideo(url, quality, playlist = false, title = "") {
  if (!quality) quality = (await getSettings()).quality;
  const ok = await api("/add", { url, kind: "video", quality, playlist, title, ...(await siteAuth(url)) });
  if (!ok) notify("Boltly is not running", "Open Boltly and try again.");
  return !!ok;
}

// Open Boltly's "Choose quality" card for the video on this page (sizes, MP4/WebM/MP3, subtitles).
// src/poster/title: the file the page plays, for when yt-dlp can't read the post.
async function chooseVideo(url, extra = {}, tabId = -1) {
  await streamsLoaded;
  const more = { poster: extra.poster || "", page_title: extra.title || "",
                 streams: tabId >= 0 ? streamsFor(tabId, Array.isArray(extra.ids) ? extra.ids : []) : [] };
  if (extra.src) {
    more.src = extra.src;
    more.src_cookies = await cookieHeader(extra.src);
  }
  const ok = !!(await api("/add", { url, kind: "video", choose: true, ...(await siteAuth(url)), ...more }));
  if (!ok) notify("Boltly is not running", "Open Boltly and try again.");
  return ok;
}

const isYouTube = (url) => /^https?:\/\/([a-z0-9-]+\.)?(youtube\.com|youtu\.be)\//i.test(url || "");
const hasList = (url) => { try { return new URL(url).searchParams.has("list"); } catch { return false; } };

// ---------- catch browser downloads ----------
const skipOnce = new Set();

B.downloads?.onCreated.addListener(async (item) => {
  const url = item.finalUrl || item.url;
  if (!/^https?:/i.test(url) || skipOnce.has(url)) { skipOnce.delete(url); return; }
  if (item.state && item.state !== "in_progress") return;
  if (catchDownloads === null) catchDownloads = (await getSettings()).catchDownloads;
  if (!catchDownloads) return;
  if (alive !== true && !(await isAlive())) return;  // Boltly closed -> browser keeps it
  try {
    await B.downloads.cancel(item.id);
  } catch (e) { return; }                   // already finished -> leave it to the browser
  B.downloads.erase({ id: item.id }).catch(() => {});
  const filename = (item.filename || "").split(/[\\/]/).pop();
  const sent = await sendFile(url, { referrer: item.referrer || "", filename });
  if (!sent) {                               // fall back to the browser
    skipOnce.add(url);
    B.downloads.download({ url });
  }
});

// ---------- video streams each tab plays ----------
// Many sites (LinkedIn, news sites, course sites...) play video as a stream (HLS .m3u8 / DASH
// .mpd) through a blob: player, and some hide the post link. Remember the stream addresses a
// tab loads (only those, nothing else) so the Download button can hand them to Boltly.
const streams = new Map();   // tab id -> [{ url, kind, at }]
const SEG = /\.(ts|m4s|aac|vtt)(\?|$)|[/_-](seg|segment|chunk|frag|fragment)[-_]?\d+/i;
function noteStream(d) {
  if (d.tabId < 0 || !/^https?:/.test(d.url)) return;
  const ct = ((d.responseHeaders || []).find((h) => h.name.toLowerCase() === "content-type") || {}).value || "";
  const path = new URL(d.url).pathname;
  // never documents, pictures or subtitles (LinkedIn's slide documents are "...document-manifest")
  if (/\/(document|image|images)\/|\.(pdf|jpe?g|png|webp|gif|vtt|srt)$/i.test(path) || /^(image|text\/vtt)/i.test(ct)) return;
  const av = /^(video|audio)\//i.test(ct);
  let kind = "";
  if (/mpegurl/i.test(ct) || /\.m3u8$/i.test(path)) kind = "hls";
  else if (/dash\+xml/i.test(ct) || /\.mpd$/i.test(path)) kind = "dash";
  // lists without the usual ending (LinkedIn: /playlist/vid/dash/<id>/...): yt-dlp checks them
  else if (!av && /\/(dash|hls)\/|manifest|master\b/i.test(path) && d.type !== "media") kind = "dash";
  else if (SEG.test(path) || /^video\/mp2t|^video\/iso\.segment/i.test(ct) || (av && d.type !== "media")) kind = "seg";
  else if (d.type === "media" && /^video\//i.test(ct)) kind = "file";
  if (!kind) return;
  const list = streams.get(d.tabId) || [];
  const old = list.find((s) => s.url === d.url);
  if (old) old.at = Date.now(); else list.push({ url: d.url, kind, at: Date.now() });
  streams.set(d.tabId, list.slice(-60));
  saveStreams();
}
// The background worker can be stopped when idle: keep the list in session storage (memory only,
// gone when the browser closes) and read it back when it starts again.
let saveTimer = 0;
function saveStreams() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    try { B.storage.session?.set({ streams: [...streams.entries()] }); } catch (e) { /* no session storage */ }
  }, 400);
}
const streamsLoaded = (async () => {
  try {
    const r = await B.storage.session?.get("streams");
    for (const [id, list] of (r && r.streams) || []) if (!streams.has(id)) streams.set(id, list);
  } catch (e) { /* older browser */ }
})();
try {
  B.webRequest.onHeadersReceived.addListener(noteStream, { urls: ["<all_urls>"], types: ["xmlhttprequest", "media", "other"] },
                                             ["responseHeaders"]);
} catch (e) { /* no webRequest (Safari): only yt-dlp's own page reading */ }
B.tabs.onRemoved.addListener((id) => { streams.delete(id); saveStreams(); });

// The streams most likely to be the video you clicked: the lists that share the most parts of
// their address with the piece of video fetched last (the one playing: a feed preloads many
// lists, but only the playing video keeps fetching pieces), then the newest.
// ids: from the clicked video's cover picture. When given, only streams named after the same id
// count (a feed holds many videos; sending another one's stream downloads the wrong thing).
function streamsFor(tabId, ids = []) {
  const now = Date.now();
  const list = (streams.get(tabId) || []).filter((s) => now - s.at < 10 * 60 * 1000);
  const lists = list.filter((s) => s.kind !== "seg");
  const seg = list.filter((s) => s.kind === "seg").sort((a, b) => b.at - a.at)[0];
  const parts = (u) => { try { const x = new URL(u); return new Set([x.host, ...x.pathname.split("/").filter((p) => p.length > 3)]); } catch { return new Set(); } };
  const own = new Set(ids);
  const byId = (s) => [...parts(s.url)].some((p) => own.has(p));
  if (own.size && lists.some(byId)) return lists.filter(byId).sort((a, b) => b.at - a.at).slice(0, 4).map((s) => s.url);
  if (own.size && list.some(byId)) return [];      // its pieces are here but not its list: the page has to be reloaded
  const segParts = seg ? parts(seg.url) : new Set();
  const score = (s) => [...parts(s.url)].filter((p) => segParts.has(p)).length;
  lists.sort((a, b) => score(b) - score(a) || b.at - a.at);
  return lists.slice(0, 4).map((s) => s.url);
}

// ---------- context menus ----------
function buildMenus() {
  Promise.resolve(B.contextMenus.removeAll()).then(() => {
    B.contextMenus.create({ id: "ldm-link", title: "Download with Boltly", contexts: ["link"] });
    B.contextMenus.create({ id: "ldm-media", title: "Download media with Boltly",
                            contexts: ["video", "audio", "image"] });
    B.contextMenus.create({ id: "ldm-page-video", title: "Download video on this page with Boltly",
                            contexts: ["page"] });
    B.contextMenus.create({ id: "ldm-links", title: "Download links on this page with Boltly…",
                            contexts: ["page"] });
  });
}
B.runtime.onInstalled.addListener(buildMenus);
B.runtime.onStartup?.addListener(buildMenus);

B.contextMenus.onClicked.addListener(async (info, tab) => {
  const ref = tab?.url || "";
  if (info.menuItemId === "ldm-link") {
    const url = info.linkUrl;
    if (isYouTube(url)) await sendVideo(url, null, hasList(url));
    else await sendFile(url, { referrer: ref });
  } else if (info.menuItemId === "ldm-media") {
    const url = info.srcUrl;
    if (url && /^https?:/.test(url)) await sendFile(url, { referrer: ref });   // a real file (.mp4 ...)
    else await chooseVideo(ref, { title: tab?.title }, tab?.id ?? -1);   // blob: stream: the page / its streams
  } else if (info.menuItemId === "ldm-links") {
    await openLinks(tab);
  } else if (info.menuItemId === "ldm-page-video") {
    if (isYouTube(ref) && hasList(ref)) await sendVideo(ref, null, true, tab?.title || "");
    else await chooseVideo(ref, { title: tab?.title }, tab?.id ?? -1);
  }
});

// ---------- "download links on this page" ----------
const pageLinks = new Map();   // tab id -> { page, title, links }

// runs inside the page: every link, plus images / video / audio sources
function collectLinks() {
  const out = new Map();
  const add = (u, text) => {
    try {
      const url = new URL(u, location.href);
      if (!/^https?:$/.test(url.protocol)) return;
      url.hash = "";
      const k = url.href;
      if (!out.has(k)) out.set(k, { url: k, text: (text || "").trim().replace(/\s+/g, " ").slice(0, 160) });
    } catch (e) { /* bad link */ }
  };
  document.querySelectorAll("a[href]").forEach((a) => add(a.getAttribute("href"), a.textContent || a.title));
  document.querySelectorAll("img[src]").forEach((i) => add(i.currentSrc || i.src, i.alt));
  document.querySelectorAll("video[src], audio[src], source[src]").forEach((v) => add(v.src, ""));
  return [...out.values()].slice(0, 3000);
}

async function openLinks(tab) {
  if (typeof tab === "number") tab = await B.tabs.get(tab);
  if (!tab || !/^https?:/.test(tab.url || "")) return false;
  try {
    const [res] = await B.scripting.executeScript({ target: { tabId: tab.id }, func: collectLinks });
    pageLinks.set(tab.id, { page: tab.url, title: tab.title || "", links: (res && res.result) || [] });
  } catch (e) {
    return false;
  }
  await B.tabs.create({ url: B.runtime.getURL(`links.html?tab=${tab.id}`), index: tab.index + 1 });
  return true;
}

async function sendLinks(items, referrer, queue) {
  const cookies = {};
  for (const host of new Set(items.map((x) => { try { return new URL(x.url).host; } catch { return ""; } }))) {
    if (host) cookies[host] = await cookieHeader(`https://${host}/`);
  }
  const r = await api("/add_batch", { items, referrer, queue, cookies, user_agent: navigator.userAgent }, 5000);
  return r ? { ok: true, n: r.n } : { ok: false };
}

// ---------- messages from popup / YouTube button ----------
B.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    if (msg.type === "status") sendResponse({ alive: await isAlive() });
    else if (msg.type === "video") sendResponse({ ok: await sendVideo(msg.url, msg.quality, msg.playlist, msg.title) });
    else if (msg.type === "choose") sendResponse({ ok: await chooseVideo(msg.url, msg, sender.tab ? sender.tab.id : -1) });
    else if (msg.type === "prefetch") {             // start reading the video before the click
      await api("/prefetch", { url: msg.url, ...(await siteAuth(msg.url)) }, 2000);
      sendResponse({ ok: true });
    }
    else if (msg.type === "show") sendResponse({ ok: !!(await api("/show", {})) });
    else if (msg.type === "openLinks") sendResponse({ ok: await openLinks(msg.tab) });
    else if (msg.type === "getLinks") sendResponse(pageLinks.get(msg.tab) || null);
    else if (msg.type === "sendLinks") sendResponse(await sendLinks(msg.items, msg.referrer, msg.queue));
  })();
  return true; // async response
});

// ---------- keep Boltly's "Browser connected" indicator fresh ----------
B.alarms.create("ldm-ping", { periodInMinutes: 1 });
B.alarms.onAlarm.addListener((a) => { if (a.name === "ldm-ping") isAlive(); });
isAlive();
