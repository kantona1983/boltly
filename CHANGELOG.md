# Changelog

## 1.7.0
- **No more installing ffmpeg and Deno yourself.** The Windows installer checks whether this PC already has them; if not, it downloads them from their official sites while installing (with a progress bar), checks them against their published checksums and sets them up for Boltly.
- **Mac:** the first time Boltly opens it gets them by itself — no Homebrew needed. The status bar shows the progress.
- Boltly keeps its own copies up to date: it looks for newer versions once a week.
- No internet while installing? Boltly is installed anyway and downloads them the next time it starts. The **Install** buttons in Settings → Video now do the same download.

## 1.6.6
- **Quit always closes Boltly**: on a Mac it sometimes stayed open after Quit. Your download list is saved first, then Boltly closes for sure.
- The Mac files (Apple chip and Intel) are back with this version.

## 1.6.5
- **The Mac with an Apple chip (M1, M2, M3, M4) is back**: 1.6.4 came out without it because GitHub had no Apple-chip Mac free to build it. It is now built and tested on the latest macOS.
- Everything new in 1.6.4 is in this version too.

## 1.6.4
- **No more downloads that sit at 100 %.** After a video's last byte, Boltly still joins the picture and the sound and adds the cover and subtitles: the list now says which step it is on ("Joining video and audio…") with a moving bar.
- The video you're watching keeps playing when you press **Download** on it.
- **Download whole playlist** only shows when the link is a playlist. Switched off, a box lists every video of the playlist (picture, title, length) to tick the ones you want, with Select all, a search and the quality; they go into one folder named after the playlist.
- The same video in another form (MP3 of an MP4, another quality, WebM) is no longer called "already downloaded".
- The percentage shows the whole time a video downloads (the moving bar is only for the steps after it).

## 1.6.3
- **A new, professional Windows installer**: Windows 11 look that follows your light / dark mode, Boltly's own pictures, and English or Arabic picked from your Windows language.
- The setup file and Windows' Installed apps now show the version, publisher, copyright and links to the website, support and updates.
- Updating over an older Boltly no longer asks "the folder already exists, install anyway?".
- Uninstalling asks whether to also delete your settings and download list (your downloaded files are never touched).

## 1.6.2
- **Pick the time each download starts.** On the quality card choose **At a time…**, set the hour and minute on the clock and press Download: it goes in the list now and starts by itself at that time (today, or tomorrow if that time has passed). The list shows when it starts, and **Start now** starts it early.
- **"On schedule" really waits.** A download added On schedule while the schedule was off started at once (the schedule only holds downloads while it's on). Boltly now turns the schedule on with its hours and says so.
- The quality card says when an On schedule download will start, and confirms it after Download.
- A link to a file pasted in Boltly starts at once again (it waited a second or two while Boltly checked whether it was a video site).

## 1.6.1
- **The quality card has its own small window.** The Download button on a video in the browser opens it on top of the browser; the main Boltly window stays where it is. It closes by itself after Download.
- **The Download button opens the card on the first click.** When Boltly was hidden next to the clock, the window came up but the card only appeared after another click (the trick used to bring the window to the front put it in menu mode). Fixed, and the window looks for the card the moment it shows.
- **Videos played as a stream (sites yt-dlp doesn't know)**: the extension notes the video stream a tab plays (.m3u8 / .mpd), and the card reads it with every quality when the page itself can't be read. (LinkedIn feed videos still don't work reliably.) Feeds preload many videos: the stream named after the clicked video's cover picture is picked, never a document or a picture.
- **Steady download speed**: the speed is now the average of the last few seconds for every download. Videos used to jump between 0 and peaks, because yt-dlp's own number restarts with every piece of the video.
- **The Choose quality card opens faster**: Boltly starts reading the video when you point at the Download button, or as soon as you paste a link, and keeps the answer for a few minutes. The picture and title show at once while the sizes load.
- If the page plays a normal video file, the card can save that file.
- The Download button no longer shows on animations (short silent loops such as LinkedIn's celebration posts).
- Clearer messages in the card: "play the video, then press Download" instead of yt-dlp's own errors.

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
