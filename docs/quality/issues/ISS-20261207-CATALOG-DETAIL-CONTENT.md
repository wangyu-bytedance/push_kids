# ISS-20261207-CATALOG-DETAIL-CONTENT — 回填内容不得只做结构检查

- Status: RESOLVED，content04独立复评APPROVE并已生产交付/独立SQL复读；旧稿未写生产。
- Feature: FEAT-001 / FEAT-014
- Spec: `CATALOG-DETAILS-SPEC-01` / `CATALOG-DETAILS-ARCH-01`
- Owner: 主会话；独立审查者`details_independent_review`。
- Source: 固定snapshot01/02与私有content03的R2首审；[证据](../../../specs/evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md)。

## 发现与修复范围

| ID | 严重度/来源 | 已确认问题 | 修复与验证状态 |
| --- | --- | --- | --- |
| CD-01 | MAJOR，继承内容未被初审纠正 | A05一道加数变化题答案和解析中的算术结果不正确 | builder04改正结果及解释，复评fixed，生产后像一致 |
| CD-02 | MINOR，本次生成 | B10生成口诀中的10被写成“十”，标准口诀缺少“一” | 修正口诀10分支，45句逐句独立核对PASS，生产后像一致 |
| CD-03 | MAJOR，继承内容未被初审纠正 | A09两道可见面题描述正前方却计算顶面/侧面，观察条件不足或冲突 | 明确斜上方与可见面并保留ID，复评fixed，生产后像一致 |
| CD-04 | MINOR，实施状态收尾 | Spec尾部/修订记录、索引仍称待批准或仅调查 | snapshot02/03复评fixed；当前正文已记录实际数据库交付及UI待实施 |
| CD-05 | MINOR，继承题面 | A69要求每空一词但选项及答案为两个词 | 明确选词或词组，不限制每空一词，复评fixed，生产后像一致 |

## 根因与防回归

字段完整、长度合法和每点有题不证明数学计算或文字条件正确。复用旧题仍须逐题解题；生成口诀应对照标准45句。首审独立重读数学全组并扫描数值等式，英语由独立内容审计核对全部262道原题，中文词表/诗文追溯原来源。具体资料缺失诚实标注，不能因补字段而转ready。

本次在生产apply前发现；content03及其准备manifest保留为被拒绝的历史稿，不覆盖文件伪造一次通过。修复稿重新prepare并生成新固定快照，只对该摘要执行dry-run/apply。最终原缺项、父Spec未交付API/UI及设备验收仍独立记录，不以内容修复关闭这些工作。

## 关闭条件

修复稿内容复评无未解决MAJOR，生产完整事务干跑回滚、apply和独立SQL复读匹配，日期/进度/反馈/其他数据保护摘要不变；同步当前文档与实际交付证据后关闭。

2026-12-07以上条件均满足，记RESOLVED：[第二轮评审](../../../specs/evidence/REVIEW-20261207-CATALOG-DETAILS.md)APPROVE/0未解决问题；生产04干跑、提交、独立复读和幂等通过，[交付](../../deploy/releases/20261207-catalog-review-details.md)保留真实回执索引。防复发采用本次逐题解题、45句标准表独立比较和私有稿固定摘要，未增加持久化原儿童题面的回归夹具；尚无长期内容自动回放REG，后续内容变更仍须独立语义检查。六缺来源、API/UI与家长/设备验收不因本ISS解决而改为通过。
