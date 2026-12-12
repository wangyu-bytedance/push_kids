# 第 1、2、4 项独立复评

2026-12-12 · R3 第 2 轮 · REQUEST_CHANGES · 1 MAJOR，0 BLOCKER，0 MINOR。置信度高。由主会话根据独立评审 `/root/review124` 回传整理。[前轮](REVIEW-01.md)与[固定 03](implementation-03.json)采用同一基线、修订、批准和评审政策。独立校验 85 个路径全部匹配。03 排除并行错题变更。

## 增量和结论

本轮核阅 20 个变化文件，均必要、归属正确。knowledge 的 catalog_repository、identity_models、learning_context、observed_points 负责对象、候选索引及来源。learning 的 commit、compatibility、resolutions、router、save_results、schemas、service 负责旧协议和限定提交。0032、persistence 下的 canonical_schema_v1 和 models、platform/database 统一旧库与新库身份约束。新增或修订的五组测试为 canonical_knowledge_intake、canonical_knowledge_migration、canonical_knowledge_mysql、intake_guards 和 knowledge_catalog。未发现误入或可安全移除项。

| 编号 | 处置及依据 |
|---|---|
| R124-01 | fixed。已有意图走兼容服务，按开关与孩子使用历史校验身份。apple 复用，未知对象被拒绝。未启用且从未进入新链路的旧人工路径保留。 |
| R124-02 | fixed。复核 0032、SQLite 原库替换和触发器保护，bank 两义可分别保存。 |
| R124-03 | 仍为 MAJOR。原动作按片段分配及同对象多来源已修复。独立在内存库以语文和显式单字模式提交“清和晴认读”“清与晴认读”，两次均保存 3 个对象，连接词也生成一份复习。“清、晴认读”对照为 2。应区分连接词与单独学习的和、与。 |
| R124-04 | fixed。按限定的来源位置与科目核对剩余片段，重放不推进第二段，汇总原收据。22 个字先 20 再 2，重试不重复。 |

独立执行三个文件共 34 项通过，并另做上述边界复现。核阅主会话 SQLite、MySQL、前端、静态及原生证据。本轮没有前端改动。另只读核对从空库升到 0031、0032 及运行时 head 的测试方向，未代替主会话执行 MySQL。真机、读屏、键盘、真实用户资料及线上模型未验。问题跟踪见 [ISS](../../../docs/quality/issues/ISS-20261212-INTAKE-IDENTITY.md)。
