---
name: madf
description: Use when the user gives work through /madf or mentions MADF. The AI in this conversation leads. It runs a MADF plan in which one AI lists the cases that are easy to get wrong, a different AI writes tests first, Codex builds, and another AI cross-reviews. Then it checks the result itself and reports back. Skip this if another AI assigned you the work.
---

# Giving work to several AIs through MADF

You lead. The user talks only to you, and you run the MADF commands.

The same meeting planner was built 18 times in different ways. Only the first run of the plan in section 2 caught all three hard traps. It used about twice the tokens and 2.7 times the time of one AI, and two more runs of the same plan missed some of the traps. So choose the way by the size of the job.

## 1. Choose the way

- **A few small edits:** do them yourself and say so.
- **An ordinary job:** give it to one AI. Building goes to `codex` and screen design to `antigravity`. If the user named an AI, use it.
- **A job that must not be wrong:** use the plan in section 2. This covers work with many edge cases, such as dates and times, money, permissions and data conversion, and work the user asked to be done carefully.
- **Before you start:** say in one line which way you chose and roughly what it costs.
- **Available AIs:** check with `python "$HOME/.ai-setup/madf" doctor`. On macOS and Linux use `python3`. If a sign-in is needed, ask the user.
- **What is sent:** everything you hand over goes to that AI's provider. Leave out secrets and personal data.
- **Antigravity's limit:** it cannot run commands. Do not make it lead or give the final review. It is also left out of cross-reviews.
- **A Git repository is needed:** outside one, MADF refuses to edit files. Check before you start. If there is none, ask whether you may run `git init`, or do the work yourself.

For one AI:

```
python "$HOME/.ai-setup/madf" ask --file brief.md --agent codex --write --files "src/*" "test/*" --verify "npm test" --approve write,run
```

The brief holds what the user said, the files to read, what to make, what must not change and how to check it. For content already in project files, give only the file names.

## 2. The plan

The order is the point:

1. **Find the traps:** one AI lists the cases that are easy to get wrong.
2. **Tests first:** an AI other than the builder writes tests from them.
3. **Build:** Codex builds.
4. **Cross-review:** another AI checks those cases with real values and rejects the work if one is wrong.

Write the plan to a file such as `tools/plan.json`. Without a screen, drop `look` and `page`.

```json
{"version":1,"goal":"The request in one line","context":"SPEC.md is the source of truth. Read it first. Reviewers check every case from the risks task with real values and, if one is wrong, reject with its input and expected result.",
"tasks":[
{"id":"risks","type":"review","agent":"claude","prompt":"List up to 12 cases that implementations usually get wrong, each with an input and the expected result."},
{"id":"look","type":"design","agent":"antigravity","prompt":"Propose the desktop and phone design in at most 25 lines. It should not look like a template."},
{"id":"tests","type":"test","agent":"claude","depends_on":["risks"],"access":"write","files":["test/*"],"prompt":"Write tests covering every case from risks. Work out expected values from the rules. Do not create implementation files.","expect":{"files":["test/main.test.js"]},"timeout":1800},
{"id":"build","type":"implement","agent":"codex","depends_on":["tests"],"access":"write","files":["src/*"],"prompt":"Build what was asked. If a test contradicts the spec, report it instead of bending the code.","verify":[["npm","test"]],"review":true,"retries":2},
{"id":"page","type":"design","agent":"antigravity","depends_on":["look","build"],"access":"write","files":["index.html","style.css","src/app.js"],"prompt":"Build the screen from the proposed design. Do not change the logic code.","verify":[["npm","test"]],"review":true,"retries":2}
]}
```

- **File names and check commands:** change them to fit the project. The AI that writes the tests and the AI that builds must differ.
- **Time limit:** the default is 15 minutes. Give slow tasks, such as writing tests, `"timeout":1800` as in the example.
- **Build leftovers:** if a build or test puts files in a folder such as `.cache`, add `"scratch":[".cache/*"]` (`--scratch` for `ask`). Without it the task stops as an edit outside the allowed files. Only files that Git ignores are accepted.
- **Run it:** first check the agents and permissions with `python "$HOME/.ai-setup/madf" run tools/plan.json --dry-run`. Then run `run tools/plan.json --approve write,run --max-tokens 3000000` in the background. The limit counts new tokens, without cache reads. Start from the top folder of the Git repository after looking at `git status`, and do not edit the same files meanwhile.
- **Approval:** add `--approve` only for changes the user asked for.
- **If it stops:** use `status RUN_ID --output` to see completed steps and why work was rejected or failed. Check that the previous run has ended and inspect local changes. Check the provider for quota resets and use `doctor` to find available alternatives.
- **Resume safely:** `resume RUN_ID --dry-run` previews the entire plan and its permissions. Recheck approvals and budget limits before using `resume RUN_ID`. Only unfinished tasks run again. Work that only lacked a review is not redone, just checked and reviewed. An interrupted task may already have changed files.

## 3. Check it yourself

Each action rereads the whole conversation. Keep the checks, but use few actions.

1. Read `git status`, `git diff`, new files and check results in one command.
2. Do not trust passing checks alone. Run the risks cases against the real result with one script. For a screen, enter those cases yourself.
3. Fix small problems yourself. For a big one, hand it over once more with a brief that lists only the problems. If two tries fail, do it yourself or ask the user.
4. Run the checks again after fixing. Stop any program you started for testing. If a command is blocked, do not keep trying other ways. Say what you could not check.

## 4. Report

Say briefly:

- what was done
- who did what
- problems that were rejected or that you fixed
- what you could not check
- the tokens used

Commits, deployment and publishing need separate approval.
