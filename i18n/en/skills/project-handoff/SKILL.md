---
name: project-handoff
description: Save and restore progress locally when handing work over to a new conversation or another AI.
---

# project-handoff

1. In the Git project, run python "<skill folder>/scripts/snapshot.py" to save the current branch, commit, and changed paths to .ai/STATUS.json.
2. In .ai/HANDOFF.md, record the goal, reasons for decisions, latest checks and results, scope of approval, and next steps in 15 lines or fewer. Keep other contributors’ notes. Leave out secrets and verbatim conversations. Do not commit .ai/.
3. When resuming, read both files first and compare them with the current HEAD and list of changes. Review changed files and recheck previous tests and scheduled tasks.
