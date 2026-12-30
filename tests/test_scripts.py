"""The helper scripts bundled with the skills: Korean output for Korean installs, English otherwise."""
from array import array
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import zipfile
import zlib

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

    def bundle(self, *extra):
        """A minimal app bundle: the manifest as aapt.pb.XmlNode, plus one code file."""
        def field(number, data):
            size, head = len(data), bytes([number << 3 | 2])
            return head + (bytes([size]) if size < 128 else bytes([size & 127 | 128, size >> 7])) + data

        def element(name, attributes, child=b""):
            body = b"".join(field(4, field(2, k.encode()) + field(3, v.encode())) for k, v in attributes.items())
            return field(1, field(3, name.encode()) + body + child)

        manifest = element("manifest", {"package": "com.a.b", "versionName": "1.2.0", "versionCode": "12"}, field(5, element("application", {"label": "x"})))
        path = self.dir / "app.aab"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("base/manifest/AndroidManifest.xml", manifest)
            z.writestr("base/dex/classes.dex", b"\n".join(extra))
        return path

    def test_release_check(self):
        script, real = str(SKILLS / "android-test-release/scripts/release_kit.py"), b"ca-app-pub-1111111111111111/2222222222"
        (self.dir / "ids").write_bytes(b"unit=" + real)
        (self.dir / "notes.txt").write_text("<ko-KR>\nhello\n</ko-KR>\n", encoding="utf-8")
        run = lambda *a, lang="ko": self.run_script(sys.executable, script, "check", "app.aab", *a, lang=lang)
        self.bundle(real)
        r = run("--package", "com.a.b", "--version", "1.2.0", "--code", "12", "--ids", "ids", "--notes", "notes.txt")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("com.a.b  1.2.0 (12)", r.stdout)
        self.assertIn("ko-KR 5", r.stdout)
        self.assertNotIn("1111111111111111", r.stdout)
        self.assertEqual(run("--code", "13").returncode, 1)
        (self.dir / "notes.txt").write_text("<ko-KR>\n" + "a" * 501 + "\n</ko-KR>", encoding="utf-8")
        self.assertIn("501 > 500", run("--notes", "notes.txt").stdout)
        self.bundle(real, b"ca-app-pub-3940256099942544/5224354917")
        r = run("--ids", "ids", lang="en")
        self.assertEqual(r.returncode, 1)
        self.assertIn("NG no Google test ad IDs", r.stdout)

    def test_release_kit(self):
        script = str(SKILLS / "android-test-release/scripts/release_kit.py")
        self.bundle()
        for lang in ("ko", "en"):
            r = self.run_script(sys.executable, script, "kit", "app.aab", "out-" + lang, "--name", "a-1.2.0-12", "--key", "~/keys/up.jks", lang=lang)
            self.assertEqual(r.returncode, 0, r.stderr)
            ps1, sh = (self.dir / ("out-" + lang) / "sign.ps1").read_bytes(), (self.dir / ("out-" + lang) / "sign.sh").read_text(encoding="utf-8")
            self.assertTrue(ps1.startswith(b"\xef\xbb\xbf"))
            self.assertIn(b"%USERPROFILE%\\keys\\up.jks", ps1)
            self.assertIn("$HOME/keys/up.jks", sh)
            self.assertFalse(re.search("@[A-Z]+@", ps1.decode("utf-8") + sh))
        again = self.run_script(sys.executable, script, "kit", "app.aab", "out-ko", "--name", "b", "--key", "k.jks", lang="en")
        self.assertIn("not empty", again.stderr)
        self.assertNotEqual(self.run_script(sys.executable, script, "kit", "app.aab", "n", "--name", "a'b", "--key", "k.jks", lang="en").returncode, 0)

    def test_phone_guard_and_board(self):
        spec = importlib.util.spec_from_file_location("phone", SKILLS / "android-emulator/scripts/phone.py")
        phone = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(phone)
        frame = struct.pack("<IIII", 4, 6, 1, 0) + bytes([10, 20, 30, 255]) * 24
        answers = {"devices": "List of devices attached\nemulator-5610\tdevice\n", "emu": "mine\nOK"}
        with mock.patch.object(phone, "adb", lambda *a, raw=False, **k: frame if raw else answers.get(a[0], "")):
            phone.guard("emulator-5610", "mine")
            for serial, avd in (("emulator-5610", "other"), ("emulator-5600", "mine")):
                with self.assertRaises(SystemExit):
                    phone.guard(serial, avd)
            shot = phone.screen("emulator-5610", 2)
        self.assertEqual((len(shot), len(shot[0])), (3, 8))
        phone.board([shot] * 3, 2, self.dir / "b.png")
        data = (self.dir / "b.png").read_bytes()
        wide, tall = struct.unpack(">II", data[16:24])
        self.assertEqual((wide, tall), (2 * 10 + 8, 2 * 11 + 8))
        size = struct.unpack(">I", data[33:37])[0]
        self.assertEqual(len(zlib.decompress(data[41:41 + size])), tall * (wide * 4 + 1))

    def test_song_check(self):
        script = str(SKILLS / "game-music/scripts/song_check.py")

        def write(name, samples):
            with wave.open(str(self.dir / name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(8000)
                w.writeframes(array("h", samples).tobytes())

        tone = [int(9000 * math.sin(2 * math.pi * 200 * i / 8000)) for i in range(8000 * 4)]
        write("good.wav", tone)
        write("gap.wav", tone + [0] * 2400)
        write("click.wav", tone[:-30])
        r = self.run_script(sys.executable, script, "good.wav", "--clips", "clips", lang="en")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(list((self.dir / "clips").iterdir())), 2)
        self.assertIn("deliberately broken", r.stdout)
        self.assertIn("silence at the loop point", self.run_script(sys.executable, script, "gap.wav", lang="en").stdout)
        self.assertIn("may click", self.run_script(sys.executable, script, "click.wav", lang="en").stdout)
        self.assertEqual(self.run_script(sys.executable, script, "gap.wav", "--loop", "0,4", lang="en").returncode, 0)

    def test_words_check(self):
        script = str(SKILLS / "app-i18n/scripts/words_check.py")
        write = lambda name, data: (self.dir / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        write("ko.json", {"a": {"b": "{n}개 남음"}, "c": "시작"})
        write("en.json", {"a": {"b": "{n} left"}, "c": "Start"})
        self.assertEqual(self.run_script(sys.executable, script, "ko.json", "en.json", lang="ko").returncode, 0)
        write("ja.json", {"a": {"b": "残り{m}"}, "d": "시작"})
        r = self.run_script(sys.executable, script, "ko.json", "ja.json", lang="en")
        self.assertEqual(r.returncode, 1)
        for text in ("missing: c", "not in the source: d", "placeholders differ: a.b", "letters of another language: d"):
            self.assertIn(text, r.stdout)
        write("en.json", {"{n}개": "{n:m} left", "시작": "Start"})
        write("ja.json", {"{n}개": "残り{n}"})
        self.assertIn("missing: 시작", self.run_script(sys.executable, script, "--keys", "ko", "en.json", "ja.json", lang="en").stdout)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow is not installed")
    def test_sheet(self):
        from PIL import Image, ImageDraw
        script, im = str(SKILLS / "character-art/scripts/sheet.py"), Image.new("RGB", (400, 200), "#ff00ff")
        draw = ImageDraw.Draw(im)
        for x in range(4):
            draw.rectangle((x * 100 + 30, 20 + x * 5, x * 100 + 70, 80), fill="#203040")
            draw.rectangle((x * 100 + 30, 120, x * 100 + (99 if x == 2 else 70), 180), fill="#806020")
        im.save(self.dir / "s.png")
        r = self.run_script(sys.executable, script, "cut", "s.png", "o", "--names", "a,b", "--cell", "60x50", "--body", "40", lang="en")
        self.assertEqual(r.returncode, 1)
        self.assertIn("OK a.png", r.stdout)
        self.assertIn("NG b.png pose 3 touches its cell edge", r.stdout)
        strip = Image.open(self.dir / "o/a.png")
        self.assertEqual(strip.size, (240, 50))
        self.assertEqual([strip.crop((x * 60, 0, x * 60 + 60, 50)).getbbox()[3] for x in range(4)], [49] * 4)
        self.assertEqual(self.run_script(sys.executable, script, "board", "b.png", "o/a.png", "o/b.png", lang="en").returncode, 0)

    @unittest.skipUnless(shutil.which(os.getenv("BLENDER_PATH") or "blender"), "Blender is not installed")
    def test_prop_example(self):
        script = str(SKILLS / "blender-3d/scripts/prop_example.py")
        command = [shutil.which(os.getenv("BLENDER_PATH") or "blender"), "--background", "--factory-startup",
                   "--python-exit-code", "1", "--python", script]
        self.assertEqual(subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=120).returncode, 1)
        r = subprocess.run(command + ["--", str(self.dir / "out")], stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        for name, size in (("big", 512), ("small", 48)):
            data = (self.dir / "out" / (name + ".png")).read_bytes()
            self.assertEqual(struct.unpack(">II", data[16:24]), (size, size))
        self.assertEqual((self.dir / "out/mug.glb").read_bytes()[:4], b"glTF")
        self.assertTrue((self.dir / "out/mug.blend").is_file())


if __name__ == "__main__":
    unittest.main()
