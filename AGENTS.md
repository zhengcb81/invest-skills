# invest-skills — 维护规范（AGENTS）

> 本文件与 `STATUS.md`、`docs/ACTIVE_PLAN.md` 共同构成最小三文件 PWF；不再维护根目录历史 `task_plan.md`、`findings.md`、`progress.md`。

## 职责边界

`invest-skills` 是围绕 `revenue-forecast` 的确定性模块化投资分析技能套件（`invest-core`、`invest-financials`、`invest-valuation`、`invest-sotp`、`invest-management`、`invest-moat`、`invest-distribution`、`invest-compare`、`invest-psychology`、`invest-framework`）：

- 收入预测归 `revenue-forecast` 独占；`invest-*` 只消费冻结的正式收入预测结果，禁止在下游重建第二套收入预测。
- 模块产物遵循 `invest-suite 5.2.0` / `artifact schema 2.1`（R7 + Wave D3），以确定性公式重算、内容哈希与维度/期间/情景一致性为权威边界。

## 核心安全护栏（不可放松）

1. **完整性哈希**：`result_sha256`、`artifact_id`、`artifact_sha256` 及 `ValidationMemo` / `validation_session()` 的 canonical JSON 类型等价检查不得绕过。
2. **正式非草稿与 PIT 约束**：无条件拒绝带 `draft_limitations` 或 `formal_output_mode == "draft"` 的收入预测；严守 `published_date <= as_of_date` 与 `published_date <= verified_date`。
3. **零凭据与路径卫生**：递归拒绝所有 secret-like 字段（含 CamelCase）；禁止向仓库夹具、测试或示例提交个人绝对路径（如 `C:\Users\...`）。
4. **R7 + Wave D3 原则**：不新增非实质性的仪式门禁；`compliance_receipt`、`publication_receipt`、`workflow_compliance_receipt` 及非快照 `source.capture` 字段均为可选（存在时严验，缺失时不阻断合法产物）。

## CI 与验收卫生

- `requirements-dev.txt` 锁定所有开发/测试依赖版本，`.github/workflows/quality.yml` 禁止无版本 `pip install`。
- 推送前须通过全量 `pytest`（含 `tests/` 与全部 `invest-*/tests/`）、`ruff check .`、`mypy`、`schemas/*.schema.json` 校验及离线 Biren E2E（`python e2e/run_biren_invest_e2e.py`）。
- 仅在完成验收后通过 `tools/sync_installations.py` 显式同步全局技能副本，Git hooks 不得隐式覆写安装目录。
