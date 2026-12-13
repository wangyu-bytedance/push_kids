# EDU-10 · 联调证据增补

2026-12-13，基线 25412ff2605562e52ea65b0aff6e299669c12f8b，REVIEW-05c.sha256 绑定当前切片。延续 [04 交接](HANDOFF-04.md)。[EDU-10-SPEC-03](../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) 仍为 APPROVED / active，未交付。独立评审由主会话安排。

- 05 对 04 增量为[无损资源和包体](PACKAGE-05.md)，尚无新设计、业务行为、数据库或发布流程。05b 合入 [08 修复版](../EDU-08/fix-05/EVD.md)的界面与行为事实，核 11 项和依赖 26 项。分组、整日计数、原生、真机与真实链仍未验，不关闭问题。05c 仅同步 [03 的逐题依据](../EDU-03/EVD-03-SOURCES-08.md)到 FEAT-001、行为与架构，并补以下验证。当前题图范围只能定位，不能证明几何断言。
- 02 content_templates.py 为 76aff4da，保留冲突、跨题借用及已核真实文字的反例和对照。运行下方命令所用[61 项依赖](DEPENDENCIES-05c.sha256)前后一致。6 passed / 3 skipped / 7 deselected / 1 Starlette 弃用提示。三项跳过是未再次启动独立 MySQL 的参数。前轮 04b 双库通过按原始输入重放，无统一最终双库通过结论。

```bash
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k 'learning_http or target_plan or http_cancel_finalizes or mistake_http or resolution_questions'
```

- [前端 05](APP-05.sha256)与[配套测试](TESTS-05.sha256)只覆盖当时工作树。07 学习组件仅注册，挂载后须重核。08 四项修复待独立复评。当前停用真实执行器。归档编辑、AI 参考载体、旧卡计数及取材等新方案未在本轮落地。01 混合失败与零目标重试、I01 文本边界、持久计划及组目录仍需后续方案或复评。不因组件存在、临时包体通过或部分 HTTP 验证而自动开启。
- 原 04、05、05b 清单及原件按各自快照保留。05c 以后改动另行核验，不冒用本轮证据。当前没有可按云交付规则迁移的 EDU-10 Spec。
