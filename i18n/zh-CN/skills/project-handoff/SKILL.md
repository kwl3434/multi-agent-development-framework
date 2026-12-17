---
name: project-handoff
description: 把工作移交给新对话或其他 AI 时，在本地记录工作进度，以便接着做。
---

# project-handoff

1. 在 Git 项目中运行 python "<技能文件夹>/scripts/snapshot.py"，把当前分支、提交和变更路径保存到 .ai/STATUS.json。
2. 在 .ai/HANDOFF.md 中用不超过 15 行记录目标、决策依据、最后一次检查及结果、批准范围和下一步行动。保留其他工作者的备注。不要写入敏感信息和对话原文，也不要提交 .ai/。
3. 恢复工作时，先读这两个文件，并与当前 HEAD 和变更列表核对。查看有变化的文件，并重新确认之前的检查和定时任务。
