---
name: web-walkthrough
description: Automatically run through a web service from start to finish several times in a browser to find overflowing text, off-screen buttons, errors, and places where users get stuck. Use this when asked for an end-to-end walkthrough, automated playtesting, or real-world checks on phones or across languages, and after changing a multi-step interface. Use web-ui-check for code-only reviews.
---

# Automated end-to-end walkthroughs

`scripts/walk.mjs` handles screen sizes, languages, repeated runs, checks, and screenshots. Only the clicks vary by service, so write just that part in a short flow file.

## 1. Setup

1. If the project already has a flow file such as `tests/walkthrough.mjs`, adapt it. Otherwise, create one in a temporary folder. If it looks worth reusing, ask whether to add it to the project.
2. Look up the actual selectors in the interface code. Prefer `input[value=...]` or classes over text so the flow works across languages.
3. Start the service locally. Record the URL and process ID. When finished, stop only what you started.
4. You need Node and a copy of Playwright installed in the project (one of `@playwright/test`, `playwright`, or `playwright-core`). Ask before installing anything missing.

## 2. Flow file

```js
export default {
  langs: ['ko', 'en'],       // Defaults to ['ko']. Sets the browser language and lang in flow
  runs: 3,                   // Use 3 or more if anything is random
  // sizes: [['<size>', 375, 812]],  // Replace <size> with a custom name
  // If omitted, the defaults are a desktop (1280x900), a laptop with a short screen (1278x800), and a phone (375x812)
  // block: ['**/api/count'],  Block requests that leave records, such as visitor counts
  async flow({ page, lang, size, run, check }) {
    await page.click('.start');
    await check('question', { see: ['.next'] });   // All of .next must be visible without scrolling
    await page.click('.next');
    await page.waitForSelector('.result');
    await check('result');
  },
};
```

- `check(name, { see })` checks for horizontal overflow, clipped button text, and whether the items in `see` are on screen at that moment. You can call it repeatedly with the same name.
- In `see`, list only items that must be visible without scrolling. If scrolling is expected on phones, use `size.name` to handle them separately. Match the size name exactly as shown in the script output, including for the default sizes.
- Limit the number of loop iterations. At the end, use `waitForSelector` to wait for the final screen so a stalled run cannot count as a success.
- Include any behavior changed in this update, such as going back, canceling, or leaving an input blank.

## 3. Running the walkthrough

```
node <skill folder>/scripts/walk.mjs flow.mjs --project projectFolder --url http://localhost:5173 --out screenshotFolder
```

- To rerun one combination, use `--only phone/tr/2` (the default sizes are `PC`, `laptop` and `phone`). On local URLs, random values stay fixed for each combination, making it easy to recreate the same situation. Time-dependent screens may still differ. Increase `runs` to try more random combinations.
- Live URLs require `--live`. This blocks requests that may save data (all non-GET requests) and reports the blocked URLs. Add URLs that count visits or other events via GET to `block` yourself. Never run flows involving orders, payments, posting, or required sign-in on a live site.
- Exit code 1 means the walkthrough found problems. Exit code 2 means it could not run.

## 4. Reviewing results

1. Open each issue's screenshot to see whether it shows a real problem. `ellipsis` problems are often intentional. Repeated issues appear on one line with a screenshot from the worst affected combination.
2. If a run stalls, the cause may be a service issue or a faulty selector in the flow file. Use the screenshot to tell which.
3. Even if the report shows no issues, review a few of the final screenshots saved for each combination. Automated checks miss overlaps, color problems, and awkward wording.
4. If asked to fix issues, make the fixes, verify them with `--only`, then rerun the full set. If asked only to check, leave everything unchanged.

In plain language, report the sizes, languages, and number of runs. List separately what you found, what you fixed, and what you could not check. Never claim an issue is fixed just because it did not recur.
