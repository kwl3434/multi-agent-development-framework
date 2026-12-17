import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ManagerTest(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d).resolve()
            project = home / "project"
            subprocess.run(["git", "init", "-q", project], check=True)
            name = "simulation-test"
            for tool in [".agents", ".claude"]:
                path = home / tool / "skills" / name
                path.mkdir(parents=True)
                (path / "SKILL.md").write_text("name: simulation-test")
            def run(*args, ok=True):
                r = subprocess.run([sys.executable, str(Path(__file__).with_name("manage.py")), *args],
                                   cwd=project, capture_output=True, encoding="utf8",
                                   env=dict(os.environ, AI_SETUP_HOME=str(home), PYTHONUTF8="1", MADF_LANG="ko"))
                self.assertEqual(r.returncode == 0, ok, r.stderr)
                return r.stdout
            run("disable", "../bad", ok=False)
            run("disable", name)
            run("disable", name)
            run("add", name)
            run("add", name)
            self.assertIn("프로젝트", run("list"))
            self.assertFalse(subprocess.check_output(["git", "status", "--porcelain"], cwd=project))
            run("used", name, name)
            self.assertIn(name + " 1", run("stats"))
            run("enable", name)
            self.assertIn("본문 동일", run("audit"))
            run("remove", name)
            self.assertNotIn("프로젝트", run("list"))
            self.assertTrue((path / "SKILL.md").exists())
            run("disable", name)
            path.mkdir()
            run("enable", name, ok=False)
            self.assertFalse((home / ".agents/skills" / name).exists())


if __name__ == "__main__":
    unittest.main()
