---
id: ISS-20261212-MISTAKE-EVIDENCE
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: resolved
source: ai-review
owner: FEAT-017
severity: MAJOR
disposition: confirmed
observed_revision: specs/evidence/mistake-notebook-20261212/review-snapshot-01.json
source_evidence: specs/evidence/mistake-notebook-20261212/REVIEW-01.md
regression_case: docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md
closure_evidence: specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md
observation_evidence: "N/A: 发布前使用合成错题及隔离库复现"
prevention_control: tests/integration/test_mistake_notebook.py
closure_reason: "第三轮独立复评通过，SQLite 与隔离 MySQL 回放通过，真实服务与云端观察另记"
---

# 照片错题的知识依据误记为家长文字

[首轮只读评审](../../../specs/evidence/mistake-notebook-20261212/REVIEW-01.md) 确认 MISTAKE-R3-01。旧归类函数对手动摘录和照片转录都写入 parent_text。跨页题目同时丢失图片页码，后续无法追溯知识依据。真实用户数据未迁入本地实验。

修正后自动归类从当前题目关联的原图传入有序页号，并以 image 保存。手动录入或显式改写依据使用 parent_text。实际保存链、两页圈选及人工修订均有[可执行回放](../regressions/REG-20261212-MISTAKE-EVIDENCE.md)。同轮 MISTAKE-R3-02 已将[架构正文](../../architecture/ARCHITECTURE.md)中“不写错题”限定于第 1、2、4 项。

[第二轮](../../../specs/evidence/mistake-notebook-20261212/REVIEW-02.md)发现，独立学习输入没有媒体，但沿用了错题页号。现由学习命令验证原归类，按家长确认的知识和考点生成可独立核对的文字。必要时只保留数字范围或句式中用于验证的原文片段，重新核对身份、实际考点及依据归属。错题原图和答题内容留在错题集。重复确认和删除错题后检查相同正式记录及考点来源。

[第三轮复评](../../../specs/evidence/mistake-notebook-20261212/REVIEW-03.md) 已确认两项修复。照片归类、正式学习、重复确认、删除后的独立依据及拒绝失配均有本地证据，云端未交付。
