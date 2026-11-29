## ⬇️ Download

| | |
|---|---|
| **Windows 10 / 11** | **[Boltly-Setup-__VERSION__.exe](https://github.com/kantona1983/boltly/releases/download/v__VERSION__/Boltly-Setup-__VERSION__.exe)** |
| macOS (Apple Silicon) | [Boltly-__VERSION__-mac-arm64.dmg](https://github.com/kantona1983/boltly/releases/download/v__VERSION__/Boltly-__VERSION__-mac-arm64.dmg) |
| macOS (Intel) | [Boltly-__VERSION__-mac-x86_64.dmg](https://github.com/kantona1983/boltly/releases/download/v__VERSION__/Boltly-__VERSION__-mac-x86_64.dmg) |
| Chrome / Edge / Brave extension | [boltly-chrome-extension-__VERSION__.zip](https://github.com/kantona1983/boltly/releases/download/v__VERSION__/boltly-chrome-extension-__VERSION__.zip) |
| Firefox extension | [boltly-firefox-__VERSION__.xpi](https://github.com/kantona1983/boltly/releases/download/v__VERSION__/boltly-firefox-__VERSION__.xpi) |

**Windows:** run the setup. If Windows says *"Windows protected your PC"*, click **More info → Run anyway** (the app isn't signed with a paid certificate yet).
The Chrome / Edge extension is installed with the app; Boltly shows how to add it the first time it opens.

<div dir="rtl">

**ويندوز:** شغّل ملف الـ Setup. لو ويندوز قال "Windows protected your PC" اضغط **More info** وبعدين **Run anyway**.
إضافة Chrome وEdge بتتسطب مع البرنامج، والبرنامج بيوريك إزاي تضيفها أول ما يفتح.

</div>

**macOS:** open the .dmg and drag Boltly to Applications. The first time, macOS says it can't check the app (it isn't notarized by Apple yet): open **System Settings → Privacy & Security** and click **Open Anyway**, or run `xattr -dr com.apple.quarantine /Applications/Boltly.app` in Terminal.

<div dir="rtl">

**ماك:** افتح ملف الـ dmg واسحب Boltly لفولدر Applications. أول مرة الماك هيقول إنه مش قادر يتأكد من البرنامج: افتح **System Settings ← Privacy & Security** واضغط **Open Anyway**، أو شغّل الأمر اللي فوق في Terminal.

</div>

**Chrome / Edge extension on its own:** unzip it, open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the `boltly-extension` folder. (The Windows setup already includes it.)

<div dir="rtl">

**إضافة كروم لوحدها:** فك الضغط، وافتح `chrome://extensions`، وشغّل **Developer mode**، واضغط **Load unpacked** واختار فولدر `boltly-extension`. (ملف التسطيب لويندوز فيه الإضافة أصلًا.)

</div>

To check a file, compare its SHA-256 with `SHA256SUMS.txt`.

## What's new
