"""File categories used by the sidebar (Videos, Music, Documents, ...)."""
import os

EXT_CATEGORY = {}
for _cat, _exts in {
    "video": "mp4 mkv webm avi mov wmv flv m4v ts 3gp",
    "music": "mp3 m4a aac wav flac ogg opus wma",
    "document": "pdf doc docx xls xlsx ppt pptx txt epub csv rtf odt",
    "archive": "zip rar 7z tar gz bz2 xz iso cab",
    "program": "exe msi msix apk dmg deb rpm appx",
    "image": "jpg jpeg png gif webp bmp svg ico heic",
}.items():
    for _e in _exts.split():
        EXT_CATEGORY[_e] = _cat


def category(t):
    if t.kind == "yt":
        return "music" if t.quality == "Audio (MP3)" else "video"
    name = t.filename or t.name_hint or t.title or t.url
    ext = os.path.splitext(name.split("?")[0])[1].lower().lstrip(".")
    return EXT_CATEGORY.get(ext, "other")
