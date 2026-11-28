const B = globalThis.browser ?? globalThis.chrome;
const $ = (id) => document.getElementById(id);
const GROUPS = {
  archive: ["Archives", "zip rar 7z tar gz bz2 xz iso cab"],
  document: ["Documents", "pdf doc docx xls xlsx ppt pptx txt epub csv rtf odt"],
  video: ["Videos", "mp4 mkv webm avi mov wmv flv m4v ts 3gp"],
  music: ["Music", "mp3 m4a aac wav flac ogg opus wma"],
  image: ["Images", "jpg jpeg png gif webp bmp svg heic"],
  program: ["Programs", "exe msi msix apk dmg deb rpm appx"],
  other: ["Pages & other", ""],
};
const EXT2G = {};
for (const [g, [, exts]] of Object.entries(GROUPS)) for (const e of exts.split(" ").filter(Boolean)) EXT2G[e] = g;
let data = null, items = [], picked = new Set(), groups = new Set();

const ext = (u) => { try { const m = new URL(u).pathname.match(/\.([a-z0-9]{1,5})$/i); return m ? m[1].toLowerCase() : ""; } catch { return ""; } };
const group = (u) => EXT2G[ext(u)] || "other";
const fname = (u) => { try { return decodeURIComponent(new URL(u).pathname.split("/").pop()) || new URL(u).host; } catch { return u; } };
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function visible() {
  const q = $("q").value.trim().toLowerCase();
  return items.filter((x) => groups.has(x.group) && (!q || x.url.toLowerCase().includes(q) || x.text.toLowerCase().includes(q)));
}

function render() {
  const counts = {};
  items.forEach((x) => { counts[x.group] = (counts[x.group] || 0) + 1; });
  $("chips").innerHTML = Object.entries(GROUPS).filter(([g]) => counts[g])
    .map(([g, [name]]) => `<button class="chip${groups.has(g) ? " on" : ""}" data-g="${g}">${name}<b>${counts[g]}</b></button>`).join("");
  const vis = visible();
  $("list").innerHTML = vis.map((x) => `<label class="it" data-u="${esc(x.url)}"><input type="checkbox"${picked.has(x.url) ? " checked" : ""}>
    <span class="ext">${esc(ext(x.url) || "link")}</span>
    <span><div class="t">${esc(x.text || fname(x.url))}</div><div class="u">${esc(x.url)}</div></span></label>`).join("")
    || `<div class="msg">No links of these types on the page.</div>`;
  const on = vis.filter((x) => picked.has(x.url)).length;
  $("all").checked = vis.length > 0 && on === vis.length;
  $("all").indeterminate = on > 0 && on < vis.length;
  const n = items.filter((x) => picked.has(x.url) && groups.has(x.group)).length;
  $("count").textContent = `${n} selected of ${vis.length}`;
  $("send").disabled = !n;
  $("send").textContent = n ? `Send ${n} to Boltly` : "Send to Boltly";
}

(async () => {
  const tab = +new URLSearchParams(location.search).get("tab");
  data = await B.runtime.sendMessage({ type: "getLinks", tab }).catch(() => null);
  if (!data) { $("msg").textContent = "Open this from the Boltly button on a page."; return; }
  $("page").textContent = data.title ? `${data.title} — ${data.page}` : data.page;
  items = data.links.map((x) => ({ ...x, group: group(x.url) }));
  // start with real files ticked and visible, pages hidden
  Object.keys(GROUPS).forEach((g) => { if (g !== "other") groups.add(g); });
  if (!items.some((x) => x.group !== "other")) groups.add("other");
  items.forEach((x) => { if (x.group !== "other") picked.add(x.url); });
  render();
  $("chips").addEventListener("click", (e) => {
    const c = e.target.closest("[data-g]"); if (!c) return;
    groups.has(c.dataset.g) ? groups.delete(c.dataset.g) : groups.add(c.dataset.g); render();
  });
  $("q").addEventListener("input", render);
  $("list").addEventListener("change", (e) => {
    const row = e.target.closest(".it"); if (!row) return;
    e.target.checked ? picked.add(row.dataset.u) : picked.delete(row.dataset.u); render();
  });
  $("all").addEventListener("change", (e) => { visible().forEach((x) => (e.target.checked ? picked.add(x.url) : picked.delete(x.url))); render(); });
  $("send").addEventListener("click", async () => {
    const sel = items.filter((x) => picked.has(x.url) && groups.has(x.group)).map((x) => ({ url: x.url, filename: x.group === "other" ? "" : fname(x.url) }));
    $("send").disabled = true;
    const r = await B.runtime.sendMessage({ type: "sendLinks", items: sel, referrer: data.page, queue: $("queue").value }).catch(() => null);
    $("msg").className = "msg " + (r && r.ok ? "ok" : "err");
    $("msg").textContent = r && r.ok ? `Sent ${r.n} links to Boltly ✓` : "Boltly is not running.";
    $("send").disabled = false;
  });
})();
