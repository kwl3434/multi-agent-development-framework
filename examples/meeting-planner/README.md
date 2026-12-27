# A real run: meeting planner

Three real agents built the page in [`result`](result) from [`start/SPEC.md`](start/SPEC.md) and [`plan.json`](plan.json) on 27 December 2026. Nobody edited the code by hand. Windows 11, MADF 0.1.0, one run.

| Time | What happened |
|---|---|
| 0:00 | Antigravity proposes the design. At the same time Claude Code lists 12 date and time cases that are easy to get wrong. |
| 1:17 | Claude Code writes the tests, before any code exists. |
| 3:56 | Codex writes `src/time.js`. All 39 tests pass, and Claude Code approves it at 6:06. |
| 6:06 | Antigravity builds the page from its own design. |
| 12:11 | All tests pass. Claude Code starts its review. |
| 14:37 | **Claude Code rejects the page:** pressing Ctrl+C after choosing a time copies nothing and changes the chosen time from 07:30 to 07:00. It also lists four smaller problems, such as cut-off city names. |
| 18:12 | Antigravity has fixed them. All tests pass again. |
| 20:07 | Claude Code approves. |

| Agent | Calls | Tokens | Cost |
|---|---|---|---|
| Claude Code | 5 | 403,276 | $2.57 as reported by the CLI |
| Antigravity | 3 | 509,923 | not reported |
| Codex | 1 | 214,096 | not reported |

More than half of the tokens (637,174) are cache reads.

Afterwards we compared 3,000 time calculations with Python's own time zone data, and all were right. We also used the page in Chrome at desktop and phone width: adding and removing cities, changing the home city, copying, the arrow keys, Ctrl+C and a day when the clocks go back.

**What the review missed.** The page uses half-hour columns. For Kathmandu, London and San Francisco on 17 December the only common time is 21:45 to 22:00 in Kathmandu, and the page says there is none. With London and Kathmandu it marks everyone as awake until 16:30, although Kathmandu reaches 22:00 at 16:15. The page also has no icon.

One run proves little, and other runs will differ. An earlier run of this plan did find the 21:45 problem. How this compares with a single agent is in [COMPARISON.md](COMPARISON.md).

## Open the result

```sh
python -m http.server 8000 --bind 127.0.0.1 -d examples/meeting-planner/result
```

Then open http://127.0.0.1:8000.

## Run it yourself

This uses your own plans and takes a while. Copy `start` to a new folder, make it a Git repository, and run the plan there.

```sh
madf run plan.json --workspace ../my-planner --approve write,run --max-cost 5 --max-tokens 3000000
```
