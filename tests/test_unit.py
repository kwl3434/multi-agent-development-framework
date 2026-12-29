"""Unit tests: plans, routing, secrets, adapters, languages."""
import json
import os
from pathlib import Path
import re
import string
import tempfile
import unittest
from unittest import mock

from madf import agents, i18n, plan, security

ROOT = Path(__file__).resolve().parent.parent
FAKE_KEY = "sk-" + "a1B2" * 8


def one(**extra):
    return {"tasks": [{"id": "a", "prompt": "do it", **extra}]}


class PlanTest(unittest.TestCase):
    def test_invalid_plans(self):
        two = lambda x, y: {"tasks": [{"id": "a", "prompt": "p", "depends_on": x}, {"id": "b", "prompt": "p", "depends_on": y}]}
        for bad in (None, [], {}, {"tasks": []}, {"tasks": [5]}, one(typo=1), {**one(), "extra": 1}, one(id="../x"), one(prompt=" "),
                    one(type="magic"), one(agent="other"), one(access="exec"), one(retries=99), one(retries=True), one(timeout=0),
                    one(verify=["rm -rf /"]), one(verify=[[]]), one(files=["a"]), one(access="write", files=["../a"]),
                    one(access="write", files=["C:/a"]), one(access="write", files=["/etc/passwd"]), one(expect={"nope": 1}),
                    one(review="yes"), one(depends_on=["zzz"]), two(["b"], ["a"]), two(["a"], []), {"version": 2, **one()}):
            with self.subTest(bad=bad), self.assertRaises(plan.PlanError):
                plan.load(bad)

    def test_round_trip(self):
        p = plan.load(one(access="write", files=["src/*"], verify=[["python", "-V"]]))
        self.assertEqual(plan.load(json.loads(p.to_json())), p)

    def test_examples(self):
        for path in [*(ROOT / "examples").glob("*.json"), ROOT / "examples/meeting-planner/plan.json"]:
            data = json.loads(path.read_text(encoding="utf-8"))
            if "tasks" in data:
                plan.load(data)

    def test_classify_in_four_languages(self):
        for text, kind in (("Design a landing page layout", "design"), ("로그인 화면 디자인을 다듬어줘", "design"), ("设计登录界面", "design"),
                           ("ログイン画面のデザインを改善", "design"), ("경쟁 서비스 10곳을 조사해줘", "research"), ("调查竞争产品", "research"),
                           ("競合サービスを調査して", "research"), ("Fix the bug in parser code", "implement"), ("버그를 수정해줘", "implement"),
                           ("修复这个错误", "implement"), ("バグを修正して", "implement"), ("Review this change", "review"), ("hello", "general")):
            self.assertEqual(plan.classify(text), kind, text)

    def test_candidates(self):
        t = lambda **k: plan.load(one(**k)).tasks[0]
        self.assertEqual(plan.candidates(t(type="design"))[0], "antigravity")
        self.assertEqual(plan.candidates(t(type="design", agent="codex")), ["codex", "antigravity", "claude"])
        self.assertEqual(plan.candidates(t(agent="codex", fallback=False)), ["codex"])
        self.assertEqual(plan.candidates(t(type="docs"), {"docs": ["codex"]}), ["codex"])

    def test_research_routing(self):
        prices = plan.Task("a", "경쟁 서비스 10곳의 가격을 조사해줘")
        self.assertEqual(prices.routed_type(), "research")
        self.assertEqual(plan.candidates(prices), ["codex", "claude", "antigravity"])
        scraping = plan.Task("a", "Research Python libraries for screen-scraping", type="research")
        self.assertEqual(plan.candidates(scraping)[0], "codex")
        for prompt, kind in (
            ("경쟁 앱의 로그인 화면과 사용 흐름 사례를 조사해줘", "research"),
            ("사용 흐름을 조사해줘", "auto"),
            ("Research checkout user flows", "auto"),
            ("Compare login screens", "auto"),
            ("競合アプリのユーザーフローを調査して", "auto"),
            ("调查竞品的用户流程", "auto"),
            ("경쟁 앱의 UI/UX를 조사해줘", "research"),
        ):
            with self.subTest(prompt=prompt):
                task = plan.Task("a", prompt, type=kind)
                self.assertEqual(task.routed_type(), "research")
                self.assertEqual(plan.candidates(task), ["antigravity", "codex", "claude"])

    def test_research_overrides(self):
        task = plan.Task("a", "Research UI layouts", type="research")
        routes = {"research": ["claude", "codex"]}
        self.assertEqual(plan.candidates(task, routes), ["claude", "codex"])
        task.agent = "codex"
        self.assertEqual(plan.candidates(task), ["codex", "antigravity", "claude"])
        self.assertEqual(plan.candidates(task, routes), ["codex", "claude"])

    def test_extract_json(self):
        self.assertEqual(plan.extract_json('x {bad} {"a":1} ```{"verdict":"approve"}```', "verdict"), {"verdict": "approve"})
        self.assertIsNone(plan.extract_json("{ nothing", "verdict"))


class SkillPlanTest(unittest.TestCase):
    def test_localized_plans(self):
        for root in [ROOT, *(ROOT / "i18n" / lang for lang in i18n.LANGS if lang != "ko")]:
            with self.subTest(root=root):
                skill = (root / "skills/madf/SKILL.md").read_text(encoding="utf-8")
                examples = re.findall(r"```json\s+(.*?)```", skill, re.S)
                self.assertTrue(examples)
                for example in examples:
                    tasks = plan.load(json.loads(example)).tasks
                    owners = {task.id: plan.candidates(task)[0] for task in tasks}
                    self.assertNotEqual(owners["tests"], owners["build"])


class SecurityTest(unittest.TestCase):
    def test_redact(self):
        with mock.patch.dict(os.environ, {"MY_SERVICE_TOKEN": "correct-horse-battery"}):
            text = security.redact("a %s b correct-horse-battery c ghp_%s" % (FAKE_KEY, "x" * 36))
        self.assertEqual(text, "a [REDACTED] b [REDACTED] c [REDACTED]")
        self.assertFalse(security.has_secret("an ordinary sentence about skills and tokens"))

    def test_child_env(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "x", "ANTHROPIC_API_KEY": "y", "DB_PASSWORD": "z", "PLAIN": "p"}):
            env = agents.Codex().env()
        self.assertIn("OPENAI_API_KEY", env)
        self.assertIn("PLAIN", env)
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("DB_PASSWORD", env)
        self.assertEqual(env["MADF_DEPTH"], "1")

    def test_argv(self):
        for bad in (["x", "--dangerously-skip-permissions"], ["x", "--permission-mode", "bypassPermissions"], ["x", "-s", "danger-full-access"]):
            with self.assertRaises(security.SecurityError):
                security.check_argv(bad)
        security.check_argv(["agy", "-p", "explain why --dangerously flags are bad"])
        with mock.patch.object(security.os, "name", "nt"), self.assertRaises(security.SecurityError):
            security.check_argv(["npm.cmd", "a&calc"])

    def test_policy(self):
        write = plan.load(one(access="write")).tasks
        check = plan.load(one(verify=[["python", "-m", "unittest"]])).tasks
        with self.assertRaises(security.SecurityError):
            security.check_policy(write, {"max_access": "read"})
        with self.assertRaises(security.SecurityError):
            security.check_policy(check, {"allow_verify": [["npm", "test"]]})
        security.check_policy(check, {"allow_verify": [["python", "-m"]]})
        self.assertEqual(security.required_approvals(write + check), {"write", "run"})


class ScratchTest(unittest.TestCase):
    def test_only_named_folders(self):
        row = {"id": "a", "prompt": "p", "access": "write"}
        self.assertEqual(plan.load({"tasks": [{**row, "scratch": [".cache/*", "build/out/*"]}]}).tasks[0].scratch, [".cache/*", "build/out/*"])
        for bad in ("*", "*/x", ".env", ".git/*", ".GIT/hooks/*", "../x/*", "/tmp/*", "C:/x/*", "./.env", "[.]env/x", "?env/*"):
            with self.subTest(bad=bad), self.assertRaises(plan.PlanError):
                plan.load({"tasks": [{**row, "scratch": [bad]}]})
        with self.assertRaises(plan.PlanError):
            plan.load({"tasks": [{"id": "a", "prompt": "p", "scratch": [".cache/*"]}]})


class AdapterTest(unittest.TestCase):
    def test_commands_stay_inside_their_limits(self):
        for cls in agents.AGENTS.values():
            for access in ("read", "write"):
                args, stdin = cls().command(access, ROOT, "PROMPT", 1.0)
                security.check_argv([cls.binary, *args])
                self.assertTrue(stdin == "PROMPT" or "PROMPT" in args)
        read = " ".join(agents.Claude().command("read", ROOT, "", None)[0])
        self.assertNotRegex(read, "Bash|Edit|Write|acceptEdits")
        self.assertIn("read-only", agents.Codex().command("read", ROOT, "", None)[0])
        self.assertIn("plan", agents.Antigravity().command("read", ROOT, "", None)[0])

    def test_errors(self):
        for text, kind in (("HTTP 429 Too many", "rate_limit"), ("Rate limit reached, try again in 20s", "rate_limit"),
                           ("code 429: Individual quota reached. Resets in 145h29m33s.", "quota"), ("Not logged in. Please run /login", "auth"), ("boom", "crash"),
                           ('a tool required the "read_file" permission that headless mode cannot prompt for, so it was auto-denied', "permission")):
            self.assertEqual(agents.classify(text), kind)

    def test_claude_limit_in_result(self):
        for period in ("", "daily ", "weekly ", "monthly ", "5-hour "):
            message = "You've hit your " + period + "limit"
            for failed in (True, False):
                with self.subTest(period=period, failed=failed):
                    raw = json.dumps({"subtype": "success", "is_error": failed, "result": message})
                    result = agents.Claude().parse(raw)
                    self.assertEqual(result.error, "quota" if failed else "")
                    self.assertEqual(result.text, message)

    def test_claude_empty_or_noisy_output(self):
        # An empty stdout used to raise IndexError and stop the whole run as an internal error.
        self.assertEqual(agents.Claude().parse("").text, "")
        self.assertEqual(agents.Claude().parse("  \n").error, "")
        ok = '{"type":"result","subtype":"success","is_error":false,"result":"done","usage":{"output_tokens":3}}'
        self.assertEqual(agents.Claude().parse(ok + "\nwarning: something\n").text, "done")
        with self.assertRaises(ValueError):
            agents.Claude().parse("Segmentation fault")

    def test_empty_output_is_a_task_error_not_a_crash(self):
        raw = mock.Mock(out="", err="", code=0, cancelled=False, timed_out=False)
        a = agents.Claude()
        with mock.patch.object(a, "base", return_value=["claude"]), mock.patch.object(agents.process, "run", return_value=raw):
            r = a.invoke("hi", "write", ROOT)
        self.assertEqual(r.error, "empty")
        raw.code = 1
        raw.err = "Killed"
        with mock.patch.object(a, "base", return_value=["claude"]), mock.patch.object(agents.process, "run", return_value=raw):
            self.assertEqual(a.invoke("hi", "write", ROOT).error, "crash")
        with mock.patch.object(a, "base", return_value=["claude"]), \
                mock.patch.object(a, "parse", side_effect=IndexError("x")), mock.patch.object(agents.process, "run", return_value=raw):
            self.assertEqual(a.invoke("hi", "write", ROOT).error, "bad_output")

    def test_price(self):
        a = agents.Codex({"price": {"input": 2, "cached": 1, "output": 10}})
        r = agents.Result(input_tokens=3_000_000, cached_tokens=1_000_000, output_tokens=100_000)
        a._price(r)
        self.assertEqual((r.cost, r.cost_source), (6.0, "estimated"))
        with self.assertRaises(security.SecurityError):
            agents.Codex({"model": "x & calc"})


class LanguageTest(unittest.TestCase):
    def test_messages_match(self):
        fields = lambda s: sorted(f for _, f, _, _ in string.Formatter().parse(s) if f)
        base = json.loads((ROOT / "madf/locales/en.json").read_text(encoding="utf-8"))
        for lang in i18n.LANGS:
            table = json.loads((ROOT / f"madf/locales/{lang}.json").read_text(encoding="utf-8"))
            self.assertEqual(table.keys(), base.keys(), lang)
            for k in base:
                self.assertEqual(fields(table[k]), fields(base[k]), (lang, k))
        install = json.loads((ROOT / "i18n/install.json").read_text(encoding="utf-8"))
        self.assertEqual(set(install), set(i18n.LANGS))
        self.assertEqual(len({tuple(sorted(v)) for v in install.values()}), 1)

    def test_error_kinds_have_text(self):
        source = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "madf").glob("*.py"))
        kinds = set(re.findall(r'error="(\w+)"|return "(\w+)", ', source))
        table = i18n.Messages("en").table
        for pair in kinds:
            self.assertIn("err_" + "".join(pair), table)

    def test_detect(self):
        for value, lang in (("ko_KR.UTF-8", "ko"), ("ja-JP", "ja"), ("zh_Hans_CN", "zh-CN"), ("en_US", "en"), ("fr_FR", None), ("C", None)):
            self.assertEqual(i18n.normalize(value), lang)
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"MADF_LANG": ""}):
            (Path(d) / ".claude").mkdir()
            (Path(d) / ".claude/CLAUDE.md").write_text("<!-- ai-setup:start -->\n## 공통 작업 방식\n", encoding="utf-8")
            self.assertEqual(i18n.detect(d), "ko")
            (Path(d) / ".ai-setup").mkdir()
            (Path(d) / ".ai-setup/lang").write_text("ja\n", encoding="utf-8")
            self.assertEqual(i18n.detect(d), "ja")

    def test_translated_files(self):
        for lang in ("en", "zh-CN", "ja"):
            for src in (ROOT / "skills").rglob("SKILL.md"):
                with self.subTest(lang=lang, skill=src.parent.name):
                    path = ROOT / "i18n" / lang / src.relative_to(ROOT)
                    self.assertTrue(path.is_file())
                    a, b = src.read_text(encoding="utf-8"), path.read_text(encoding="utf-8")
                    name = lambda s: re.search(r"(?m)^name: (.+)$", s)[1]
                    self.assertEqual(name(a), name(b))
                    self.assertRegex(b, r"\A---\nname: .+\ndescription: .+\n---\n")
                    self.assertEqual(a.count("```"), b.count("```"))
                    self.assertNotRegex(b, "[가-힣]{2}")


if __name__ == "__main__":
    unittest.main()
