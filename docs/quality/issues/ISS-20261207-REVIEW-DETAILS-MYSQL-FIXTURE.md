---
id: "ISS-20261207-REVIEW-DETAILS-MYSQL-FIXTURE"
type: issue
created: "2026-12-07"
updated: "2026-12-07"
status: resolved
source: test
owner: Codex
severity: MINOR
disposition: confirmed
observed_revision: REUSE-DETAILS-04
source_evidence: specs/evidence/reuse-details-20261207/mysql-fixture-red.log
regression_case: tests/integration/test_review_details_mysql.py
closure_evidence: specs/evidence/reuse-details-20261207/mysql-fixture-green-result.json
observation_evidence: "N/A: 仅测试夹具，未修改生产默认或发布到云端"
prevention_control: "fixture自身声明材料能力前提，monkeypatch在每例结束恢复"
closure_reason: "本地修正经26项真实MySQL和独立snapshot05增量评审验证；整套发布结论独立"
---

历史状态说明（2026-12-07）：本文记录Spec01本地实现/检查，用户随后要求保留旧前端和旧接口；相关未发布增量已撤出，Spec01取消。以下历史结果不追认当前源码，当前核验见 REUSE-DETAILS-SPEC-02。

# 明细 MySQL 测试隐式依赖外部开关

## Impact and reproduction

FEAT-001/014、批准REUSE-DETAILS-SPEC-01 R03。初次独立命令设置材料能力为true，26项通过；模块却直接复用默认关闭能力的MySQL app fixture。外层false时真实HTTP404“复习资料未启用”，阻止完整回归验证。生产接口与默认值不受此夹具问题影响。

## Root cause and escaped controls

单独验证把被测能力的前提放在命令环境，未验证模块在默认关闭环境下是否自行构造前提。正确owner是本测试的app fixture。前面的unknown-database试跑发生在setup，已独立保存，不算行为Red。全量诊断launcher漏基础迁移、后续全局通知scheduler与默认合同冲突是独立的诊断准备问题，不能由本修正推断全量通过。

## Fix and verification

批准R03范围内，app fixture用同一个monkeypatch设置材料能力true，再`yield from`原逐例建库/迁移/销毁fixture；断言、disabled分支、生产代码、默认值及发布超时均保持。有效[Red](../../../specs/evidence/reuse-details-20261207/mysql-fixture-red.log)后，外层false的[26项Green](../../../specs/evidence/reuse-details-20261207/mysql-fixture-green.log)为26PASS/0skip/109.03s。Ruff check/format通过。

独立snapshot05[第三轮复评](../../../specs/evidence/REVIEW-20261207-REUSE-DETAILS.md#第三轮增量测试夹具snapshot05)APPROVE、0新确认问题；Reviewer独立内存验证先设置后委派、真实Settings读到true、yield/teardown和结束恢复false，并执行Ruff；真实MySQL由主会话执行、Reviewer只审核日志。测试本身是防复发控制，无需新增镜像式断言。

## Closure and recurrence

本地resolved，不把它或定向26PASS改写为完整发布通过。云交付、完整MySQL诊断和真实双账号/图片owner仍按[发布记录](../../deploy/releases/20261207-reuse-review-details.md)的真实结果分别推进；无生产缺陷关闭或上线观察声明。
