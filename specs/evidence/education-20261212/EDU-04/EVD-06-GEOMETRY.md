# EDU-04 同题图示和诗文来源定向核验

2026-12-13 · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) · 仅增补[第六版证据](EVD-06.md)。基线 25412ff2605562e52ea65b0aff6e299669c12f8b，R3。04 生产代码、原测试与 Spec 无变动，[原清单](snapshot-06.sha256)和[归档副本](preserved-06.sha256)各 19/19 一致。无新实现，不设 Red。

02 content_templates.py 为 76aff4da3049d2ad94a183862fdb13913e2f98c1f69392579a19112e21b53a34。对照旧 dependencies-06.sha256，12/15 一致，另三项为该文件和 03 的 test_education_curriculum_resolution.py、test_education_textbook_resolution.py。原件不覆盖。[增量依赖和探针清单](dependencies-06-geometry.sha256) SHA-256 为 2eb8c9d274297701d6f10b12ba66ef7e7371dd093e53b05064c227b6ac731555，采集后 shasum -a 256 -c 核对 20/20。

## 实际命令与结果

```bash
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'poem or confirm_one_new_definition or each_question_must_support or confirmed_identity_does or equivalent_verified_members or second_real_submission or worker_only_auto or textbook_coverage_requires'
nice -n 15 .venv/bin/python -m pytest specs/evidence/education-20261212/EDU-04/probe_06_geometry.py -p tests.conftest -p no:cacheprovider -q --tb=short
```

1. 首条 exit 0，21 passed、49 deselected、1 Starlette 弃用警告，6.70s。覆盖逐题依据、诗稿互斥与完整正文、首存、自动资格、已确认定义复用、教材绑定和错图示角色。
2. 第二条显式加载[合成探针](probe_06_geometry.py)，原样 4 passed。首次 Ruff 报 E501 和格式差异。仅对探针运行 .venv/bin/ruff format，随后 .venv/bin/ruff check 和 .venv/bin/ruff format --check 各 exit 0。格式化后第二条重跑 exit 0，4 passed，1.18s，加载时同一弃用警告。仅计一组 4 项。
3. 内存 SQLite 使用两道合成题，按各自文字区间绑定来源，经 stage_target、publish_aggregates 和 confirm_learning。两题各自明示 AB、共线和任务时 committed。第二题仅图一及指令、第二题描述 AC、同题另有禁止数线段且所有引用均选中，三例均在正式保存抛目标依据冲突。三例各断言 DefinitionMap、LearningRecord、KnowledgeOccurrence、LearningCommitReceipt、ReviewItem 均零。未断言登记操作或草稿为零。文字例不能证明图片像素的几何关系。

原归档内容编辑失败及合同待批状态不变。无 UI、功能合同、ER 或发布事实变更，未改共享文档。仅定向，最终独立复评、全套检查、MySQL、真实图像与评测、外部调用和云交付均 NOT_RUN。Spec 仍 APPROVED、active。
