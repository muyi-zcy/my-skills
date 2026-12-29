# 个人技能库

这个仓库用于长期维护自己的技能。把多次用到的工作方法沉淀为技能，在实际使用中持续改进，并在需要的环境中安装。

## 技能索引

### 工程开发

- [my-git-commit-message](skills/my-git-commit-message/SKILL.md) 默认根据 Git 本地改动生成中文 Angular 风格的提交信息，也支持按暂存区或用户提供的说明起草。

### 工作流自动化

- [my-cad-to-png](skills/my-cad-to-png/SKILL.md) 将本地 DWG 或 DXF 渲染为 PNG，支持指定布局、自定义宽度或选择 2,000 至 40,000 像素的五档尺寸，适合预览、分享和放大查看标注。

### 技能维护

- [my-create-skill](skills/my-create-skill/SKILL.md) 把可复用的工作方法沉淀为个人技能，完成查重、编写、验收和登记。
- [my-skill-manager](skills/my-skill-manager/SKILL.md) 改进和审查现有个人技能，管理本地安装、同步和归档。

## 分类规划

技能源码统一放在 `skills/my-名称/` 下，按主要交付物在 README 索引中分组。下表给出了可沉淀的方向和命名示例。

| 分类 | 主要交付物 | 未来技能示例 |
| --- | --- | --- |
| 工程开发 | 代码修改、故障定位、测试和发布验证 | `my-debug-regression`、`my-verify-release` |
| 产品与设计 | 需求范围、验收标准和交互方案 | `my-scope-feature`、`my-review-interaction` |
| 数据分析 | 指标口径、数据核对和分析结论 | `my-define-metric`、`my-reconcile-data` |
| 写作与沟通 | 面向特定读者的文档、说明和沟通稿 | `my-write-decision-record`、`my-draft-project-update` |
| 工作流自动化 | 可重复执行的跨工具流程和批量处理 | `my-consolidate-reports`、`my-organize-downloads` |
| 技能维护 | 技能沉淀、审查、安装和归档 | 已有 `my-create-skill`、`my-skill-manager` |

一次任务涉及多个领域时，以用户最后要拿到的结果归类。例如，发布前验证归入工程开发，给用户看的发布说明归入写作与沟通。等第一项技能实际创建后再在索引中增加对应分组。

## 创建和维护技能

安装创建技能后，可在 Codex 输入 `$my-create-skill 把这套发布前验证流程沉淀为个人技能`。

1. 先查技能索引和现有技能的描述，职责相近时更新已有技能。
2. 新建时从 [模板](templates/SKILL.md) 开始，放在 `skills/my-名称/`，让目录名和 `SKILL.md` 的 `name` 一致。
3. 在技能正文记录适用场景、关键判断和验收条件。按需添加 `references/` 和 `scripts/`，为重要行为提供验收场景或可执行测试。
4. 更新技能索引和 [变更记录](CHANGELOG.md)，运行技能自己的测试及 `bash tests/smoke.sh`。仓库脚本的冒烟测试使用临时安装目录。

## 本地安装和同步

在仓库根目录运行以下命令。

```bash
bash scripts/list.sh
bash scripts/install.sh --dry-run
bash scripts/install.sh my-skill-manager
bash scripts/uninstall.sh --dry-run my-skill-manager
```

安装脚本在 `~/.agents/skills` 中为每个技能创建指向仓库源码的软链接，可用 `SKILLS_TARGET_DIR` 指定目标目录。省略名称会安装全部个人技能。卸载时须指定名称，确认预览后移除 `--dry-run` 即可移除对应的仓库链接。同名目录和第三方链接会被保留。

安装后可在 Codex 输入 `$my-skill-manager 查看个人技能安装状态`。编辑已经链接的源码即可更新技能。工作区干净且已配置上游分支时，运行 `bash scripts/sync.sh` 可快进更新仓库并安装新技能。列表会报告失效的 `my-` 链接。
