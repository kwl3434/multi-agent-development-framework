<img src="assets/logo.svg" width="96" height="96" alt="MADF">

# Multi-Agent Development Framework (MADF)

[English](README.md) · [한국어](README.ko.md) · **简体中文** · [日本語](README.ja.md)

MADF 让 Claude Code、Codex 和 Antigravity 在你自己的电脑上像一个团队一样工作。它为每个任务选择合适的代理，并行运行互不依赖的任务，把结果传给后续任务；失败时重试或更换代理，由另一个代理审查成果，并记录 token、费用和时间。

它直接使用你已安装并登录的 CLI。没有服务器，除 Python 外无需安装其他东西。

<img src="assets/run.zh-CN.gif" width="800" alt="MADF">

这是一次真实运行，原时长 20 分钟，已快进。三个 AI 做出了一个跨时区会议时间工具：Claude Code 写测试，Codex 写时间计算，Antigravity 做页面。39 项测试全部通过，但 Claude Code 在审查时发现，按 Ctrl+C 不会复制，反而会改变已选定的会议时间。页面被退回给 Antigravity 并修好。视频中的审查意见经过缩短和翻译。[完整过程、计划和成果](examples/meeting-planner)（英文）

MADF 并不节省 token：这个计划用的 token 约为单个 AI 的两倍，耗时也更长。审查也不能发现所有问题：完成后的页面仍然无法选择落在一刻钟上的共同时间，例如 21:45。[实测对比](examples/meeting-planner/COMPARISON.md)（英文）

```mermaid
flowchart LR
  Plan["计划或单个任务"] --> Approve{"你的批准"}
  Approve --> Engine["MADF 引擎"]
  Engine --> Claude["Claude Code"]
  Engine --> Codex
  Engine --> Agy["Antigravity"]
  Claude --> Check["检查 + 其他代理审查"]
  Codex --> Check
  Agy --> Check
  Check -->|未通过或失败| Engine
  Check -->|通过| Result["结果 + 统计"]
```

## 一分钟试用引擎

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
python -m madf demo     # macOS, Linux: python3
```

无需账号和 API 密钥，只要有 Git 和 Python。演示使用很小的示例和预先写好的回答，只在临时文件夹中工作，不会发送任何内容。

> 原名 **AI Team Setup**。旧链接、`~/.ai-setup`、`AI_SETUP_*` 环境变量和 `manage.py` 命令仍可使用。

## 安装

需要 Git、Python 3.9 或更高版本，以及至少一个已登录的 CLI。

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
```

| 系统 | 命令 |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File ./install.ps1` |
| macOS、Linux | `bash ./install.sh` |

安装程序会先校验文件，然后为三个工具添加通用说明和 19 个技能，并把 MADF 复制到 `~/.ai-setup/madf`。你在说明文件中写的内容会保留，并生成 `.ai-setup.bak` 备份。同名技能会被覆盖，如有修改请先备份。

已经安装过？执行 `git pull` 后重新运行安装命令即可。已关闭的技能和使用统计会保留。

只想使用引擎？在下载的目录中运行 `pip install .`，然后使用 `madf` 命令。不使用 pip 时，请把下文的 `madf` 换成 `python ~/.ai-setup/madf`。

## 在 Claude Code 中用对话安排工作

安装后，像平时一样和 Claude Code 对话，用 `/madf` 开头即可：

```
/madf 给报表页面添加 CSV 导出
```

Claude 负责统筹，按工作大小选择方式：

| 工作 | 方式 |
|---|---|
| 改几处 | Claude 自己改 |
| 普通工作 | 一个 AI 来做（代码用 Codex，设计用 Antigravity），Claude 审查 |
| 调研（`research`） | 界面、用户流程等 UI/UX 案例优先交给 Antigravity，其他调研优先交给 Codex。每项调研一次只交给一个 AI。 |
| 不能出错的工作 | 计划方式：一个 AI 找出容易出错的情况，另一个 AI 先写测试，Codex 实现，再由另一个 AI 用这些情况交叉审查 |

计划方式与上面视频中的运行顺序相同。同一个会议时间规划器用 10 种方式做了 18 次，只有这种方式的第 1 次抓住了全部 3 个难点。但它的 token 约为只用 Claude 的 2 倍，时间约 2.7 倍，第 2 次和第 3 次也漏掉了一部分难点。一个、两个、三个 AI 以及共享记忆（knowledge-mcp）的对比见[实测对比](examples/meeting-planner/COMPARISON.md)（英文）。

测量得出的结论：

- 小任务用一个 AI 最便宜也最快。三个 AI 分工时 token 多用 4 到 10 倍，基本质量相同。
- 多个 AI 的审查更常抓住棘手的难点，但不是每次都能抓住。
- 统筹者应该是能运行命令、亲自检查结果的 AI。Antigravity 不能运行命令。
- 让 Codex 写代码时，Claude 用量约少 57%，但总 token 增加。

下面的命令适合脚本和较大的计划。

## 使用

```sh
madf doctor                                    # 查看可用的代理
madf ask "审查 src/login.py 中的错误"             # 单个任务，自动选择代理
madf ask "优化登录界面" --type design --write --files "src/*" --review
madf plan "添加深色模式" -o plan.json            # 由代理起草计划，不执行
madf run plan.json --dry-run                   # 预览代理、权限和命令
madf run plan.json --approve write,run --max-tokens 500000
madf resume 运行编号                             # 只运行未完成的任务
madf status 运行编号 --output
madf stats --days 30
```

**订阅额度用完时：** 达到上限的代理在这次运行中不再调用，下一个代理立即接手。如果没有可用的代理，该任务失败，依赖它的任务会跳过，已完成的工作会保留。中断的任务可能留下改到一半的文件，请先查看 `madf status 运行编号` 和 `git diff`，再用 `madf resume 运行编号` 只运行未完成的任务。 如果只差审查，已完成的工作会保留，恢复时只重新运行检查和审查，不会重做。 `--max-tokens` 只计算新 token，不含缓存读取。

语言跟随系统设置，可用 `--lang` 或 `MADF_LANG` 更改：`en`、`ko`、`zh-CN`、`ja`。

## 计划文件

示例：[examples/review-and-fix.json](examples/review-and-fix.json)

| 任务字段 | 含义 | 默认值 |
|---|---|---|
| `id`、`prompt` | 名称和指令 | 必填 |
| `type` | `research` `implement` `design` `plan` `review` `test` `docs` `general`，`auto` 表示根据指令判断 | `auto` |
| `agent`、`fallback` | 首选代理，以及失败后是否允许其他代理接手 | 按类型，`true` |
| `access`、`files` | `read` 或 `write`，以及允许修改的文件（`*` 包含子目录） | `read`，所有文件 |
| `scratch` | 可以留下构建临时文件的文件夹，例如 `[".cache/*"]`。只适用于 Git 忽略的文件 | 无 |
| `depends_on` | 必须先完成的任务，其结果会加入指令 | 无 |
| `verify` | 检查命令，例如 `[["npm", "test"]]` | 无 |
| `expect` | 结果必须具备的 `contains`（文字）、`json`、`files` | 无 |
| `review` | 必须由另一个代理批准。Antigravity 不能运行命令，默认不参与，写入 `routes.review` 后才会使用 | `false` |
| `retries`、`timeout` | 每个代理的额外尝试次数、每次调用的秒数上限 | `1`，`900` |

顶层的 `goal` 和 `context` 由所有任务共享。只读任务同时运行；修改任务单独运行，因此每处改动都能对应到具体任务。

## 设置

`~/.madf/config.json` 为可选文件。MADF 不读取项目目录中的设置，因此克隆他人的仓库不会改变你的设置。示例：[examples/config.json](examples/config.json)

| 键 | 用途 |
|---|---|
| `routes` | 各任务类型的代理顺序 |
| `agents.名称` | `enabled`、`model`、`command`、`price`（`input`、`cached`、`output`，每百万 token 的美元价格） |
| `policy` | `max_access`、`allow_verify`（允许的命令前缀） |
| `jobs`、`backoff` | 并行代理数、达到使用上限后的等待秒数 |

## 安全

- 修改文件和运行检查命令每次都需要你的批准，计划文件不能自行批准。
- 拒绝 `--dangerously-...` 等绕过权限的选项。Claude 没有命令行工具，Codex 保持在沙箱内，Antigravity 以计划模式或允许编辑模式运行。
- 如果 `files` 以外的文件或 Git 钩子被改动，任务会停止。
- 看起来像机密的环境变量不会传给代理，该代理自家服务商的除外。包含疑似密钥的指令不会发送，保存的文本会被遮盖。但模式匹配无法发现所有机密。
- MADF 不会提交、推送或部署。指令和代理读取的文件会发送给对应的服务商。

详见 [SECURITY.md](SECURITY.md)（英文、韩文）。

## 已实现与未实现

| 可用，并有测试覆盖 | 尚未实现 |
|---|---|
| 三个 CLI 的统一接口 | 在独立工作树中并行修改 |
| 按任务类型分配（四种语言） | 根据历史结果学习的分配 |
| 并行与顺序运行，共享上下文和状态 | 实时查看代理输出、网页界面 |
| 重试、额度用完时立即更换代理、超时、取消、继续 | 防止同一目录同时运行两个 MADF 的锁 |
| 检查、交叉审查、改动跟踪 | 由代理自行运行命令 |
| token、费用、时间统计与上限 | 自动提交、合并或部署（有意不做） |
| 技能安装与管理 | PyPI 软件包 |

需要了解的限制：只有 Claude 会报告费用，其他代理在未设置单价时显示“未知”。上限在每次调用前检查，正在进行的调用可能超出上限。只读模式依赖各 CLI 自身的控制。自动测试使用模拟 CLI，真实 CLI 仅在 Windows 上验证过，最近一次是 2026 年 12 月 27 日（Claude Code 2.1.358、Codex 0.177.4、Antigravity 1.6.4）。

## 技能

```sh
madf skills list
madf skills disable simulation-test    # 全局停用
madf skills add simulation-test        # 仅在当前 Git 项目中启用
madf skills remove simulation-test     # 撤销
madf skills enable simulation-test
madf skills audit
```

详见 [MANAGER.md](MANAGER.md)（韩文）。

| 技能 | 用途 |
|---|---|
| agy-design | 把设计交给 Antigravity 并检查成果 |
| android-emulator | 在安卓模拟器上试用应用并汇总截图 |
| android-test-release | 构建安卓测试版、检查包内容、准备签名文件夹 |
| app-i18n | 添加多种语言并找出遗漏的翻译 |
| aseprite-pixel | 用 Aseprite 绘制像素画和动画并导出 |
| blender-3d | 用 Blender 制作 3D 道具并导出图片或 GLB |
| character-art | 用统一画风绘制角色动作并抠图 |
| data-license | 调查数据的使用条款 |
| design-review | 审查手机和电脑界面 |
| feedback-apply | 整理用户反馈并确认修改 |
| game-balance | 用机器人调整难度和数值 |
| game-music | 创作背景音乐并检查循环衔接 |
| madf | 把开发工作分给多个 AI 并审查（`/madf`） |
| play-store-launch | 准备首次在 Google Play 上架 |
| project-handoff | 把工作交接给新对话或其他 AI |
| safe-deploy | 部署前检查，并与线上页面对比 |
| simulation-test | 验证模拟中的碰撞和等待时间 |
| verified-research | 核对引文与来源原文 |
| web-walkthrough | 在浏览器中从头到尾试用并找出错误 |

卸载时，请删除 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.gemini/AGENTS.md` 中从 `ai-setup:start` 到 `ai-setup:end` 的内容，再从 `~/.claude/skills` 和 `~/.agents/skills` 删除上述技能文件夹，以及 `~/.ai-setup` 和 `~/.madf`。

## 开发

```sh
python -m unittest discover -s . -t .
python verify.py --write    # 修改并审查要安装的文件之后
```

要添加代理，请继承 [madf/agents.py](madf/agents.py) 中的 `Agent`，并实现 `command()` 和 `parse()`。

## 许可证

[MIT](LICENSE) © 2026 kwl3434
