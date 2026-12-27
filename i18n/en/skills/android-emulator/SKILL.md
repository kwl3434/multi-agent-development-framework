---
name: android-emulator
description: Start an Android emulator, install and tap through an app, collect the screens on one board, and look for crash logs. Use when asked to try an app on a phone, test an update over an old version, or capture app screens, and whenever several emulators must not be mixed up.
---

# Testing an app on an emulator

`scripts/phone.py` touches only the phone whose AVD name matches. Any other running phone may belong to the user or to another task.

## 1. Start

```
python <skill folder>/scripts/phone.py list
python <skill folder>/scripts/phone.py start AVD_NAME
```

`start` picks a free port and prints a serial such as `emulator-5610`. If no AVD exists, ask before creating one, since the download is large.

## 2. Tap and capture

```
python <skill folder>/scripts/phone.py run emulator-5610 AVD_NAME --app com.a.b --out screens.png install:app.apk open wait:6 shot tap:540,1200 wait:1 shot
```

- Steps run in the order given: `install:` `open` `close` `tap:x,y` `swipe:x1,y1,x2,y2,ms` `key:back` `text:` `wait:seconds` `shot`
- Coordinates are real phone pixels. The board is shrunk to one third with 8-pixel gaps between screens, so subtract the gaps and multiply by 3. To read small text, take a single screen with `--shrink 1`.
- Run a few steps, look at the board, then choose the next ones. A long blind sequence ends up tapping the wrong things.
- On an opening screen, the first tap may only skip the intro. Confirm that the next screen really appeared.
- For brief effects, list `shot` several times in a row.
- The last line shows the installed version and whether the app is running. The exit code is 1 if there is a crash log.

Do not tap anything irreversible, such as delete, pay, or publish. For a real phone, write `real` in place of the AVD name, and only when the user asked for it.

## 3. What to check every time

Saved data after installing over the old version, resuming after a forced stop, leaving to the home screen and returning, the back button, and the screens changed this time.

Measure speed on a freshly started emulator. One that has run for a long time can slow down.

## 4. Stop and report

Stop only what you started: `phone.py stop emulator-5610 AVD_NAME`. An emulator cannot confirm real speed, sound, live ads, or payments, so say those were not checked.
