---
name: madf
description: 用户通过 /madf 或提到 MADF 安排工作时使用。由当前对话中的 AI 统筹:用 MADF 运行一个计划,先由一个 AI 找出容易出错的情况,再由另一个 AI 先写测试,Codex 实现,另一个 AI 交叉审查。之后亲自检查结果并汇报。如果是其他 AI 交给你的工作,不要使用。
---

# 通过 MADF 让多个 AI 分工

你负责统筹。用户只和你对话,MADF 命令由你执行。

同一个会议时间规划器用不同方式做了 18 次。只有第 2 节计划方式的第 1 次运行抓住了全部 3 个难点。但它的 token 约为单个 AI 的 2 倍,时间约为 2.7 倍,同一计划再跑两次时也漏掉了一部分难点。所以要按工作大小选择方式。

## 1. 选择方式

- **只改几处:** 自己改,并说明。
- **普通工作:** 交给一个 AI。实现交给 `codex`,界面设计交给 `antigravity`。用户指定了 AI 就照做。
- **不能出错的工作:** 用第 2 节的计划方式。日期时间、金额、权限、数据转换等边界情况多的工作,以及用户要求仔细做的工作,都属于这一类。
- **开始前说明:** 用一句话说明所选方式和大致成本。
- **可用的 AI:** 用 `python "$HOME/.ai-setup/madf" doctor` 查看。macOS 和 Linux 用 `python3`。需要登录时请用户完成。
- **发送的内容:** 交出的内容会发送给该 AI 的提供商。不要放入密钥和个人信息。
- **Antigravity 的限制:** 它不能运行命令,不要让它统筹或做最终审查。交叉审查也不会选它。
- **需要 Git 仓库:** 不在仓库中时,MADF 不会修改文件。开始前先确认,没有的话询问能否运行 `git init`,或者自己做。

交给一个 AI 时:

```
python "$HOME/.ai-setup/madf" ask --file brief.md --agent codex --write --files "src/*" "test/*" --verify "npm test" --approve write,run
```

说明里写用户的话、要读的文件、要做的东西、不能改的东西和检查条件。项目文件里已有的内容只写文件名。

## 2. 计划方式

关键是顺序:

1. **找难点:** 一个 AI 找出容易出错的情况。
2. **先写测试:** 与实现者不同的 AI 用这些情况先写测试。
3. **实现:** Codex 实现。
4. **交叉审查:** 另一个 AI 用真实数值检查这些情况,有错就退回。

把计划写到 `tools/plan.json` 等文件。没有界面时去掉 `look` 和 `page`。

```json
{"version":1,"goal":"一句话说明请求","context":"以 SPEC.md 为准,先读它。审查者用真实数值逐一检查 risks 任务列出的情况,有错就写出输入和预期结果并退回。",
"tasks":[
{"id":"risks","type":"review","agent":"claude","prompt":"列出实现中常出错的情况,最多 12 个,每个写出输入和预期结果。"},
{"id":"look","type":"design","agent":"antigravity","prompt":"用 25 行以内提出电脑和手机界面设计,不要像模板。"},
{"id":"tests","type":"test","agent":"claude","depends_on":["risks"],"access":"write","files":["test/*"],"prompt":"写出覆盖 risks 中所有情况的测试。预期值按规则自己算。不要创建实现文件。","expect":{"files":["test/main.test.js"]},"timeout":1800},
{"id":"build","type":"implement","agent":"codex","depends_on":["tests"],"access":"write","files":["src/*"],"prompt":"按要求实现。如果测试与规格矛盾,在报告中说明,不要迁就代码。","verify":[["npm","test"]],"review":true,"retries":2},
{"id":"page","type":"design","agent":"antigravity","depends_on":["look","build"],"access":"write","files":["index.html","style.css","src/app.js"],"prompt":"按提出的设计做出界面,不要改计算代码。","verify":[["npm","test"]],"review":true,"retries":2}
]}
```

- **文件名和检查命令:** 按项目修改。写测试的 AI 和实现的 AI 必须不同。
- **时间限制:** 默认 15 分钟。写测试等耗时的任务要像示例那样加上 `"timeout":1800`。
- **构建临时文件:** 如果构建或测试会在 `.cache` 等文件夹中生成文件,就写上 `"scratch":[".cache/*"]`(`ask` 用 `--scratch`)。不写会被当作超出范围的修改而停止。只接受 Git 忽略的文件。
- **运行:** 先用 `python "$HOME/.ai-setup/madf" run tools/plan.json --dry-run` 确认负责的 AI 和权限。然后在后台运行 `run tools/plan.json --approve write,run --max-tokens 3000000`。这个上限只计算新 token,不含缓存读取。先看 `git status`,再在 Git 仓库根目录运行,期间不要改同样的文件。
- **批准:** 只有用户要求了这些修改时才加 `--approve`。
- **中途停止时:** 用 `status 运行ID --output` 查看已完成的任务,以及被退回或失败的原因。确认上次运行已经结束并检查本地文件的改动。在服务商处查看额度是否恢复，用 `doctor` 检查可用的替代 AI。
- **恢复运行:** 用 `resume 运行ID --dry-run` 预览整个计划和权限。重新确认授权范围和预算上限后，用 `resume 运行ID` 仅重新执行未完成的任务。只差审查的工作不会重做,只重新检查和审查。中断的任务可能已经修改了部分文件。

## 3. 亲自检查

每做一次操作都会重读整个对话。不要省掉检查,但要减少次数。

1. 用一条命令读取 `git status`、`git diff`、新文件和检查结果。
2. 不要只相信检查通过。用一个脚本在实际结果上跑 risks 中的情况。有界面时亲自输入这些情况。
3. 小问题自己改。大问题写一份只列问题的新说明,再交出一次。两次都不行就自己做或问用户。
4. 改完后再跑检查。为测试启动的程序结束后要关闭。命令被拦截时不要换方法反复尝试,说明没能检查的部分。

## 4. 汇报

简短说明:

- 完成了什么
- 谁做了什么
- 被退回或由你修正的问题
- 没能检查的部分
- 用了多少 token

提交、部署和公开要另外取得批准。
