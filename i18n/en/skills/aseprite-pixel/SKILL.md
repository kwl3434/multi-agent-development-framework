---
name: aseprite-pixel
description: Draw pixel art and pixel animation in Aseprite, match palettes, check the result, and export PNG, GIF, or sprite sheets. Use when asked for pixel art, .aseprite files, tiles, or sprite sheets. To draw character pose sheets with an image generation AI, use character-art.
---

# Drawing pixel art with Aseprite

Use the Aseprite MCP ([diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp)) tools. They edit files directly without opening a window. If the user has the same file open in Aseprite, ask them to save first, and tell them to reopen it when you finish.

## 1. Rules

- Use absolute paths. Frames count from 1, and coordinates start at (0, 0) in the top left.
- `create_if_missing` does not create layers. Without calling `add_layer` first, you get `Layer not found`.
- Failures may come back as plain text, so read the answer. "Failed" or "not found" means nothing was drawn.
- Before editing an existing file, leave a point to return to with `create_snapshot`.

## 2. Draw

1. **Decide**: Set the size, number of colors, light direction, and outline style first. For a game, follow the size and palette of the existing art (`get_palette`, `extract_palette`).
2. **Palette**: Use `apply_palette_preset` or `set_palette`. Make shading colors with `generate_color_ramp`.
3. **Draw**: `create_canvas` → `add_layer` → `draw_rows`. `draw_rows` places pixels from rows of text, which is accurate for small art. Separate base, shading, and props into layers.
4. **Look**: Check every step with `view_sprite`, which shows rulers and coordinates. Do not keep drawing without looking.
5. **Check**: Find stray pixels with `lint_sprite`. It also reports intended ones, such as a glint in an eye, so judge before fixing.
6. **View at real size**: Look at it at the size and on the background used in the game. Art that looks good enlarged can turn muddy when small.

Reproduce a chosen design with its size, position, and colors unchanged. If you want to change something, say so first.

## 3. Animate

- Read `animation_workflow_guide` (`character`, `idle`, `environment`) before starting.
- Redraw the key poses frame by frame. Use `tween_*` and `oscillate_*` only for rigid objects and secondary motion such as hair.
- Name ranges with `set_tag`, and check with `animation_contact_sheet`, `check_loop_continuity`, and `check_foot_sliding`. Motion is hard to inspect in a GIF, so export one only as the final result.

## 4. Export

- Use `export_frame` for one image (whole-number scaling), `export_animation` for motion, and `export_spritesheet` for games. Passing `data_filename` also writes JSON.
- Always keep the original `.aseprite` file.

## 5. Turning photos or 3D into pixel art

Shrink with `pixelate_image`, setting the size and number of colors, then redraw smudged parts such as outlines, eyes, and hands. Do not call a merely shrunken image finished. Make 3D bases with the `blender-3d` skill.

## Cautions

- `run_lua_script` runs on the computer with nothing to stop it. Use it only for what the dedicated tools cannot do.
- Do not give away or upload an Aseprite program built from source. Art made with it may be sold.
- When Codex or agy runs unattended, MCP tools may be refused at the permission check. Do not allow everything; open only the tools the task needs, for that run.
  - Codex: `-c 'mcp_servers.aseprite.tools.create_canvas.approval_mode="approve"'`
  - agy: `--settings '{"permissions":{"allow":["mcp(aseprite/create_canvas)"]}}'`

## Without the MCP

- You can draw directly with `aseprite -b --script-param name=value --script draw.lua`. Look for the program in PATH, then the `ASEPRITE_PATH` environment variable, then the `ASEPRITE_PATH` written in the MCP settings.
- If the user wants it installed, clone the repository and run `uv sync --locked` (Python 3.13). Register `python -m aseprite_mcp` from the virtual environment with each tool's `mcp add`, setting `ASEPRITE_PATH` to the program's path and `PYTHONPATH` to the repository folder.
