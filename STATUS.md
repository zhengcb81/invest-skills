# invest-skills 当前状态（PWF）

> 最后更新：2026-12-28
> 归档基线 Tag：`archive/pre-simplification-2026-12-28`（commit `ba41522`）
> 本文件与 `AGENTS.md`、`docs/ACTIVE_PLAN.md` 共同构成最小三文件 PWF。

## 1. 当前版本与架构状态

- **套件版本**：`invest-suite 5.2.0` / `artifact schema 2.1` / `revenue-reference 1.2`（动态消费 `revenue-forecast` schema `3.7–3.10`）。
- **Wave D3 去仪式化收口（`6132c0b`、`ba41522`）**：
  - `invest-core/scripts/invest_contracts.py` 与 `invest-framework` 移除非实质仪式门禁与冗余重复验证，引入 canonical-JSON 键控 `validation_session()` / `ValidationMemo`。
  - 保留全部核心安全护栏：`result_sha256` / `artifact_sha256`、正式非草稿校验、`published_date <= as_of_date` PIT、secret 字段递归拒绝、维度/币种/单位对齐与确定性语义重算。

## 2. 2026-12-28 修复、卫生治理与 3-File PWF 迁移

- 创建归档 Tag `archive/pre-simplification-2026-12-28` 于 `ba41522`。
- **JSON Schema 对齐 Wave D3**：更新 `schemas/invest-artifact-2.1.schema.json` 与 `schemas/revenue-reference-1.2.schema.json`，将 `compliance_receipt`、`publication_receipt`、`workflow_compliance_receipt` 设为可选，放宽 `source`（允许 `url: null`、可选 `accessed_date` 与可选 `capture`）及 `source.capture`（仅要求 `captured_date` + `snapshot_sha256`，新增支持 `host_receipt`），并在 `invest-core/tests/test_wave_d3_ceremony_removal.py` 新增 schema 校验回归单测。
- **修复 `tools/verify_suite.py`**：支持对 `revenue-forecast/tests/` 及 `invest-*` 内的 pytest 风格测试文件自动走 `pytest` 执行（并保留对独立 `unittest` 脚本的完整向后兼容与 coverage 支持），新增 `tests/test_verify_suite.py` 回归测试。
- **夹具隐私路径清理**：移除 `e2e/fixtures/biren_forecast.json` 中的个人绝对路径，使用相对路径经 `e2e/generate_biren_fixture.py` 规范重算生成（`input_sha256=2e5fdc960106...`），12 项核心经济指标与 `module_counts` 零漂移，刷新对应 golden（`e2e/expected/expected-2e5fdc960106.json`）并使 `test_e2e_contract_boundaries.py` 动态解析当前 fixture golden。
- **CI 依赖锁版本**：`requirements-dev.txt` 全部精确锁定版本（含 `pytest==9.1.1`、`ruff==0.15.18`、`mypy==1.19.0`、`coverage==7.12.0`、`jsonschema==4.26.0`、`PyYAML==6.0.3`、`radon==6.0.1`），`.github/workflows/quality.yml` 移除无版本 `pytest` 安装并覆盖根目录 `tests`。
- **文档与 PWF 迁移**：更新 `README.md`、`COMPATIBILITY.md`、`MIGRATION.md`、`invest-core/references/compliance-contract.md` 与 `schemas/README.md` 以匹配 R7 + Wave D3 + revenue schema `3.7–3.10`；移除过时的 2026-08-02 `task_plan.md` / `findings.md` / `progress.md`，建立三文件 PWF。

## 3. 验收状态

- 全量 `pytest`（全部 10 个 `invest-*` 技能 + `tests/`）、`ruff check .`、`mypy`、JSON Schema 校验、`tools/validate_skills.py`、`e2e/run_biren_invest_e2e.py` 及 `tools/verify_suite.py` 对接 `revenue-forecast` 均验证通过。
