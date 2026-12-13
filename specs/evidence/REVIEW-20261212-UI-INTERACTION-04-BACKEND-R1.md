# UI04 后端独立评审 — Round 1

- Reviewer: 独立只读reviewer；2026-12-12。本文由主会话据reviewer完整回传整理，保留其结论、发现与验证边界。
- Policy: REVIEW-20261028-01；Spec: UI-INTERACTION-SPEC-04 / UI-INTERACTION-ARCH-02，用户“落地”批准。
- Target: [snapshot01](ui-interaction-04-backend-snapshot01.json)，SHA-256 `4259fdf9a413bf5de4c69f2467f06aa346acc7ad2cd4205ef1e040b26efc5d2f`，baseline `25412ff2605562e52ea65b0aff6e299669c12f8b`。Reviewer实际核验全部21路径与清单hash一致。
- Scope: 仅本地后端完整切片及对应当前文档，不含前端、设计资产、其他教育Spec、云发布或真实MySQL。

## 1. Verdict

**APPROVE_WITH_MINOR：BLOCKER 0 / MAJOR 0 / MINOR 1，代码确认缺陷0。** 后端本地行为信心high；MySQL5.7、云端及完整前端不在通过范围。不授予提交、合并或发布权限。

## 2. Scope and per-file audit

每行均为necessary/correct；未发现questionable、unnecessary、misplaced或可安全删除的新增代码。所有路径与hash详见快照。

| 文件 | 类型 | 必要性与落点依据 |
|---|---|---|
| apps/api/src/push_kids/agent_processing/curriculum_options.py | add | 固定公开目录边界、校验、传输及cache |
| apps/api/src/push_kids/children/curriculum_options.py | add | 授权科目/年级范围与有效教材解释 |
| apps/api/src/push_kids/children/term_policy.py | add | 唯一纯日期政策 |
| apps/api/src/push_kids/children/curriculum_preferences.py | modify | additive输出、凭据、事务与重验，旧PUT必要兼容 |
| apps/api/src/push_kids/children/router.py | modify | 仅传输及委派 |
| apps/api/src/push_kids/bootstrap/app.py | modify | 应用实例目录装配，无全局定位器 |
| apps/api/src/push_kids/platform/context.py | modify | 身份owner复用两消费者核验，非重复角色规则 |
| apps/api/src/push_kids/learning/intake.py | modify | 新批发生日冻结，旧快照不重建 |
| tests/unit/test_term_policy.py | add | 日期、假期与分册独立期望 |
| tests/unit/test_kebiao_catalog_options.py | add | 不可信源、预算、cache、并发 |
| tests/integration/test_curriculum_options.py | add | 真实API/DB、权限、幂等与规模 |
| tests/integration/test_curriculum_preferences.py | modify | 旧合同与additive投影 |
| tests/integration/test_textbook_intake.py | modify | 新旧上下文、学期与显式覆盖 |
| docs/domain/features/FEAT-001-push-kids-mvp.md | modify | 新批冻结事实 |
| docs/domain/features/FEAT-005-multi-child-profiles.md | modify | 目录/偏好/旧客户端事实分开 |
| docs/domain/BEHAVIOR-CATALOG.md | modify | 实际行为与本地范围 |
| docs/architecture/ARCHITECTURE.md | modify | owner、依赖、I/O及cache |
| docs/design/frontend/ui/UI-001-parent-miniapp.md | modify | 后端已实现，客户端仍旧UI |
| specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md | add | 任务权威；含UI04-BE-R1-01 |
| specs/evidence/EVD-20261212-UI-INTERACTION-04.md | add | 全任务阶段与证据索引 |
| specs/evidence/EVD-20261212-UI-INTERACTION-04-BACKEND.md | add | 切片验证、历史失败与限制 |

## 3. Contract and documentation alignment

固定公开host/参数、无儿童材料外发；完整目录/条数/字节预算；nullable出版/起点元数据；128/TTL600 cache及同键成功/失败singleflight；无网络写入的偏好GET；纯上海学期、可靠分册；单科凭据与旧PUT兼容；503/409失败零写；I/O外事务、回来重验身份；收据优先；发生日新批冻结与旧显式覆盖；20项/固定4 SELECT/SQLite实际计划均PASS于本地合同。原worker/章节消费者已检查。

Feature001/005、BHV、Architecture、UI001均aligned于snapshot01；FEAT013、原教材Spec/ADR、Test strategy及deploy README的diff外相关合同已核对。主Spec存在批准状态矛盾；EVD的历史FAIL/RUNNING必须保留其版本，新增结果可准确追加。前端未实施和DREV未批准不得标成整体通过。

## 4. Finding

**UI04-BE-R1-01 / MINOR / introduced / non-block**：主Spec §1仍称实施授权、日期政策尚缺/尚未获批，§7.1为PROPOSED，§8及trade-offs仍待批准，与批准块和§17相反。影响批准追溯与恢复条件，不造成已测后端运行错误。Owner主会话接受修正，需snapshot02文档增量复核；本轮尚未标fixed。[ISS](../../docs/quality/issues/ISS-20261212-UI-APPROVAL-DOCUMENT-STATE.md)。

## 5. Redundancy and deletion

未发现无消费者抽象、重复政策、页面复制规则、顺手整理或应清退生产flag。原PUT/旧显式覆盖/旧快照为获批兼容。目录不借章节搜索伪造版本，也不新增模型工具或错题教材消费者。

## 6. Correctness and risks

本地API、权限/租户、状态、SQLite事务/并发/幂等、兼容、失败、隐私日志与资源预算有真实反例和结果断言；真实MySQL5.7未验证，未来后端发布前须补。无DDL/迁移、后台新增业务或生产更改。平台、设备与完整产品验收未覆盖。

## 7. Test validity

日期独立固定期望；adapter观察真实MockTransport请求；singleflight用Event/Barrier/Future协同；权限撤回在外呼回调与另一Session复现并断言零写；学习/章节验证DB快照及出站实参；规模使用5000外家庭+20当前条。Reviewer未重建旧树重放Red，引用实现者37项Baseline/2项行为Red，不冒称本人执行。

## 8. Architecture

DAG、owner、单一政策/事实源、身份helper共享必要性、router职责、事务及最小设计均通过。无新表、框架、通用上传或全局状态库；不批准未来边界变化。

## 9. Actual reviewer checks

| 检查 | 实际结果 |
|---|---|
| snapshot01及21内容hash | PASS |
| term/catalog/options/preferences/grade/intake/family-onboarding/cloud-runtime定向 | 117PASS，1既有warning，5.82s |
| edit_drafts、textbook_chapter_worker、textbook_definitions、textbook_chapter、intake_guards、canonical_knowledge_intake | 139PASS，1既有warning，20.92s |
| check_architecture.py | PASS，5 policies /255 modules |
| 13个后端路径ruff --no-cache | PASS |
| mypy --cache-dir=/dev/null apps/api/src | PASS，255文件，仅既有untyped note |
| git diff --check | PASS |
| MySQL配置存在性 | ABSENT，未输出URL，NOT_RUN |

测试使用`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider`，未安装依赖或写仓库产物。未重新执行完整suite、全库format、公开实网sample、原生或发布检查；实现者结果按其版本限制理解。

## 10. Follow-up

第2轮仅复核UI04-BE-R1-01及文档增量/新hash，代码未变无需重跑。Spec保持IMPLEMENTING/active，真实MySQL和前端等缺项独立保留。全需求无匹配云交付，不设DONE。
