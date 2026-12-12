---
id: ISS-20261212-INTAKE-IDENTITY
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-001
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/design-intake-20261212/implementation-02.json
source_evidence: specs/evidence/design-intake-20261212/REVIEW-01.md
regression_case: docs/quality/regressions/REG-20261212-INTAKE-IDENTITY.md
closure_evidence: specs/evidence/EVD-20261212-INTAKE-01.md
observation_evidence: "N/A: 发布前在隔离环境复现，未在真实学习数据上执行"
prevention_control: tests/integration/test_intake_guards.py
closure_reason: "本地行为和迁移回归已通过，云端交付与观察另记"
---

# 同一批学习在新旧客户端和不同材料间保持一致

[独立首轮](../../../specs/evidence/design-intake-20261212/REVIEW-01.md)在新增实现中确认四个影响正式记录的 MAJOR。下表按同一学习写入责任追踪。未使用真实孩子资料，未改历史进度。

| 发现 | 触发、根因及影响 | 修正与验证 |
|---|---|---|
| R124-01 | 旧客户端以不同分类确认 apple，原实现按名称和分类查找，多建进度。 | 新版已启用或已有新版意图的孩子必须解析登记身份。旧客户端显式指定旧 ID 也须校验原科目和候选。未登记的身份待核。 |
| R124-02 | 两个独立义项都名为 bank。旧数据库限制同名同类，第二个保存失败。 | 0032 保留每个旧 ID，改用规范键去重，名称保留检索。SQLite 与 MySQL 均验证异义分开、选择后复用及旧库升级。 |
| R124-03 | 先是跨分句共享动作，随后[第二轮](../../../specs/evidence/design-intake-20261212/REVIEW-02.md)和[第三轮](../../../specs/evidence/design-intake-20261212/REVIEW-03.md)依次复现将连接词、标签当成学习对象。 | 放弃逐次剥词并把剩余汉字全数保存的假设。单字模式区分纯字串、显式列表和带动作的完整分句。登记每个动作时单独核对直接来源，含歧义的描述待处理。 |
| R124-04 | 旧客户端确认新版已部分保存的批次，原入口一律拒绝。 | 核对保存意图、执行权限和冻结的对象/科目，原始记录从收据取回，只处理匹配且剩余的片段。重放同一请求不能推进第二段或修改已保存项。 |

按[回放合同](../regressions/REG-20261212-INTAKE-IDENTITY.md)复核实际知识、发生、考点来源、进度和反馈。该记录只说明本地修复和证据，不表示迁移或发布已经执行。
