---
name: blender-3d
description: 用 Blender 制作 3D 模型、道具和场景，导出为图片（PNG）或游戏用的 GLB，也可把 3D 当作像素画的底稿。用户要求使用 Blender、3D 建模、渲染或处理 .blend、.glb 文件时使用。平面像素画请用 aseprite-pixel。
---

# 用 Blender 制作 3D

## 1. 选择方式

| 情况 | 方式 |
|---|---|
| 用户开着 Blender 一起看，或要修改已打开的场景 | Blender MCP 工具 |
| 只需要文件，或要一次制作很多个 | 不开窗口运行脚本 |

依次在 PATH、环境变量 `BLENDER_PATH`、MCP 设置中的 `BLENDER_PATH` 里查找 Blender 程序。找不到时，先询问是否安装。看不到 MCP 工具时，用 `claude mcp list`、`codex mcp list` 或 `agy mcp list` 检查。不开窗口的方式不需要 MCP。

## 2. 在打开的 Blender 中

1. 先用 `get_objects_summary` 查看当前场景。不要未经询问就删除或修改已有物体。
2. 大改之前，用另一个名字保存一份。
3. 用 `execute_blender_code` 一步步制作。结果用 `result = {...}`（dict）返回，不要用 `print`。
4. 每一步都用 `get_screenshot_of_window_as_image` 或 `render_thumbnail_to_path` 亲自查看。缩略图可能保存在 Blender 的临时文件夹，而不是你指定的位置，请打开结果中的 `filepath`。
5. 不要猜函数名或取值，用 `search_api_docs` 和 `get_python_api_docs` 查找。

连接失败时，先看 Blender 是否在运行。名称以 `_for_cli` 结尾的工具不需要打开 Blender，但需要已保存的 `.blend` 文件。

## 3. 不开窗口

```
blender --background --factory-startup --python-exit-code 1 --python make.py -- 输出文件夹
```

- `<技能文件夹>/scripts/prop_example.py` 是一个示例：制作一个杯子，并输出大图、小图、`.blend` 和 `.glb`。复制后只替换形状部分。已在 Blender 5.3 上确认。
- `--python-exit-code 1` 要写在 `--python` 前面。没有它，脚本出错也会以成功结束。
- `--factory-startup` 不使用用户的设置和插件，因此在哪里结果都一样。
- 从其他程序调用时，要清空标准输入（`</dev/null`，Python 用 `stdin=subprocess.DEVNULL`），否则可能卡住。
- Blender 5 的渲染器名称是 `BLENDER_EEVEE`。不要使用 4.2–4.5 示例中的 `BLENDER_EEVEE_NEXT`。

完成后亲自打开生成的图片查看。命令成功不等于作品完成。

## 4. 用于游戏

- 网页游戏（three.js）导出 GLB。必须有 `export_apply=True`，修改器才会反映到形状上。
- 导出前确认大小（1 = 1 米）、原点（底部中央）、名称和面数。
- 透明背景用 `film_transparent=True` 和 RGBA PNG；要保持所选颜色，用 `view_transform="Standard"`。

## 5. 作为像素画底稿

1. 用正交相机输出 512px 的透明 PNG。
2. 用 Aseprite MCP 的 `pixelate_image` 缩小并设定颜色数。一开始就渲染成小图，边缘容易留下黑点。
3. 按 `aseprite-pixel` 技能修整轮廓和糊掉的地方。

需要以相同比例制作多个方向或动作时尤其有用。

## 注意事项

- 通过 MCP 发送的代码会直接在电脑上运行，没有任何阻拦。不要加入删除文件或向互联网发送文件的代码。来源不明的 `.blend` 文件用 `--disable-autoexec` 打开。
- 下载的模型和材质要确认使用条款（`data-license`）。
- 只关闭自己启动的 Blender，不要关闭用户打开的。
- 让 Codex 或 agy 在无人值守时工作，MCP 工具可能在权限确认时被拒绝。不要全部允许，只在那次运行中开放任务需要的工具。

## 安装 MCP

仅在用户需要时进行。官方 [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) 需要 Blender 5.1 或更高版本以及 Python 3.10 或更高版本。

1. 下载仓库，在新的虚拟环境中运行 `pip install ./blender_mcp/mcp`。
2. 用 `blender --command extension build --source-dir blender_mcp/addon/blender_mcp_addon --output-dir .` 打包，再用 `blender --command extension install-file -r user_default -e mcp-<版本>.zip` 安装。
3. 只有在 Blender 设置中允许联网访问，插件才能工作。开启前先告诉用户。
4. 用各工具的 `mcp add` 注册虚拟环境中的 `blender-mcp`，并把环境变量 `BLENDER_PATH` 设为程序路径。
5. 打开窗口确认一次，再用 `_for_cli` 工具确认一次。如果在 Windows 上只有 `_for_cli` 在 120 秒后失败，请在 `blmcp/tools_helpers/blender_cli.py` 的 `subprocess.run` 中加入 `stdin=subprocess.DEVNULL`（在 1.0.2 中确认）。
