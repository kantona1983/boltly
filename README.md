<div align="center">

<img src="assets/icon.png" width="96" alt="Boltly">

# Boltly

**A fast, light download manager for Windows and Mac — files, YouTube videos and whole playlists.**

<p dir="rtl"><b>برنامج تحميل سريع وخفيف لويندوز والماك: ملفات وفيديوهات يوتيوب وقوايم تشغيل كاملة.</b></p>

[![Download for Windows](https://img.shields.io/badge/Download-Windows-6470ff?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/kantona1983/boltly/releases/latest)
[![Download for Mac](https://img.shields.io/badge/Download-macOS-111111?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/kantona1983/boltly/releases/latest)

[![Release](https://img.shields.io/github/v/release/kantona1983/boltly?label=version&color=6470ff)](https://github.com/kantona1983/boltly/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/kantona1983/boltly/total?color=22c55e)](https://github.com/kantona1983/boltly/releases)
![Windows 10/11](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)
![macOS](https://img.shields.io/badge/macOS-Apple%20Silicon%20%7C%20Intel-555555)
![Arabic | English](https://img.shields.io/badge/UI-Arabic%20%7C%20English-f59e0b)

<img src="docs/screenshot-dark.png" alt="Boltly" width="860">

</div>

---

## Features

- **Fast** — up to 16 connections per file, with smart splitting: when a connection finishes it takes over half of the biggest part still downloading.
- **Never lose a download** — resumes after closing the app, a lost connection or a restart.
- **YouTube** — any quality (see the size of each one first), MP4 / WebM / MP3 / M4A, subtitles, cover picture, whole playlists and channels.
- **Videos from 1800+ other sites** — LinkedIn, Facebook, Instagram, TikTok, X, Vimeo, Reddit, Twitch, TED and many more. Videos that need you signed in work from the browser button.
- **Browser extension** for Chrome, Edge and Firefox — catches downloads, adds a download button on videos on every site, and can grab every link on a page.
- **Schedule** — a queue that runs only at the hours you pick, a different speed limit during the day, and sleep or shut down when everything is done.
- **Organised** — downloads by status and type, sorted into folders, duplicate warning, expired-link refresh, MD5 / SHA-1 / SHA-256 checks.
- **Lives next to the clock** (Windows) or **in the menu bar** (Mac) and keeps downloading in the background; starts with your computer if you want.
- **Arabic and English**, dark and light theme, statistics page, and it updates itself.

## Install

### Windows

1. Download **`Boltly-Setup-x.y.z.exe`** from the [latest release](https://github.com/kantona1983/boltly/releases/latest).
2. Run it. No administrator rights are needed.
3. Windows may show **"Windows protected your PC"** because the app isn't signed with a paid certificate yet. Click **More info → Run anyway**.
4. When Boltly opens, it shows how to add the browser extension (takes a minute).

### Mac

1. Download **`Boltly-x.y.z-mac-arm64.dmg`** for Apple Silicon (M1, M2, M3, M4) or **`…-mac-x86_64.dmg`** for Intel Macs
   ( → About This Mac tells you which one you have).
2. Open it and drag **Boltly** to **Applications**.
3. The first time, macOS says it can't check the app, because it isn't notarized by Apple yet. Open **System Settings → Privacy & Security** and click **Open Anyway**, or run this once in Terminal:
   ```bash
   xattr -dr com.apple.quarantine /Applications/Boltly.app
   ```
4. Boltly lives in the menu bar at the top. For the browser extension, load
   `~/Library/Application Support/Boltly/extension/chromium` in `chrome://extensions` (press ⌘⇧G in the folder picker to paste the path).

**For YouTube** Boltly needs **ffmpeg** and **Deno**. If they're missing, there is an **Install** button for each in *Settings → Videos*.

<details>
<summary><b>Add the browser extension by hand</b></summary>

- **Chrome / Edge:** open `chrome://extensions` (or `edge://extensions`), turn on **Developer mode**, click **Load unpacked** and choose
  `%LOCALAPPDATA%\Programs\Boltly\extension\chromium`
- **Firefox:** open `about:debugging` → **This Firefox** → **Load Temporary Add-on** and choose
  `%LOCALAPPDATA%\Programs\Boltly\extension\firefox\manifest.json`
</details>

---

<div dir="rtl">

## المميزات

- **سريع:** لحد 16 اتصال للملف، وتقسيم ذكي زي IDM: لما اتصال يخلص الجزء بتاعه، بياخد نص أكبر جزء لسه بيتحمّل.
- **مفيش تحميل بيضيع:** بيكمل لو قفلت البرنامج أو النت قطع أو الجهاز طفى.
- **يوتيوب:** أي جودة وتشوف حجمها قبل ما تحمّل، وMP4 أو WebM أو MP3 أو M4A، والترجمة، وصورة الغلاف، وقوايم التشغيل والقنوات كاملة.
- **فيديوهات من أكتر من 1800 موقع تاني:** لينكدإن وفيسبوك وإنستجرام وتيك توك وX وVimeo وReddit وTwitch وTED وغيرهم. والفيديوهات اللي محتاجة تسجيل دخول بتشتغل من الزرار اللي في المتصفح.
- **إضافة للمتصفح** (Chrome وEdge وFirefox): بتاخد التحميلات من المتصفح، وبتحط زرار تحميل على الفيديوهات في أي موقع، وتقدر تحمّل كل روابط الصفحة.
- **جدولة:** طابور بيشتغل في الساعات اللي تحددها، وحد سرعة مختلف في وقت معين، والجهاز ينام أو يقفل لما كل حاجة تخلص.
- **منظم:** التحميلات متقسمة حسب الحالة والنوع، وفولدرات حسب نوع الملف، وتنبيه لو الملف اتحمل قبل كده، وتجديد الروابط اللي صلاحيتها خلصت، والتأكد من سلامة الملف ببصمة MD5 أو SHA-1 أو SHA-256.
- **بيستخبى جنب الساعة** في ويندوز أو **في الشريط اللي فوق** في الماك، ويكمل التحميل وهو مستخبي، وممكن يشتغل مع الجهاز.
- **عربي وإنجليزي**، ثيم غامق وفاتح، صفحة إحصائيات، وبيحدّث نفسه.

## التسطيب

### ويندوز

1. نزّل **`Boltly-Setup-x.y.z.exe`** من [آخر نسخة](https://github.com/kantona1983/boltly/releases/latest).
2. شغّله. مش محتاج صلاحيات Admin.
3. ويندوز ممكن يقول **"Windows protected your PC"** علشان البرنامج لسه مش موقّع بشهادة مدفوعة. اضغط **More info** وبعدين **Run anyway**.
4. أول ما Boltly يفتح، هيوريك إزاي تضيف إضافة المتصفح (دقيقة واحدة).

### ماك

1. نزّل **`Boltly-x.y.z-mac-arm64.dmg`** لو ماكك Apple Silicon (M1 أو M2 أو M3 أو M4)، أو **`…-mac-x86_64.dmg`** لو Intel. تعرف نوعه من  ← About This Mac.
2. افتحه واسحب **Boltly** لفولدر **Applications**.
3. أول مرة، الماك هيقول إنه مش قادر يتأكد من البرنامج، علشان لسه مش متوثّق من Apple. افتح **System Settings ← Privacy & Security** واضغط **Open Anyway**، أو شغّل الأمر اللي في الجزء الإنجليزي فوق مرة واحدة في Terminal.
4. Boltly بيفضل في الشريط اللي فوق. وعلشان إضافة المتصفح، اختار الفولدر `~/Library/Application Support/Boltly/extension/chromium` من `chrome://extensions` (دوس ⌘⇧G علشان تلصق المسار).

**علشان يوتيوب** البرنامج محتاج **ffmpeg** و**Deno**. لو مش موجودين، فيه زرار **Install** لكل واحد في الإعدادات ← الفيديو.

</div>

<div align="center">
<img src="docs/screenshot-arabic.png" alt="Boltly بالعربي" width="860">
<br><br>
<img src="docs/screenshot-settings.png" alt="Boltly settings" width="860">
</div>

---

## Privacy

Boltly runs on your computer only. It has no account, no ads and sends no usage data;
the only thing it asks the internet for on its own is whether a newer Boltly or yt-dlp is out (from GitHub).
The browser extension talks only to the app on your own computer (`127.0.0.1`), and websites can't reach it.
When you click Download on a video, the extension hands Boltly that one site's cookies so it can see the video the way you do; they never leave your computer and are dropped when the download ends.
"Report a problem" files never include cookies or the private parts of links.

## Build from source

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) (Windows installer, macOS app, Safari extension, publishing a release).

Boltly is built with [yt-dlp](https://github.com/yt-dlp/yt-dlp), [pywebview](https://github.com/r0x0r/pywebview) and [pystray](https://github.com/moses-palmer/pystray).
