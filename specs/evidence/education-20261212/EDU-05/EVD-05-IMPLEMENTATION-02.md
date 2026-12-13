---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: recorded
owner: EDU-05
---

# EDU-05 本地错题流程与受控联测 02

- Evidence ID: EVD-20261212-EDU-05-IMPLEMENTATION-02
- Requirement / acceptance: [EDU-05-SPEC-02](../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md) §3、§9、TP-01..08，R3。按 [EXEC](../../../education/EDU-SESSION-EXECUTION-20261212.md) 中已批 02 合同、03 C01 及机械拆分、清理分工执行。
- spec_revision: EDU-05-SPEC-02 / EDU-MP-ARCH-01 / EDU-CONTRACTS-02 + 03 C01 / EDU-CORE-TEST-01。保留 [原批准件](EDU-05-SPEC-02-approved.txt) 和 [旧基线](EVD-05-BASELINE-01.md)。
- subject_revision: `codex/feat-001-kebiao-mcp`，基线 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [05 末版 17 路径](IMPLEMENTATION-02.sha256)。清单 SHA-256 `a2ddd8c6e50bf4cd301a1e8e5b7cbf00b64724f31beabb4eaf98bc81a393715b`。末版测试开始与结束逐字节摘要一致。工作区并行修改，未固定其他领域整仓版本。
- 方法/命令见下。result: passed，仅指末版定向自动化。整体验收 PARTIAL，R3 实现独立评审 NOT_RUN。未交付，Spec 保留 active。
- 运行时间 2026-12-12 上海晚间，末版回归在 23:14 左右。uv 0.9.18，Python 3.12.11，pytest 8.4.2，ruff 0.16.5，mypy 1.20.2。内存 SQLite、临时媒体目录、合成图头与注入快照、脚本化核对，未使用真实图片、模型、生产数据、付费或发布。会话按登记 gpt-6.3-astra / high，速度与 token 明细无可核数据，未派子代理，收益 NOT_MEASURED。

## Scope and output

末版代码共 13 个 Python 产品文件和一个测试文件。相对基线新增 `mistakes/education_{models,intake,checks,queries}.py`、`tests/integration/test_education_mistakes.py`。改动 `mistakes/{models,intake,assisted,service,queries,sources,router}.py` 及 `agent_processing/mistake_{extraction,jobs}.py`。Spec 和当前证据目录也未跟踪，完整交接清单另列。没有改 00 的 DTO、01 的材料表或 10 的迁移、全局装配及前端。末版联测后核对的公开依赖摘要如下，其他 owner 后续修改需协调会话按最新版联验。

| 依赖 | SHA-256 |
|---|---|
| material_analysis/execution.py | 5f3ab376cdfcc6f974e1ef26acc3ba69d69653b32c5bc001597a0c38e45e6f6b |
| material_analysis/service.py | 5139275ac750ac84c0a2edd5fa90307aa8b4e2fa256cfec2d63163eeac5ed86f |
| mistakes/education_contracts.py | 48e4d63942d6f5820d6b5a8faf19b3cf9585353ad4e0b0188ea2cb645a3c99d2 |
| persistence/education_operations.py | b0dd6ff1181883d3bf3ae16f872ab269c53170bd03e37a77dc26a3271a6bf8de |

实际末版命令。工作目录为仓库根，以下 files 和 prod 分别对应执行时展开的实参。

```bash
files="apps/api/src/push_kids/mistakes/models.py apps/api/src/push_kids/mistakes/education_models.py apps/api/src/push_kids/mistakes/education_intake.py apps/api/src/push_kids/mistakes/education_checks.py apps/api/src/push_kids/mistakes/education_queries.py apps/api/src/push_kids/mistakes/intake.py apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/queries.py apps/api/src/push_kids/mistakes/assisted.py apps/api/src/push_kids/mistakes/router.py apps/api/src/push_kids/mistakes/sources.py apps/api/src/push_kids/agent_processing/mistake_extraction.py apps/api/src/push_kids/agent_processing/mistake_jobs.py tests/integration/test_education_mistakes.py"
prod="apps/api/src/push_kids/mistakes/models.py apps/api/src/push_kids/mistakes/education_models.py apps/api/src/push_kids/mistakes/education_intake.py apps/api/src/push_kids/mistakes/education_checks.py apps/api/src/push_kids/mistakes/education_queries.py apps/api/src/push_kids/mistakes/intake.py apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/queries.py apps/api/src/push_kids/mistakes/assisted.py apps/api/src/push_kids/mistakes/router.py apps/api/src/push_kids/mistakes/sources.py apps/api/src/push_kids/agent_processing/mistake_extraction.py apps/api/src/push_kids/agent_processing/mistake_jobs.py"
uv run --frozen pytest tests/integration/test_education_mistakes.py tests/unit/test_assisted_mistake_check.py tests/integration/test_mistake_review.py tests/unit/test_mistake_policy.py tests/integration/test_mistake_assisted.py tests/integration/test_assisted_worker.py tests/integration/test_mistake_notebook.py -q --tb=short
uv run --frozen ruff check $files
uv run --frozen ruff format --check $files
uv run --frozen mypy $prod --follow-imports=silent
uv run --frozen python tools/check_architecture.py
git diff --check -- $files specs/active/EDU-05-MULTI-SUBJECT-MISTAKES.md
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-03.sha256
shasum -a 256 -c specs/evidence/education-20261212/EDU-05/IMPLEMENTATION-02.sha256
```

- 末版 pytest 退出 0，82 passed（新增 28、旧 54），20.19 s，1 条 Starlette TestClient 的 httpx 弃用提示。Ruff 退出 0，14 个文件格式一致。定向 mypy 退出 0，13 个产品文件。架构检查退出 0，5 policies、297 modules，包含运行时及延迟依赖。git diff --check 退出 0，只覆盖跟踪差异，未跟踪内容由清单与 Ruff 覆盖。冻结时 FROZEN-02 校验 6/6，增量 DRAFT-03 校验 4/4，FROZEN-03 校验 7/7。
- 路由采用 10 的 enabled 与受限 Operations 注入。测试在独立 FastAPI 挂载验证读取及拒绝，写入多数直达真实服务。10 的全局 gate 当前只允许显式开启的取消写，未接可信媒体和执行器时，05 创建与识别入口拒绝新建任务。测试不能证明已上线或可在真机执行。

## Coding slice 与阶段记录

基础命令 `P=uv run --frozen pytest tests/integration/test_education_mistakes.py -q --tb=short`。下表 P 后为实际附加参数。早期迭代未逐次保留全量文件字节，按用例、观察、阶段绑定，不把它们计入末版通过。新增接口尚不存在时产生的 AttributeError、ImportError 仅记录为接口缺口。

| 阶段 | 命令与首次实际结果 | 修正及重验 |
|---|---|---|
| Red 兼容 | P 去掉 --tb=short，退出 1，原 subject_id 非空断言失败。P -k 0035 退出 1，旧表 INSERT 独立复现新列不存在 | 可空科目、延迟加载、旧 INSERT 不取默认列，首项 1 passed，0035 进入后续回归 |
| Red 重号及授权 | P 退出 1，原候选按题号折叠、指定和批注进入独立核验、关闭开关及错题来源守卫共 5 处失败。另有 04 重复知识或发生索引导致建库 ERROR，和行为 Red 分开 | 以题键校验并隔离临时核验别名。先 5 passed / 1 ERROR，再 6 passed / 1 ERROR。04 修复后全组可运行 |
| Red 观察 | P 退出 1，7 passed / 3 failed，模糊原答、答案对过程错和家长指定。第一次修正后 9 passed / 1 failed，空串与旧空值混用 | 原字段保留区分，仅旧抄读适配做空值对齐。P 退出 0，10 passed |
| 功能增量 | P -k test_start，-k recognition，-k persist，-k 'withdraw or counts_decide' 均先因未有用例入口退出 1 | 实际 01 + 10 联测依次 1、1、1 项通过，P 15 passed。-k 'readback or cancel_only' 2 passed |
| Red 过程 | P -k 'process_verdict or inherited' 退出 1，无过程却给过程判错仍保存，第 2 项尚无继承函数 | 限制同题可见过程、已核前小问与同父同科，P 20 passed，旧+新 74 passed |
| Red 局部失败 | P -k disabled_during 退出 1，停用一科导致整批 NotFound。P -k persist 退出 1，重放相同未决数据导致决定版本由 1 升到 2 | 锁内批查当前科目，单题降级未配置，完全相同的未决不重写。P -k 'persist or disabled_during' 退出 0，2 passed |
| 机械拆分 | [SPLIT-02.json](SPLIT-02.json) 固定原位与拆后路径和摘要，原 intake/queries 中相应主体移除，31 个定义迁移，原入口具名导出 | 上述整组 pytest 命令在当时均 77 passed，41.16 s / 32.39 s，DAG 分别 293 / 296 模块，退出 0。48/48 顶层函数与类 AST 完全一致。此后新增清理、重试守卫和测试通过独立末版再验 |
| 清理 | P -k purge_education 退出 0，1 passed | 新增事务参与者，只作用于已冻结的 05 三张表。错域、未冻结、0035 关闭、同域两次调用、单孩/整户回滚、旧作答及媒体引用保留有断言 |
| Red 领取后重试 | P -k 'retry_rechecks or legacy_null or current_observation' 退出 1，1 failed / 2 passed。education_checks.py:244 抛 StaleRevision。主会话反馈 00 联合回归同一项 261 passed / 1 failed，此处未运行 00 全集 | 详见下文。相同 3 项严格守卫重验退出 0，3 passed。旧 null 未转空白，I03 非 saved 的 3 种正式引用都被 Observation 与 summary 拒绝 |
| 静态 | 首次定向 mypy 23 个错误，主要为 ORM 插件与字典类型，随后 6、5、1 个，Ruff 初始有排序、行长及嵌套条件失败 | ORM 改用项目 declarative_mixin + Column 及显式可空性，改正类型和导入，末版重验见上。没有放宽门槛 |

重试首败对应 [拆后原检查逻辑](SPLIT-02.json) `8c6ee6fc…`。新增测试先将 job 置 running、sub 置 analyzing，但未让已定位的 edu_inputs 从 queued 转 processing。01 跳过已成功的 locate，不会自行触发这个切换。曾本地尝试允许有重试子集的 queued 结果，3 项通过，此中间版本已舍弃。最终由材料 owner 的 `service.resume_analysis` 在已领取事务内重核原题、媒体、输入、预算与租约，转 processing，再提交后执行核对。测试先断言 queued 仍被拒绝，最后只重核 q6，不重做 locate，不放松 writeback。末版检查文件 `91f3d80e…`，测试 `3b24d886…`。00 的 [联合测试输入清单](../EDU-00/consumers-262-r2.sha256) 由 00 另行保留，不充当本轮实现通过证据。

## 验收边界与接线

| TP | 实测范围 | 仍缺 |
|---|---|---|
| 01、02 | 跨页重号、同批语数英、停用一科、未知/空白、正确题排除、教师标记与冲突、8−6=2 与 8+8=16 分角色按作答读取 | 六题是合成角色夹具，不能据此断言实际题干、OCR 或整卷正确率 |
| 03 | 同题来源、连续引文、过程缺失不归因、答案对过程错转待核、同父同科前小问的继承约束 | 跨分片继承与复杂题型尚未用真实金标验证，现有错误类别保守为 unknown |
| 04 | 未主动、开关关闭、普通学习、只读、错孩子、错租约与旧 worker 拒绝，0035 隔离兼容 | MySQL 锁、真实并发和跨进程授权撤销由 10 联测 |
| 05 | 四桶计数、分页、同页重放、同日同解码摘要去重及家长显式另记、服务失败只重试未决、四版本取消和重放、编辑换版保留旧作答 | 解码摘要来自合成注入，未实际解码。真实超额、崩溃、过期清理与同图变体需 10 执行 |
| 06 | 标记/清除订正、按次撤回、共享页保留、3B 投影、旧 54 项回归，保护 learning_records、review_items、review_feedback 和队列表计数。页长 1/50 的 SQL 数相同且 ≤8，六题页低于 65500 字节 | 大库 explain、全量历史逐行摘要、真实双库清理与回滚演练未执行 |
| 07、08 | [逐题矩阵](MATRIX-01.md) 和合成回归 | NOT_RUN。真实 66 图、P-02、H-01、B 组、三次评测与独立金标待 10 及人工裁决。历史聊天中“3 道”不是事实依据 |

- 05 提供 `mistakes.router.build_router` 的 13 个具名操作，`mistakes.intake` 保留 start_education、recognize_education、publish_checks、decide_education、retry_mistake、invalidate、cancel_pending。01 唯一取消事务校验四版本，05 不提交回调、不重复推进。01 freeze_input / queue_retry / advance_decision 各自持有一次 C01，finish_analysis 单独在受控完成事务执行。04 持有重试 transport。10 必须按需注入可信 snapshots、预算执行器和 enqueue，未就绪保持关闭。
- `mistakes.sources.retained` 返回同批 SubmissionMedia.id，含在用冻结页，跨题和撤回后不由旧 worker 回收。10 处理取消媒体回收隔离及全档案/全户授权清理，按顺序先调 `purge_education`，原 `purge_data` 保留旧职责。静态回滚为关新写并保留收据，未授权真实删除或迁库。
- 归类复用原 classify 及现有知识引用，未接真实 02/03 新内容，content_ids 为空。区域选择目前只接收严格同图同变换同框的已核题位，不能匹配时拒绝写入。无额外学习、反馈或排期入口，09 未实施。适用的人工/真实环境项保持 NOT_RUN。
- 文档冲突已核。FEAT-017 的手动及主动 assisted 例外、BHV-048 和原有 3B 继续适用。架构原“result_json / 没有新增表”须限定旧版，增加 05 的三张表、公共 01 版本和 10 挂载门禁。FEAT-001、016 仅补输入/媒体兼容边界，UI05 的本地页面与 DREV 保持原状。Feature、Behavior、Architecture、UI 和 release 正文由 10 统一合并，05 仅更新本 Spec 与 EVD，未写共享文档。没有部署、上传、提审或正式发布。
- 后续由主会话按完整快照安排新上下文 critical_reviewer。未提交、未推送。未运行全仓 pytest、全仓静态、完整 MySQL/云链和小程序构建/原生验收，局部联测不替代上述门禁。
