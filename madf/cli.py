"""Command line interface."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

from . import __version__, demo, i18n, plan as plans
from .agents import build
from .engine import Engine
from .security import SecurityError, redact, required_approvals
from .store import Store

PLAN_PROMPT = """Split the goal below into the smallest useful set of tasks (1 to 8) for several AI agents. Read the project first if it helps.
Reply with one JSON object and nothing else:
{"goal": "...", "context": "facts every task needs", "tasks": [{"id": "short-id", "prompt": "complete instructions", "type": "%s",
"access": "read or write", "files": ["patterns a write task may change"], "depends_on": ["ids"], "review": true or false}]}
Rules: tasks that can run at the same time must not depend on each other. Use access "write" only when files must change, and list the files.
Ask for review on risky changes. Do not add other keys. Write prompts in %s.

Goal: %s"""


def config_folder():
    return i18n.home() / ".madf"


def load_config():
    path = config_folder() / "config.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    known = {"agents", "routes", "jobs", "backoff", "policy"}
    if not isinstance(data, dict) or set(data) - known:
        raise plans.PlanError("config.json: allowed keys are " + ", ".join(sorted(known)))
    for kind, order in (data.get("routes") or {}).items():
        if kind not in plans.ROUTES or not order or set(order) - set(plans.AGENTS):
            raise plans.PlanError("config.json: invalid route " + kind)
    if set(data.get("agents") or {}) - set(plans.AGENTS):
        raise plans.PlanError("config.json: unknown agent")
    if set(data.get("policy") or {}) - {"max_access", "allow_verify"}:
        raise plans.PlanError("config.json: unknown policy key")
    return data


class App:
    def __init__(self, args):
        self.args = args
        self.t = i18n.Messages(args.lang)
        self.config = load_config()
        self.agents = build(self.config)
        self.opened = []

    def store(self):
        self.opened.append(Store(config_folder()))
        return self.opened[-1]

    def close(self):
        while self.opened:
            self.opened.pop().close()

    def event(self, kind, **info):
        t = self.t
        if kind == "started":
            line = t("ev_started", task=info["task"], agent=self.agents[info["agent"]].label, n=info["attempt"], type=info["type"])
        elif kind == "done":
            line = t("ev_done", task=info["task"], seconds="%.0f" % info["seconds"])
            if info["reviewer"]:
                line += " " + t("ev_reviewed", agent=self.agents[info["reviewer"]].label)
            if info["changed"]:
                line += "\n    " + "\n    ".join(info["changed"][:20])
        elif kind in ("fallback", "review", "attempt_failed"):
            line = t("ev_" + kind, task=info["task"], agent=self.agents[info["agent"]].label, error=t("err_" + info.get("error", "")))
            if info.get("detail"):
                line += "\n    " + info["detail"].strip().replace("\n", "\n    ")
        elif kind == "failed":
            line = t("ev_failed", task=info["task"], error=t("err_" + info["error"])) + ("\n    " + info["detail"].replace("\n", "\n    ") if info["detail"] else "")
        elif kind == "read_changed":
            line = t("ev_read_changed", task=info["task"], files=", ".join(info["changed"][:10]))
        elif kind == "verify":
            line = t("ev_verify", command=info["command"].splitlines()[0][:120])
        else:
            line = t("ev_skipped", task=info["task"])
        print(line, file=sys.stderr if self.args.json else sys.stdout, flush=True)

    # ---- plans ----
    def describe(self, plan, workspace):
        t = self.t
        print(t("workspace", path=workspace))
        for task in plan.tasks:
            order = [n for n in plans.candidates(task, self.config.get("routes")) if self.agents[n].installed()]
            print("- %s [%s, %s] %s" % (task.id, task.routed_type(), t("access_" + task.access), " > ".join(self.agents[n].label for n in order) or t("none")))
            if task.depends_on:
                print("    " + t("after", tasks=", ".join(task.depends_on)))
            if task.files:
                print("    " + t("may_change", files=", ".join(task.files)))
            if task.scratch:
                print("    " + t("may_leave", files=", ".join(task.scratch)))
            for cmd in task.verify:
                print("    " + t("will_run", command=" ".join(cmd)))
            if task.review:
                print("    " + t("will_review"))

    def approve(self, plan):
        need = required_approvals(plan.tasks)
        given = {x for x in (self.args.approve or "").split(",") if x}
        if given - {"write", "run"}:
            raise plans.PlanError("--approve: write, run")
        left = need - given
        if left:
            for x in sorted(left):
                print(self.t("need_" + x), file=sys.stderr if self.args.json else sys.stdout)
            try:
                answer = input(self.t("approve_question")) if sys.stdin.isatty() and not self.args.json else None
            except EOFError:
                answer = None
            if answer is None:
                raise SecurityError(self.t("approve_hint", flags=",".join(sorted(need))))
            if answer.strip().lower() not in ("y", "yes"):
                raise SecurityError(self.t("declined"))
            given |= left
        return given

    def execute(self, plan, workspace, resume=None):
        a, t = self.args, self.t
        workspace = Path(workspace).resolve()
        if not workspace.is_dir():
            raise plans.PlanError("workspace: " + str(workspace))
        if not a.json:
            self.describe(plan, workspace)
            print(t("vendor_notice"))
        if getattr(a, "dry_run", False):
            return 0
        approved = self.approve(plan)
        if a.max_cost is not None and not a.json:
            print(t("cost_notice"))
        store = self.store()
        engine = Engine(self.agents, store, workspace, self.config, i18n.NAMES[t.lang], a.jobs, a.max_cost, a.max_tokens, self.event)
        try:
            rid, status = engine.run(plan, approved, resume)
        except KeyboardInterrupt:
            print(t("cancelled", run=getattr(engine, "rid", "")), file=sys.stderr)
            return 130
        rows = store.tasks(rid)
        if a.json:
            print(json.dumps({"run": rid, "status": status, "outputs": {k: r["output"] for k, r in rows.items()},
                              "errors": {k: r["error"] for k, r in rows.items() if r["error"]},
                              "stats": [dict(r) for r in store.stats(run=rid)]}, ensure_ascii=False))
        else:
            needed = {d for x in plan.tasks for d in x.depends_on}
            for task in plan.tasks:
                if task.id not in needed and status[task.id] == "done":
                    print("\n## " + task.id + "\n" + rows[task.id]["output"].strip())
            print()
            self.print_stats(store.stats(run=rid))
            print(t("finished", run=rid, done=sum(s == "done" for s in status.values()), total=len(status)))
            if any(s != "done" for s in status.values()):
                print(t("resume_hint", run=rid))
        return 0 if all(s == "done" for s in status.values()) else 1

    def print_stats(self, rows):
        t = self.t
        if not rows:
            print(t("no_stats"))
        for r in rows:
            cost = []
            if r["reported"] is not None:
                cost.append(t("cost_reported", cost="%.4f" % r["reported"]))
            if r["estimated"] is not None:
                cost.append(t("cost_estimated", cost="%.4f" % r["estimated"]))
            if r["unpriced"]:
                cost.append(t("cost_unknown", calls=r["unpriced"]))
            print(t("stat_line", agent=self.agents[r["agent"]].label if r["agent"] in self.agents else r["agent"], calls=r["calls"], ok=r["ok"],
                    seconds="%.0f" % r["seconds"], input=format(r["input"], ","), cached=format(r["cached"], ","),
                    output=format(r["output"], ","), cost=", ".join(cost) or "-"))

    # ---- commands ----
    def doctor(self):
        ready = 0
        print("MADF %s  (%s)" % (__version__, self.t.lang))
        for agent in self.agents.values():
            if not agent.installed():
                state = "agent_missing"
            elif agent.logged_in():
                state, ready = "agent_ready", ready + 1
            else:
                state = "agent_login"
            print("- %s: %s" % (agent.label, self.t(state, command=" ".join([agent.binary, "login"] if agent.binary != "claude" else ["claude"]))))
        print(self.t("config_path", path=config_folder() / "config.json"))
        return 0 if ready else 1

    def run(self):
        source = sys.stdin.read() if self.args.file == "-" else Path(self.args.file).read_text(encoding="utf-8-sig")
        return self.execute(plans.load(json.loads(source)), self.args.workspace)

    def ask(self):
        a = self.args
        if bool(a.prompt) == bool(a.file):
            raise plans.PlanError("ask: give a prompt or --file")
        prompt = a.prompt or Path(a.file).read_text(encoding="utf-8-sig")
        task = {"id": "task", "prompt": prompt, "verify": [shlex.split(c) for c in a.verify or []], "type": a.type, "agent": a.agent or "", "review": a.review,
                "access": "write" if a.write else "read", "files": a.files or [], "scratch": a.scratch or [], "fallback": not a.no_fallback}
        return self.execute(plans.load({"tasks": [task]}), a.workspace)

    def plan(self):
        a, t = self.args, self.t
        out = Path(a.output)
        if out.exists():
            raise plans.PlanError(t("exists", path=out))
        store = self.store()
        prompt = PLAN_PROMPT % ("|".join(["auto", *plans.ROUTES]), i18n.NAMES[t.lang], a.goal)
        problem = ""
        for _ in range(2):
            extra = "\n\nYour previous answer was rejected: " + problem if problem else ""
            draft = plans.load({"tasks": [{"id": "plan", "type": "plan", "agent": a.agent or "", "prompt": prompt + extra}]})
            engine = Engine(self.agents, store, a.workspace, self.config, i18n.NAMES[t.lang], 1, a.max_cost, a.max_tokens, self.event)
            rid, status = engine.run(draft)
            if status["plan"] != "done":
                return 1
            data = plans.extract_json(store.tasks(rid)["plan"]["output"], "tasks")
            try:
                if data is None:
                    raise plans.PlanError("no JSON object with tasks")
                result = plans.load(data)
                if any(x.verify for x in result.tasks):
                    raise plans.PlanError("verify: a generated plan may not contain commands")
                break
            except (plans.PlanError, TypeError) as e:
                problem = str(e)
        else:
            raise plans.PlanError(problem)
        out.write_text(json.dumps(json.loads(result.to_json()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.describe(result, Path(a.workspace).resolve())
        print(t("plan_saved", path=out))
        return 0

    def resume(self):
        row = self.store().run(self.args.run)
        if not row:
            raise plans.PlanError(self.t("no_run", run=self.args.run))
        return self.execute(plans.load(json.loads(row["plan"])), row["workspace"], self.args.run)

    def status(self):
        store, t = self.store(), self.t
        if not self.args.run:
            for r in store.runs():
                print("%s  %s  %s" % (r["id"], t("st_" + r["status"]), (r["goal"] or "")[:60]))
            return 0
        if not store.run(self.args.run):
            raise plans.PlanError(t("no_run", run=self.args.run))
        for r in store.tasks(self.args.run).values():
            print("- %s: %s %s%s" % (r["id"], t("st_" + r["status"]), r["agent"], " / " + r["reviewer"] if r["reviewer"] else ""))
            if r["error"]:
                print("    " + r["error"][:500].replace("\n", "\n    "))
            if self.args.output:
                for x in store.attempts(self.args.run):
                    if x["task"] == r["id"] and x["detail"]:
                        print("    [%s, %s] %s" % (x["agent"], x["role"], x["detail"][:1000].replace("\n", "\n    ")))
            if self.args.output and r["output"]:
                print(r["output"])
        self.print_stats(store.stats(run=self.args.run))
        return 0

    def stats(self):
        self.print_stats(self.store().stats(self.args.days))
        return 0

    def demo(self):
        return demo.run(self, 0 if self.args.fast else 1.5)

    def clean(self):
        print(self.t("cleaned", count=self.store().clean(self.args.days)))
        return 0


def skills(arguments):
    """The original skill manager, unchanged: ~/.ai-setup/manage.py, or manage.py in a checkout."""
    for folder in (Path(__file__).resolve().parent.parent, i18n.home() / ".ai-setup"):  # the second covers pip installs
        if (folder / "manage.py").is_file():
            return subprocess.call([sys.executable, str(folder / "manage.py"), *arguments])
    print("madf: run the installer first (install.ps1 or install.sh)", file=sys.stderr)
    return 2


def parser():
    p = argparse.ArgumentParser(prog="madf", description="Multi-Agent Development Framework")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--lang", help="en, ko, zh-CN, ja")
    sub = p.add_subparsers(dest="command", required=True)

    def limits(c, approve=True):
        c.add_argument("--max-cost", type=float, help="USD; stops starting new work once reached")
        c.add_argument("--max-tokens", type=int, help="new tokens, without cache reads; stops starting new work once reached")
        c.add_argument("--json", action="store_true", help="machine readable result on stdout")
        c.add_argument("--jobs", type=int, help="parallel agents, 1 to 8")
        if approve:
            c.add_argument("--approve", help="write, run or write,run")
            c.add_argument("--dry-run", action="store_true", help="show agents and permissions, then stop")

    c = sub.add_parser("demo", help="see the engine work in 10 seconds; no account, nothing is sent")
    c.add_argument("--fast", action="store_true", help="without pauses")
    sub.add_parser("doctor", help="check the three CLIs")
    c = sub.add_parser("run", help="run a plan file")
    c.add_argument("file")
    c.add_argument("--workspace", default=".")
    limits(c)
    c = sub.add_parser("ask", help="run one task")
    c.add_argument("prompt", nargs="?")
    c.add_argument("--file", help="read the prompt from a file")
    c.add_argument("--type", default="auto", choices=["auto", *plans.ROUTES])
    c.add_argument("--agent", choices=list(plans.AGENTS))
    c.add_argument("--no-fallback", action="store_true")
    c.add_argument("--write", action="store_true", help="allow file edits (needs approval)")
    c.add_argument("--files", nargs="+", help="patterns the task may change")
    c.add_argument("--scratch", nargs="+", help="Git-ignored folders for build leftovers, for example \".cache/*\"")
    c.add_argument("--verify", action="append", metavar="COMMAND", help="check command, for example \"npm test\"; repeatable (needs approval)")
    c.add_argument("--review", action="store_true", help="another agent must approve")
    c.add_argument("--workspace", default=".")
    limits(c)
    c = sub.add_parser("plan", help="let an agent split a goal into a plan file; nothing is executed")
    c.add_argument("goal")
    c.add_argument("-o", "--output", default="madf-plan.json")
    c.add_argument("--agent", choices=list(plans.AGENTS))
    c.add_argument("--workspace", default=".")
    limits(c, approve=False)
    c = sub.add_parser("resume", help="run only the unfinished tasks of an earlier run")
    c.add_argument("run")
    limits(c)
    c = sub.add_parser("status", help="list runs, or show one")
    c.add_argument("run", nargs="?")
    c.add_argument("--output", action="store_true")
    c = sub.add_parser("stats", help="tokens, cost and time per agent")
    c.add_argument("--days", type=int, default=30)
    c = sub.add_parser("clean", help="delete old local run records")
    c.add_argument("--days", type=int, default=30)
    sub.add_parser("skills", help="skill manager: list, audit, disable, enable, add, remove, used, stats", add_help=False)
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["skills"]:
        return skills(argv[1:])
    args = parser().parse_args(argv)
    args.json = getattr(args, "json", False)
    app = None
    try:
        app = App(args)
        return getattr(app, args.command)()
    except (plans.PlanError, SecurityError, OSError, json.JSONDecodeError) as e:
        print("madf: " + redact(str(e)), file=sys.stderr)
        return 2
    finally:
        if app:
            app.close()
