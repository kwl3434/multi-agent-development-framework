# AI Team Setup

[한국어](README.md) · [Security and releases](SECURITY.md)

Share instructions and ten skills across Claude Code, Codex and Antigravity. The active assistant can delegate a bounded task when authorized, check the results and ask before publishing. The animation illustrates a possible workflow.

```mermaid
flowchart LR
  User --> Lead["Active assistant"]
  Lead -->|Research| Codex
  Lead -->|Design| Antigravity
  Codex --> Review["Review + tests"]
  Antigravity --> Review
  Review --> User
  User -->|Approval| Publish
```

![Example setup and collaboration](docs/demo.gif)

## Install from a reviewed checkout

Use Git, Python 3.10+ and PowerShell 7 on Windows. Back up custom skills with matching names. Check the commit against a trusted reference and inspect the scripts before running them.

```sh
git clone https://github.com/kwl3434/ai-team-setup.git
cd ai-team-setup
git log -1 --oneline
```

Windows PowerShell

```powershell
python -I verify.py
pwsh -File ./install.ps1
```

macOS or Linux

```bash
python3 -I verify.py
bash ./install.sh
```

Stop if verification fails. The default setup checks existing CLIs and installs shared instructions under ~/.claude, ~/.codex and ~/.gemini. It writes skills under ~/.agents/skills and ~/.claude/skills. Install vendor tools separately and sign in yourself. MCP connections remain account-specific.

## Manage skills

Run `python ~/.ai-setup/manage.py list` from a Git project root. Use `audit` for duplicates and `stats --days 30` for local self-reported counts. To scope a skill, run `disable simulation-test`, then `add simulation-test` with the same command prefix. Reverse with `remove simulation-test` then `enable simulation-test`. Restart the assistant in the project.

To uninstall, preserve custom edits, remove the managed instruction blocks between ai-setup markers and move the installed skill folders and manager to a backup. Local usage data stays under ~/.ai-setup.

## License

[MIT](LICENSE) © 2026 kwl3434

The [GitHub Actions example](docs/check.yml.example) requires separate activation.
