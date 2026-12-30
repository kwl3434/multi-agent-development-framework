---
name: aseprite-pixel
description: 用 Aseprite 绘制像素画和像素动画，统一配色，检查后导出为 PNG、GIF 或精灵图。用户要求制作像素画、.aseprite 文件、图块或精灵图时使用。用图像生成 AI 绘制角色动作图表时，请用 character-art。
---

# 用 Aseprite 绘制像素画

使用 Aseprite MCP（[diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp)）的工具。它不打开窗口，直接修改文件。如果用户正在 Aseprite 中打开同一个文件，请先让用户保存，完成后再提醒重新打开。

## 1. 规则

- 文件使用绝对路径。帧从 1 开始，坐标从左上角 (0, 0) 开始。
- `create_if_missing` 不会创建图层。不先调用 `add_layer`，就会出现 `Layer not found`。
- 失败也可能只以文字返回，所以要读结果。出现“Failed”或“not found”就表示没有画上。
- 修改已有文件之前，用 `create_snapshot` 留下可以恢复的位置。

## 2. 绘制

1. **确定**：先定好大小、颜色数、光线方向和轮廓方式。用于游戏时，沿用已有图片的大小和调色板（`get_palette`、`extract_palette`）。
2. **调色板**：使用 `apply_palette_preset` 或 `set_palette`。明暗颜色用 `generate_color_ramp` 生成。
3. **绘制**：`create_canvas` → `add_layer` → `draw_rows`。`draw_rows` 用文字行来点像素，画小图很准确。把底色、明暗和道具分到不同图层。
4. **查看**：每一步都用 `view_sprite` 亲自查看，它会显示刻度和坐标。不要不看就继续画。
5. **检查**：用 `lint_sprite` 找出孤立的像素。眼睛高光这类有意画的点也会列出，要分辨后再改。
6. **按实际大小查看**：也要在游戏中的大小和背景上查看。放大时好看的图，缩小后可能会糊。

选定的设计要保持原来的大小、位置和颜色。想改动时先说明。

## 3. 动画

- 开始前先读 `animation_workflow_guide`（`character`、`idle`、`environment`）。
- 主要姿势要逐帧重画。`tween_*` 和 `oscillate_*` 只用于坚硬的物体或头发等次要动作。
- 用 `set_tag` 给区间命名，并用 `animation_contact_sheet`、`check_loop_continuity`、`check_foot_sliding` 检查。GIF 不便于检查动作，只作为最终结果导出。

## 4. 导出

- 单张用 `export_frame`（整数倍放大），动画用 `export_animation`，游戏用 `export_spritesheet`。传入 `data_filename` 还会输出 JSON。
- 始终保留原始 `.aseprite` 文件。

## 5. 把照片或 3D 变成像素画

用 `pixelate_image` 设定大小和颜色数并缩小，再重画轮廓、眼睛、手等糊掉的地方。只是缩小的图不能算完成。3D 底稿用 `blender-3d` 技能制作。

## 注意事项

- `run_lua_script` 会直接在电脑上运行，没有任何阻拦。只用于专用工具做不到的事。
- 不要把自己用源码编译的 Aseprite 程序送给他人或上传。用它画的作品可以出售。
- 让 Codex 或 agy 在无人值守时工作，MCP 工具可能在权限确认时被拒绝。不要全部允许，只在那次运行中开放任务需要的工具。
  - Codex：`-c 'mcp_servers.aseprite.tools.create_canvas.approval_mode="approve"'`
  - agy：`--settings '{"permissions":{"allow":["mcp(aseprite/create_canvas)"]}}'`

## 没有 MCP 时

- 可以用 `aseprite -b --script-param 名称=值 --script draw.lua` 直接绘制。依次在 PATH、环境变量 `ASEPRITE_PATH`、MCP 设置中的 `ASEPRITE_PATH` 里查找程序。
- 用户想安装时，下载仓库并运行 `uv sync --locked`（Python 3.13）。用各工具的 `mcp add` 注册虚拟环境中的 `python -m aseprite_mcp`，把环境变量 `ASEPRITE_PATH` 设为程序路径，`PYTHONPATH` 设为仓库文件夹。
