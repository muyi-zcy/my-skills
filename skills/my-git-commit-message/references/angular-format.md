# Angular 提交信息格式细节

## 类型和范围

以 [Angular 官方提交指南](https://github.com/angular/angular/blob/main/contributing-docs/commit-message-guidelines.md) 为准。类型为 `build`、`ci`、`docs`、`feat`、`fix`、`perf`、`refactor`、`test`，回滚有专用格式。在 Angular 仓库中使用指南列出的适用范围，例如 `core`、`forms`、`router`。其他项目可使用其真实的包名或模块名。Angular 允许省略范围。

## 脚注

上一段结束后空一行开始脚注。公开接口发生不兼容变更时，用 `BREAKING CHANGE:` 开头写一句摘要，空一行后解释影响与迁移步骤。宣布弃用时，用 `DEPRECATED:` 开头写清弃用项，空一行后说明推荐迁移路径。

确实解决了已知议题时可用 `Fixes #123`，确认应关闭对应 PR 时可用 `Closes #123`。关联但不关闭的议题可用 `Refs #123`。议题引用另起脚注段。

## 回滚

标题为 `revert: <原提交标题>`。正文包含一行 `This reverts commit <SHA>`，并明确说明回滚原因。原提交标题、SHA 或回滚原因缺失时，先根据仓库记录和用户说明核实，仍不明确时请用户补充。
