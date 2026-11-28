# التطوير والبناء

## التشغيل من الكود
```powershell
pip install -r requirements.txt
python app.py
```
`python app.py --tray` بيشغّله مستخبي جنب الساعة.

## بناء البرنامج والـ installer على ويندوز
محتاج Python 3.13 أو أحدث و[Inno Setup 6](https://jrsoftware.org/isinfo.php):
```powershell
.\build.ps1
```
بيطلع `dist\Boltly-Setup-<version>.exe`.

## نسخة الماك
الكود نفسه بيشتغل على ويندوز والماك، وكل الفروق بين النظامين في `plat.py`.
لازم تتبني على جهاز ماك:
```bash
./build_mac.sh
```
بيطلع `dist/Boltly.app` وملف `dist/Boltly-<version>-mac-<arm64|x86_64>.dmg`.

البرنامج مش موقّع بشهادة Apple، فأول مرة افتحه بكليك يمين ثم **Open**، أو:
```bash
xattr -dr com.apple.quarantine "/Applications/Boltly.app"
```

## Safari
على ماك فيه Xcode: `./build_safari.sh` بيعمل `dist/Boltly for Safari.app`.
افتحه مرة، وبعدين من Safari: Settings ← Extensions ← فعّل Boltly.
Safari مفيهوش طريقة تخلي إضافة تاخد التحميلات العادية؛ اللي بيشتغل: أزرار يوتيوب والمواقع، والكليك يمين، و"تحميل روابط الصفحة".

## نشر نسخة جديدة
1. غيّر `VERSION` في `version.py`.
2. `git tag v<version>` ثم `git push --tags`.
3. الـ workflow في `.github/workflows/build.yml` بيبني نسخة ويندوز والماك، ويختبرهم، ويعمل Release فيه الملفات و`SHA256SUMS.txt`.
4. البرامج المتسطبة عند الناس بتلاقي النسخة الجديدة لوحدها (`UPDATE_REPO` في `version.py`)، وبتتأكد من بصمتها قبل التسطيب.

## الملفات
| الملف | الوظيفة |
|---|---|
| `engine.py` | قائمة الانتظار، حفظ الحالة، التحميل بعدة اتصالات والاستكمال |
| `ytdl.py` | YouTube وقوايم التشغيل (yt-dlp) |
| `server.py` | سيرفر محلي على `127.0.0.1:47321` الإضافة بتكلمه، وبيقبل طلبات الإضافات بس |
| `app.py` | الأيقونة جنب الساعة، والشباك، والـ API اللي الواجهة بتكلمه |
| `ui/` | الواجهة (HTML/CSS/JS) في WebView2 |
| `i18n.py`, `ui/i18n.json` | النصوص بالعربي والإنجليزي |
| `ytupdate.py`, `updater.py` | تحديث yt-dlp، وتحديث البرنامج نفسه |
| `settings.py`, `tools.py`, `stats.py`, `logs.py` | الإعدادات، ffmpeg/Deno، الإحصائيات، سجل الأخطاء |
| `plat.py` | كل الفروق بين ويندوز والماك |
| `extension/src` | كود الإضافة؛ `build_extension.py` بيعمل منه نسخة Chrome/Edge وFirefox وSafari |
| `installer.iss`, `build.ps1`, `build_mac.sh` | البناء والـ installer |
| `ci_smoke.py` | اختبار سريع للنسخة المبنية |
