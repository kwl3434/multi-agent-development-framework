---
name: safe-deploy
description: Check a website, get approval, deploy it, and verify the update at the live URL. Use this when asked to deploy, upload to a site, publish online, or roll out a new version.
---

# Deploying safely

## 1. Before deployment

1. Check the project instructions (`CLAUDE.md`, `AGENTS.md`, `README.md`) for the deployment command, destination, and folder to upload.
2. If the project displays a version number, bump it. If it has patch notes, follow “Writing patch notes” below. Then build the project and run all checks. Do not deploy if even one check fails.
3. Inspect the changed screens yourself at desktop and phone sizes.
4. Review the file list in the folder to upload. It must contain no secrets, personal information, `.env`, private material, or raw research files.
5. Commit the version you tested. Repeat the checks if any files change afterward.

### Writing patch notes

- Write notes only for projects that already have patch notes or a changelog. If neither exists, ask whether one is needed before creating one.
- Follow the project instructions and the previous entry for location and format. If user-facing notes and development records are separate, update both.
- Gather all changes since the last deployed version from the commits. Never rely on memory or this conversation alone.
- Write one change users will notice per line. List new features, changes, then fixes. Leave out file names, function names, and task numbers. Include removed features too.
- If users will see no changes, keep it brief with wording like “Stability improvements.” Never invent changes. Describe security fixes without revealing how to exploit the issue.
- Include the same number of entries with the same content in every language the service supports. Use the exact button and menu labels shown in each language.
- Check that the top entry has the version and date of this deployment. Write a new version entry and leave entries for deployed versions untouched.

## 2. Getting approval

Briefly explain what will change, what users will notice (use the patch notes if available), and what still needs work. Give the destination URL and ask for approval. Ask about pushing to GitHub at the same time.

- Approval covers only that version. Ask again for each new version.
- If the user approved before testing finished and the content has since changed, get approval again.
- If the request already says “deploy it,” skip asking again for work within that scope.

## 3. Deploying

- Use the command specified by the project. If sign-in is required, ask the user to sign in.
- Command output may contain email addresses or account numbers. Keep it out of your reply.
- Before pushing to GitHub, check the remote for new commits. For repositories that must stay private, verify visibility with `gh repo view --json visibility`. Never force an overwrite.

## 4. Checking the live URL

The new version may take more than 1 minute to reach everyone. Seeing the old screen right away does not mean deployment failed.

```
python <skill folder>/scripts/compare_live.py https://address/ dist/index.html
```

Retry for up to 3 minutes until the content matches. If the server changes files as it serves them (through compression or code injection), the content may differ. Check the version number on screen in that case.

Then open the URL in a browser at desktop and phone sizes and go through the most important task once. Check for on-screen errors and failed requests. Do not take actions that leave real records, such as increasing visitor counts or placing orders.

## 5. Reporting back

Share the URL, what changed, and what you actually verified. Tell the user to refresh if they see the old screen. Report any problems immediately and ask whether to roll back to the previous version.
