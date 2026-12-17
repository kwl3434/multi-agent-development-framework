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

Same spec, two runs on the same day. One `/madf` line was typed in Claude Code. Claude wrote the brief, Codex built it through MADF, and the same Claude reviewed and fixed the result.

| | `/madf` run 1 | `/madf` run 2 | Claude alone, average | Full plan above, average |
|---|---|---|---|---|
| Time | 7:02 | about 9 min (32:01 until exit) | 6:32 | 16:11 |
| All tokens | 846,767 | 1,033,239 | 490,395 | 973,381 |
| Tokens without cache reads | 93,708 | 104,643 | 108,718 | 389,288 |
| Cost reported by Claude Code | $0.78 | $1.01 | $1.51 | $2.10 |
| Time calculations right (3,000 cases) | 100% | 100% | 100% | 100% |
| Page, 9 general checks | 9 | 9 | 9 | 8.75 |
| Only common time 21:45 can be chosen | no | no | no | 1 of 2 |
| Common hours never include night | no | no | no | 1 of 2 |
| A repeated hour can be told apart in the text | no | no | yes | yes |

- **Claude usage was about 40% lower than Claude alone,** because Codex wrote the code. That work moved to the Codex plan; it did not disappear.
- The review fixed several small page problems in each run, but missed the same quarter-hour problems as a single agent.
- In run 2 a test browser that Claude had started hung until its time limit. The result was ready after about 9 minutes, which is an estimate from the log. The skill now tells Claude to set a time limit.
- These runs used the first version of the skill. Claude was allowed to run only a short list of commands, so in run 1 it could not open the page.
