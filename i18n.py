"""Texts in English and Arabic. The same file (ui/i18n.json) is used by the interface."""
import json
import os
import sys

import plat

_HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
try:
    with open(os.path.join(_HERE, "ui", "i18n.json"), encoding="utf-8") as _f:
        STRINGS = json.load(_f)
except (OSError, ValueError):
    STRINGS = {"en": {}}

LANGS = ("en", "ar")
current = "en"


def resolve(setting):
    """'auto' follows the system language (Arabic if the system is in Arabic)."""
    if setting in LANGS:
        return setting
    return "ar" if plat.system_language().startswith("ar") else "en"


def set_language(setting):
    global current
    current = resolve(setting)
    return current


def t(key, **params):
    s = STRINGS.get(current, {}).get(key) or STRINGS.get("en", {}).get(key) or key
    for k, v in params.items():
        s = s.replace("{" + k + "}", str(v))
    return s
