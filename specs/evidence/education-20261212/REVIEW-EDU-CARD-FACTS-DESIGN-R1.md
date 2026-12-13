# MISTAKE-CARD-FACTS-01 独立设计评审 R1

**4 项 MAJOR，0 BLOCKER、0 MINOR，REQUEST_CHANGES。** 2026-12-13，独立只读 `/root/card_facts_design`，REVIEW-20261028-01 第 1/3 轮，主会话记录。现有语义及 SQLite 反例判断信心高，实际新实现未验。

基线 25412ff2605562e52ea65b0aff6e299669c12f8b。[设计](EDU-00/mistake-card-facts-01/MISTAKE-CARD-FACTS-01.md) cba1af9f，[清单](EDU-00/mistake-card-facts-01/DRAFT-MISTAKE-CARD-FACTS-01.sha256) adb4c4640bc08d9e7eabdc4be4b03f37e3665bb207aaac13df2f0d42139d01b4 前后 2/2。依赖由 62/65 到 59/65，变动为 platform/database.py、bootstrap/education.py、test_education_migration.py、10 Spec、FEAT-017、UI-019。已比对 bootstrap 原 70752797 和当前 bb80536e。01/05/08 核心代码、DREV 2e69ecba 和批准清单 4e0a8421 稳定。设计、依赖和清单均有必要。重送须重绑。

依据 EDU-05/08-SPEC-02、冻结合同 02/03、FEAT-017、BHV-048、UI-019 和 FEC 读预算。组目录与整题模式只核交界。错题前端与录入 ISS、核心 REG 及原 08 R2 问题仍开放。

| 编号 | 证据 | 修订要求 |
| --- | --- | --- |
| CF-R1-01 | §2 第 24 行把 NULL 定义为无作答。education_checks.py 196–208 仅将 material 且 present 写入原答。未核、存疑、已确空、家长更正、旧未知均可无值。 | 00/05/08 将缺失映为无可靠预览，只有精确字段证实空白才可显示未填。旧参考和家长改写不能充当原答。 |
| CF-R1-02 | 旧 ParentEntry 和 Edit 可存空白、Tab、CRLF、NUL。实际 DTO 对照显示新守卫拒绝内部 Tab 和 CRLF。SQLite substr 对内嵌 NUL 的 303 码点文本只取到 1。 | 00/05 对旧不安全或无法确认截断的文本降为无预览，避免阻塞全页或回写。双库测 299/300/301、四字节、中间页及继承 summary。 |
| CF-R1-03 | mistakes/review_queries.py 14–36 的 pending_condition 从题经全部作答查学习关联。真实 ORM DDL 和谓词在内存 SQLite 对纯旧无关联 1/100/10000 次作答消耗 164/1329/130029 条虚拟机指令。索引不能消除整题扫描。 | 00/05/10 优先去掉历史页冗余题级复习状态。现有筛选、计数与末页须双库验证单题 10k/100k 无关联、最旧关联、失效及撤回。往返次数不足以证明有界。 |
| CF-R1-04 | 两连接真实 cards 在总数与题卡 SQL 间撤回末题，先后观察到旧摘要 1 题 1 行、旧摘要 1 题 0 行、新摘要 0 题 0 行。驱动第三次读前未开事务。现有读快照只覆盖 readBatch。 | 05/10 在首读前建立一致读，覆盖两 GET 和目录交界。真实 HTTP 双连接验证库存、计数、来源、共享父项读期间的写入、撤回和失权。 |

初次 SQL 探针缺 review_schedule_overrides，补真实表定义后得到上述数据。首次上线应先提供兼容读取，不能把任意 422 或 404 当作降级许可。未知依据不能默认显示家长指定。核同题组内重复、真实子题页、缩页续取和指定作答来源。无新接口、MySQL、原生、真机、金标与云交付实测。
