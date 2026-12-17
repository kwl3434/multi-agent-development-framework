---
name: ai-team
description: Split large tasks among Claude, Codex (GPT), and Antigravity (agy), then check and merge the results. Use this when the user asks you to use codex, GPT, or agy, to split work to save tokens, or to give implementation or design work to another AI. Skip this if another AI assigned you the work.
---

# Sharing work among AI tools

| Task | Assign to |
|---|---|
| Repeated research using the same method | Codex with low reasoning effort (also use the `verified-research` skill if available) |
| Large implementation with a clear scope | Codex |
| Interface design | agy |
| Planning, small edits, merging, checking screens, and explaining results to the user | Claude |

Writing a brief and checking the results take time too. Make small changes in just a few places yourself.

## Before assigning work

1. Check sign-in with `codex login status` and `agy login --status`. If signed out, ask the user to sign in. Never accept sign-in codes or passwords.
2. Commit the current state or create a separate working folder (git worktree). Do not edit the same files while the other AI works.
3. Files you share go to the AI provider. Share only what the task requires. Leave out secrets, personal information, and material subject to usage restrictions.
4. Write the brief in a file.

```markdown
# What to change and why    Use the user's exact words
## What to read             List files and functions, plus large files to avoid opening
## What to build            Describe how the result should look and behave
## What to preserve         List behavior, files, calculation results, and speed that must stay the same
## Checks                   Give measurable pass criteria
When done, briefly list changed files, test results, and remaining limitations. Do not commit.
```

Include what already works under “What to preserve.” Anything left out might disappear, including spacing between people in a queue, the shape of tables, or the colors used for people.

## Running the tools

Run these in the background.

```
codex exec -s workspace-write -C <folder> -o <result.md> "Read <brief> and implement it exactly as written." < /dev/null
agy --mode accept-edits --print-timeout 900s -p "Read BRIEF.md and carry it out. Edit only the files it allows. Do not run commands."
```

- If Windows cannot find `agy`, run it using the full path `%LOCALAPPDATA%\agy\bin\agy.exe`.
- In Git Bash, codex may stall waiting for input without `< /dev/null`.
- Never use options that disable safeguards (`--dangerously-...`).
- If you hit a usage limit, wait until the time shown in the notice and try again. If the brief becomes outdated while you wait, append the changes.

## After receiving the results

1. Use `git status` and `git diff` to check that only allowed files changed, then read the code.
2. Run all checks yourself, even if the report says everything passed.
3. Capture the same scenes before and after the work and compare them side by side. Include the full view, a close-up, a phone-sized view, and the busiest moment. Tests can miss overlaps and missing objects.
4. Fix any issues you find and add checks to catch them if they return.
5. Tell the user what changed and what limitations remain. Get separate approval for deployment and public release.
