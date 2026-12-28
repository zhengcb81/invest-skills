# invest-skills 活跃计划

> 最后更新：2026-12-28
> 归档基线：`archive/pre-simplification-2026-12-28`（`ba41522`）
> 当前状态摘要见根目录 `STATUS.md`。

## 1. 已完成里程碑

- **Wave D3（`6132c0b`、`ba41522`）**：移除研究仪式门禁与冗余重验证，兼容 `revenue-forecast` schema `3.7–3.10`。
- **Schema / 验证门 / 卫生收尾（2026-12-28）**：
  - `schemas/invest-artifact-2.1.schema.json` 与 Wave D3 运行时完全对齐并纳入单测回归。
  - `tools/verify_suite.py` 兼容 pytest 与 unittest 双运行模式，可正常校验现役 `revenue-forecast/tests/`。
  - 清除 `e2e/fixtures/biren_forecast.json` 个人绝对路径（12 项经济指标零漂移），锁定 CI 开发依赖版本，完成文档对齐与 3 文件 PWF 迁移。

## 2. 后续维护原则

1. **契约与 Schema 同步演进**：任何 `invest_contracts.py` 契约字段变化须同步更新 `schemas/*.schema.json` 与 `invest-core/tests/` 回归校验，避免文档/Schema 与运行时漂移。
2. **与 `revenue-forecast` 协同验证**：消费层仅依赖公开适配器与强校验器，新增 `revenue-forecast` `3.x` 次版本保持向后兼容，CI 与 `tools/verify_suite.py` 持续覆盖跨仓联调。
3. **保持最小三文件 PWF**：所有后续状态与计划演进仅维护 `AGENTS.md`、`STATUS.md`、`docs/ACTIVE_PLAN.md`。
