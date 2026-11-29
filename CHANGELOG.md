# Changelog

## 1.6.0
- **Videos from almost any site** (LinkedIn, Vimeo, Reddit, Twitch, TED, Dailymotion... 1800+ sites through yt-dlp). A link pasted in Boltly that belongs to one of those sites is downloaded as a video, not as a web page.
- The **Download** button now shows on videos on every website (not only Facebook, Instagram, TikTok and X) and opens the **Choose quality** card. On LinkedIn it finds the post the video belongs to.
- Videos that need you signed in work from the browser: the extension passes that site's sign-in (only that site's) to Boltly. It stays on your computer and is dropped when the download ends.
- Right-click → **Download video on this page with Boltly** opens the Choose quality card too.
- Clear messages when a page has no video, or when a video needs you signed in.

## 1.5.3
- macOS: the Boltly icon now shows in the menu bar at the top (it was being set up off the main thread, so macOS ignored it).
- macOS: when you close the window Boltly leaves the Dock and lives only in the menu bar, like other menu-bar apps; opening the window brings the Dock icon back.

## 1.5.2
- macOS: downloads from secure (https) links failed with an SSL error because the app couldn't find a list of trusted certificates. Boltly now brings its own list (certifi) on every system, and still trusts the ones Windows has.
- TikTok and other sites that only answer real browsers now work: Boltly includes yt-dlp's browser impersonation (curl_cffi).
- Each build now checks that it can open secure links before it is published.

## 1.5.1
- YouTube button: opens Boltly's **Choose quality** card (size of each quality, MP4 / WebM / MP3 / M4A, subtitles) instead of downloading straight away. On a playlist it asks: this video, or the whole playlist.
- The download list: drag the line between column titles to make a column wider or narrower (double-click it to reset), and click a title to sort by name, size, progress or speed.
- The Boltly window now comes to the front when the browser sends it something.

## 1.5.0
- First public release of **Boltly** (the app was called Flash DM before; settings and downloads move over by themselves).
- New look: a clearer list with columns for size, progress and speed, a status bar with total speed, free disk space and browser connection, and a Paste button next to the link box.
- Settings are now split into pages: General, Downloads, Schedule, Videos, Network, Updates & help, Backup.
- A checksum typed in after a download has finished is now checked straight away.
- Subtitles: if YouTube refuses them (HTTP 429), the video still downloads and the subtitles are tried again afterwards.
- "Delete…" removes the files from the disk by default; removing from the list only is a separate switch.
