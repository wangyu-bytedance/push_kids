# C04 · 只读设计核证

2026-12-12。HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，状态 DRAFT。见[独立提案与 TP](EDU-00-C04-COUNT-SPEC-01.md)，本次没有产品、测试、授权或冻结合同变更。

- `rg -n 'observed_points_page|decorate_cards|education_schema_ready|session_factory.*info' apps/api/src/push_kids/{bootstrap,platform,planning,reporting,knowledge}` 结合逐段阅读定位旧计数与调用点。knowledge/observed_queries.py:26、148、240 只读旧 Evidence，两个外层查询先构造受限页。knowledge/review_router.py:28、planning/service.py:481/893、reporting/service.py:124 直接消费投影。bootstrap/app.py:87 和 platform/database.py:323 使用合并 info，具名注入不需反向导入。未发现现行固定计数 port。
- `rg -n 'OccurrenceSource|LearningEvent|observed_scope_revision' apps/api/src/push_kids/{learning,knowledge}` 配合 save_results.py:320–464、observed_points.py:159–263 核对新边落点，education_service.occurrence_sources 用同范围事件、正式记录、收据及已接收行验证归属。旧 KnowledgeOccurrence 无 child_id，不能单列替代孩子约束。
- `sed -n '181,267p' tests/integration/test_focused_review.py` 核 5 万考点、3+3 SQL、24,000 字节与 10s 断言。上述读取命令 exit 0。未运行产品或评测，尚无真实双库计划、时间、功能或独立 Review 结论。严禁从代码存在推断 SQL 优化成功。
- 初次 `shasum -a 256 -c` 生成核验 19/19。并行开发后再次复核 exit 1，仅以下三项变化。已重读来源绑定和相关测试落点，设计按新摘要登记。下列为历史摘要，不作当前执行证据。

```text
57d0be145c2293f9bbb4327d70953e460ee39998645a2e161408ec5791e46522  apps/api/src/push_kids/learning/education_service.py
7236b0db3600533e3aa0b1257ea28f59ab472b38d7df91a00109906be5cf7ad8  tests/integration/test_education_confirmation.py
878516d57f8057ff36eae9d151492b6cc04db411d6746e808aa616032e9d84ad  tests/integration/test_education_end_to_end.py
```

最终读取依赖见 [baseline-c04.sha256](baseline-c04.sha256)。待审件由独立清单绑定。无新增子代理，未提交、发布或变更其他 owner 文件。
