# QCOS Claude Code 指引

> 本文件是 `.claude/` 配置入口，项目通用规范由根目录 `AGENTS.md` 统一维护。

@../AGENTS.md

## Claude Code 加载约定

- 所有任务均须遵守 `.claude/rules/core.md`；编写或调试代码时同时遵守 `.claude/rules/code.md`；问答与分析时同时遵守 `.claude/rules/ask.md`。
- 任务匹配 `.claude/skills/` 中的技能时，必须加载并严格执行对应的 `SKILL.md`，每次只加载一个最匹配的技能。
- 可通过 `/develop-new-module`、`/develop-new-driver` 或 `/develop-new-webui-page` 手动调用技能。
- `.claude/rules/` 与 `.claude/skills/` 分别对应 `.agents/rules/` 和 `.agents/skills/`；修改任一处规则或技能时，必须同步另一处，避免内容漂移。
