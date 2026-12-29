"""Integration tests: the real engine and CLI start real processes, with fake_cli.py in place of the vendors."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from madf import agents, cli, plan
from madf.engine import Engine
from madf.security import SecurityError
from madf.store import Store

ROOT = Path(__file__).resolve().parent.parent
FAKE = str(ROOT / "tests" / "fake_cli.py")
PY = sys.executable


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        self.ws = self.dir / "project"
        self.ws.mkdir()
        subprocess.run(["git", "init", "-q", str(self.ws)], check=True)
        self.env = {"FAKE_DIR": str(self.dir), "AI_SETUP_HOME": str(self.dir), "MADF_LANG": "en", "MADF_DEPTH": ""}
        patch = mock.patch.dict(os.environ, self.env)
        patch.start()
        self.addCleanup(patch.stop)
        self.config = {"backoff": 0, "agents": {n: {"command": [PY, FAKE, n]} for n in agents.AGENTS}}
        self.store = Store(self.dir / ".madf")
        self.addCleanup(self.store.close)
        self.events = []

    def steps(self, name, *steps):
        (self.dir / (name + ".json")).write_text(json.dumps(steps), encoding="utf-8")

    def log(self):
        return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(self.dir.glob("call-*.log"))]

    def engine(self, **kw):
        return Engine(agents.build(self.config), self.store, self.ws, self.config, on_event=lambda k, **i: self.events.append((k, i)), **kw)

    def go(self, *tasks, approved=("write", "run"), engine=None, **top):
        rows = [{"id": "t%d" % i, "prompt": "work", "type": "research", **t} for i, t in enumerate(tasks)]
        self.rid, status = (engine or self.engine()).run(plan.load({"tasks": rows, **top}), approved)
        return status

    def row(self, tid="t0"):
        return self.store.tasks(self.rid)[tid]


class EngineTest(Base):
    def test_parallel_then_sequential_with_shared_context(self):
        self.steps("codex", {"sleep": 1.5, "text": "FOUND-ONE"})
        self.steps("claude", {"sleep": 1.5, "text": "FOUND-TWO"})
        status = self.go({"id": "a"}, {"id": "b", "agent": "claude"}, {"id": "c", "agent": "antigravity", "depends_on": ["a", "b"]},
                         goal="BIG-GOAL", context="SHARED-FACT")
        self.assertEqual(set(status.values()), {"done"})
        log = {x["name"]: x for x in self.log()}
        self.assertLess(max(log["codex"]["start"], log["claude"]["start"]), min(log["codex"]["end"], log["claude"]["end"]))
        self.assertGreater(log["antigravity"]["start"], max(log["codex"]["end"], log["claude"]["end"]))
        for text in ("FOUND-ONE", "FOUND-TWO", "BIG-GOAL", "SHARED-FACT"):
            self.assertIn(text, log["antigravity"]["prompt"])

    def test_retry_then_fallback(self):
        self.steps("codex", {"fail": "429 too many requests"}, {"fail": "429 too many requests"})
        self.assertEqual(self.go({}, {"depends_on": ["t0"]}), {"t0": "done", "t1": "done"})
        self.assertEqual([x["name"] for x in self.log()], ["codex", "codex", "claude", "claude"])  # codex is not asked again
        self.assertEqual(self.row()["agent"], "claude")

    def test_ui_research_falls_back_sequentially(self):
        self.steps("antigravity", {"fail": "boom"})
        self.assertEqual(self.go({"prompt": "Research login screens", "retries": 0}), {"t0": "done"})
        calls = self.log()
        self.assertEqual([call["name"] for call in calls], ["antigravity", "codex"])
        self.assertLessEqual(calls[0]["end"], calls[1]["start"])

    def test_retry_same_agent_recovers(self):
        self.steps("codex", {"exit": 3, "stderr": "boom"})
        self.go({})
        self.assertEqual([x["name"] for x in self.log()], ["codex", "codex"])

    def test_silent_permission_denial_is_not_success(self):
        """agy exits 0 with no output when headless mode refuses a tool."""
        self.steps("antigravity", {"raw": "", "stderr": 'a tool required the "read_file" permission, so it was auto-denied'})
        self.go({"type": "design"})
        self.assertEqual([x["name"] for x in self.log()], ["antigravity", "claude"])
        self.assertEqual(self.store.attempts(self.rid)[0]["error"], "permission")

    def test_signed_out_or_missing_agents_are_skipped(self):
        (self.dir / "codex.loggedout").touch()
        self.config["agents"]["claude"] = {"enabled": False}
        self.go({})
        self.assertEqual([x["name"] for x in self.log()], ["antigravity"])
        (self.dir / "antigravity.loggedout").touch()
        self.assertEqual(self.go({}), {"t0": "failed"})
        self.assertIn("unavailable", self.row()["error"])

    def test_timeout_kills_the_process(self):
        self.steps("codex", {"sleep": 30})
        start = time.time()
        self.assertEqual(self.go({"agent": "codex", "fallback": False, "retries": 0, "timeout": 1}), {"t0": "failed"})
        self.assertLess(time.time() - start, 15)
        self.assertIn("timeout", self.row()["error"])

    def test_failed_dependency_skips_the_rest(self):
        self.steps("codex", {"fail": "boom"})
        status = self.go({"fallback": False, "retries": 0}, {"depends_on": ["t0"]}, {"depends_on": ["t1"]}, {"agent": "claude"})
        self.assertEqual(status, {"t0": "failed", "t1": "skipped", "t2": "skipped", "t3": "done"})

    def test_resume_runs_only_unfinished_tasks(self):
        self.steps("codex", {"text": "KEEP"}, {"fail": "boom"})
        rows = {"tasks": [{"id": "a", "prompt": "p", "type": "research"},
                          {"id": "b", "prompt": "p", "type": "research", "depends_on": ["a"], "fallback": False, "retries": 0}]}
        rid, status = self.engine().run(plan.load(rows))
        self.assertEqual(status, {"a": "done", "b": "failed"})
        saved = plan.load(json.loads(self.store.run(rid)["plan"]))
        rid2, status = self.engine().run(saved, resume=rid)
        self.assertEqual((rid2, status), (rid, {"a": "done", "b": "done"}))
        self.assertEqual(len(self.log()), 3)
        self.assertIn("KEEP", self.log()[-1]["prompt"])

    def test_writers_run_alone(self):
        self.steps("codex", {"sleep": 0.7, "write": {"a.txt": "1"}}, {"sleep": 0.7, "write": {"b.txt": "1"}})
        self.go({"access": "write", "files": ["a.txt"]}, {"access": "write", "files": ["b.txt"]}, {"agent": "claude"})
        spans = sorted((x["start"], x["end"]) for x in self.log())
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertGreaterEqual(start, end)
        self.assertEqual(self.row()["changed"], "a.txt")

    def test_ask_with_a_brief_file_and_checks(self):
        (self.dir / "brief.md").write_text("Add a.txt. \ud55c\uae00", encoding="utf-8")
        home = self.dir / "home"
        (home / ".madf").mkdir(parents=True)
        (home / ".madf/config.json").write_text(json.dumps(self.config), encoding="utf-8")
        self.steps("codex", {"write": {"a.txt": "1"}})
        run = ["ask", "--file", str(self.dir / "brief.md"), "--agent", "codex", "--write", "--files", "a.txt", "--workspace", str(self.ws),
               "--verify", "git --version", "--json"]
        with mock.patch.dict(os.environ, {"AI_SETUP_HOME": str(home)}), contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli.main(run + ["--approve", "write"]), 2)  # the check command needs its own approval
            self.assertEqual(self.log(), [])
            self.assertEqual(cli.main(run + ["--approve", "write,run"]), 0)
        self.assertIn("\ud55c\uae00", self.log()[0]["prompt"])
        self.assertIn("$ git --version", err.getvalue())
        self.assertEqual(json.loads(out.getvalue())["status"], {"task": "done"})

    def test_used_up_plan_is_not_retried(self):
        self.steps("codex", {"fail": "code 429: Individual quota reached. Resets in 145h29m33s."})
        self.go({"id": "a", "type": "implement"}, {"id": "b", "type": "implement", "depends_on": ["a"]})
        self.assertEqual([c["name"] for c in self.log()].count("codex"), 1)
        self.assertEqual(self.row("a")["status"], "done")

    def test_claude_weekly_limit_switches_agent_without_retry(self):
        self.steps("claude", {"fail": "You've hit your weekly limit"})
        self.go({"id": "a", "type": "plan"}, {"id": "b", "type": "plan", "depends_on": ["a"]})
        self.assertEqual([call["name"] for call in self.log()], ["claude", "codex", "codex"])
        self.assertEqual(self.row("b")["status"], "done")

    def test_changes_add_up_over_retries(self):
        self.steps("codex", {"write": {"a.txt": "1"}}, {"write": {"b.txt": "1"}})
        self.steps("claude", {"text": '{"verdict": "reject", "issues": ["more"]}'})
        self.go({"access": "write", "files": ["*.txt"], "review": True})
        self.assertEqual(self.row()["changed"], "a.txt\nb.txt")
        self.assertIn("a.txt\nb.txt", self.log()[-1]["prompt"])

    def test_read_task_that_writes_is_reported(self):
        self.steps("codex", {"write": {"sneaky.txt": "x"}})
        self.go({})
        self.assertIn(("read_changed", ["sneaky.txt"]), [(k, i.get("changed")) for k, i in self.events])

    def test_change_outside_allowed_files_stops(self):
        for path in ("other.txt", ".git/hooks/pre-commit"):
            self.steps("codex", {"write": {path: "x"}})
            self.assertEqual(self.go({"access": "write", "files": ["src/*"]}), {"t0": "failed"})
            self.assertIn("scope", self.row()["error"])
        self.assertEqual(len(self.log()), 2)  # no retry and no fallback

    def test_verify_feedback_reaches_the_next_try(self):
        self.steps("codex", {"write": {"v.txt": "bad"}}, {"write": {"v.txt": "good"}})
        check = [PY, "-c", "import sys; s=open('v.txt').read(); print('SAW', s); sys.exit(s != 'good')"]
        self.assertEqual(self.go({"access": "write", "files": ["v.txt"], "verify": [check]}), {"t0": "done"})
        self.assertIn("SAW bad", self.log()[1]["prompt"])

    def test_expect(self):
        self.steps("codex", {"text": "no"}, {"text": '```json\n{"ok": 1}\n```'})
        self.assertEqual(self.go({"expect": {"json": True, "contains": ["ok"]}}), {"t0": "done"})
        self.assertEqual(self.go({"expect": {"files": ["missing.txt"]}, "retries": 0}), {"t0": "failed"})

    def test_cross_review(self):
        self.steps("claude", {"text": '{"verdict": "reject", "issues": ["MISSING-CASE"]}'})
        self.assertEqual(self.go({"review": True}), {"t0": "done"})
        log = self.log()
        self.assertEqual([x["name"] for x in log], ["codex", "claude", "codex", "claude"])
        self.assertIn("MISSING-CASE", log[2]["prompt"])
        self.assertEqual((self.row()["agent"], self.row()["reviewer"]), ("codex", "claude"))

    def test_review_never_passes_silently(self):
        self.steps("claude", {"text": "looks good to me"})
        self.assertEqual(self.go({"review": True}), {"t0": "failed"})
        self.assertIn("review_unavailable", self.row()["error"])
        self.config["agents"]["claude"]["enabled"] = self.config["agents"]["antigravity"]["enabled"] = False
        self.assertEqual(self.go({"review": True}), {"t0": "failed"})

    def test_antigravity_reviews_only_when_asked(self):
        self.config["agents"]["claude"]["enabled"] = False
        self.assertEqual(self.go({"review": True}), {"t0": "failed"})
        self.assertEqual([x["name"] for x in self.log()], ["codex"])
        self.config["routes"] = {"review": ["antigravity"]}
        self.assertEqual(self.go({"review": True}), {"t0": "done"})
        self.assertEqual(self.row()["reviewer"], "antigravity")

    def resume(self, **kw):
        saved = plan.load(json.loads(self.store.run(self.rid)["plan"]))
        return self.engine(**kw).run(saved, ("write", "run"), resume=self.rid)[1]

    def test_resume_reviews_finished_work_without_redoing_it(self):
        task = {"access": "write", "files": ["a.txt"], "review": True}
        self.steps("codex", {"write": {"a.txt": "1"}, "text": "MY-REPORT"})
        self.steps("claude", *[{"fail": "You've hit your 5-hour limit"}] * 2)
        self.assertEqual(self.go(task, {"depends_on": ["t0"]}), {"t0": "failed", "t1": "skipped"})
        self.assertEqual(self.resume(), {"t0": "failed", "t1": "skipped"})  # still no reviewer: the work is kept again
        self.assertEqual(self.resume(), {"t0": "done", "t1": "done"})
        log = self.log()
        self.assertEqual([x["name"] for x in log], ["codex", "claude", "claude", "claude", "codex"])
        self.assertIn("MY-REPORT", log[3]["prompt"])
        self.assertIn("a.txt", log[3]["prompt"])
        self.assertIn("MY-REPORT", log[4]["prompt"])
        row = self.row()
        self.assertEqual((row["agent"], row["reviewer"], row["changed"], row["error"]), ("codex", "claude", "a.txt", ""))

    def test_resumed_review_can_still_reject(self):
        self.steps("codex", {"write": {"a.txt": "1"}}, {"write": {"b.txt": "1"}})
        self.steps("claude", {"fail": "You've hit your 5-hour limit"}, {"text": '{"verdict": "reject", "issues": ["MISSING-CASE"]}'})
        self.go({"access": "write", "files": ["*.txt"], "review": True})
        self.assertEqual(self.resume(), {"t0": "done"})
        log = self.log()
        self.assertEqual([x["name"] for x in log], ["codex", "claude", "claude", "codex", "claude"])
        self.assertIn("MISSING-CASE", log[3]["prompt"])
        self.assertEqual(self.row()["changed"], "a.txt\nb.txt")

    def test_resumed_work_is_checked_again(self):
        """The user may have edited the files while the run was stopped."""
        self.steps("codex", {"write": {"v.txt": "good"}}, {"write": {"v.txt": "good"}})
        self.steps("claude", {"fail": "You've hit your 5-hour limit"})
        check = [PY, "-c", "import sys; s=open('v.txt').read(); print('SAW', s); sys.exit(s != 'good')"]
        self.go({"access": "write", "files": ["v.txt"], "verify": [check], "review": True})
        (self.ws / "v.txt").write_text("broken", encoding="utf-8")
        self.assertEqual(self.resume(), {"t0": "done"})
        self.assertEqual([x["name"] for x in self.log()], ["codex", "claude", "codex", "claude"])
        self.assertIn("SAW broken", self.log()[2]["prompt"])

    def test_rejected_work_is_not_kept(self):
        self.steps("claude", {"text": '{"verdict": "reject", "issues": ["no"]}'})
        self.assertEqual(self.go({"review": True, "retries": 0, "fallback": False}), {"t0": "failed"})
        self.assertEqual(self.row()["output"], "")
        self.assertEqual(self.resume(), {"t0": "done"})
        self.assertEqual([x["name"] for x in self.log()], ["codex", "claude", "codex", "claude"])

    def test_scratch_folder(self):
        (self.ws / ".gitignore").write_text(".cache/\n.env\n", encoding="utf-8")
        task = {"access": "write", "files": ["src/*"], "scratch": [".cache/*", "tmp/*"]}
        self.steps("codex", {"write": {"src/a.txt": "1", ".cache/deep/x.exe": "1"}})
        self.assertEqual(self.go(task), {"t0": "done"})
        self.assertEqual(self.row()["changed"], "src/a.txt")
        for path in (".env", "tmp/not-ignored.txt", ".git/hooks/pre-commit"):
            with self.subTest(path=path):
                self.steps("codex", {"write": {path: "x"}})
                self.assertEqual(self.go(task), {"t0": "failed"})
                self.assertIn(path, self.row()["error"])

    def test_check_command_leftovers_are_not_blamed_on_the_agent(self):
        check = [PY, "-c", "import sys; open('out.log','a').write('x'); sys.exit(open('v.txt').read() != 'good')"]
        task = {"access": "write", "files": ["v.txt"], "verify": [check]}
        self.steps("codex", {"write": {"v.txt": "bad"}}, {"write": {"v.txt": "good"}})
        self.assertEqual(self.go(task), {"t0": "done"})
        self.steps("codex", {"write": {"v.txt": "bad"}}, {"write": {"v.txt": "good", "out.log": "agent wrote this"}})
        self.assertEqual(self.go(task), {"t0": "failed"})
        self.assertIn("scope", self.row()["error"])

    def test_reason_for_a_retry_is_recorded(self):
        self.steps("codex", {"text": "no"}, {"text": "WANTED"})
        self.steps("claude", {"text": '{"verdict": "reject", "issues": ["MISSING-CASE"]}'})
        self.go({"expect": {"contains": ["WANTED"]}})
        self.assertIn("expect_failed", self.store.attempts(self.rid)[0]["detail"])
        self.go({"review": True})
        first = self.store.attempts(self.rid)[0]
        self.assertIn("MISSING-CASE", first["detail"])
        self.assertEqual(first["error"], "")  # still counted as a successful call

    def test_budget(self):
        self.assertEqual(self.go({}, {"depends_on": ["t0"]}, engine=self.engine(max_tokens=40)), {"t0": "done", "t1": "failed"})
        self.assertIn("budget", self.row("t1")["error"])
        # 100 in, 60 of them cached, 5 out: 45 new tokens per call. Cache reads do not count.
        self.assertEqual(self.go({}, {"depends_on": ["t0"]}, engine=self.engine(max_tokens=46)), {"t0": "done", "t1": "done"})
        self.go({"agent": "claude"}, engine=self.engine(max_cost=0.5))
        self.assertIn("--max-budget-usd", self.log()[-1]["args"])

    def test_stats(self):
        self.config["agents"]["codex"]["price"] = {"input": 1, "cached": 0, "output": 2}
        self.go({}, {"agent": "claude"}, {"agent": "antigravity"})
        s = {r["agent"]: dict(r) for r in self.store.stats(run=self.rid)}
        self.assertAlmostEqual(s["codex"]["estimated"], 50e-6)
        self.assertAlmostEqual(s["claude"]["reported"], 0.01)
        self.assertEqual((s["claude"]["input"], s["claude"]["cached"]), (100, 90))
        self.assertEqual((s["antigravity"]["unpriced"], s["antigravity"]["reported"]), (1, None))
        self.assertEqual(self.store.clean(0), 1)
        self.assertFalse(self.store.runs())

    def test_approval_policy_and_secrets(self):
        with self.assertRaises(SecurityError):
            self.go({"access": "write"}, approved=())
        with self.assertRaises(SecurityError):
            self.go({"verify": [["python", "-V"]]}, approved=("write",))
        with self.assertRaises(SecurityError):
            self.go({"prompt": "use sk-" + "a1B2" * 8})
        with mock.patch.dict(os.environ, {"MADF_DEPTH": "1"}), self.assertRaises(SecurityError):
            self.go({})
        self.assertFalse(self.log())
        self.steps("codex", {"text": "key is sk-" + "a1B2" * 8})
        self.go({})
        self.assertEqual(self.row()["output"], "key is [REDACTED]")
        self.assertNotIn(b"a1B2a1B2", (self.dir / ".madf/state.db").read_bytes())

    def test_write_needs_git(self):
        engine = self.engine()
        engine.workspace = self.dir
        with self.assertRaises(SecurityError):
            self.go({"access": "write"}, engine=engine)

    def test_cancel(self):
        self.steps("codex", {"sleep": 30})
        engine = self.engine()
        threading.Timer(1.5, engine.stop.set).start()
        start = time.time()
        self.go({}, {"depends_on": ["t0"]}, engine=engine)
        self.assertLess(time.time() - start, 15)
        self.assertEqual(self.store.run(self.rid)["status"], "cancelled")


class CliTest(Base):
    def cli(self, *args, code=0, **env):
        (self.dir / ".madf/config.json").write_text(json.dumps(self.config), encoding="utf-8")
        r = subprocess.run([PY, str(ROOT / "madf"), *args], cwd=self.ws, capture_output=True, encoding="utf-8",
                           stdin=subprocess.DEVNULL, env={**os.environ, **env})
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout + r.stderr if not code else r.stderr

    def test_commands(self):
        self.assertIn("ready", self.cli("doctor"))
        out = json.loads(self.run_json("ask", "조사해줘"))
        self.assertEqual(out["outputs"]["task"], "answer from codex")
        self.assertIn(out["run"], self.cli("status"))
        self.assertIn("answer from codex", self.cli("status", out["run"], "--output"))
        self.assertIn("Codex: 1 calls", self.cli("stats"))
        self.assertIn("呼び出し 1 回", self.cli("--lang", "ja", "stats"))
        self.assertIn("调用 1 次", self.cli("stats", MADF_LANG="zh-CN"))

    def run_json(self, *args):
        (self.dir / ".madf/config.json").write_text(json.dumps(self.config), encoding="utf-8")
        return subprocess.run([PY, str(ROOT / "madf"), *args, "--json"], cwd=self.ws, capture_output=True, encoding="utf-8",
                              stdin=subprocess.DEVNULL).stdout

    def test_write_needs_approval(self):
        self.assertIn("--approve write", self.cli("ask", "x", "--write", code=2))
        self.assertFalse(self.log())
        self.assertIn("edits files", self.cli("ask", "x", "--write", "--dry-run"))
        self.cli("ask", "x", "--write", "--approve", "write")

    def test_research_dry_run_and_execution(self):
        data = {"tasks": [{"id": "a", "prompt": "Research login screens"}]}
        (self.ws / "p.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertIn("Antigravity > Codex > Claude Code", self.cli("run", "p.json", "--dry-run"))
        self.assertFalse(self.log())
        self.cli("run", "p.json")
        self.assertEqual([call["name"] for call in self.log()], ["antigravity"])

    def test_plan_then_run(self):
        good = {"goal": "g", "context": "", "tasks": [{"id": "one", "prompt": "p", "type": "research"}]}
        evil = {"tasks": [{"id": "one", "prompt": "p", "verify": [["rm", "-rf", "/"]]}]}
        self.steps("claude", {"text": json.dumps(evil)}, {"text": "Here: " + json.dumps(good)})
        self.cli("plan", "make something", "-o", "p.json")
        self.assertEqual(len(self.log()), 2)
        self.cli("plan", "again", "-o", "p.json", code=2)
        self.assertIn("1 of 1", self.cli("run", "p.json"))

    def test_bad_input(self):
        (self.ws / "bad.json").write_text("{", encoding="utf-8")
        self.cli("run", "bad.json", code=2)
        self.cli("resume", "nope", code=2)
        self.config["typo"] = 1
        self.cli("doctor", code=2)


if __name__ == "__main__":
    unittest.main()
