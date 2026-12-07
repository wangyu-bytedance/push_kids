---
id: ISS-20261130-KG-MATH
type: issue
created: "2026-11-30"
updated: "2026-11-30"
status: open
source: production
owner: "学习分析与确认维护者"
severity: MAJOR
disposition: confirmed
observed_revision: "生产 044；staged-20261130-14 至 staged-20261130-20；045 零流量交付 staged-20"
source_evidence: "specs/evidence/EVD-20261130-KG-MATH-01.md"
regression_case: "docs/quality/regressions/REG-20261130-KG-MATH.md"
closure_evidence: "specs/evidence/EVD-20261130-KG-MATH-01.md"
observation_evidence: "044 定向家庭 30 天为 36/38；045 零流量且线上样本待取得"
prevention_control: "固定 40、真实模型数学探针、家长确认与 MySQL 并发回归"
closure_reason: "045 已灰度交付，待定向验证、线上成功率及历史范围决策"
---

# 照片生成未达目标与相同分合技能重复复习

两笔线上失败分别落在证据复核与局部纠正。局部纠正要求模型重写受保护内容，同一个错误码混合了引用越界和受保护字段漂移。线上还出现具体数字各有一条活动进度。[只读诊断及分母](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)

首个本地候选对“6 的分解”规范了返回标题，历史查询仍按旧标题登记，最终按精确标题核对时拒绝草稿。另有旧草稿和真实手填载荷的确认范围丢失。独立评审及修复按版本记录。[回归合同](../regressions/REG-20261130-KG-MATH.md)

11 月 28 日两张原件在实施前版本的隔离重放均能出稿。后一张在 staged-16 的局部纠正连续遭遇名称超长，又在 staged-17 被最终内容复核拒绝。两个版本的失败原因不同。复杂材料稳定出稿和生产 99% 目标仍待验收。

staged-17 合成数学确认的新草稿用了规范主标题加数字副标题，产生第二份分合进度。staged-19 以同一标题真实确认回归并扩展旧标题查询。复杂页的双目标证据对调也能在合成输入中复现。按组检查已经 045 交付，独立复杂页评测留存各版本结果。[复杂页修订](../../../specs/completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md)

staged-20 固定评测达到 40/40。已学 6 再确认“数的分与合：6、7分成两部分并合回原数”仍产生两条进度，而方法、数字和证据都已明确。线上指标和该问题继续跟踪。[按方法确定身份的修订](../../../specs/active/BUG-20261130-EVIDENCED-MATH-METHOD-IDENTITY.md)
