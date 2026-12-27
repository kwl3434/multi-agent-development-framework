<img src="assets/logo.svg" width="96" height="96" alt="MADF">

# Multi-Agent Development Framework (MADF)

**English** · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

MADF runs Claude Code, Codex and Antigravity as one team on your own computer. It picks an agent for each task, runs independent tasks in parallel, passes results along, retries or switches agents on failure, has a different agent review the work, and records tokens, cost and time.

It uses the CLIs you already installed and signed in to. There is no server and nothing to install besides Python.

<img src="assets/run.en.gif" width="800" alt="MADF">

A real run, sped up from 17 minutes. Claude Code and Codex built a meeting planner. Every version passed the 90 tests, but Codex found times that were wrong or could not be chosen and sent the page back twice. Antigravity ran out of its plan limit on the way, so MADF moved its work to Claude Code. Review texts in the video are shortened. [Full story, plan and result](examples/meeting-planner) MADF is not a way to save tokens: here it used about twice as many as one agent and took longer, and a second run missed this problem. [Measured comparison](examples/meeting-planner/COMPARISON.md)

```mermaid
flowchart LR
  Plan["Plan or single task"] --> Approve{"Your approval"}
  Approve --> Engine["MADF engine"]
  Engine --> Claude["Claude Code"]
  Engine --> Codex
  Engine --> Agy["Antigravity"]
  Claude --> Check["Checks + review by another agent"]
  Codex --> Check
  Agy --> Check
  Check -->|rejected or failed| Engine
  Check -->|accepted| Result["Result + statistics"]
```

## Try the engine in a minute

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
python -m madf demo     # macOS, Linux: python3
```

No account, no API key, nothing to install besides Git and Python. The demo uses a tiny example and scripted answers, works in a temporary folder and sends nothing.

> Formerly **AI Team Setup**. Old links, `~/.ai-setup`, `AI_SETUP_*` variables and `manage.py` commands keep working.

## Install

You need Git, Python 3.9 or newer, and at least one of the three CLIs, signed in.

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
```

| System | Command |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File ./install.ps1` |
| macOS, Linux | `bash ./install.sh` |

The installer verifies file checksums, adds shared instructions and seventeen skills for the three tools, and copies MADF to `~/.ai-setup/madf`. Text you wrote in the instruction files stays, and a `.ai-setup.bak` copy is made. Skills with the same names are overwritten, so back up any you edited.

Want only the engine? Run `pip install .` in the checkout and use the `madf` command. Without pip, replace `madf` below with `python ~/.ai-setup/madf`.

## Use it from Claude Code

After installing, talk to Claude Code as usual and start with `/madf`:

```
/madf Add a CSV export to the report page
```

Claude leads and picks a way that fits the size of the job:

| Job | Way |
|---|---|
| A few edits | Claude does them itself |
| An ordinary job | One AI builds, Codex for code or Antigravity for design, and Claude reviews |
| Research (`research`) | MADF tries one AI at a time. Antigravity goes first for screens, user flows and other UI/UX examples. Codex goes first for other research. |
| A job that must not be wrong | The plan: one AI lists the cases that are easy to get wrong, a different AI writes tests first, Codex builds, and another AI cross-reviews those cases |

The plan follows the same order as the run in the video. The same meeting planner was built 17 times in 10 ways, and only the first run of this plan caught all three hard traps. It used about twice the tokens and two and a half times the time of Claude alone, and its second run missed the traps. Results for one, two and three AIs and for shared memory (knowledge-mcp) are in the [measured comparison](examples/meeting-planner/COMPARISON.md).

What the measurements showed:

- For a small job one AI is the cheapest and fastest. Three AIs splitting the work used 4 to 10 times the tokens for the same basic quality.
- Reviews by several AIs caught tricky traps more often, but not every time.
- The lead should be an AI that can run commands and check the result. Antigravity cannot run commands.
- With Codex writing the code, Claude usage was about 57% lower. Total tokens went up.

The commands below are for scripts and for larger plans.

## Use

```sh
madf doctor                                    # which agents are ready
madf ask "Review src/login.py for bugs"        # one task, agent chosen automatically
madf ask "Tidy the login page" --type design --write --files "src/*" --review
madf plan "Add a dark mode" -o plan.json       # an agent drafts a plan; nothing is executed
madf run plan.json --dry-run                   # agents, permissions and commands
madf run plan.json --approve write,run --max-tokens 500000
madf resume RUN_ID                             # only the unfinished tasks
madf status RUN_ID --output
madf stats --days 30
```

The language follows your system. Change it with `--lang` or `MADF_LANG`: `en`, `ko`, `zh-CN`, `ja`.

## Plan file

See [examples/review-and-fix.json](examples/review-and-fix.json).

| Task field | Meaning | Default |
|---|---|---|
| `id`, `prompt` | name and instructions | required |
| `type` | `research` `implement` `design` `plan` `review` `test` `docs` `general`, or `auto` to detect it from the prompt | `auto` |
| `agent`, `fallback` | preferred agent, and whether others may take over | by type, `true` |
| `access`, `files` | `read` or `write`, and patterns a write task may change (`*` also matches subfolders) | `read`, any file |
| `depends_on` | tasks that must finish first; their results are added to the prompt | none |
| `verify` | check commands as argument lists, such as `[["npm", "test"]]` | none |
| `expect` | `contains`, `json`, `files` the result must have | none |
| `review` | a different agent must approve | `false` |
| `retries`, `timeout` | extra tries per agent, seconds per call | `1`, `900` |

Top-level `goal` and `context` are shared with every task. Read tasks run together. A write task runs alone, so each change can be traced to one task.

## Settings

Optional file `~/.madf/config.json`. MADF never reads settings from a project folder, so a cloned repository cannot change them. See [examples/config.json](examples/config.json).

| Key | Use |
|---|---|
| `routes` | agent order per task type |
| `agents.NAME` | `enabled`, `model`, `command`, `price` (`input`, `cached`, `output`, USD per million tokens) |
| `policy` | `max_access`, `allow_verify` (allowed command prefixes) |
| `jobs`, `backoff` | parallel agents, seconds to wait after a usage limit |

## Safety

- Edits and check commands need your approval each time. A plan cannot approve itself.
- Permission bypass options such as `--dangerously-...` are rejected. Claude gets no shell tool, Codex stays in its sandbox, Antigravity runs in plan or accept-edits mode.
- A changed file outside `files`, or a changed Git hook, stops the task.
- Agents do not receive environment variables that look like secrets, except their own vendor's. Prompts containing something that looks like a key are not sent, and stored text is masked. Pattern matching cannot catch every secret.
- MADF never commits, pushes or deploys. Prompts and files an agent reads go to that agent's provider.

More in [SECURITY.md](SECURITY.md).

## What works and what does not yet

| Works, covered by tests | Not implemented |
|---|---|
| Common interface for three CLIs | Parallel editing in separate worktrees |
| Routing by task type, in four languages | Routing that learns from past results |
| Parallel and sequential runs, shared context and state | Live view of agent output, web dashboard |
| Retry, fallback, timeout, cancel, resume | Lock against two MADF runs in one folder |
| Checks, cross review, change tracking | Shell commands run by the agents themselves |
| Token, cost and time statistics, limits | Automatic commit, merge or deploy (by design) |
| Skill installer and manager | PyPI package |

Limits worth knowing: only Claude reports a cost, so the others show "unknown" unless you set a price. Limits are checked before each call, so a running call can go past them. Read-only mode relies on each CLI's own controls. CI tests use stand-in CLIs; real CLIs were tried on Windows only.

## Skills

```sh
madf skills list
madf skills disable simulation-test    # turn off everywhere
madf skills add simulation-test        # then enable in the current Git project only
madf skills remove simulation-test     # undo
madf skills enable simulation-test
madf skills audit
```

Included: agy-design, android-emulator, android-test-release, app-i18n, character-art, data-license, design-review, feedback-apply, game-balance, game-music, madf, play-store-launch, project-handoff, safe-deploy, simulation-test, verified-research, web-walkthrough.

To uninstall, remove the text between the `ai-setup:start` and `ai-setup:end` markers in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/.gemini/AGENTS.md`, then delete these skill folders from `~/.claude/skills` and `~/.agents/skills`, plus `~/.ai-setup` and `~/.madf`.

## Develop

```sh
python -m unittest discover -s . -t .
python verify.py --write    # after reviewing changes to installed files
```

To add an agent, subclass `Agent` in [madf/agents.py](madf/agents.py) and implement `command()` and `parse()`.

## License

[MIT](LICENSE) © 2026 kwl3434
