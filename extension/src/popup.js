const B = globalThis.browser ?? globalThis.chrome;
const $ = (id) => document.getElementById(id);
const send = (msg) => B.runtime.sendMessage(msg).catch(() => null);

function flash(text) {
  $("msg").textContent = text;
  setTimeout(() => ($("msg").textContent = ""), 2500);
}

(async () => {
  const settings = await B.storage.local.get({ catchDownloads: true, quality: "Best" });
  $("catch").checked = settings.catchDownloads;
  $("quality").value = settings.quality;
  $("catch").addEventListener("change", () => B.storage.local.set({ catchDownloads: $("catch").checked }));
  $("quality").addEventListener("change", () => B.storage.local.set({ quality: $("quality").value }));

  const status = await send({ type: "status" });
  const alive = status && status.alive;
  $("status").className = "status " + (alive ? "on" : "off");
  $("status-text").textContent = alive ? "Connected" : "Boltly is not running";

  const [tab] = await B.tabs.query({ active: true, currentWindow: true });
  const url = tab?.url || "";
  if (/^https?:/.test(url)) {
    const yt = /^https?:\/\/([a-z0-9-]+\.)?(youtube\.com|youtu\.be)\//i.test(url);
    const list = yt && new URL(url).searchParams.has("list");
    const isPlaylistPage = yt && new URL(url).pathname === "/playlist";
    $("video").hidden = false;
    $("page-title").textContent = (tab.title || url).replace(/ - YouTube$/, "");
    $("dl-video").textContent = yt ? "Download video" : "Find video on page";
    if (isPlaylistPage) $("dl-video").disabled = true;
    $("dl-playlist").hidden = !list;
    const go = async (playlist) => {
      const r = await send({ type: "video", url, quality: $("quality").value, playlist,
                             title: playlist ? "" : $("page-title").textContent });
      flash(r && r.ok ? "Sent to Boltly ✓" : "Boltly is not running");
    };
    $("dl-video").addEventListener("click", () => go(false));
    $("dl-playlist").addEventListener("click", () => go(true));
  }
  $("links").addEventListener("click", async () => {
    const r = await send({ type: "openLinks", tab: tab && tab.id });
    if (r && r.ok) window.close(); else flash("This page can't be read");
  });
  if (!B.downloads) $("catch-sec").hidden = true;   // Safari: no download catching
  $("open").addEventListener("click", async () => {
    const r = await send({ type: "show" });
    if (!r || !r.ok) flash("Boltly is not running");
    else window.close();
  });
})();
