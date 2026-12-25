---
name: my-skill-manager
description: 维护 my-skills 个人技能库。在用户请求改进、审查、安装、卸载、同步、归档现有个人技能或查看安装状态时使用。
---

# 管理个人技能

从当前技能目录的物理路径（进入目录后执行 `pwd -P`）向上两级定位仓库。读取仓库的 `AGENTS.md` 并检查 `git status --short`，在该仓库内操作。

- 查看安装状态时运行 `bash scripts/list.sh`。
- 改进、审查或归档技能时，按需读取 [维护规则](references/management-rules.md)。
- 创建个人技能时，使用 [my-create-skill](../my-create-skill/SKILL.md)。
- 安装或卸载时，先给对应脚本加 `--dry-run` 核对目标，再按用户授权执行。用户请求同步时，运行 `bash scripts/sync.sh`。若同步中止，说明具体原因。

修改技能源码后，运行相关技能测试和 `bash tests/smoke.sh`，检查变更，报告测试结果以及未验证项。
