"""언어별 JSON 파일에서 빠진 말, 남은 말, 자리표시 차이, 옮기지 않은 말을 찾는다. Find gaps between JSON translation files.

사용 · usage:
  python words_check.py ko.json en.json ja.json      첫 파일이 기준 · the first file is the source
  python words_check.py --keys ko en.json ja.json    열쇠가 곧 원문(ko)일 때 · the keys themselves are the source text
파일 이름이 언어 코드여야 한다(ko, en-US, zh-Hant ...) · file names must be language codes
"""
import argparse
import json
import os
import pathlib
import re
import sys

SCRIPTS = {"ko": "\uac00-\ud7a3", "ja": "\u3041-\u3096\u30a1-\u30fa"}  # Hangul, kana: letters that belong to one language only


def korean():
    """Korean output for Korean installs (and installs older than MADF), English for everyone else."""
    saved = pathlib.Path(os.getenv("AI_SETUP_HOME") or pathlib.Path.home()) / ".ai-setup" / "lang"
    return (os.getenv("MADF_LANG") or (saved.read_text(encoding="utf-8") if saved.is_file() else "ko")).strip().lower().startswith("ko")


KO = korean()


def m(ko, en):
    return ko if KO else en


def flat(value, at=""):
    if isinstance(value, (dict, list)):
        for k, v in (value.items() if isinstance(value, dict) else enumerate(value)):
            yield from flat(v, at + "." + str(k) if at else str(k))
    elif isinstance(value, str):
        yield at, value


def load(path):
    return dict(flat(json.loads(path.read_text(encoding="utf-8-sig"))))


def slots(text):
    """Placeholders ({name}, {0:x}, ${x}, %s, %1$d) and tags that every language must keep."""
    return sorted(set(re.findall(r"\{\s*(\w[\w.]*)\s*[,:}]", text))) + sorted(re.findall(r"%(?:\d+\$)?[sdif@]", text)) + sorted(re.findall(r"</?[a-zA-Z][\w-]*", text))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+", type=pathlib.Path)
    p.add_argument("--keys", metavar="LANG")
    p.add_argument("--show", type=int, default=5)
    a = p.parse_args()
    if a.keys:
        words, home, others = {f: load(f) for f in a.files}, a.keys, a.files
        base = {k: k for f in others for k in words[f]}
    else:
        base, home, others = load(a.files[0]), a.files[0].stem, a.files[1:]
        words = {f: load(f) for f in others}
    if not others:
        p.error(m("견줄 파일이 필요합니다.", "Give at least one file to compare."))
    total = 0
    for f in others:
        w, lang = words[f], f.stem
        found = {
            m("빠짐", "missing"): [k for k in base if k not in w],
            m("원문에 없음", "not in the source"): [k for k in w if k not in base],
            m("비어 있음", "empty"): [k for k in w if not w[k].strip() and base.get(k, "").strip()],
            m("자리표시 다름", "placeholders differ"): [k for k in w if k in base and w[k].strip() and slots(w[k]) != slots(base[k])],
            m("다른 언어 글자가 남음", "letters of another language"): [k for k in w if any(re.search("[%s]" % r, w[k]) for code, r in SCRIPTS.items() if lang.split("-")[0].split("_")[0] != code)],
        }
        same = [k for k in w if base.get(k) == w[k] and re.search(r"[^\W\d_]{3}", w[k])] if lang.split("-")[0] != home.split("-")[0] else []
        bad = sum(map(len, found.values()))
        total += bad
        print("%s  %d%s" % (lang, len(w), m("개, 문제 %d", " entries, problems: %d") % bad))
        for name, keys in found.items():
            for k in keys[:a.show]:
                print("  NG %s: %s" % (name, k))
            if len(keys) > a.show:
                print("  NG %s: %s" % (name, m("그 밖에 %d개", "%d more") % (len(keys) - a.show)))
        if same:  # often a product name, so only a hint
            print("  - " + m("원문과 같음 %d개: ", "%d same as the source: ") % len(same) + ", ".join(same[:a.show]))
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
