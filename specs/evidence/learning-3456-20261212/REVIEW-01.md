# 三项后端首轮独立评审记录

2026-12-12 · REVIEW-20261028-01 · 由主会话根据三份独立只读报告汇总。基线 fdd14d497ec69dd7dabdb6dd25223e04a6b12d16 叠加任务前未提交内容。三位评审分别核对了[清单](review-snapshot-01.json)和全部 454 个文件 SHA-256。清单哈希为 `9fbf40d8b65102656160889e99e279aed0c001cd95bda6f944a07fb4da6c5340`。任务前已有未跟踪文件仅保留内容摘要，在无前像处按实际调用链判断。

| 独立评审 | 范围 | 决定 | 证据与限制 |
| --- | --- | --- | --- |
| tk_review_01 · R3 | [教材 Spec01 与 ARCH-01](../../active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md) | REQUEST_CHANGES，1 MAJOR | 独立执行 69 项，另用 SQLite 验证旧 resolver 和 make_plan。核对 INTAKE-IDENTITY、MCP-HTTP-LOGS。未独立重跑 MySQL |
| mr_review_01 · R2 | [3B Spec01 与 ARCH-01](../../active/FEAT-017-MISTAKE-REVIEW.md) | APPROVE，0 个已确认问题 | 10 个文件 AST、两数据库 SQL 编译，核对 35 项集成、MySQL 4 项、SQLite 规模及 0034/35 联合回退日志。核对 MISTAKE-EVIDENCE、MISTAKE-RETRY-DECISIONS、MISTAKE-PARTIAL-DELETE。未独立重跑数据库测试 |
| kd_review_01 · R3 | [保留编辑 Spec01 与 ARCH-01](../../active/FEAT-001-KEEP-EDITED-DRAFT.md) | REQUEST_CHANGES，1 MAJOR | 单 head 0035，独立执行 20 PASS / 4 条等待隔离 MySQL。另以真实 API 在内存 SQLite 复现。核对 INTAKE-IDENTITY、CORE-TRANSACTION-REPAIR |

## 已确认问题与修正

- **[TK-R1-01](../../../docs/quality/issues/ISS-20261212-TEXTBOOK-GRAMMAR.md)**。catalog_repository 中的词条识别只排除特定类别。材料为「练习apple的名词复数变化」，分类写作「英语词汇」时，即使教学目标明确为规则复数，旧分类仍抢先返回 word-apple-fruit。首轮实际复现 ready，违反 TK03/04。按名称、类别、材料与目标共同排除语法任务的词义复用。旧分类规则原已存在，本轮防护不完整。
- **[KD-R3-01](../../../docs/quality/issues/ISS-20261212-EDITED-DRAFT-VERSION.md)**。edit_drafts.after_segment 将空副本删除。仅暂存 A 的版本 1，确认 A 后编辑 B 又得到版本 1。带旧版本的取消返回 200 并清理 B，随后读取 409。违反 KD04。本轮引入。改为同一提交持续递增，只清空已失效的编辑。
- 主会话同时发现原 records 页只送未绑定科目的 edition。单科输入中本批人教版、下册误用原北师大版、上册。新增反例后按唯一学科应用覆盖，混合学科不把同一个值套到各科。
- 修复前定向实跑 4 FAIL / 1 PASS，分别为语法误归、空副本版本归零、旧版覆盖的出版社及册次不生效。修复后原命令 5 PASS。另跑真实提交、worker、首次确认与复用，以及部分处理、接管和取消回放 20 PASS。见[验证记录](../EVD-20261212-LEARNING-3456-01.md)。

## 必要性与范围

路径及增改类型以首轮逐文件 SHA 清单为准。三个报告对各自范围内实际改动逐项核对。下表按所有者归纳，均为必要且位置合适，未确认可直接删除项。

| 路径组 | 审核范围 |
| --- | --- |
| agent_processing、bootstrap、platform/config 与 .env.example | 受控工具和模型结构、阶段投影、快照、授权失败、租约与回退 |
| knowledge 的目录、身份、私有定义、观察点和证据，learning 的解析与确认 | 权限与来源、粒度、结构查重、并发和事务，受 TK-R1-01 影响 |
| mistakes、learning/mistake_*、planning/effective_reviews、persistence/models、0035 | 精确作答、已确认学习、正常安排、兼容筛选和按家庭查找索引。误收后旧作答不能重放 |
| learning 的草稿命令、模型、版本、router、service、0034 与 platform/database | 共享读写权限、带版本副本、部分清理、存储边界与恢复，受 KD-R3-01 影响 |
| tests 新增教材、错题复习和草稿用例 | 真实事务与隔离数据。R3 首轮覆盖不足的两个反例已补 |
| Spec、ADR、Feature、BHV、架构、UI、测试、部署、EVD 和设计源及导出 | 当前状态与增量、已批准范围及仍待批准的 DREV 分开。只核对设计清单和状态，未授予 UI 验收 |

本轮没有确认 BLOCKER 或 MINOR。两项 MAJOR 的处置为 fixed，须对变更再次独立复核。未授予合并、上传、部署或发布许可。
