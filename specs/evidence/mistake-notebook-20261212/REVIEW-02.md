# 第 3 项错题集 · 第二轮增量复评

2026-12-12 · 独立只读 critical_reviewer / review_mistakes3 · REVIEW-20261028-01 · R3 · 信心 medium。[首轮范围与基线](REVIEW-01.md)不变。批准版本 MISTAKE-NOTEBOOK-SPEC-01、LEARNING-IDENTITY-ARCH-01、DREV-20261212-MISTAKE-NOTEBOOK-01。[快照 02](review-snapshot-02.json) SHA-256 `778febc0bf472efe31d558ac6830f8651cf14b01d909891031a3a6ed324c8ae2`，1,182 项均匹配。

**REQUEST_CHANGES**。1 个未解决 MAJOR，0 BLOCKER，0 未解决 MINOR，0 新增问题。MISTAKE-R3-02 已修正。MISTAKE-R3-01 在错题域已修正，正式学习的来源还需修正。[ISS](../../../docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md) 继续跟踪。

## 调用链与复现

快照 02 的 learning/mistake_commands.py 创建只有知识摘要且无媒体的手工学习记录，将原有带页码的 targets 传给 learning/commit.py 和 knowledge/observed_points.py。独立临时 SQLite 真实 API 回放两页自动提取、确认学习、删除错题。正式学习在两个考点上存下 4 行图片依据，正式输入有 0 张图片。删除错题后私有图片为 0，正式依据仍引用原页号。M02、M05、M07 要求与自身来源一致并保留独立学习。

主会话补测 `test_photo_learning_keeps_only_independent_confirmed_evidence`。修改前失败，实际为 (image, 1) 和 (image, 2)，预期独立文字 (parent_text, None)。下一轮复核校验、保存、幂等和删除后的可追溯性，不改原题证据或复制图片。

## 增量清单及必要性

主会话按评审结论和 01→02 清单补列。下表动作相对首轮清单，新纳入的两个 README 是现有索引更新。均属 necessary / correct，版本证据 acceptable，未发现错放、冗余或可删除的实现。共享文件排除其他会话内容。

| 路径 | 清单变化 | 必要性 |
|---|---|---|
| `apps/api/src/push_kids/mistakes/classification.py` | modify | 规范知识关联及证据来源 |
| `apps/api/src/push_kids/mistakes/intake.py` | modify | 识别输入与任务生命周期 |
| `apps/api/src/push_kids/mistakes/service.py` | modify | 作答保存和编辑事务 |
| `apps/api/src/push_kids/platform/database.py` | modify | 启动时检查迁移和数据库结构 |
| `apps/miniprogram/pages/records/index.js` | modify | 记录页独立错题模式及草稿隔离 |
| `docs/architecture/ARCHITECTURE.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/design/frontend/ui/UI-019-mistake-notebook.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/features/FEAT-017-mistake-notebook.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md` | add | 绑定发现、复现版本与处置 |
| `docs/quality/issues/README.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/quality/regressions/README.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md` | add | 绑定发现、复现版本与处置 |
| `specs/active/FEAT-017-MISTAKE-NOTEBOOK.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/mistake-notebook-20261212/REVIEW-01.md` | add | 绑定发现、复现版本与处置 |
| `specs/evidence/mistake-notebook-20261212/contracts.json` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/mistake-notebook-20261212/review-snapshot-01.json` | add | 绑定发现、复现版本与处置 |
| `tests/frontend/mistake-notebook.test.js` | modify | 回放第 3 项可失败的验收断言 |
| `tests/integration/test_mistake_cloud.py` | add | 回放云媒体认领、预览和清理 |
| `tests/integration/test_mistake_notebook.py` | modify | 回放第 3 项可失败的验收断言 |



## 实际执行与限制

评审独立执行错题集成、云媒体替身、迁移及策略 20 项和前端目标 7 项，均通过。测试缺少照片进入正式学习的断言，独立复现补齐缺口。复核取消与回收、启动检查、切换档案确认及架构正文。未独立运行 MySQL、全仓、真实 COS、真机、系统弹窗与读屏。本轮未改视觉稿，不重复采集原生矩阵。维持 VERIFYING，未发布。
