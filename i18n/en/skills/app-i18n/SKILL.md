---
name: app-i18n
description: Add languages to an app, game, or web service and find missing translations, placeholder mismatches, overflowing text, and font problems. Use when asked for multilingual support, a new language, or a translation check, and after editing text in an app that has several languages.
---

# Adding languages

## 1. Choose the method

Follow the project's existing translation method if it has one. Otherwise keep the source text in one place and use one JSON file per language. Start in the device language, fall back to English if it is not supported, and remember the user's choice.

## 2. Translate

1. Make a glossary first. Buttons, menus, and names use the same word on every screen.
2. Do not join sentence fragments, because word order differs by language. Insert numbers and names with placeholders such as `{count}`.
3. Translate the meaning. Look at the screen where the text appears, and keep buttons short. Translate Simplified and Traditional Chinese separately.
4. Find and fix code that makes decisions by reading on-screen text. Translation breaks it silently.

## 3. Find gaps

```
python <skill folder>/scripts/words_check.py en.json ko.json ja.json
python <skill folder>/scripts/words_check.py --keys en ko.json ja.json
```

The first file is the source. If the source text itself is the key, use `--keys SOURCE_LANGUAGE`. It finds missing, leftover, and empty entries, different placeholders or tags, and letters from another language. The exit code is 1 if there are problems. Add it to the project's tests so later edits are caught too.

## 4. Look at the screens

- View every screen in every language on a narrow phone (320 wide) and a regular one. For web pages, use `web-walkthrough`.
- English and German run long. Japanese and Chinese have no spaces, so lines break differently. Check that words are not split.
- Fonts have different widths on computers and phones. Check with the phone's font too.
- Check numbers, dates, money, and plurals. Make sure screen reader labels, notifications, and error messages are translated.

## 5. Fonts

Chinese, Japanese, and Korean fonts are large. Keeping only the characters in use makes them small, but the font must be rebuilt after every text change. Test automatically for characters that would show as boxes. Check with `data-license` that the font may be modified and bundled this way.

## 6. Report

Say which screens you viewed in each language and what you fixed. If no native speaker reviewed the text, say so. Recommend human review for terms and payment text.
