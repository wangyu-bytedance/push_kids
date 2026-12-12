# 第 3 项错题集 · 第三轮独立复评

2026-12-12 · 独立只读 critical_reviewer / review_mistakes3 · R3 · REVIEW-20261028-01。主会话按独立报告归档。[首轮](REVIEW-01.md)及[第二轮](REVIEW-02.md)的批准范围和基线不变。MISTAKE-NOTEBOOK-SPEC-01 / LEARNING-IDENTITY-ARCH-01 / DREV-20261212-MISTAKE-NOTEBOOK-01，FEAT-017、UI-019 及 FEAT-001、006、016 相关调用。

**APPROVE，所审本地范围**。0 个已确认未解决问题，BLOCKER、MAJOR、MINOR 均为 0。信心 medium。[快照 03](review-snapshot-03.json) SHA-256 `5f2f41fdc02b71e68146f9bc18e603f082fc0c9bc78b23c5ab4bcf4274730144`，1,185 项在评审前后均无漂移。基线 `960bb9e2b0c1cc1ca9cf369910f4659749b8294d`。共享工作树已另行提交学习、复习改动。知识身份文件只审查相对 `fdd14d497ec69dd7dabdb6dd25223e04a6b12d16` 新增的导入和 confirmed_scope。

## 发现处置与可执行证据

- MISTAKE-R3-01（MAJOR）fixed。学习命令先校验原归类，独立整理家长确认的文字，在正式写入时重新验证身份和考点。错题中保留两个原图页码。相同请求重放和新键同日确认后仍只有一条学习和一份排期。正式记录使用自身输入中的 parent_text，无图片页号。删题、删图后正式依据 ID、键、文字及考点不变。[ISS](../../../docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md) · [REG](../../../docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md)
- MISTAKE-R3-02（MINOR）fixed。第二轮已核对第 1、2、4 项的学习与复习入口同独立错题域的作用范围。
- 独立执行错题策略、SQLite 真实装配、云媒体替身及迁移 28 项，已有知识身份 5 项，全部通过。另验证原有考点失配和独立文字无法支持目标时均由 verify_resolution 拒绝。修正前的失败记录见前两轮。

## 增量、必要性与边界

02 到 03，主会话按报告补列文件。生产和测试项均为 necessary / correct，文档与证据为 necessary / acceptable。知识规则由 knowledge 持有，来源转换由 learning 命令调用，复用原事务及去重。未确认新增冗余、错放或可安全删除项，Feature 和回放说明与实际行为一致。

| 路径 | 动作 | 必要性 |
|---|---|---|
| `apps/api/src/push_kids/knowledge/identity.py` | modify | 复用知识规则生成可核验的独立文字 |
| `apps/api/src/push_kids/learning/mistake_commands.py` | modify | 在正式学习边界校验归类并适配来源 |
| `docs/domain/features/FEAT-017-mistake-notebook.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md` | modify | 绑定发现、复现版本与处置 |
| `docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md` | modify | 绑定发现、复现版本与处置 |
| `specs/active/FEAT-017-MISTAKE-NOTEBOOK.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/mistake-notebook-20261212/REVIEW-02.md` | add | 绑定发现、复现版本与处置 |
| `specs/evidence/mistake-notebook-20261212/review-snapshot-02.json` | add | 绑定发现、复现版本与处置 |
| `tests/integration/test_mistake_notebook.py` | modify | 回放第 3 项可失败的验收断言 |
| `tests/integration/test_mistake_notebook_mysql.py` | modify | 回放第 3 项可失败的验收断言 |
| `tests/unit/test_mistake_policy.py` | modify | 回放第 3 项可失败的验收断言 |



## 局限与恢复条件

本轮独立评审未重跑 MySQL、全量、前端及原生矩阵，MySQL 仅核对[主会话验证](../EVD-20261212-MISTAKE-NOTEBOOK-01.md)。真实供应商、COS、真机、系统弹窗和读屏未验收。未上传或发布，Spec 继续 VERIFYING。已完成三轮，后续代码变化须重新指定版本、假设、范围和预算。
