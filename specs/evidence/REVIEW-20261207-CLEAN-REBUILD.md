# R3 Independent Review — 清旧存量并重建126项

- Reviewer：新上下文`/root/reset_final_review`，critical_reviewer，只读。主会话按其完整回传结论存档。
- Date：2026-12-07；Policy：REVIEW-20261028-01。
- Decision：**APPROVE**；未解决BLOCKER0 / MAJOR0 / MINOR0。
- Approved scope：[Spec02](../completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)、ARCH-20261207-CLEAN-REBUILD-02。评审时路径为active，生产交付后移completed；固定快照保持原样。
- Base：`7c5c5744f755074e5093ed9fd6b063d5d0d26692`。
- Fixed snapshot：[snapshot03-doc01.json](catalog-reset-20261207/snapshot03-doc01.json)，SHA256 `84e1cf4fc444d441a9155c424e53c0325e3492d69281c7c719182c3d5bbc3d9a`，31/31内容哈希匹配；最终仅STATUS文档增量。
- 实现/本地验证信心高；本gate不代表生产删除或业务内容验收完成。

## Findings and disposition

| ID | 原因及独立复现 | 修复/复评 | Disposition |
|---|---|---|---|
| CR-RESET-001 MAJOR | freeze后时钟+3h，apply报confirmation_expired、prepare报already_frozen，无法恢复 | reconfirm验证旧sealed清单、租约/媒体/双基线，仅更新确认/未来T0并savepoint演练，仍冻结；已提交只复验；SQLite及MySQL覆盖 | fixed |
| CR-RESET-002 MINOR | 索引及统计表仍称待批准 | APPROVED与READY4/APPROVED1/active9一致，顺序图也同步pending_verify | fixed |
| CR-RESET-003 MAJOR | pendingverify中真实材料worker claim会cancel新材料，最终cancelled1/queued125却verified | 无限available_at hold，verified/解冻同事务核126并激活；真实worker冻结时不能领取、解冻后可领取，重复不再激活 | fixed |
| CR-RESET-004 MAJOR | realCoverage discover推进游标并建新job，首次与重试均postcommit_preservation_mismatch | coverage owner稳定暂停旧范围，新126 cancelled/parent_catalog_fixed；严格双基线，仅runtime单调扫描游标为元数据例外；realprocess/discover且provider不调用 | fixed |

关联[ISS](../../docs/quality/issues/ISS-20261207-CATALOG-RESET-CONCURRENCY.md)和[REG](../../docs/quality/regressions/REG-20261207-CATALOG-RESET.md)。REG坏版本可执行归档不完整，保持draft，不冒称CI/完整审查器回放接入。

## Per-file audit

全部判断necessary / correct；无可疑、无关或位置错误文件。索引只审本任务相关段落，未放行工作树其他功能。

| File | Change | 必要性/owner |
|---|---|---|
| data_management/catalog_reset.py | add | 用例事务、冻结、恢复 |
| data_management/catalog_audit.py | add | 有界闭包、摘要与保护 |
| agent_processing/catalog_coverage.py | add | 原owner暂停coverage任务 |
| knowledge/catalog_materials.py | add | 材料hold/activate |
| knowledge/catalog_receipt.py | add | 无旧内容阶段回执 |
| knowledge/catalog_cleanup.py | add | 旧恢复日志/知识上下文 |
| learning/catalog_import.py | add | 家长确认目录登记 |
| planning/catalog_release.py | add | 无DB/模型依赖的纯日期政策 |
| planning/catalog_reset.py | add | 规划清理、引用、新Review |
| notifications/catalog_cleanup.py | add | 精确学习摘要、保留活动 |
| media/catalog_cleanup.py | add | 精确媒体及全局反查 |
| footprints/catalog_references.py | add | 相册owner只读保护 |
| tools/reset_learning_catalog.py | add | 固定来源、schema、私有文件、脱敏CLI |
| tools/release/catalog_storage.cjs | add | 官方SDK精确删除/HEAD/复列 |
| tests/unit/test_catalog_release.py | add | 唯一覆盖、42日与休息日 |
| tests/integration/test_catalog_import.py | add | 时间、事实、拒绝、事务中立 |
| tests/integration/test_catalog_planning_reset.py | add | 范围、回滚、投影 |
| tests/integration/test_catalog_media_cleanup.py | add | 路径/共享/票据/容量 |
| tests/integration/test_catalog_owned_cleanup.py | add | 日志、通知owner边界 |
| tests/integration/test_catalog_reset.py | add | 完整历史规模/HTTP/保留/反馈 |
| tests/integration/test_catalog_reset_safety.py | add | 失败/幂等/恢复/真实worker |
| tests/integration/test_catalog_reset_mysql.py | add | 真实5.7/FK/触发器/锁/回滚 |
| specs/active/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md | add | 批准范围、细化及验收 |
| docs/architecture/decisions/ADR-20261207-CLEAN-REBUILD.md | add | owner/替代/恢复/非原子风险 |
| specs/evidence/EVD-20261207-CLEAN-REBUILD.md | add | 阶段、失败、检查与未执行项 |
| specs/README.md | modify | 本任务批准及阶段 |
| specs/STATUS.md | modify | 状态与分类数量 |
| docs/quality/issues/ISS-20261207-CATALOG-RESET-CONCURRENCY.md | add | 根因修复可追溯 |
| docs/quality/regressions/REG-20261207-CATALOG-RESET.md | add | 隔离重放及归档限制 |
| docs/quality/issues/README.md | modify | 检索入口 |
| docs/quality/regressions/README.md | modify | 检索入口 |

前12项路径前缀为`apps/api/src/push_kids/`；所有完整路径/哈希在固定snapshot。旧刷新入口保留其历史保留功能，无需删除；本次为closed维护扩展，无新公开API/Schema/UI。

## Spec alignment / safety

限定Family→Child→作业/提交/媒体锁，FK可达不当授权，跨家庭/孩子引用拒绝，nullable补集不漏审。各域purge清365/120/270/449等完整合成历史、媒体和恢复日志；3新记录/126知识/126关联/126零进度Review、HTTP52/19/55、history3、normal126/superseded0本地通过。

42普通日×3项与7回顾日由固定SHA蓝图和纯政策生成，不改正式事实发生时间；后续反馈确定性且≤30分钟。共享学习媒体与相册upload/original/display/thumbnail全局保护；旧孤票据需长期终态、时间、无租约及双稳定HEAD，不能把expiry当COS撤权。

SQL可回滚、媒体不可回滚的区别明确；失败留冻，pendingverify外部/独立连接通过后第三事务激活材料并解冻。verified重复不purge、不重置后续家长进度。读取/文件/媒体有cap，官方存储批次及并发有界，CLI错误脱敏，0600私有文件，业务回执无旧正文/图片/model payload。

048冻结source中proposal/history/material worker/models/materials/persistence六个关键合同与普通运行代码字节相同；空points proposal与knowledge-bound材料兼容，无需新runtime部署。

## Test evidence

Reviewer亲自执行：snapshot01/02/03及最终doc01哈希匹配；原79测试PASS；最终七文件82 PASS（19.42s、无skip、禁pytest缓存/字节码）；增量8Python Ruff无缓存PASS；node --check PASS；048六合同字节比较相同；三条缺陷独立真实合成复现。

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest \
  tests/unit/test_catalog_release.py tests/integration/test_catalog_import.py \
  tests/integration/test_catalog_planning_reset.py tests/integration/test_catalog_media_cleanup.py \
  tests/integration/test_catalog_owned_cleanup.py tests/integration/test_catalog_reset.py \
  tests/integration/test_catalog_reset_safety.py -q -p no:cacheprovider
```

Reviewer检查EVD中的最终真MySQL5.7.44七PASS、相关85PASS、12模块mypy/ruff/format/DAG证据及测试，但未独立重跑MySQL/mypy/DAG/生产，不冒称亲自执行。缺模块/夹具错误不是行为断言Red，EVD如实区分。

## Documentation and residual risk

Spec/ADR与最终恢复/hold/coverage/pendingverify一致；批准索引一致；EVD未将只读盘点写成已删。Feature001/006/014、Behavior、Architecture、发布当前事实在生产后必须同步，Spec届时DONE迁completed并修引用。当前APPROVED/active合理。

剩余风险：媒体与SQL不原子；沿用用户既有备份、不再备份，真实云对象备份及隔离恢复NOT_RUN；HEAD不等于COS撤权，须提交前后实际复验；长时间pending跨T0可能已有过期due，原事实不自动移日；真实生产与微信/完整题库/缺图材料尚未验证，必须按实际结果记录。前端N/A，无UI/主题变更，真实微信读取仍必验。

**Sign-off：APPROVE，可进入已批准生产维护；0个已确认未解决缺陷。**
