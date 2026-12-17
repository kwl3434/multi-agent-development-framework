# A real run: meeting planner

Three real agents built the page in [`result`](result) from [`start/SPEC.md`](start/SPEC.md) and [`plan.json`](plan.json) on 17 December 2026. Nobody edited the code by hand. Windows 11, MADF 0.1.0, one run.

| Time | What happened |
|---|---|
| 0:00 | Claude Code lists date and time traps while Antigravity starts on the design. Antigravity is refused a file, so Claude Code takes over. |
| 0:49 | Claude Code writes the tests, before any code exists. |
| 2:34 | Codex writes `src/time.js`. The tests pass and Claude Code approves it. |
| 3:47 | Antigravity starts the page and uses up its plan limit. Claude Code takes over. |
| 13:37 | All tests pass. **Codex rejects the page:** the common hours are wrong when a city is a quarter hour off, and two different 01:00 columns look the same when the clocks go back. |
| 15:38 | All tests pass. **Codex rejects it again:** with Kathmandu, London and San Francisco the only common time is 21:45, and nobody can select it. |
| 17:16 | Codex approves. |

Usage: Claude Code 7 calls and $2.59 as reported by the CLI, Codex 4 calls, Antigravity 4 failed calls. Codex and Antigravity do not report a cost.

Afterwards we opened the result in Chrome at desktop and phone width, and checked the 21:45 case, copying, the arrow keys and a daylight saving date.

What this does not show: one run proves little. In a second run all three agents finished their work, but the reviewer missed the 21:45 problem. See the [comparison with one agent](COMPARISON.md). Antigravity finished nothing in this first run. MADF also retried twice after the plan limit, which it no longer does.

## Open the result

```sh
python -m http.server 8000 --bind 127.0.0.1 -d examples/meeting-planner/result
```

Then open http://127.0.0.1:8000.

## Run it yourself

This uses your own plans and takes a while. Copy `start` to a new folder, make it a Git repository, and run the plan there.

```sh
madf run plan.json --workspace ../my-planner --approve write,run --max-cost 5
```
