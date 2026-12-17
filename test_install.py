import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class InstallTest(unittest.TestCase):
    def test_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "source"
            src.mkdir()
            repo = Path(__file__).resolve().parent
            for name in ("install.sh", "install.ps1", "verify.py", "AGENTS.md", "manage.py", "SHA256SUMS"):
                shutil.copy(repo / name, src)
            shutil.copytree(repo / "skills", src / "skills")
            bash = "bash" if os.name != "nt" else r"C:\Program Files\Git\bin\bash.exe"
            for command in ([bash, "install.sh"], ["pwsh", "-NoProfile", "-File", "install.ps1"]):
                home = root / command[-1].split(".")[-1]
                env = dict(os.environ, AI_SETUP_HOME=str(home), AI_SETUP_SKIP_INSTALL="1")
                def run():
                    return subprocess.run(command, cwd=src, env=env, capture_output=True)
                rules = src / "AGENTS.md"
                data = rules.read_bytes()
                rules.write_bytes(data + b"changed")
                self.assertNotEqual(run().returncode, 0)
                self.assertFalse(home.exists())
                rules.write_bytes(data)
                result = run()
                self.assertEqual(result.returncode, 0, result.stderr)
                for tool in (".claude", ".agents"):
                    for file in (src / "skills").rglob("*"):
                        if file.suffix in (".md", ".py", ".mjs"):
                            self.assertEqual(file.read_bytes(), (home / tool / file.relative_to(src)).read_bytes())


if __name__ == "__main__":
    unittest.main()
