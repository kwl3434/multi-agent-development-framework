# MADF compared with one agent

Same [SPEC.md](start/SPEC.md), two runs each, 17 December 2026, Windows 11. The single agents could run the tests themselves and were told to check their own work. **On this task MADF did not save tokens or time, and its quality was not reliably better.**

| | MADF run 1 | MADF run 2 | Claude alone 1 | Claude alone 2 | Codex alone 1 | Codex alone 2 |
|---|---|---|---|---|---|---|
| Time | 17:16 | 15:06 | 5:56 | 7:07 | 4:56 | 4:43 |
| All tokens | 1,002,118 | 944,643 | 361,916 | 618,873 | 480,743 | 608,918 |
| Tokens without cache reads | 340,913 | 437,663 | 98,108 | 119,328 | 30,614 | 29,937 |
| Cost reported by Claude Code | $2.59 | $1.61 | $1.35 | $1.67 | - | - |
| Time calculations right (3,000 cases) | 100% | 100% | 100% | 100% | 100% | 100% |
| Page, 9 general checks | 9 | 8.5 | 9 | 9 | 9 | 9 |
| Only common time 21:45 can be chosen | yes | no | no | no | no | no |
| Common hours never include night | yes | no | no | no | no | no |
| Tests written by the agents | 90 | 54 | 16 | 21 | 7 | 7 |

- The two quarter-hour problems were found by a reviewer in run 1, so checking for them favours MADF. In run 2 the reviewer found other real problems but missed these.
- A repeated hour could be told apart in every version, at least in the copied text.
- Run 2 lost half a point for a missing page icon, which shows as a browser error.
- The checks were written down before the single-agent results were seen. The person scoring knew which version was which.
- Codex and Antigravity do not report a cost. In run 1 Antigravity finished nothing, and the single runs overlapped with run 2, which may have affected the times.
- Two runs of one small task show a tendency, not a rule.

A small task with a clear specification is a good fit for one agent. MADF is worth trying when a second opinion matters more than tokens, when one plan runs out halfway, or when work has to be split across plans.

## The plan again, ten days later

27 December 2026, one run with the current engine. The [plan](plan.json) has one more sentence than in runs 1 and 2: reviewers must check every listed case with real values. This time all three agents did their own part and none ran out of its plan.

| | Run 3 | Average of runs 1 and 2 | Claude alone, average |
|---|---|---|---|
| Time | 20:07 | 16:11 | 6:32 |
| All tokens | 1,127,295 | 973,381 | 490,395 |
| Tokens without cache reads | 490,121 | 389,288 | 108,718 |
| Cost reported by Claude Code | $2.57 | $2.10 | $1.51 |
| Time calculations right (3,000 cases) | 100% | 100% | 100% |
| Page, 9 general checks | 8.5 | 8.75 | 9 |
| Only common time 21:45 can be chosen | no | 1 of 2 | 0 of 2 |
| Common hours never include night | no | 1 of 2 | 0 of 2 |
| A repeated hour can be told apart | yes | 2 of 2 | 2 of 2 |
| Tests written by the agents | 39 | 90 and 54 | 16 and 21 |

- Claude Code rejected the first page. Pressing Ctrl+C after choosing a time copied nothing and moved the choice from 07:30 to 07:00. We took the fix out again and saw the same thing happen, so the finding was real. No test covered it.
- The page uses half-hour columns, so it says there is no common time for Kathmandu, London and San Francisco, although 21:45 to 22:00 works. For London and Kathmandu it marks everyone as awake until 16:30, although Kathmandu reaches 22:00 at 16:15. The reviewer missed both.
- It lost half a point for a missing page icon, as run 2 did.
- The 3,000 cases were drawn again with a new script, so they are not the same cases as before. The old result also gets all of them right.
- The result of run 1 is [in the history](https://github.com/kwl3434/multi-agent-development-framework/tree/7087911/examples/meeting-planner/result).

## `/madf` from Claude Code

Same spec, same day. One `/madf` line was typed in Claude Code. Claude wrote the brief, Codex built it through MADF, and the same Claude reviewed and fixed the result. After runs 1 and 2 the skill was changed to use fewer actions: read everything in one command, fix problems together, open the page once at the end, and stop when a command is blocked. Runs 3 and 4 use that version.

| | Run 1 | Run 2 | Run 3 | Run 4 | Average 1-2 | Average 3-4 | Claude alone, average |
|---|---|---|---|---|---|---|---|
| Time | 7:02 | about 9 min (32:01 until exit) | 5:31 | 7:57 | about 8 min | 6:44 | 6:32 |
| Claude actions | 26 | 33 | 14 | 17 | 30 | 16 | - |
| Claude tokens | 425,397 | 804,702 | 400,111 | 333,723 | 615,050 | 366,917 | 490,395 |
| Codex tokens | 421,370 | 228,537 | 255,618 | 697,781 | 324,954 | 476,700 | - |
| All tokens | 846,767 | 1,033,239 | 655,729 | 1,031,504 | 940,003 | 843,617 | 490,395 |
| Tokens without cache reads | 93,708 | 104,643 | 74,931 | 92,417 | 99,176 | 83,674 | 108,718 |
| Cost reported by Claude Code | $0.78 | $1.01 | $0.60 | $0.71 | $0.90 | $0.65 | $1.51 |
| Time calculations right (3,000 cases) | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| Page, 9 general checks | 9 | 9 | 9 | 9 | 9 | 9 | 9 |
| Only common time 21:45 can be chosen | no | no | no | no | | | no |
| Common hours never include night | no | no | no | no | | | no |
| A repeated hour can be told apart in the text | no | no | yes | yes | | | yes |

- **Claude cost was 57% lower than Claude alone with the current skill,** because Codex wrote the code. That work moved to the Codex plan; it did not disappear.
- All tokens together are still higher than with one agent. About 90% of them are cache reads: the same conversation read again at every action.
- Codex use varied threefold between runs. The skill changes do not control that.
- The review fixed small problems but never found the quarter-hour ones.
- Claude was allowed to run only a short list of commands, so in runs 1, 3 and 4 it could not open the page and said so. The page checks above were done afterwards.
- In run 2 a test browser that Claude had started hung until its time limit. The 9 minutes is an estimate from the log.
- Two runs each show a tendency, not a rule.

## Other ways of splitting the work

Same spec, 17 and 18 December 2026. Tokens are for building the page once; where there were two runs, the average. "New tokens" leaves out cache reads. Only Claude reports a cost.

| | Antigravity alone | Antigravity leads three | Claude leads three | Three, shared memory | Three, no memory |
|---|---|---|---|---|---|
| Runs | 2 | 2 | 1 | 1 | 1 |
| Time | 9:00 | 21:56 | 25:38 | 31:44 | 27:42 |
| All tokens | 693,140 | 1,930,012 | about 3,960,000 | 4,893,971 | 4,831,699 |
| New tokens | about 240,000 | 610,609 | about 590,000 | 737,666 | 654,183 |
| Time calculations right (3,000 cases) | 100% | 100% | 100% | 100% | 100% |
| Page, 9 general checks | 8.75 | 8.75 | 9 | 9 | 9 |
| Only common time 21:45 can be chosen | 0 of 2 | 0 of 2 | no | no | no |
| Common hours never include night | 0 of 2 | 1 of 2 | yes | yes | no |
| A repeated hour can be told apart | 2 of 2 | 2 of 2 | yes | no | yes |

- **Antigravity alone:** Antigravity built the whole page.
- **Antigravity leads three:** Antigravity wrote the plan and the reviews, and MADF ran them with Claude, Codex and Antigravity. Antigravity cannot run commands, so it judged the result from the code only. Claude's screen code was rejected twice in both runs and Codex finished it.
- **Claude leads three:** Claude led in one conversation, Antigravity designed and chose fonts, and Codex wrote and checked the code. The test setup blocked the font download, so the fonts were added before scoring.
- **Three, with and without shared memory:** Claude led, Codex built and Antigravity designed. In the shared-memory runs all three could read and write a local [knowledge-mcp](https://github.com/tjdskaqks/knowledge-mcp) server. A second conversation then added a 12/24-hour switch. With memory that step took 1,689,158 tokens and 8:13; without it, 1,366,038 tokens and 10:08. Both switches worked: they start at 24 hours, change every time on the page and in copied text, and survive a reload. Claude's reported cost for both steps was $2.99 with memory and $3.23 without. The second pair of runs stopped at a Claude usage limit.

**What the 18 runs show.** For a small job with a clear spec, one AI was cheapest and fastest. Splitting the work between three AIs cost 4 to 10 times the tokens for the same basic quality. Reviews by several AIs caught the night-time trap in 4 of 8 runs, against 0 of 6 for one AI alone, but only the first run of the original MADF plan caught all three traps. Shared memory did not help on a task this size. This is why `/madf` now picks the way by the size of the job and keeps the original plan for work that must not be wrong.
