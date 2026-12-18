import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parent


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / "source"
        self.src.mkdir()
        for name in ("install.sh", "install.ps1", "install.py", "verify.py", "AGENTS.md", "manage.py", "SHA256SUMS"):
            shutil.copy(REPO / name, self.src)
        for name in ("skills", "madf", "i18n"):
            shutil.copytree(REPO / name, self.src / name, ignore=shutil.ignore_patterns("__pycache__"))

    def env(self, home, lang):
        return dict(os.environ, AI_SETUP_HOME=str(home), AI_SETUP_SKIP_INSTALL="1", MADF_LANG=lang, LC_ALL="C", PYTHONDONTWRITEBYTECODE="1")

    def install(self, home, lang="ko"):
        r = subprocess.run([sys.executable, "-I", "install.py"], cwd=self.src, env=self.env(home, lang), capture_output=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_install(self):
        bash = "bash" if os.name != "nt" else r"C:\Program Files\Git\bin\bash.exe"
        commands = [[bash, "install.sh"]]
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if shell:
            commands.append([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "install.ps1"])
        for command in commands:
            home = self.root / command[-1].split(".")[-1]

            def run():
                return subprocess.run(command, cwd=self.src, env=self.env(home, "ko"), capture_output=True)
            rules = self.src / "AGENTS.md"
            data = rules.read_bytes()
            rules.write_bytes(data + b"changed")
            self.assertNotEqual(run().returncode, 0)
            self.assertFalse(home.exists())
            rules.write_bytes(data)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            for tool in (".claude", ".agents"):
                for file in (self.src / "skills").rglob("*"):
                    if file.suffix in (".md", ".py", ".mjs"):
                        self.assertEqual(file.read_bytes(), (home / tool / file.relative_to(self.src)).read_bytes())

    def test_upgrade_keeps_user_content(self):
        """An existing Korean ai-setup installation stays Korean, keeps the user's text and respects disabled skills."""
        home = self.root / "home"
        rules = home / ".claude/CLAUDE.md"
        rules.parent.mkdir(parents=True)
        rules.write_bytes("내 규칙\r\n\r\n<!-- ai-setup:start -->\n## 공통 작업 방식\n옛 내용\n<!-- ai-setup:end -->\n끝 줄\n".encode("utf-8"))
        (home / ".ai-setup/disabled/.claude/design-review").mkdir(parents=True)
        (home / ".ai-setup/counts.db").write_bytes(b"keep")
        self.install(home, "")
        text = rules.read_bytes().decode("utf-8")
        self.assertTrue(text.startswith("내 규칙\r\n"))
        self.assertTrue(text.endswith("<!-- ai-setup:end -->\n끝 줄\n"))
        self.assertIn("쉬운 한국어", text)
        self.assertNotIn("옛 내용", text)
        self.assertIn("옛 내용", (home / ".claude/CLAUDE.md.ai-setup.bak").read_text(encoding="utf-8"))
        self.assertFalse((home / ".claude/skills/design-review").exists())
        self.assertTrue((home / ".agents/skills/design-review/SKILL.md").exists())
        self.assertEqual((home / ".ai-setup/counts.db").read_bytes(), b"keep")
        before = text
        self.install(home, "")
        self.assertEqual(rules.read_bytes().decode("utf-8"), before)

    def test_languages(self):
        for lang, rule, skill_list in (("en", "plain English", "global"), ("zh-CN", "简体中文", "全局"), ("ja", "日本語", "共通"), ("ko", "한국어", "공통")):
            home = self.root / lang
            self.install(home, lang)
            self.assertIn(rule, (home / ".codex/AGENTS.md").read_text(encoding="utf-8"))
            env = self.env(home, "")  # the choice was saved at install time
            for command, expected in ((["madf", "skills", "list"], skill_list), (["manage.py", "list"], skill_list), (["madf", "stats"], "")):
                r = subprocess.run([sys.executable, str(home / ".ai-setup" / command[0]), *command[1:]], cwd=self.root, env=env,
                                   capture_output=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn(expected, r.stdout)


if __name__ == "__main__":
    unittest.main()
