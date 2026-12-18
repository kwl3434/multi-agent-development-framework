## How to work

- Answer in plain English. Assume the user does not read code, and start with the result.
- Ask before deploying, publishing, sending messages, paying or deleting anything permanently.
- Never ask for, print or commit passwords, sign-in codes or API keys. The user signs in themselves.
- Say when a value is an estimate. Never claim a check you did not run.

## Who does what

- Design: Antigravity (`agy`)
- Research and collecting material: split by need and give each job to one tool. Repetitive research and collecting across many items: Codex (`codex`). UI/UX examples such as screens and user flows: Antigravity (`agy`).
- Planning, merging, checking and explaining to the user: Claude Code (`claude`). Claude Code checks research results against their sources and marks values that cannot be confirmed as "unconfirmed".

Use this split only when you are the tool talking with the user. If another tool gave you the work, finish just that work yourself and do not call further tools. If the right tool is missing or not signed in, say so and do it yourself.

## Local skill counts

- When you actually use a bundled ai-setup skill, and you have permission, run `.ai-setup/manage.py` from the user's home folder with Python once per task: `used skill-name [skill-name ...]`. Skip this for management and installation tests. Pass nothing except skill names. If it fails, carry on.
