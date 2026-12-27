---
name: android-test-release
description: Build a new test or release bundle (AAB) of an Android app and get it ready to upload, covering the version bump, build, installing over the previous version, signing folder, and release notes. Use when asked for a closed-test file or a new version to upload to Google Play Console.
---

# Building an Android test release

If the project already has build and test commands, use those. The user types the signing password and uploads to the console.

## 1. Version and checks

1. `versionCode` must rise with every upload. Go past every number already uploaded and every number already built. Change `versionName` too, along with any other file that states the version.
2. Run the full test suite. If anything fails, do not build.
3. If the app wraps web pages, rebuild the pages first. Otherwise the old ones ship.

## 2. Build and look inside

Build with `./gradlew bundleRelease assembleRelease`, then inspect the bundle.

```
python <skill folder>/scripts/release_kit.py check app-release.aab --package com.a.b --version 1.2.0 --code 12 --ids ad-ids-file --notes notes.txt
```

- `--ids` checks that every real ad ID is present and that no Google test ID slipped in. It never prints the IDs. Leave it out if the app has no ads.
- Write release notes as a `<en-US>` line, the text, and a `</en-US>` line. The limit is 500 characters per language. List only changes users will notice, and name buttons as they appear in that language.

## 3. Install over the previous version

Testing only the debug app misses problems that appear once the release build is shrunk.

1. Sign the release APK with the debug key (`~/.android/debug.keystore`) using `apksigner sign`. Treat it as signed only after `apksigner verify` passes.
2. On an emulator, install the previous version, create some saved data, and install the new version on top. Use the `android-emulator` skill.
3. Check that the data survives, that the changed screens work, and that the app restarts cleanly.

Test a build with real ad IDs only on an emulator. Tapping your own ads on a real phone can count as invalid clicks.

## 4. Make the signing folder

```
python <skill folder>/scripts/release_kit.py kit app-release.aab output-folder --name myapp-1.2.0-12 --key ~/keys/upload.jks --notes notes.txt
```

- The user runs `sign.bat` (Windows) or `sign.sh` and types the password there. Never take the password in chat.
- Add `--new-key` only if the app has never been uploaded. The console rejects a bundle signed with a different key.
- Existing folders are not overwritten, because they may hold a signed file.

## 5. Keep testers off real ads

AdMob app testing is switched on per version. After building a new version, ask whether to add it. A version in test mode earns nothing, so never add the production release. [AdMob help](https://support.google.com/admob/answer/17080939)

## 6. Report

Give the folder location and the user's steps in order, and separate what you checked from what you could not. Record the version, its code, and the next code in the project notes.
