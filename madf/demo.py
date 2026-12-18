"""`madf demo`: the real engine in a throwaway project, with scripted answers instead of real agents.

Nothing is sent anywhere and no account is needed. Routing, parallel work, file edits, the test run, the review loop and the
retry are the engine's own work. Only the text an agent would have written is prepared in advance.
"""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from . import i18n, plan as plans, security
from .agents import AGENTS, Agent, Result
from .engine import Engine
from .store import Store

FILES = {
    "README.md": "# Shop\n\nA coupon takes a percentage off the total. 10% off $200 is $180.\n",
    "cart.py": "def total(prices, percent=0):\n    return sum(prices)\n",
    "test_cart.py": "import unittest\n\nfrom cart import total\n\n\nclass CartTest(unittest.TestCase):\n    def test_coupon(self):\n"
                    "        self.assertEqual(total([100], 10), 90)\n\n\nif __name__ == \"__main__\":\n    unittest.main()\n",
}
WRONG = "sum(prices) - percent"  # passes the test above, because 10% of 100 happens to be 10
RIGHT = "sum(prices) * (100 - percent) / 100"


class Scripted(Agent):
    """Looks like an agent to the engine. Reads and edits the sample project, but starts no program and opens no connection."""

    def __init__(self, real, t, pause):
        super().__init__()
        self.name, self.label, self.t, self.pause = real.name, real.label + " (demo)", t, pause

    def installed(self):
        return True

    def logged_in(self):
        return True

    def invoke(self, prompt, access, workspace, timeout=600, stop=None, budget=None):
        time.sleep(self.pause)
        cart = Path(workspace) / "cart.py"
        code = cart.read_text(encoding="utf-8")
        if access == "write":
            text = "demo_second" if WRONG in code else "demo_first"
            new = code.replace(WRONG, RIGHT) if WRONG in code else code.replace("sum(prices)", WRONG)
            cart.write_text(new, encoding="utf-8")
        elif '"verdict"' in prompt:
            if WRONG in code:
                return Result('{"verdict": "reject", "issues": ["%s"]}' % self.t("demo_issue"), seconds=self.pause)
            return Result('{"verdict": "approve", "issues": []}', seconds=self.pause)
        else:
            text = "demo_rule" if "README.md" in prompt else "demo_code"
        return Result(self.t(text), seconds=self.pause)


def sample_plan(t):
    return plans.load({"goal": t("demo_goal"), "tasks": [
        {"id": "rules", "type": "research", "agent": "antigravity", "prompt": "Find the coupon rule in README.md."},
        {"id": "code", "type": "research", "agent": "claude", "prompt": "Explain what cart.py does now."},
        {"id": "coupon", "type": "implement", "agent": "codex", "depends_on": ["rules", "code"], "access": "write", "files": ["cart.py"],
         "prompt": t("demo_goal"), "verify": [[sys.executable, "-B", "-m", "unittest"]], "review": True}]})


def run(app, pause):
    t = app.t
    if not shutil.which("git"):
        raise security.SecurityError(t("demo_git"))
    print(t("demo_intro") + "\n")
    time.sleep(pause)
    app.agents = {name: Scripted(cls, t, pause) for name, cls in AGENTS.items()}
    folder = Path(tempfile.mkdtemp(prefix="madf-demo-"))
    store = None
    try:
        shop = folder / "shop"
        shop.mkdir()
        for name, text in FILES.items():
            (shop / name).write_text(text, encoding="utf-8")
        git = ["git", "-C", str(shop), "-c", "user.name=demo", "-c", "user.email=demo@example.invalid", "-c", "commit.gpgsign=false",
               "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + str(folder / "none")]
        for args in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "sample"]):
            subprocess.run([*git, *args], check=True, capture_output=True, env=security.child_env())

        def event(kind, **info):
            if kind == "verify":
                info["command"] = "python -m unittest"
            app.event(kind, **info)

        store = Store(folder / "state")
        plan = sample_plan(t)
        rid, status = Engine(app.agents, store, shop, {}, i18n.NAMES[t.lang], on_event=event).run(plan, {"write", "run"})
        ok = all(s == "done" for s in status.values())
        if ok:
            answer = subprocess.run([sys.executable, "-B", "-c", "from cart import total; print('%g' % total([200], 10))"], cwd=str(shop),
                                    capture_output=True, encoding="utf-8", env=security.child_env()).stdout.strip()
            print("\n" + t("demo_result", code=(shop / "cart.py").read_text(encoding="utf-8").strip().splitlines()[-1].strip(), answer=answer))
            print("\n" + t("demo_next"))
        return 0 if ok else 1
    finally:
        if store:
            store.close()
        shutil.rmtree(folder, onerror=_unlock)


def _unlock(function, path, _):
    """Git marks its objects read-only, which blocks deletion on Windows."""
    try:
        Path(path).chmod(0o700)
        function(path)
    except OSError:
        pass
