"""The helper scripts bundled with the skills: Korean output for Korean installs, English otherwise."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

SKILLS = Path(__file__).resolve().parent.parent / "skills"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class ScriptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def run_script(self, *args, lang):
        env = dict(os.environ, MADF_LANG=lang, AI_SETUP_HOME=str(self.dir))
        return subprocess.run(args, cwd=self.dir, env=env, capture_output=True, encoding="utf-8")

    def test_compare_live(self):
        (self.dir / "a.html").write_text("hello", encoding="utf-8")
        (self.dir / "b.html").write_text("other!", encoding="utf-8")
        server = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: Quiet(*a, directory=str(self.dir)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = "http://127.0.0.1:%d/a.html" % server.server_port
        script = str(SKILLS / "safe-deploy/scripts/compare_live.py")
        for lang, same, different in (("ko", "같음 (5바이트", "다름"), ("en", "match (5 bytes", "different"), ("ja", "match", "different"), ("", "같음", "다름")):
            r = self.run_script(sys.executable, script, url, "a.html", "1", lang=lang)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(same, r.stdout)
            r = self.run_script(sys.executable, script, url, "b.html", "1", lang=lang)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn(different, r.stdout)

    def test_check_quotes(self):
        (self.dir / "r.json").write_text(json.dumps([{"id": 1, "field": "f", "value": "5", "url": "https://x.test", "quote": "a"}]), encoding="utf-8")
        for lang, text in (("ko", "문구가 짧음 1"), ("zh-CN", "quote too short 1")):
            r = self.run_script(sys.executable, str(SKILLS / "verified-research/scripts/check_quotes.py"), "r.json", lang=lang)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(text, r.stdout)

    def test_check_quotes_reads_agy_output(self):
        fact = {"id": 1, "field": "f", "value": "5", "url": "https://x.test", "quote": "a"}
        (self.dir / "agy.json").write_text(json.dumps({"status": "SUCCESS", "response": "", "structured_output": {"facts": [fact]}}), encoding="utf-8")
        r = self.run_script(sys.executable, str(SKILLS / "verified-research/scripts/check_quotes.py"), "agy.json", lang="ko")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("문구가 짧음 1", r.stdout)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_walk_usage(self):
        script = str(SKILLS / "web-walkthrough/scripts/walk.mjs")
        for lang, text in (("ko", "주소가 잘못됐습니다"), ("en", "Invalid address")):
            r = self.run_script("node", script, "f.mjs", "--url", "nope", "--out", "o", lang=lang)
            self.assertEqual(r.returncode, 2)
            self.assertIn(text, r.stderr)


if __name__ == "__main__":
    unittest.main()
