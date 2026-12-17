"""Shared installer used by install.ps1 and install.sh. Safe to run again: only the ai-setup block is replaced."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
from madf import i18n  # noqa: E402

START, END = "<!-- ai-setup:start -->", "<!-- ai-setup:end -->"
WIN = os.name == "nt"
VENDORS = (
    ("claude", "Claude Code", "https://claude.ai/install", ("auth", "status"), "claude"),
    ("codex", "Codex", "https://chatgpt.com/codex/install", ("login", "status"), "codex login"),
    ("agy", "Antigravity", "https://antigravity.google/cli/install", ("login", "--status"), "agy login"),
)


class HttpsOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise SystemExit("Refusing a redirect that is not HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def extend_path():
    """Find tools that were installed after this terminal was opened."""
    extra = [str(Path.home() / ".local" / "bin")]
    if WIN:
        import winreg
        extra.append(os.path.join(os.getenv("LOCALAPPDATA", ""), "agy", "bin"))
        for hive, key in ((winreg.HKEY_CURRENT_USER, "Environment"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            try:
                with winreg.OpenKey(hive, key) as k:
                    extra += os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]).split(";")
            except OSError:
                pass
    have = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(have + [p for p in dict.fromkeys(extra) if p and p not in have])


def install_vendor(cmd, url):
    """Opt-in only, and only when the script matches a hash the user verified elsewhere."""
    key = "AI_SETUP_SHA256_" + cmd.upper()
    expected = os.getenv(key, "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise SystemExit("Missing " + key)
    suffix = ".ps1" if WIN else ".sh"
    with urllib.request.build_opener(HttpsOnly).open(url + suffix, timeout=60) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit("SHA256 mismatch: " + cmd)
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / (cmd + suffix)
        script.write_bytes(data)
        runner = ["powershell", "-NoProfile", "-File"] if WIN else ["sh" if cmd == "codex" else "bash"]
        if subprocess.run([*runner, str(script)], stdin=subprocess.DEVNULL).returncode:
            raise SystemExit("Vendor installer failed: " + cmd)


def merge(path, block):
    old = path.read_bytes().decode("utf-8") if path.exists() else ""
    a, b = old.find(START), old.find(END)
    if a >= 0 and b > a:
        new = old[:a] + block + old[b + len(END):]
    elif old.strip():
        new = old.rstrip() + "\n\n" + block + "\n"
    else:
        new = block + "\n"
    if new != old:
        if old:
            shutil.copy2(path, str(path) + ".ai-setup.bak")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(new.encode("utf-8"))


def localized(lang, rel):
    path = BASE / "i18n" / lang / rel
    return path if path.is_file() else BASE / rel


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    root = Path(os.getenv("AI_SETUP_HOME") or Path.home())
    lang = i18n.detect(root)
    text = json.loads((BASE / "i18n" / "install.json").read_text(encoding="utf-8"))[lang]

    print("\n[1/3] " + text["programs"])
    extend_path()
    for cmd, label, url, _, _ in VENDORS:
        if shutil.which(cmd):
            print("  %s  %s" % (text["found"], label))
        elif os.getenv("AI_SETUP_SKIP_INSTALL") or os.getenv("AI_SETUP_INSTALL_TOOLS") != "1":
            print("  %s  %s" % (text["optional"], label))
        else:
            install_vendor(cmd, url)
            extend_path()

    print("\n[2/3] " + text["connect"])
    rules = localized(lang, "AGENTS.md").read_text(encoding="utf-8").strip()
    for rel in (".claude/CLAUDE.md", ".codex/AGENTS.md", ".gemini/AGENTS.md"):
        merge(root / rel, START + "\n" + rules + "\n" + END)
        print("  %s  %s" % (text["rules"], root / rel))
    home = root / ".ai-setup"
    home.mkdir(parents=True, exist_ok=True)
    (home / "lang").write_text(lang + "\n", encoding="utf-8")
    shutil.copyfile(BASE / "manage.py", home / "manage.py")
    for src in sorted((BASE / "madf").rglob("*")):
        if src.suffix in (".py", ".json"):
            dst = home / src.relative_to(BASE)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    print("  MADF  %s" % (home / "madf"))
    # Claude reads .claude/skills. Codex and Antigravity read .agents/skills.
    for src in sorted((BASE / "skills").rglob("*")):
        if src.suffix not in (".md", ".py", ".mjs"):
            continue
        rel = src.relative_to(BASE)
        for tool in (".claude", ".agents"):
            if (home / "disabled" / tool / rel.parts[1]).exists():
                continue
            dst = root / tool / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(localized(lang, rel), dst)
        print("  %s  %s" % (text["skill"], rel.relative_to("skills").as_posix()))

    print("\n[3/3] " + text["check"])
    checks = [("Git", ["git", "--version"], "winget install --id Git.Git -e" if WIN else text["git"])]
    checks += [("%s (%s)" % (label, text["login"]), [cmd, *args], todo) for cmd, label, _, args, todo in VENDORS]
    for label, command, todo in checks:
        exe = shutil.which(command[0])
        try:
            ok = exe and subprocess.run([exe, *command[1:]], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        print("  [%s] %s" % (text["ok"], label) if ok else "  [%s] %s  ->  %s" % (text["todo"], label, todo))
    print("\n" + text["end"])
    print('  %s "%s" doctor\n' % ("python" if WIN else "python3", home / "madf"))


if __name__ == "__main__":
    main()
