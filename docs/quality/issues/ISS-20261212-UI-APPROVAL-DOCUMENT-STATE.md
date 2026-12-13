---
id: ISS-20261212-UI-APPROVAL-DOCUMENT-STATE
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: closed
source: ai-review
owner: 主会话
severity: MINOR
disposition: fixed
observed_revision: UI-INTERACTION-SPEC-04 / backend-snapshot01
source_evidence: specs/evidence/REVIEW-20261212-UI-INTERACTION-04-BACKEND-R1.md
regression_case: "N/A: 仅批准事实文档，定向正文检索/快照复核，未新增镜像测试"
closure_evidence: specs/evidence/REVIEW-20261212-UI-INTERACTION-04-BACKEND-R2.md
observation_evidence: "N/A: 本地文档状态错误，无线上发布影响"
prevention_control: "批准块与正文/方案/权衡/恢复条件联合核对"
closure_reason: "snapshot02独立文档复评APPROVE，UI04-BE-R1-01 fixed/verified"
---

# Spec批准状态正文残留

## Impact and reproduction

- UI04-BE-R1-01，MINOR。本地Spec04批准块/§17记录用户“落地”批准Spec/架构，§1/§7.1/§8却残留未批准表述。
- snapshot01与R1报告记录原内容hash及位置。影响授权追溯，不造成运行错误，无生产副作用。

## Root cause and escaped controls

更新批准块后未同步全文旧草案状态；生成设计与后端阶段说明追加时仍保留矛盾正文。独立联合文档审查拦截。批准发生后应同时检索PROPOSED/待批准/尚缺并区分Spec与DREV。

## Fix and verification

- 既有Spec04批准范围内事实修正，不扩产品范围或追认DREV。
- 主会话统一§1/§2/§7.1/§8/§9/§16～18状态，更新Feature/UI/索引及EVD，保留历史检查版本。
- 后端13代码/测试未变；snapshot02后独立文档增量复核，不需重跑代码测试。主会话Owner，2026-12-12本轮收尾。

## Closure and recurrence

2026-12-12独立Round2核验snapshot02、31路径hash、批准状态全文及对应文档，APPROVE，UI04-BE-R1-01 fixed/verified，现closed。13个后端代码/测试未变；无线上观察要求，不将文档关闭当作前端或云发布完成。
