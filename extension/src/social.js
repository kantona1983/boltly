// "Download" button on videos on every site (YouTube has its own, youtube.js).
// It appears in the top corner of the video you point at and opens Boltly's "Choose quality"
// card for that video. On feeds (Facebook, Instagram, TikTok, X, LinkedIn...) it finds the
// link of the post the video belongs to: yt-dlp needs the post, not the feed page.
(() => {
  if (/(^|\.)youtube\.com$|(^|\.)youtu\.be$/.test(location.hostname)) return;
  const B = globalThis.browser ?? globalThis.chrome;
  const BOLT = '<svg viewBox="0 0 24 24"><path fill="#ffd60a" d="M14.4 1.7 6 13.4h5L9 22.3l9.4-12.2h-5.3l3.4-8.4z"/></svg>';
  // links that point at a single post with a video, on the big sites
  const POST = /\/(status\/\d+|p\/[\w-]+|reels?\/[\w-]+|video\/\d+|videos\/[\w.-]+|watch\/?\?v=\d+|share\/[rv]\/[\w-]+|posts\/[^/?#]+-\d+-\w{4}|feed\/update\/urn:li:activity:\d+)/i;
  let host, root, current = null, hideTimer = 0;

  // LinkedIn: each post in the feed carries its id (data-urn="urn:li:activity:123...")
  function linkedinPost(video) {
    if (!/(^|\.)linkedin\.com$/.test(location.hostname)) return "";
    const box = video.closest("[data-urn*='urn:li:activity:'], [data-id*='urn:li:activity:']");
    const urn = (box && (box.getAttribute("data-urn") || box.getAttribute("data-id"))) || "";
    const m = urn.match(/urn:li:activity:\d+/);
    return m ? `https://www.linkedin.com/feed/update/${m[0]}/` : "";
  }

  // The video's cover picture (poster, or an <img> next to it in the player)
  function coverOf(video) {
    let box = video;
    for (let i = 0; i < 6 && box; i++, box = box.parentElement) {
      const img = box.querySelector && box.querySelector("img");
      if (img && (img.currentSrc || img.src)) return img.currentSrc || img.src;
    }
    return "";
  }
  // Ids in the cover's address. Sites name the cover and the video's stream after the same id
  // (LinkedIn: /dms/image/v2/<id>/videocover... and /playlist/vid/<kind>/<id>/...), which tells
  // which of the streams a feed loaded belongs to this video.
  function videoIds(video) {
    const ids = new Set();
    for (const u of [video.poster, coverOf(video)]) {
      try {
        for (const p of new URL(u, location.href).pathname.split("/"))
          if (p.length >= 12 && /\d/.test(p) && /[A-Za-z]/.test(p) && !/\.(jpe?g|png|webp|gif)$/i.test(p)) ids.add(p);
      } catch { /* no picture */ }
    }
    return [...ids].slice(0, 6);
  }

  function postUrl(video) {
    const li = linkedinPost(video);
    if (li) return li;
    if (POST.test(location.pathname + location.search) && !/\/(home|explore|foryou|following)\b/.test(location.pathname)) {
      // a single post page (but on feeds the address bar shows the feed)
      const box = video.closest("article, [role='article'], [data-e2e*='item']");
      if (!box) return location.href;
    }
    let box = video;
    for (let i = 0; i < 25 && box; i++, box = box.parentElement) {
      for (const a of box.querySelectorAll ? box.querySelectorAll("a[href]") : []) {
        const href = a.getAttribute("href") || "";
        if (POST.test(href)) {
          try {
            const u = new URL(href, location.href);
            const v = u.searchParams.get("v");      // facebook.com/watch/?v=123 needs its ?v=
            if (/\/watch\/?$/.test(u.pathname) && v) return `${u.origin}${u.pathname}?v=${v}`;
            return (u.origin + u.pathname).replace(/\/(photo|analytics)\/.*$/, "");   // drop tracking bits
          } catch { /* ignore */ }
        }
      }
      if (box.matches && box.matches("article, [role='article']")) break;
    }
    const canon = document.querySelector("link[rel='canonical']");
    return (canon && canon.href) || location.href;
  }

  function build() {
    host = document.createElement("div");
    host.id = "boltly-social";
    root = host.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { all: initial; position: fixed; z-index: 2147483000; opacity: 0; pointer-events: none;
                transition: opacity .15s ease; }
        :host(.show) { opacity: 1; pointer-events: auto; }
        * { box-sizing: border-box; font-family: "Segoe UI", -apple-system, Roboto, Arial, sans-serif; }
        .btn { display: flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px 0 9px; border: 0; border-radius: 16px;
               background: rgba(15, 17, 25, .78); color: #fff; font-size: 13px; font-weight: 600; cursor: pointer;
               backdrop-filter: blur(8px); box-shadow: 0 2px 10px rgba(0, 0, 0, .35); }
        .btn:hover { background: linear-gradient(135deg, #4f7cff, #8b5cf6); }
        .btn svg { width: 16px; height: 16px; }
        .toast { position: absolute; right: 0; top: 38px; white-space: nowrap; background: rgba(22, 25, 34, .97); color: #e7e9ef;
                 padding: 8px 12px; border-radius: 10px; font-size: 13px; }
      </style>
      <button class="btn" id="btn" title="Download with Boltly">${BOLT}Download</button>`;
    root.getElementById("btn").addEventListener("click", send);
    // pointing at the button: Boltly starts reading the video now, so the card opens faster
    root.getElementById("btn").addEventListener("pointerenter", () => {
      if (current) B.runtime.sendMessage({ type: "prefetch", url: postUrl(current) }).catch(() => null);
    });
    for (const ev of ["click", "mousedown", "mouseup", "pointerdown", "pointerup", "dblclick", "contextmenu"])
      host.addEventListener(ev, (e) => e.stopPropagation());
    host.addEventListener("mouseenter", () => clearTimeout(hideTimer));
    host.addEventListener("mouseleave", () => scheduleHide());
    document.documentElement.appendChild(host);
  }

  function place() {
    if (!current || !current.isConnected) { hide(); return; }
    const r = current.getBoundingClientRect();
    if (r.width < 200 || r.height < 112 || r.bottom < 0 || r.top > innerHeight) { hide(); return; }
    host.style.top = Math.max(8, r.top + 10) + "px";
    host.style.left = "auto";
    host.style.right = Math.max(8, innerWidth - r.right + 10) + "px";
  }

  function show(video) {
    if (!host) build();
    clearTimeout(hideTimer);
    current = video;
    place();
    host.classList.add("show");
  }
  function hide() { if (host && !root.querySelector(".toast")) host.classList.remove("show"); }
  function scheduleHide() { clearTimeout(hideTimer); hideTimer = setTimeout(hide, 1200); }

  function toast(text) {
    root.querySelectorAll(".toast").forEach((t) => t.remove());
    const t = document.createElement("div");
    t.className = "toast";
    t.textContent = text;
    root.appendChild(t);
    setTimeout(() => { t.remove(); scheduleHide(); }, 2600);
  }

  function send() {
    if (!current) return;
    const url = postUrl(current);
    if (!current.paused) current.pause();          // you're picking a download, not watching
    // the file the page is playing: if yt-dlp can't read the post, Boltly can still save it
    const src = /^https?:/.test(current.currentSrc || "") ? current.currentSrc : "";
    const og = document.querySelector("meta[property='og:title']");
    B.runtime.sendMessage({ type: "choose", url, src, poster: current.poster || coverOf(current),
                            ids: videoIds(current), title: (og && og.content) || document.title || "" })
      .catch(() => null)
      .then((r) => toast(r && r.ok ? "Choose the quality in Boltly ⚡" : "Boltly is not running"));
  }

  // Find the video under the mouse (sites put layers over videos, so test boxes, not targets).
  let last = 0;
  document.addEventListener("mousemove", (e) => {
    const now = Date.now();
    if (now - last < 120) return;
    last = now;
    if (host && host.matches(":hover")) return;
    let hit = null;
    for (const v of document.querySelectorAll("video")) {
      const r = v.getBoundingClientRect();
      // big enough to be a real video (not a little animated icon or a muted background loop)
      // animations drawn as videos (a short silent loop with no controls: celebrations, banners)
      if (v.loop && v.muted && !v.controls && (r.width > innerWidth * 0.9 || (v.duration && v.duration < 30))) continue;
      if (r.width >= 200 && r.height >= 112 && e.clientX >= r.left && e.clientX <= r.right &&
          e.clientY >= r.top && e.clientY <= r.bottom) { hit = v; break; }
    }
    if (hit) show(hit); else if (current) scheduleHide();
  }, { passive: true, capture: true });
  addEventListener("scroll", () => { if (host && host.classList.contains("show")) place(); }, { passive: true, capture: true });
  addEventListener("resize", () => { if (host && host.classList.contains("show")) place(); });
})();
