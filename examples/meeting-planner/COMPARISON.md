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
