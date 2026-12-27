---
name: play-store-launch
description: Prepare a first Google Play launch, covering listing text, images, questionnaire answers, privacy policy, rights checks, and a closed-test plan. Use when asked to prepare a store listing, a Google Play launch, or a console guide. Use android-test-release to build the app file itself.
---

# Preparing a Google Play launch

The user creates accounts, pays, signs in, accepts terms, submits questionnaires, and uploads. The AI prepares the content and step-by-step instructions.

## 1. Check the current rules

These values were checked on 2026-12-27 and can change. Open the links again before uploading.

| Item | Value | Source |
|---|---|---|
| App name, short and full description | 30, 80, and 4,000 characters | [App setup](https://support.google.com/googleplay/android-developer/answer/9859152) |
| Icon | 512x512, 32-bit PNG, up to 1 MB | [Image specs](https://support.google.com/googleplay/android-developer/answer/9866151) |
| Feature graphic | 1024x500, JPEG or PNG without transparency | Same page |
| Phone screenshots | 2 to 8, sides 320 to 3,840, long side at most 2.3 times the short side | Same page |
| Release notes | 500 characters per language | [Releases](https://support.google.com/googleplay/android-developer/answer/9859348) |
| Testing before production | Personal accounts created after 2023-11-13 need a closed test with 12 testers for 14 days in a row | [Testing rules](https://support.google.com/googleplay/android-developer/answer/14151465) |
| Ads in the app | Must suit the app's content rating | [Ads policy](https://support.google.com/googleplay/android-developer/answer/9857753) |

## 2. Text and images

- Take screenshots from the real app. Do not mention missing features or benefits you have not verified.
- Prepare each launch language separately and count the characters. Use the same names in the listing as in the app.

## 3. Questionnaire answers

Base answers about rating, data safety, target age, and ads on what the code and bundled SDKs (ads, payments, analytics) really do. Keep a table with each answer and the file that supports it. Never bend an answer to get a lower rating. Look closely at random rewards, gambling-like imagery, and chat between users.

## 4. Privacy and rights

- The privacy policy states what is collected, which SDKs are used, how to have data deleted, and whom to contact. It needs a public address, so ask before publishing it. The user chooses the contact email.
- Check the terms for images, fonts, sounds, and code with `data-license`. Search for similar app names and trademarks, and record the results with the date.
- Confirm business registration, game registration, tax, and each country's rating rules with official sources. If you cannot, write "unconfirmed" and whom to ask. Do not present it as legal advice.

## 5. Closed test

Recruit more than 12 people, because some will drop out. Never fill places with fake accounts. Tell testers what to try and what to report, and keep a record of feedback and fixes for the production application.

## 6. Hand over

Put everything in one folder, numbered in console order: app file, images, text per language, questionnaire answers, privacy policy, and step-by-step instructions. Separate what the user must do, what is finished, and what is unconfirmed.
