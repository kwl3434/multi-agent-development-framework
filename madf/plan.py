"""Plan files, task types and agent routing."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import re

from .agents import AGENTS

# First choice first. Users can override any row with `routes` in their config.
ROUTES = {
    "research": ["codex", "claude", "antigravity"],
    "implement": ["codex", "claude", "antigravity"],
    "design": ["antigravity", "claude", "codex"],
    "plan": ["claude", "codex", "antigravity"],
    "review": ["claude", "codex", "antigravity"],
    "test": ["codex", "claude", "antigravity"],
    "docs": ["claude", "antigravity", "codex"],
    "general": ["claude", "codex", "antigravity"],
}
# Checked in this order; the type with the most distinct hits wins, ties go to the earlier row.
WORDS = {
    "review": r"review|audit|critique|리뷰|검토|审查|评审|审核|レビュー|査読",
    "test": r"unit test|test case|tests?\b|테스트|测试|テスト",
    "design": r"design|\bui\b|\bux\b|css|layout|styl(e|ing)|디자인|화면|레이아웃|设计|界面|布局|デザイン|画面|レイアウト",
    "docs": r"docs?\b|readme|document(ation)?|translat|문서|번역|文档|翻译|ドキュメント|翻訳|文書",
    "research": r"research|investigate|find out|compare|collect|조사|찾아|비교|수집|调研|调查|比较|収集|調査|比較",
    "plan": r"\bplan\b|architect|roadmap|계획|설계|规划|方案|架构|計画|設計",
    "implement": r"implement|\bfix\b|\bbug|refactor|\bcode\b|\badd\b|build|구현|수정|버그|고쳐|추가|코드|实现|修复|代码|重构|実装|修正|バグ|コード",
}
# Only refine research routing, without changing how auto selects a task type.
UI_RESEARCH = re.compile(
    r"\b(?:ui|ux|screens?(?![- ]?scrap)|screenshots?|layouts?|user[ -]+flows?|user interface|user experience|design examples?)\b"
    r"|화면|사용(?:자)?\s*흐름|사용자\s*경험|레이아웃|디자인\s*사례"
    r"|界面|屏幕|布局|用户体验|(?:用户|使用|操作)流程|设计(?:案例|示例)"
    r"|画面|レイアウト|ユーザー?フロー|操作の流れ|デザイン(?:事例|例)",
    re.I | re.ASCII,
)
ID = re.compile(r"[A-Za-z0-9_-]{1,40}")


class PlanError(ValueError):
    pass


def classify(text):
    best, score = "general", 0
    for kind, pattern in WORDS.items():
        hits = len({m.group(0).lower() for m in re.finditer(pattern, text, re.I)})
        if hits > score:
            best, score = kind, hits
    return best


@dataclass
class Task:
    id: str
    prompt: str
    type: str = "auto"
    agent: str = ""                # preferred agent; empty means route by type
    fallback: bool = True          # allow other agents after the preferred one fails
    access: str = "read"           # read or write
    files: list = field(default_factory=list)       # patterns a write task may change
    scratch: list = field(default_factory=list)     # Git-ignored folders where build leftovers are fine
    depends_on: list = field(default_factory=list)
    verify: list = field(default_factory=list)      # commands the engine runs, as argument lists
    expect: dict = field(default_factory=dict)      # contains, json, files
    review: bool = False           # a different agent must approve the result
    retries: int = 1               # extra tries per agent
    timeout: int = 900

    def routed_type(self):
        return classify(self.prompt) if self.type == "auto" else self.type


@dataclass
class Plan:
    tasks: list
    goal: str = ""
    context: str = ""

    def to_json(self):
        return json.dumps({"version": 1, "goal": self.goal, "context": self.context,
                           "tasks": [asdict(t) for t in self.tasks]}, ensure_ascii=False)


def _need(ok, message):
    if not ok:
        raise PlanError(message)


def _strings(value, where):
    _need(isinstance(value, list) and all(isinstance(x, str) and x for x in value), where + ": list of strings expected")


def load(data):
    """Validate everything. Unknown keys are errors, so a typo never silently drops a safety setting."""
    _need(isinstance(data, dict), "plan: object expected")
    _need(not set(data) - {"version", "goal", "context", "tasks"}, "plan: unknown key")
    _need(data.get("version", 1) == 1, "version: only 1 is supported")
    for key in ("goal", "context"):
        _need(isinstance(data.get(key, ""), str), key + ": text expected")
    rows = data.get("tasks")
    _need(isinstance(rows, list) and 1 <= len(rows) <= 50, "tasks: 1 to 50 tasks expected")
    tasks, seen = [], set()
    for row in rows:
        _need(isinstance(row, dict), "task: object expected")
        extra = set(row) - set(Task.__dataclass_fields__)
        _need(not extra, "task: unknown key %s" % ", ".join(sorted(extra)))
        tid = row.get("id")
        _need(isinstance(tid, str) and ID.fullmatch(tid), "task id: letters, digits, _ and - only")
        _need(tid not in seen, tid + ": duplicate id")
        seen.add(tid)
        _need(isinstance(row.get("prompt"), str) and row["prompt"].strip(), tid + ".prompt: text expected")
        t = Task(**row)
        _need(t.type == "auto" or t.type in ROUTES, tid + ".type: unknown type")
        _need(t.agent in ("", *AGENTS), tid + ".agent: unknown agent")
        _need(t.access in ("read", "write"), tid + ".access: read or write")
        for name in ("fallback", "review"):
            _need(isinstance(getattr(t, name), bool), "%s.%s: true or false" % (tid, name))
        _need(type(t.retries) is int and 0 <= t.retries <= 5, tid + ".retries: 0 to 5")
        _need(type(t.timeout) is int and 1 <= t.timeout <= 7200, tid + ".timeout: 1 to 7200 seconds")
        _strings(t.files, tid + ".files")
        _strings(t.scratch, tid + ".scratch")
        _strings(t.depends_on, tid + ".depends_on")
        _need(isinstance(t.verify, list), tid + ".verify: list expected")
        for cmd in t.verify:
            _strings(cmd, tid + ".verify")
            _need(cmd, tid + ".verify: empty command")
        _need(isinstance(t.expect, dict) and not set(t.expect) - {"contains", "json", "files"}, tid + ".expect: unknown key")
        _strings(t.expect.get("contains", []), tid + ".expect.contains")
        _strings(t.expect.get("files", []), tid + ".expect.files")
        _need(isinstance(t.expect.get("json", False), bool), tid + ".expect.json: true or false")
        for p in t.files + t.scratch + t.expect.get("files", []):
            _need(not re.match(r"[/\\]|[A-Za-z]:", p) and ".." not in re.split(r"[/\\]", p), tid + ": path must stay in the workspace")
        for p in t.scratch:  # a wildcard first would also cover .env and other private files
            top = re.split(r"[/\\]", p)
            _need(len(top) > 1 and top[0].lower() not in ("", ".", ".git") and not re.search(r"[*?\[]", top[0]),
                  tid + ".scratch: start with a folder name, such as .cache/*")
        _need(t.access == "write" or not (t.files or t.scratch), tid + ".files, .scratch: only for write tasks")
        tasks.append(t)
    done = set()
    for t in tasks:
        _need(set(t.depends_on) <= seen, t.id + ".depends_on: unknown task")
    while len(done) < len(tasks):
        step = {t.id for t in tasks if t.id not in done and set(t.depends_on) <= done}
        _need(step, "tasks: circular dependency")
        done |= step
    return Plan(tasks, data.get("goal", ""), data.get("context", ""))


def candidates(task, routes=None):
    """Agents to try, in order."""
    kind = task.routed_type()
    if routes and kind in routes:
        order = list(routes[kind])
    elif kind == "research" and UI_RESEARCH.search(task.prompt):
        order = ["antigravity", "codex", "claude"]
    else:
        order = list(ROUTES[kind])
    if task.agent:
        if not task.fallback:
            return [task.agent]
        order = [task.agent] + [a for a in order if a != task.agent]
    return order if task.fallback else order[:1]


def extract_json(text, want):
    """First JSON object in free text that contains the key `want`."""
    decoder, at = json.JSONDecoder(), text.find("{")
    while at >= 0:
        try:
            value, _ = decoder.raw_decode(text, at)
            if isinstance(value, dict) and want in value:
                return value
        except ValueError:
            pass
        at = text.find("{", at + 1)
    return None
