---
name: agy-design
description: Give interface design work to the Antigravity CLI (agy), then check and merge the results. Use this when asked to improve a design, polish a screen, or create mockups, or when the user mentions agy or Antigravity. Skip this if you are agy.
---

# Giving design work to agy

1. Check sign-in with `agy login --status`. If signed out, ask the user to run `agy login`.
2. Copy only the files needed for the task into a folder inside the project that git ignores, such as `.tmp/design/`. The contents go to Google, so leave out secrets, personal information, and material subject to usage restrictions.
3. Capture the current screen at desktop and phone sizes and save the screenshots in `before/`.
4. In `BRIEF.md`, describe the target, desired look and feel, fixes in priority order, files that may change, and rules to follow. Keep the list of editable files as short as possible.
5. Run this in that folder.

   ```
   agy --mode accept-edits --print-timeout 900s -p "Read BRIEF.md and carry it out. Edit only the files it allows. Do not run commands."
   ```

   Run it in the background because it takes a few minutes. Never use `--dangerously-skip-permissions`. In PowerShell, do not use double quotes inside the prompt.
6. Compare the files to make sure only allowed files changed. Capture the same screen sizes again and inspect them yourself. Look for clipped text, horizontal overflow, and missing buttons. Run the project tests.
7. Show the user the before and after screenshots. Merge the changes into the original once the user approves.
