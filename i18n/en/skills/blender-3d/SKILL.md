---
name: blender-3d
description: Build 3D models, props, and scenes in Blender, export them as PNG images or GLB files for games, and use 3D as a base for pixel art. Use when asked about Blender, 3D modeling, rendering, or .blend and .glb files. For flat pixel art, use aseprite-pixel.
---

# Making 3D with Blender

## 1. Choose a path

| Situation | Method |
|---|---|
| The user has Blender open and watches, or wants the open scene changed | Blender MCP tools |
| Only files are needed, or many items at once | Run a script without a window |

Look for the Blender program in PATH, then the `BLENDER_PATH` environment variable, then the `BLENDER_PATH` written in the MCP settings. If it is missing, ask before installing. If the MCP tools do not appear, check with `claude mcp list`, `codex mcp list`, or `agy mcp list`. The path without a window works without MCP.

## 2. In an open Blender

1. Look at the current scene with `get_objects_summary` first. Do not delete or change existing objects without asking.
2. Save under another name before a big change.
3. Build in small steps with `execute_blender_code`. Return answers as `result = {...}` (a dict), not with `print`.
4. After each step, look at it with `get_screenshot_of_window_as_image` or `render_thumbnail_to_path`. The thumbnail may be saved in Blender's temporary folder instead of the path you gave, so open the `filepath` in the answer.
5. Do not guess function or value names. Look them up with `search_api_docs` and `get_python_api_docs`.

If the connection fails, first check that Blender is running. Tools whose names end in `_for_cli` do not need a running Blender, but they need a saved `.blend` file.

## 3. Without a window

```
blender --background --factory-startup --python-exit-code 1 --python make.py -- OUTPUT_FOLDER
```

- `<skill folder>/scripts/prop_example.py` builds one mug and writes a large image, a small image, a `.blend`, and a `.glb`. Copy it and replace only the shape. Checked with Blender 5.3.
- Put `--python-exit-code 1` before `--python`. Without it, a broken script still ends as a success.
- `--factory-startup` ignores the user's settings and add-ons, so the result is the same everywhere.
- When calling it from another program, empty the standard input (`</dev/null`, or `stdin=subprocess.DEVNULL` in Python). Otherwise it can hang.
- In Blender 5 the renderer is named `BLENDER_EEVEE`. Do not use `BLENDER_EEVEE_NEXT` from 4.2–4.5 examples.

Open the resulting images and look at them. A command that succeeded is not proof that the work is finished.

## 4. For games

- Export GLB for web games (three.js). Modifiers are applied to the shape only with `export_apply=True`.
- Before exporting, check the size (1 = 1 meter), the origin (bottom center), names, and face count.
- For a transparent background, use `film_transparent=True` with an RGBA PNG. To keep colors as chosen, use `view_transform="Standard"`.

## 5. As a base for pixel art

1. Render a 512px transparent PNG with an orthographic camera.
2. Shrink it and set the number of colors with `pixelate_image` from the Aseprite MCP. Rendering small from the start tends to leave black dots on the edges.
3. Fix the outline and smudged areas with the `aseprite-pixel` skill.

This is most useful for many directions or poses at the same proportions.

## Cautions

- Code sent through MCP runs on the computer with nothing to stop it. Do not include code that deletes files or sends them over the internet. Open `.blend` files from unknown sources with `--disable-autoexec`.
- Check the terms of downloaded models and materials (`data-license`).
- Close only a Blender you started yourself, never one the user opened.
- When Codex or agy runs unattended, MCP tools may be refused at the permission check. Do not allow everything; open only the tools the task needs, for that run.

## Installing the MCP

Only when the user wants it. The official [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) needs Blender 5.1 or later and Python 3.10 or later.

1. Clone the repository and run `pip install ./blender_mcp/mcp` in a new virtual environment.
2. Package the add-on with `blender --command extension build --source-dir blender_mcp/addon/blender_mcp_addon --output-dir .` and install it with `blender --command extension install-file -r user_default -e mcp-<version>.zip`.
3. The add-on works only when online access is allowed in Blender's preferences. Tell the user before turning it on.
4. Register `blender-mcp` from the virtual environment with each tool's `mcp add`, and set the `BLENDER_PATH` environment variable to the program's path.
5. Check once with the window open and once with a `_for_cli` tool. If only `_for_cli` fails after 120 seconds on Windows, add `stdin=subprocess.DEVNULL` to `subprocess.run` in `blmcp/tools_helpers/blender_cli.py` (seen in 1.0.2).
