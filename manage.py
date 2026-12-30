"""Local skills manager. Python 3.9+, standard library only."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
import hashlib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

HOME = Path(os.getenv("AI_SETUP_HOME") or Path.home()).resolve()
BASE = HOME / ".ai-setup"
TOOLS = (".agents", ".claude")
NAMES = ("agy-design android-emulator android-test-release app-i18n aseprite-pixel blender-3d character-art data-license "
         "design-review feedback-apply game-balance game-music madf play-store-launch project-handoff safe-deploy simulation-test verified-research web-walkthrough").split()


# Korean source text: [English, Simplified Chinese, Japanese]
TEXT = {
    "연결된 경로는 수정하지 않습니다: {}": ["Linked paths are not modified: {}", "不会修改链接路径：{}", "リンクされたパスは変更しません: {}"],
    "원본 누락 또는 대상 충돌: {} -> {}": ["Source missing or target exists: {} -> {}", "源缺失或目标已存在：{} -> {}", "元がないか、移動先が既にあります: {} -> {}"],
    "Git 프로젝트 최상위 폴더를 지정하세요.": ["Use the top folder of a Git project.", "请指定 Git 项目的顶层目录。", "Git プロジェクトの最上位フォルダーを指定してください。"],
    "Git에서 이미 관리 중: {}": ["Already tracked by Git: {}", "已由 Git 管理：{}", "すでに Git で管理されています: {}"],
    "직접 설치한 폴더 보호: {}": ["Not created by this manager, left alone: {}", "非本工具创建，保持不变：{}", "このツールで作成していないため保護します: {}"],
    "먼저 disable {} 실행 후 프로젝트에 추가하세요.": ["Run disable {} first, then add it to the project.", "请先运行 disable {}，再添加到项目。", "先に disable {} を実行してから、プロジェクトに追加してください。"],
    "기존 폴더 보호: {}": ["Existing folder left alone: {}", "保留现有文件夹：{}", "既存のフォルダーを保護します: {}"],
    "Git 제외 설정 확인 실패": ["Could not confirm the Git exclude rule", "无法确认 Git 排除规则", "Git の除外設定を確認できませんでした"],
    "개": ["found", "个", "件"],
    "본문 동일": ["same content", "内容相同", "内容が同じ"],
    "본문 다름": ["different content", "内容不同", "内容が異なる"],
    "스킬 이름 또는 기간을 확인하세요.": ["Check the skill name or the number of days.", "请检查技能名称或天数。", "スキル名または日数を確認してください。"],
    "이 명령에는 이름이 필요 없습니다.": ["This command takes no names.", "此命令不需要名称。", "このコマンドに名前は不要です。"],
    "스킬 이름이 필요합니다.": ["A skill name is required.", "需要技能名称。", "スキル名が必要です。"],
    "공통": ["global", "全局", "共通"],
    "프로젝트": ["project", "项目", "プロジェクト"],
    "꺼짐": ["off", "已停用", "オフ"],
    "없음": ["none", "无", "なし"],
}


def language():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from madf.i18n import detect
        return detect()
    except ImportError:  # manage.py copied on its own, as before MADF
        return "ko"
    finally:
        sys.path.pop(0)


LANG = language()


def t(text, *values):
    if LANG != "ko":
        text = TEXT[text][("en", "zh-CN", "ja").index(LANG)]
    return text.format(*values)


def check(path):
    if path.resolve() != path or path.is_symlink():
        raise SystemExit(t("연결된 경로는 수정하지 않습니다: {}", path))


def move_pairs(pairs):
    for src, dst in pairs:
        check(src)
        check(dst)
        if not (src / "SKILL.md").is_file() or dst.exists():
            raise SystemExit(t("원본 누락 또는 대상 충돌: {} -> {}", src, dst))
    done = []
    try:
        for src, dst in pairs:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            done.append((src, dst))
    except Exception:
        for src, dst in reversed(done):
            shutil.move(str(dst), str(src))
        raise


def toggle(name, enable):
    pairs = []
    for tool in TOOLS:
        active = HOME / tool / "skills" / name
        off = BASE / "disabled" / tool / name
        src, dst = (off, active) if enable else (active, off)
        if not src.exists() and (dst / "SKILL.md").is_file():
            continue
        pairs.append((src, dst))
    move_pairs(pairs)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], encoding="utf8").strip()


def project(root, name, remove):
    if root == HOME or Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root:
        raise SystemExit(t("Git 프로젝트 최상위 폴더를 지정하세요."))
    exclude = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
    check(exclude)
    pairs = []
    rules = []
    for tool in TOOLS:
        rel = f"{tool}/skills/{name}"
        dest = root / rel
        check(dest)
        if git(root, "ls-files", "--", rel):
            raise SystemExit(t("Git에서 이미 관리 중: {}", rel))
        if remove:
            if dest.exists():
                marker = dest / ".ai-setup-local"
                if not marker.is_file() or marker.read_text() != name:
                    raise SystemExit(t("직접 설치한 폴더 보호: {}", dest))
                pairs.append((dest, tool))
            continue
        src = BASE / "disabled" / tool / name
        check(src)
        if not (src / "SKILL.md").is_file():
            raise SystemExit(t("먼저 disable {} 실행 후 프로젝트에 추가하세요.", name))
        if dest.exists():
            if (dest / ".ai-setup-local").is_file() and (dest / "SKILL.md").is_file():
                continue
            raise SystemExit(t("기존 폴더 보호: {}", dest))
        for child in src.rglob("*"):
            check(child)
        pairs.append((src, dest))
        rules.append(f"/{rel}/")
    if not pairs:
        return
    if remove:
        BASE.mkdir(parents=True, exist_ok=True)
        backup = Path(tempfile.mkdtemp(dir=BASE, prefix="removed-"))
        move_pairs([(dest, backup / tool / name) for dest, tool in pairs])
        print(backup)
        return
    exclude.parent.mkdir(parents=True, exist_ok=True)
    old = exclude.read_text(encoding="utf8").splitlines() if exclude.exists() else []
    with exclude.open("a", encoding="utf8") as stream:
        for rule in rules:
            if rule not in old:
                stream.write("\n" + rule + "\n")
    for src, dest in pairs:
        rel = (dest / "SKILL.md").relative_to(root).as_posix()
        if git(root, "check-ignore", "--", rel) != rel:
            raise SystemExit(t("Git 제외 설정 확인 실패"))
    for src, dest in pairs:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            stage = Path(tmp) / name
            shutil.copytree(src, stage)
            (stage / ".ai-setup-local").write_text(name)
            stage.rename(dest)


def audit(root):
    for tool in TOOLS:
        found = defaultdict(list)
        for base in dict.fromkeys([HOME, root]):
            for f in (base / tool / "skills").rglob("SKILL.md"):
                content = f.read_bytes()
                m = re.search(rb"(?m)^name:\s*([^\r\n]+)", content)
                name = m[1].decode("utf8", "replace").strip(" '\"") if m else f.parent.name
                found[name].append((f, hashlib.sha256(content).digest()))
        print(tool, sum(map(len, found.values())), t("개"))
        for name, entries in sorted(found.items()):
            if len(entries) > 1:
                kind = t("본문 동일") if len(set(h for _, h in entries)) == 1 else t("본문 다름")
                print(name, kind, *[str(f) for f, _ in entries], sep="\n  ")


def usage(names, days):
    BASE.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(BASE / "counts.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS counts(day TEXT,name TEXT,n INTEGER,PRIMARY KEY(day,name))")
        if names:
            for name in set(names):
                db.execute("INSERT INTO counts VALUES(?,?,1) ON CONFLICT(day,name) DO UPDATE SET n=n+1",
                           (date.today().isoformat(), name))
        else:
            start = (date.today() - timedelta(days=days-1)).isoformat()
            counts = dict(db.execute("SELECT name,SUM(n) FROM counts WHERE day>=? GROUP BY name", (start,)))
            for name in sorted(NAMES, key=lambda n: -counts.get(n, 0)):
                print(name, counts.get(name, 0))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser()
    p.add_argument("action", choices="list audit disable enable add remove used stats".split())
    p.add_argument("names", nargs="*")
    p.add_argument("--project", type=Path, default=Path.cwd())
    p.add_argument("--days", type=int, default=30)
    a = p.parse_args()
    root = a.project.resolve()
    check(BASE)
    if any(n not in NAMES for n in a.names) or not 1 <= a.days <= 36500:
        p.error(t("스킬 이름 또는 기간을 확인하세요."))
    if a.action in ("list", "audit", "stats") and a.names:
        p.error(t("이 명령에는 이름이 필요 없습니다."))
    if a.action == "list":
        for n in NAMES:
            states = []
            for tool in TOOLS:
                suffix = Path(n) / "SKILL.md"
                state = []
                if (HOME / tool / "skills" / suffix).is_file():
                    state.append(t("공통"))
                if root != HOME and (root / tool / "skills" / suffix).is_file():
                    state.append(t("프로젝트"))
                if not state and (BASE / "disabled" / tool / suffix).is_file():
                    state.append(t("꺼짐"))
                states.append(tool + "=" + ("+".join(state) or t("없음")))
            print(n, *states)
    elif a.action == "audit":
        audit(root)
    elif a.action == "stats":
        usage([], a.days)
    elif not a.names:
        p.error(t("스킬 이름이 필요합니다."))
    elif a.action == "used":
        usage(a.names, a.days)
    else:
        for name in a.names:
            if a.action in ("disable", "enable"):
                toggle(name, a.action == "enable")
            else:
                project(root, name, a.action == "remove")
            print(a.action, name)


if __name__ == "__main__":
    main()
