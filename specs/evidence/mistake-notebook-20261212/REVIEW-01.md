# 第 3 项错题集 · 首轮独立评审

2026-12-12 · critical_reviewer / review_mistakes3 · REVIEW-20261028-01 · R3 · 第 1 轮。主会话按只读报告归档，附主会话从版本清单补列的路径和职责。评审基线 `960bb9e2b0c1cc1ca9cf369910f4659749b8294d`，[快照 01](review-snapshot-01.json) 首次比对 1,175 项全部一致，SHA-256 `6ae572ab93a90fc3697454a1c557f0b601bd16f1a00ab46949f6596df6485389`。

[第 3 项](../../active/FEAT-017-MISTAKE-NOTEBOOK.md) MISTAKE-NOTEBOOK-SPEC-01 / LEARNING-IDENTITY-ARCH-01 / DREV-20261212-MISTAKE-NOTEBOOK-01。FEAT-017、UI-019 首版，与 FEAT-001、006、016 共享边界，旧版本见 Spec 表头。新域无同项历史问题，首轮发现进入 [ISS](../../../docs/quality/issues/ISS-20261212-MISTAKE-EVIDENCE.md) 和 [回放](../../../docs/quality/regressions/REG-20261212-MISTAKE-EVIDENCE.md)。

## 结论及必要性

**REQUEST_CHANGES**。确认 2 项，0 BLOCKER、1 MAJOR、1 MINOR。信心 medium。审查覆盖错题域、迁移、租约与迟到写入、确认学习、媒体归属、档案和整户删除、历史和计数隔离、主要前端控制器与模板、插画消费者和证据工具。共享文件只审查本任务相关增量。未确认错放、新增无消费者抽象或可安全删除的实现。逐项归类为 necessary、acceptable，无确认的冗余或误改。生成物以快照逐项索引。

| 路径 | 动作 | 用途与必要性 |
|---|---|---|
| `apps/api/migrations/env.py` | modify | 0033 错题表与演进 |
| `apps/api/migrations/versions/20261212_0033_mistake_notebook.py` | add | 0033 错题表与演进 |
| `apps/api/src/push_kids/agent_processing/mistake_extraction.py` | add | 校验限定范围内的转录 |
| `apps/api/src/push_kids/agent_processing/mistake_jobs.py` | add | 完成或终止转录任务 |
| `apps/api/src/push_kids/agent_processing/worker.py` | modify | 执行错题队列任务 |
| `apps/api/src/push_kids/bootstrap/app.py` | modify | 注入错题路由与任务回调 |
| `apps/api/src/push_kids/data_management/catalog_reset.py` | modify | 防止专项重建误清错题 |
| `apps/api/src/push_kids/data_management/worker.py` | modify | 纳入档案和家庭清理 |
| `apps/api/src/push_kids/knowledge/catalog_repository.py` | add | 按规范目录核对证据 |
| `apps/api/src/push_kids/learning/history.py` | modify | 学习历史排除错题材料 |
| `apps/api/src/push_kids/learning/mistake_commands.py` | add | 通过学习域维护输入与学习确认 |
| `apps/api/src/push_kids/learning/router.py` | modify | 分离旧入口和新材料 |
| `apps/api/src/push_kids/learning/service.py` | modify | 保护错题输入的读写边界 |
| `apps/api/src/push_kids/mistakes/__init__.py` | add | 界定独立错题包 |
| `apps/api/src/push_kids/mistakes/classification.py` | add | 规范知识关联及证据来源 |
| `apps/api/src/push_kids/mistakes/domain.py` | add | 材料范围与题目规则 |
| `apps/api/src/push_kids/mistakes/intake.py` | add | 识别输入与任务生命周期 |
| `apps/api/src/push_kids/mistakes/learning_link.py` | add | 家长确认并复用学习收据 |
| `apps/api/src/push_kids/mistakes/models.py` | add | 持久化真实题目和作答 |
| `apps/api/src/push_kids/mistakes/ownership.py` | add | 按家庭与档案清理 |
| `apps/api/src/push_kids/mistakes/queries.py` | add | 分页、筛选和受限查询 |
| `apps/api/src/push_kids/mistakes/router.py` | add | 鉴权传输和命令分发 |
| `apps/api/src/push_kids/mistakes/schemas.py` | add | 校验外部输入及输出 |
| `apps/api/src/push_kids/mistakes/service.py` | add | 作答保存和编辑事务 |
| `apps/api/src/push_kids/mistakes/sources.py` | add | 私有题图归属和授权 |
| `apps/api/src/push_kids/persistence/models.py` | modify | 标识独立输入类型 |
| `apps/api/src/push_kids/platform/database.py` | modify | 启动时检查迁移和数据库结构 |
| `apps/api/src/push_kids/reporting/service.py` | modify | 维持学习报表口径 |
| `apps/miniprogram/app.json` | modify | 注册非底栏页面 |
| `apps/miniprogram/assets/illustrations/record-books.png` | delete | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/assets/illustrations/record-books.webp` | add | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/assets/illustrations/record-camera.png` | delete | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/assets/illustrations/record-camera.webp` | add | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/components/theme-picker/index.wxml` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/pages/footprints/index.wxml` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/pages/mistakes/actions.js` | add | 复用两页的操作与跳转 |
| `apps/miniprogram/pages/mistakes/detail.js` | add | 原题详情、作答与学习确认 |
| `apps/miniprogram/pages/mistakes/detail.json` | add | 原题详情、作答与学习确认 |
| `apps/miniprogram/pages/mistakes/detail.wxml` | add | 原题详情、作答与学习确认 |
| `apps/miniprogram/pages/mistakes/detail.wxss` | add | 原题详情、作答与学习确认 |
| `apps/miniprogram/pages/mistakes/index.js` | add | 错题浏览和受限分页 |
| `apps/miniprogram/pages/mistakes/index.json` | add | 错题浏览和受限分页 |
| `apps/miniprogram/pages/mistakes/index.wxml` | add | 错题浏览和受限分页 |
| `apps/miniprogram/pages/mistakes/index.wxss` | add | 错题浏览和受限分页 |
| `apps/miniprogram/pages/records/index.js` | modify | 记录页独立错题模式及草稿隔离 |
| `apps/miniprogram/pages/records/index.wxml` | modify | 记录页独立错题模式及草稿隔离 |
| `apps/miniprogram/pages/records/index.wxss` | modify | 记录页独立错题模式及草稿隔离 |
| `apps/miniprogram/pages/records/mistakes.js` | add | 记录页独立错题模式及草稿隔离 |
| `apps/miniprogram/pages/records/mistakes.wxml` | add | 记录页独立错题模式及草稿隔离 |
| `apps/miniprogram/pages/settings/index.wxml` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/presentation/theme/registry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `apps/miniprogram/utils/api.js` | modify | 复用私有上传，防止走旧学习提交 |
| `apps/miniprogram/utils/cloud-media.js` | modify | 复用私有上传，防止走旧学习提交 |
| `docs/architecture/ARCHITECTURE.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/deploy/README.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/design/frontend/FRONTEND-DESIGN.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/FRONTEND-SPEC.md` | add | 可编辑设计与导出依据 |
| `docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/index.html` | add | 可编辑设计与导出依据 |
| `docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/render.py` | add | 可编辑设计与导出依据 |
| `docs/design/frontend/prototypes/DREV-20261212-MISTAKE-NOTEBOOK-01/source.html` | add | 可编辑设计与导出依据 |
| `docs/design/frontend/ui/UI-001-parent-miniapp.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/design/frontend/ui/UI-019-mistake-notebook.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/BEHAVIOR-CATALOG.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/features/FEAT-001-push-kids-mvp.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/features/FEAT-016-learning-photo-crop.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/domain/features/FEAT-017-mistake-notebook.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `docs/quality/TEST-STRATEGY.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/PRODUCT-REFACTOR-20261212.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/README.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/STATUS.md` | modify | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/active/FEAT-017-MISTAKE-NOTEBOOK.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `specs/evidence/mistake-notebook-20261212/contracts.json` | add | 按文档职责同步第 3 项现状、验收与边界 |
| `tests/frontend/mistake-notebook.test.js` | add | 回放第 3 项可失败的验收断言 |
| `tests/frontend/theme-media.test.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tests/integration/test_mistake_migration.py` | add | 回放第 3 项可失败的验收断言 |
| `tests/integration/test_mistake_notebook.py` | add | 回放第 3 项可失败的验收断言 |
| `tests/integration/test_mistake_notebook_mysql.py` | add | 回放第 3 项可失败的验收断言 |
| `tests/unit/test_mistake_policy.py` | add | 回放第 3 项可失败的验收断言 |
| `tools/footprints_geometry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/footprints_timeline_geometry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/illustration_geometry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/mistake_native.js` | add | 离线原生呈现的采集与复验 |
| `tools/prepare_mistake_native.py` | add | 离线原生呈现的采集与复验 |
| `tools/prepare_record_type_native.py` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/record_type_geometry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/theme_native.js` | modify | 无损插画替换、引用或检查，守住包体预算 |
| `tools/travel_diary_geometry.js` | modify | 无损插画替换、引用或检查，守住包体预算 |

DREV 批准目录 · add 共 361 个文件，逐项摘要与哈希见本轮清单。
native/ · add 共 724 个文件，逐项摘要与哈希见本轮清单。

## 已确认问题及复审条件

1. **MISTAKE-R3-01 · MAJOR · introduced**。快照 01 的 `mistakes/classification.py::classify` 统一构造 parent_text。照片完成回调经 store_attempt 自动归类，转录内容被记为家长文字且图片序号丢失，违反 M02。应逐页保留 image 和 image_index，人工摘录保留 parent_text，复核跨页与正式学习调用链。
2. **MISTAKE-R3-02 · MINOR · documentation**。架构正文第 3 行已有独立错题域，第 7 行“无错题写入”的适用范围仍不清楚。应明确仅限第 1、2、4 项学习与复习链路。

主会话复现补记，非首轮 Reviewer 运行。修正前执行 `uv run --no-sync pytest -q tests/integration/test_mistake_notebook.py -k existing_learning`，真实保存链断言实际 parent_text，预期 image 且 image_index 为 1，1 failed、10 deselected。复验结果记录在[本地验证](../EVD-20261212-MISTAKE-NOTEBOOK-01.md)。

## 合同、风险与验证

评审者独立执行前端目标测试 6/6、策略 7/7，通过设计源和 360 个导出哈希核验。两档原生截图各 180 张的哈希匹配，4,908 节点未记录越界或尺寸不足，抽看深色编辑冲突。FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。原生合成场景不覆盖真机、键盘、焦点、读屏和系统弹窗。

审阅主会话首轮后端 17 项、迁移 38 项、MySQL 竞争与规模、前端 494 项的测试和证据，未独立重跑。除上述 M02 来源问题外，未确认跨家庭、viewer 写入、取消后写入、学习副作用、重复学习或无界读取缺陷。真实供应商、云存储、真实内容和发布均未验收。未执行发布，继续 VERIFYING。需以新快照复核原发现和增量。
