"""One interface for Claude Code, Codex and Antigravity.

An adapter builds a command line and turns the CLI's JSON into a Result. To add an agent, subclass Agent,
implement command() and parse(), and add the class to AGENTS.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil

from . import process, security

ERRORS = (
    ("permission", re.compile(r"auto-denied|permission .{0,60}(denied|required)|headless mode cannot prompt", re.I)),
    # A used-up plan comes back in hours or days, so waiting a few seconds is pointless.
    ("quota", re.compile(r"quota reached|usage limit|hit your (?:daily |weekly |monthly |\d+-hour )?limit\b|resets? in \d+h", re.I)),
    ("rate_limit", re.compile(r"\b429\b|rate.?limit|quota|overloaded|limit reached|RESOURCE_EXHAUSTED", re.I)),
    ("auth", re.compile(r"\b401\b|not (logged|signed) in|log ?in|sign in|unauthori[sz]ed|authenticat|invalid api key|credential", re.I)),
)


def classify(text):
    for kind, pattern in ERRORS:
        if pattern.search(text or ""):
            return kind
    return "crash"


@dataclass
class Result:
    """What every agent returns. cost is None when the CLI does not report one."""
    text: str = ""
    error: str = ""          # empty on success, otherwise an error kind
    detail: str = ""
    input_tokens: int = 0    # includes cached tokens
    cached_tokens: int = 0
    output_tokens: int = 0
    cost: float | None = None
    cost_source: str = "unknown"  # reported, estimated or unknown
    seconds: float = 0.0

    @property
    def ok(self):
        return not self.error


class Agent:
    name = ""
    label = ""
    binary = ""
    login_args: tuple = ()
    own_env: tuple = ()
    prompt_limit = 400_000
    notes: dict = {}  # extra instructions per access level

    def __init__(self, settings=None):
        self.settings = settings or {}
        self.model = self.settings.get("model")
        if self.model and not re.fullmatch(r"[\w.:/\[\]-]{1,100}", self.model):
            raise security.SecurityError("invalid model name")

    # ---- to implement in an adapter ----
    def command(self, access, workspace, prompt, budget):
        """Return (arguments, stdin)."""
        raise NotImplementedError

    def parse(self, out) -> Result:
        raise NotImplementedError

    # ---- shared ----
    def extra_paths(self):
        return []

    def base(self):
        """Executable as a list, or None. `command` in the user's config replaces it."""
        custom = self.settings.get("command")
        if custom:
            return list(custom)
        found = shutil.which(self.binary)
        if not found:
            for folder in [Path.home() / ".local/bin", *self.extra_paths()]:
                found = shutil.which(self.binary, path=str(folder))
                if found:
                    break
        return [found] if found else None

    def env(self):
        return security.child_env(self.own_env, {"MADF_DEPTH": "1"})

    def installed(self):
        return self.settings.get("enabled", True) and self.base() is not None

    def logged_in(self):
        base = self.base()
        if not base:
            return False
        try:
            return process.run([*base, *self.login_args], Path.home(), self.env(), timeout=30).code == 0
        except OSError:
            return False

    def invoke(self, prompt, access, workspace, timeout=600, stop=None, budget=None) -> Result:
        base = self.base()
        if not base:
            return Result(error="missing", detail=self.binary)
        prompt += self.notes.get(access, "")
        if len(prompt) > self.prompt_limit:
            return Result(error="prompt_too_long", detail=str(len(prompt)))
        args, stdin = self.command(access, Path(workspace), prompt, budget)
        argv = [*base, *args]
        security.check_argv(argv)
        try:
            raw = process.run(argv, workspace, self.env(), stdin, timeout, stop)
        except OSError as e:
            return Result(error="missing", detail=str(e))
        try:
            result = self.parse(raw.out)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            result = Result(error="bad_output", detail=raw.out[-2000:])
        if raw.cancelled:
            result.error = "cancelled"
        elif raw.timed_out:
            result.error = "timeout"
        elif raw.code != 0 or result.error:
            detail = "\n".join(x for x in (result.detail, raw.err[-2000:]) if x)
            kind = classify(detail)
            result.error = result.error if kind == "crash" and result.error else kind
            result.detail = detail or "exit code %s" % raw.code
        elif not result.text.strip():
            kind = classify(raw.err)
            result.error, result.detail = ("empty" if kind == "crash" else kind), raw.err[-2000:]
        result.seconds = raw.seconds
        self._price(result)
        return result

    def _price(self, r):
        """Estimate a cost only when the user supplied prices (USD per million tokens)."""
        if r.cost is not None:
            r.cost_source = "reported"
            return
        p = self.settings.get("price")
        if p and (r.input_tokens or r.output_tokens):
            fresh = max(0, r.input_tokens - r.cached_tokens)
            r.cost = (fresh * p["input"] + r.cached_tokens * p.get("cached", p["input"]) + r.output_tokens * p["output"]) / 1e6
            r.cost_source = "estimated"


class Claude(Agent):
    name, label, binary = "claude", "Claude Code", "claude"
    login_args = ("auth", "status")
    own_env = ("ANTHROPIC_", "CLAUDE_")
    notes = {"write": "\n\nYou have file tools but no shell. MADF runs the checks."}

    def command(self, access, workspace, prompt, budget):
        # No shell tool is offered. The engine runs approved checks itself.
        tools = "Read,Glob,Grep" + (",Edit,Write" if access == "write" else "")
        args = ["-p", "--output-format", "json", "--tools=" + tools, "--strict-mcp-config", "--no-session-persistence",
                "--permission-mode", "acceptEdits" if access == "write" else "dontAsk"]
        if self.model:
            args += ["--model", self.model]
        if budget is not None:
            args += ["--max-budget-usd", "%.4f" % max(budget, 0.01)]
        return args, prompt

    def parse(self, out):
        # The result is the last JSON line. No output at all (the CLI was killed
        # or crashed before printing) is an empty answer, not a MADF error.
        lines = [x for x in out.splitlines() if x.strip().startswith("{")]
        if not lines:
            if out.strip():
                raise ValueError("no JSON result")
            return Result()
        d = json.loads(lines[-1])
        u = d.get("usage") or {}
        cached = u.get("cache_read_input_tokens") or 0
        text = d.get("result") or ""
        bad = d.get("is_error") or d.get("subtype") != "success"
        return Result(text=text, error=classify(text) if bad else "", detail=(text or str(d.get("subtype"))) if bad else "",
                      input_tokens=(u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + cached,
                      cached_tokens=cached, output_tokens=u.get("output_tokens") or 0, cost=d.get("total_cost_usd"))


class Codex(Agent):
    name, label, binary = "codex", "Codex", "codex"
    login_args = ("login", "status")
    own_env = ("OPENAI_", "CODEX_")

    def command(self, access, workspace, prompt, budget):
        # approval_policy=never means "refuse instead of asking"; the sandbox stays on.
        args = ["exec", "--json", "--ephemeral", "-s", "workspace-write" if access == "write" else "read-only",
                "-c", "approval_policy=never"]
        if access == "read":
            args.append("--skip-git-repo-check")
        if self.model:
            args += ["-m", self.model]
        return args + ["-"], prompt

    def parse(self, out):
        r = Result(error="bad_output")
        for line in out.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            kind, item = e.get("type"), e.get("item") or {}
            if kind == "item.completed" and item.get("type") == "agent_message":
                r.text = item.get("text") or ""
            elif kind == "turn.completed":
                u = e.get("usage") or {}
                r.input_tokens += u.get("input_tokens") or 0
                r.cached_tokens += u.get("cached_input_tokens") or 0
                r.output_tokens += u.get("output_tokens") or 0
                r.error = r.detail = ""
            elif kind == "turn.failed":
                r.error, r.detail = "crash", str((e.get("error") or {}).get("message") or e)
            elif kind == "error":
                r.detail = str(e.get("message") or e)
        return r


class Antigravity(Agent):
    name, label, binary = "antigravity", "Antigravity", "agy"
    login_args = ("login", "--status")
    own_env = ("GEMINI_", "GOOGLE_", "ANTIGRAVITY_")
    # Seen with agy 1.5.32: the default mode edits files without asking, so read tasks must use plan mode. There it answers with
    # "may I proceed?" unless told otherwise. Any shell call ends a headless run with no answer,
    # and so does reading outside the workspace, which it does for installed skills when the task sounds like one.
    notes = {"read": "\n\nThis is a question, not a change request. Answer directly in your reply. Do not write an implementation "
                     "plan or ask for approval. Use file tools only, never shell commands. Read only files inside the current "
                     "folder: no skills, no files from the home folder.",
             "write": "\n\nUse file tools only, never shell commands. MADF runs the checks. Read only files inside the current folder: "
                      "no skills, no files from the home folder."}
    # The prompt is a command line argument, and Windows limits the whole line to 32,767 characters.
    prompt_limit = 24_000 if os.name == "nt" else 100_000

    def extra_paths(self):
        local = os.getenv("LOCALAPPDATA")
        return [Path(local) / "agy/bin"] if local else []

    def command(self, access, workspace, prompt, budget):
        # Without --add-dir, headless runs are refused permission to read the workspace.
        args = ["--add-dir", str(workspace), "--output-format", "json", "--mode", "accept-edits" if access == "write" else "plan"]
        if self.model:
            args += ["--model", self.model]
        return args + ["-p", prompt], ""

    def parse(self, out):
        if not out.strip():
            return Result()
        d = json.loads(out[out.index("{"):])
        u = d.get("usage") or {}
        ok = d.get("status") == "SUCCESS"
        return Result(text=d.get("response") or "", error="" if ok else "crash",
                      detail="" if ok else str(d.get("error") or d.get("status")),
                      input_tokens=(u.get("input_tokens") or 0) + (u.get("cache_read_tokens") or 0),
                      cached_tokens=u.get("cache_read_tokens") or 0, output_tokens=u.get("output_tokens") or 0)


AGENTS = {a.name: a for a in (Claude, Codex, Antigravity)}


def build(config):
    return {name: cls((config.get("agents") or {}).get(name)) for name, cls in AGENTS.items()}
