"""`madf demo` must work on a computer without any agent, account or earlier setup."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class DemoTest(unittest.TestCase):
    def test_demo_in_every_language(self):
        for lang, caught in (("en", "must be $180"), ("ko", "$180이어야"), ("zh-CN", "应为 $180"), ("ja", "正しくは $180")):
            with self.subTest(lang), tempfile.TemporaryDirectory() as home:
                env = dict(os.environ, AI_SETUP_HOME=home, TMP=home, TEMP=home, TMPDIR=home, PYTHONPATH=str(ROOT))
                env.pop("MADF_DEPTH", None)
                r = subprocess.run([sys.executable, "-m", "madf", "--lang", lang, "demo", "--fast"], cwd=home, env=env,
                                   capture_output=True, encoding="utf-8")
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(caught, r.stdout)               # the reason for the rejection is shown
                self.assertIn("(100 - percent)", r.stdout)     # the edit is the corrected one
                self.assertIn("= $180", r.stdout)              # and running it gives the right total
                self.assertIn("(demo)", r.stdout)              # simulated agents are labelled
                self.assertEqual(os.listdir(home), [])         # nothing is left behind, not even statistics


if __name__ == "__main__":
    unittest.main()
