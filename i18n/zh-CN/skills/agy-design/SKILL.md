---
name: agy-design
description: 把界面设计工作交给 Antigravity CLI（agy），检查结果后合并。当用户要求改进设计、打磨界面、制作设计稿，或提到 agy、Antigravity 时使用。如果你自己就是 agy，则不要使用。
---

# 把设计交给 agy

1. 用 `agy login --status` 确认登录状态。如果未登录，请用户运行 `agy login`。
2. 只把工作所需的文件复制到项目内被 git 忽略的文件夹（例如 `.tmp/design/`）。内容会发送给 Google，因此不要放入敏感信息、个人信息或有使用条件限制的资料。
3. 按电脑和手机尺寸截取当前界面，放进 `before/`。
4. 在 `BRIEF.md` 中写明对象、想要的感觉、要改的地方（按重要程度排序）、允许修改的文件和要遵守的规则。允许修改的文件范围要尽量缩小。
5. 在该文件夹中运行。

   ```
   agy --mode accept-edits --print-timeout 900s -p "Read BRIEF.md and carry it out. Edit only the files it allows. Do not run commands."
   ```

   这需要几分钟，所以放在后台运行。不要使用 `--dangerously-skip-permissions`。在 PowerShell 中，提示词里不要放双引号。
6. 对比确认只有允许的文件发生了变化，再按相同尺寸重新截图，仔细查看。检查文字有没有被截断、内容有没有横向溢出、按钮有没有消失，并运行项目测试。
7. 把修改前后的界面给用户看，用户认可后再合并到原项目。
