"""Language detection and messages. The installers also run this file directly, so keep it self-contained."""
import json
import locale
import os
from pathlib import Path
import sys

LANGS = ("en", "ko", "zh-CN", "ja")
NAMES = {"en": "English", "ko": "Korean", "zh-CN": "Simplified Chinese", "ja": "Japanese"}


def normalize(value):
    """Map any locale spelling (ko_KR.UTF-8, Korean_Korea, zh-Hans) to a supported language, or None."""
    v = (value or "").strip().lower().replace("_", "-")
    for lang, starts in (("ko", ("ko",)), ("ja", ("ja", "japanese")), ("zh-CN", ("zh", "chinese")), ("en", ("en",))):
        if any(v == s or v.startswith((s + "-", s + ".")) for s in starts) or (lang == "ko" and v.startswith("korean")):
            return lang
    return None


def home():
    return Path(os.getenv("AI_SETUP_HOME") or Path.home())


def system_language():
    if os.name == "nt":
        try:
            import ctypes
            code = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return normalize(locale.windows_locale.get(code))
        except (AttributeError, OSError):
            return None
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if os.getenv(key):
            return normalize(os.environ[key])
    return None


def detect(root=None):
    """MADF_LANG, then the language chosen at install time, then the system language, then English."""
    chosen = normalize(os.getenv("MADF_LANG"))
    if chosen:
        return chosen
    root = Path(root) if root else home()
    try:
        saved = normalize((root / ".ai-setup" / "lang").read_text(encoding="utf-8"))
        if saved:
            return saved
    except OSError:
        pass
    # Installations made before MADF were Korean only. Keep them Korean.
    try:
        old = (root / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
        if "<!-- ai-setup:start -->" in old and "## 공통 작업 방식" in old:
            return "ko"
    except (OSError, UnicodeDecodeError):
        pass
    return system_language() or "en"


class Messages:
    def __init__(self, lang=None):
        self.lang = normalize(lang) or detect()
        folder = Path(__file__).resolve().parent / "locales"
        self.base = json.loads((folder / "en.json").read_text(encoding="utf-8"))
        self.table = json.loads((folder / (self.lang + ".json")).read_text(encoding="utf-8"))

    def __call__(self, key, **values):
        text = self.table.get(key) or self.base.get(key) or key
        return text.format(**values) if values else text


if __name__ == "__main__":
    print(detect(sys.argv[1] if len(sys.argv) > 1 else None))
