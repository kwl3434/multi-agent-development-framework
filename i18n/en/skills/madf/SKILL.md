---
name: madf
description: Use when the user gives work through /madf or mentions MADF. The AI in this conversation conducts. It hands the task to Codex, Antigravity or Claude, reviews the result itself and reports back. Skip this if another AI assigned you the work.
---

# Giving other AIs work from the conversation

You are the conductor. The user talks only to you, and you run the MADF commands. One AI builds and you review. Every extra call costs tokens.

## 1. Decide whether to hand it over

- If only a few places need changing, do it yourself and say so.
- Give implementation and repeated research to `codex`, and interface design to `antigravity`. Choose an AI other than yourself. If the user named one, use it.
- Check which ones are ready with `python "$HOME/.ai-setup/madf" doctor`. On macOS and Linux use `python3`. If a sign-in is needed, ask the user to do it.
- What you hand over is sent to that AI's provider. Leave out secrets and personal information.

## 2. Write the brief

Put a short brief straight in the command (`ask "..."`). Write a long one to a file and pass it with `--file`. Include the user's words, the files to read, what to build, what must not change and the conditions to check. If something is already in a project file, name the file instead of copying it.

## 3. Hand it over

Run this in the top folder of the Git repository, after looking at `git status`. It takes minutes, so run it in the background. Do not edit the same files meanwhile.

```
python "$HOME/.ai-setup/madf" ask --file BRIEF.md --agent codex --write --files "src/*" "test/*" --verify "npm test" --approve write,run
```

- For research only, leave out `--write`, `--files`, `--verify` and `--approve`.
- Keep `--files` down to the files that may change. Put the project's own check command in `--verify`.
- Add `--approve` only when the user asked for that change. If other files or commands are needed, ask first.
- Add `--review` for a second AI's review only when mistakes are expensive: payments, sign-in, personal data.
- For several separate tasks with an order, write a plan file and use `run`.

## 4. Review it yourself

Every action rereads the whole conversation, so keep the review but use few actions.

1. Read `git status`, `git diff`, the new files and the check result in one command. Do not reopen files you have already seen.
2. Passing checks are not enough. Compare the result with the request point by point, then pick two or three edge cases the checks may miss and run them in one script.
3. Collect the problems and handle them together. Fix small ones yourself. For large ones, hand over a new brief with only the problems, once. If the second try fails, do it yourself or ask the user.
4. When everything is fixed, run the checks again. If it is a page, open it now, once. Give any program you start for testing a time limit, and stop it afterwards. If a command is blocked, do not keep trying other ways; report that you could not check it.

## 5. Report

Say briefly what works now, who did it, which problems you found and fixed, and what you could not check. Get separate approval before committing, deploying or publishing.
