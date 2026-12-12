# 教材和编辑草稿服务端复评

2026-12-12 · REVIEW-20261028-01 · 主会话汇总两位原独立 critical_reviewer 的第 2 轮只读意见。基线、审核路径与首轮复现见[首轮报告](REVIEW-01.md)。[修复快照](review-snapshot-02.json)的 SHA-256 为 `9d9c5e973405f53f90281ebd43edb0ab61eae03565a61c830db78eccaeaa1b2a`。两位复评者分别核对该清单和 463 个文件的实际哈希，零漂移。未改动 3B 专用实现、索引及测试，保留首轮 R2 服务端决定。

## 结论

| 独立角色 | 修订与结论 | 亲自执行 |
| --- | --- | --- |
| tk_review_01 | TEXTBOOK-MCP-KNOWLEDGE-SPEC-01、ARCH-01 · APPROVE · TK-R1-01 fixed | 教材单元、MCP 合同、定义、intake、worker 73 PASS |
| kd_review_01 | KEEP-EDITED-DRAFT-SPEC-01、ARCH-01 · APPROVE · KD-R3-01 fixed | 编辑草稿 API 和存储测试 22 PASS / 4 SKIP，另对真实 API 做内存 SQLite 复现 |

两个后端修复各 0 个新增已确认问题。复评者没有独立运行 MySQL 或全量套件，独立测试的 4 个 SKIP 需要隔离 MySQL。主会话执行另见[验证记录](../EVD-20261212-LEARNING-3456-01.md)。本结论限服务端，不包括 DREV、真实内容、原生设备、合并或发布批准。

## 增量路径审核

| 实现文件 | 必要性和验证 |
| --- | --- |
| knowledge/identity.py、catalog_repository.py、textbook_definitions.py 与 learning/resolutions.py | 名称、分类、材料、教学目标共同约束词义归并。本次复数学习不能因词汇分类自动入水果义项。拼写路径保持可用，首次确认后同一语法目标复用 |
| agent_processing/textbook_chapter.py | 兼容旧页面的单科版本或册次字段。多科未明确归属时不外发 |
| learning/edit_drafts.py、service.py | 部分确认后继续递增版本。已无可保留正文时返回 null。人工接管清空旧字段。旧版本 1 取消返回 409，当前版本取消和继续确认均返回 200，终态副本数 0 |
| test_textbook_chapter.py、test_textbook_chapter_worker.py、test_textbook_definitions.py、test_edit_drafts.py、对应 ADR、Feature、ISS/REG、EVD | 补齐原反例及其相邻路径。按两个原发现和主会话发现的本批覆盖问题回放 |

复评认可上述增量的必要性和放置位置。未确认可删除项、额外风险或当前文档冲突。Spec 继续在 active 中实施。
