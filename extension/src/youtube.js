// "Download" button on YouTube, placed inside the video player (top-right corner).
// It shows and hides together with YouTube's own controls, moves left of any buttons
// YouTube puts in that corner, works in fullscreen / theater / mini-player and on Shorts.
// The /playlist page has no player, so there the button floats at the bottom-right.
(() => {
  const B = globalThis.browser ?? globalThis.chrome;
  const BOLT = '<svg viewBox="0 0 24 24"><path fill="#ffd60a" d="M14.4 1.7 6 13.4h5L9 22.3l9.4-12.2h-5.3l3.4-8.4z"/></svg>';
  let host, root, player = null, menuOpen = false, hoverTimer = 0;

  const isWatch = () => /^\/(watch|shorts\/|live\/)/.test(location.pathname);
  const isPlaylistPage = () => location.pathname === "/playlist";
  const hasList = () => new URLSearchParams(location.search).has("list") || isPlaylistPage();

  // The player on screen: YouTube keeps hidden players around (e.g. the watch player while
  // you are on Shorts), so take the biggest visible one.
  function findPlayer() {
    let best = null, area = 0;
    for (const p of document.querySelectorAll(".html5-video-player, #shorts-player")) {
      const r = p.getBoundingClientRect();
      const a = r.width * r.height;
      if (a > area && r.width > 120 && r.height > 80) { best = p; area = a; }
    }
    return best;
  }

  function build() {
    host = document.createElement("div");
    host.id = "boltly-yt";
    root = host.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { all: initial; position: absolute; top: 12px; right: 12px; z-index: 2147483000;
                opacity: 0; transform: translateY(-4px); pointer-events: none;
                transition: opacity .18s ease, transform .18s ease; }
        :host(.show) { opacity: 1; transform: none; pointer-events: auto; }
        :host(.floating) { position: fixed; top: auto; right: 24px; bottom: 24px; }
        * { box-sizing: border-box; font-family: "YouTube Sans", Roboto, "Segoe UI", -apple-system, Arial, sans-serif; }
        .btn { display: flex; align-items: center; gap: 7px; height: 36px; padding: 0 14px 0 10px; border: 0;
               border-radius: 18px; background: rgba(15, 17, 25, .72); color: #fff; font-size: 14px; font-weight: 600;
               cursor: pointer; backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
               box-shadow: 0 2px 10px rgba(0, 0, 0, .35); transition: background .15s, transform .1s; }
        .btn:hover { background: linear-gradient(135deg, #4f7cff, #8b5cf6); }
        .btn:active { transform: scale(.97); }
        .btn svg { width: 18px; height: 18px; }
        .menu { position: absolute; right: 0; top: 44px; min-width: 210px; overflow-y: auto; background: rgba(22, 25, 34, .96);
                color: #e7e9ef; border-radius: 12px; padding: 6px; box-shadow: 0 10px 30px rgba(0, 0, 0, .5);
                display: none; backdrop-filter: blur(10px); }
        :host(.floating) .menu { top: auto; bottom: 46px; }
        .menu.open { display: block; }
        .title { font-size: 12px; color: #8a92a6; padding: 8px 10px 4px; }
        .item { padding: 8px 10px; border-radius: 8px; font-size: 14px; cursor: pointer; }
        .item:hover { background: rgba(91, 108, 255, .28); }
        .item.strong { font-weight: 700; }
        .sep { height: 1px; background: rgba(255, 255, 255, .08); margin: 6px 4px; }
        .toast { position: absolute; right: 0; top: 44px; white-space: nowrap; background: rgba(22, 25, 34, .96);
                 color: #e7e9ef; padding: 9px 13px; border-radius: 10px; font-size: 13px; box-shadow: 0 10px 30px rgba(0, 0, 0, .5); }
        :host(.floating) .toast { top: auto; bottom: 46px; }
      </style>
      <button class="btn" id="btn" title="Download with Boltly">${BOLT}Download</button>
      <div class="menu" id="menu"></div>`;
    root.getElementById("btn").addEventListener("click", toggleMenu);
    // pointing at the button: Boltly starts reading the video now, so the card opens faster
    root.getElementById("btn").addEventListener("pointerenter", () => {
      if (!isPlaylistPage()) B.runtime.sendMessage({ type: "prefetch", url: location.href }).catch(() => null);
    });
    // Keep clicks/keys on the button from reaching the player (no pause, no seek, no fullscreen).
    for (const ev of ["click", "dblclick", "mousedown", "mouseup", "pointerdown", "pointerup", "keydown", "keyup", "contextmenu"])
      host.addEventListener(ev, (e) => e.stopPropagation());
    document.addEventListener("click", closeMenu);
  }

  function closeMenu() {
    if (!menuOpen) return;
    menuOpen = false;
    root.getElementById("menu").classList.remove("open");
    sync();
  }

  // A single video: open Boltly's "Choose quality" card (sizes, MP4/WebM/MP3/M4A, subtitles).
  // In a playlist: a small menu — this video (the card) or the whole playlist.
  function toggleMenu() {
    if (menuOpen) { closeMenu(); return; }
    if (!hasList()) { choose(); return; }
    const menu = root.getElementById("menu");
    let html = "";
    if (!isPlaylistPage()) {
      html += `<div class="title">This video</div>` +
        `<div class="item strong" data-choose="1">Choose quality & format…</div>`;
    }
    html += `${html ? '<div class="sep"></div>' : ""}<div class="title">Whole playlist</div>` +
      ["Best", "720p", "Audio (MP3)"].map((q) => `<div class="item" data-q="${q}" data-pl="1">${q}</div>`).join("");
    menu.innerHTML = html;
    menu.querySelectorAll(".item").forEach((el) =>
      el.addEventListener("click", () => el.dataset.choose ? choose() : send(el.dataset.q, el.dataset.pl === "1")));
    if (player) menu.style.maxHeight = Math.max(120, player.clientHeight - 64) + "px";
    menuOpen = true;
    menu.classList.add("open");
    sync();
  }

  function toast(text) {
    root.querySelectorAll(".toast").forEach((t) => t.remove());
    const t = document.createElement("div");
    t.className = "toast";
    t.textContent = text;
    root.appendChild(t);
    host.classList.add("show");
    clearTimeout(hoverTimer);
    hoverTimer = setTimeout(() => { t.remove(); sync(); }, 2600);
  }

  function send(quality, playlist) {
    closeMenu();
    const title = document.title.replace(/^\(\d+\)\s*/, "").replace(/ - YouTube$/, "");
    B.runtime.sendMessage({ type: "video", url: location.href, quality, playlist, title })
      .catch(() => null)
      .then((r) => toast(r && r.ok ? (playlist ? "Playlist sent to Boltly ⚡" : "Sent to Boltly ⚡")
                                   : "Boltly is not running"));
  }

  function choose() {
    closeMenu();
    const v = player && player.querySelector("video");
    if (v && !v.paused) v.pause();               // you're picking a download, not watching
    B.runtime.sendMessage({ type: "choose", url: location.href })
      .catch(() => null)
      .then((r) => toast(r && r.ok ? "Choose the quality in Boltly ⚡" : "Boltly is not running"));
  }

  // Visible while the mouse moves over the video (hides 2.5 s after it stops, like YouTube's
  // controls), while the video is paused, and while the menu or a message is open.
  let lastMove = 0, hovering = false, hideTimer = 0;
  function onMove() {
    lastMove = Date.now();
    hovering = true;
    sync();
    clearTimeout(hideTimer);
    hideTimer = setTimeout(sync, 2600);
  }
  function wanted() {
    if (!player) return false;
    if (menuOpen || root.querySelector(".toast") || host.matches(":hover")) return true;
    const v = player.querySelector("video");
    if (v && v.paused) return true;
    return hovering && Date.now() - lastMove < 2500;
  }

  // Don't cover YouTube's own top-right buttons (cards "i", share, "more"...) when shown.
  function rightOffset() {
    let right = 12;
    const pr = player.getBoundingClientRect();
    // Shorts keep their own controls (⋮ menu, volume...) in a layer above the player.
    const box = player.closest("#player-container, ytd-reel-video-renderer, ytd-shorts") || player;
    const theirs = [...player.querySelectorAll(".ytp-chrome-top-buttons > *, .ytp-chrome-top .ytp-button"),
                    ...box.querySelectorAll("ytd-shorts-player-controls #right-controls, ytd-shorts-player-controls #menu-button")];
    for (const b of theirs) {
      const r = b.getBoundingClientRect();
      if (r.width > 4 && r.height > 4 && r.left > pr.right - 320 && getComputedStyle(b).visibility !== "hidden")
        right = Math.max(right, Math.round(pr.right - r.left) + 8);
    }
    return right;
  }

  function sync() {
    if (!host || host.classList.contains("floating") || !player) return;
    host.style.right = rightOffset() + "px";
    host.classList.toggle("show", wanted());
  }

  let observer = null;
  function attach() {
    if (!host) build();
    if (isPlaylistPage()) {                       // no player here: float at the bottom-right
      if (host.parentNode !== document.documentElement) document.documentElement.appendChild(host);
      host.classList.add("floating", "show");
      host.style.right = "";
      player = null;
      return;
    }
    host.classList.remove("floating");
    const p = isWatch() ? findPlayer() : null;
    if (!p) { host.classList.remove("show"); if (host.parentNode) host.remove(); player = null; return; }
    if (p !== player || host.parentNode !== p) {
      player = p;
      p.appendChild(host);
      observer?.disconnect();
      observer = new MutationObserver(sync);    // play/pause, fullscreen, YouTube's buttons
      observer.observe(p, { attributes: true, attributeFilter: ["class"] });
    }
    sync();
  }

  // Watch the mouse on the whole page and test it against the player's box: YouTube puts
  // layers above the video (Shorts controls, overlays) that would swallow events on the player.
  document.addEventListener("mousemove", (e) => {
    if (!player || host.classList.contains("floating")) return;
    const r = player.getBoundingClientRect();
    const inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    if (inside) onMove();
    else if (hovering) { hovering = false; sync(); }
  }, { passive: true, capture: true });

  attach();
  document.addEventListener("yt-navigate-finish", () => setTimeout(attach, 300));
  document.addEventListener("fullscreenchange", () => setTimeout(sync, 200));
  let last = location.href;
  setInterval(() => {
    if (location.href !== last) { last = location.href; closeMenu(); }
    attach();                                   // YouTube swaps players (Shorts, mini-player)
  }, 1000);
})();
