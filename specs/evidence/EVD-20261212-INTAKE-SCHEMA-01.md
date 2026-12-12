# 学习意图、规范身份迁移与教材设置实施证据

- Date: 2026-12-12；base commit `960bb9e2b0c1cc1ca9cf369910f4659749b8294d`。
- Approved scope: CANONICAL-KNOWLEDGE-SPEC-01、AUTO-INTAKE-SPEC-01、LEARNING-IDENTITY-ARCH-01 学习部分；前端 DREV-20261212-CANONICAL-KNOWLEDGE-01，用户“批准这三份设计，按稿实施”。
- Implementer: `/root/schema`，受主会话分配。模型/档位及用量不可见；成本对照 NOT_MEASURED。未派发代理，未提交、推送、部署或修改生产数据库。
- 本记录只覆盖下列切片；自动 intake/知识解析 owner 的完整验收与独立 R3 review 由主会话合并。
- [历史首版 21 文件 SHA-256 快照](intake-schema-20261212/source-sha256.json) 包括新增未跟踪文件；settings index 同时含 6A 会话的已保留改动，不把其差异归为本切片。

## 实际变更与消费合同

0032（父版本 0031）新增知识目录/别名/考点/实际范围/证据/历史映射六表、学习意图/请求/决策槽/分段收据四表、教材偏好及请求收据两表。知识和 intake 表定义分别消费其他实施者的 owner 模型，迁移是冻结的显式 DDL，不在执行时导入可变业务模型。由 database/env 上层注册，未增加 persistence 到业务领域的反向依赖。

KnowledgeItem 增加非空 `identity_key VARCHAR(120)`，存量逐条回填 `legacy:<原id>`，受支持的 ORM 旧写入口沿用同一默认规则；增加 family/child/subject/identity_key 唯一约束。已按 R124-02 修订。停旧写方后，0032 按每批 500 行回填，先查有无遗漏，再将名称和类别的唯一键替换为非唯一查询索引，以规范身份确定唯一性。旧的同名不同义已可分别登记，私有候选按作用域、科目、名称和 ID 建索引。数据库变动见[复评快照](design-intake-20261212/implementation-04.json)。Child 增加教材 revision，KnowledgeItem 增加 observed_scope_revision。MySQL readiness 版本推进到 0032，并检查新增表字段和关键唯一/读取索引。

SQLite Alembic 批量重建知识表时，暂存并恢复引用该表的原触发器；本地旧库启动升级可重复执行。尚无新事实时可以回退 0031；新目录、意图、偏好、收据等任一新表已有数据，或出现正式 cn 身份时拒绝破坏性 downgrade。已有正式事实应关闭入口并回退兼容代码，不降级删除新事实。

教材合同：`CurriculumPreferences.read/snapshot(db,family_id,child_id)` 返回 Pydantic 值快照，不写入或提交；`update(db,RequestContext,child_id,CurriculumPreferenceUpdate,idempotency_key)` 拥有一次提交。GET/PUT `/children/{child_id}/curriculum-preferences`；PUT 必须携带 Idempotency-Key、subject_id、expected_revision，可部分更新 publisher/edition/starting_grade/grade/volume/term。省略保持原值，明确 null 清除。每孩子最多 20 科，数据库有序 LIMIT 21，revision 守护配置快照；同请求重放原响应，变更内容重用键或旧 revision 为 409。viewer 禁写、活动不能配教材、归档只读、删除冻结拒绝；跨家庭或孩子资源不返回。当前 `match_status=unverified`，没有虚构已核验教材目录。

删除：新增知识 owner `purge_canonical_data`，由既有 DataDeletionWorker 在 PlanningService 删除正式知识之前调用；事务锁顺序对齐 Family→Child。单档案只清除其正式知识已引用、没有其他孩子知识/考点/历史映射引用的家庭私有定义。其他孩子存在未终态 intake 时保守保留，调用 LearningService 的 pending 合同；无明确档案归属的家庭定义保留。整户删除清除该家庭全部私有定义、别名和考点，公开目录及其他家庭保留。教材配置/请求通过 child 外键级联。全部与原删除事务一起回滚，未扩展目录重置流程。

设置页每个已加入科目有“教材”按钮，只读角色仍可查看。独立 curriculum.js/WXML/WXSS 消费上述 API，不写本机持久缓存。册次不按月份猜；年级仅从当前档案预填。没有已核验目录时明确填写“其他教材”上下文，不能把设计示例版本冒充真实可核验目录。换版提示只影响新提交，历史读取其输入快照。网络失败保留草稿与重试键；409 保留草稿，查看最新配置后核对再保存。孩子/家庭切换和离开页面使旧响应失效。六主题统一使用现有 tokens，未改共享样式、harness、业务资产或现有日记入口。

## Red / Baseline 与实际自动验证

| 检查 | 实际结果 |
| --- | --- |
| 教材 API 首轮 Red | 3 FAIL，原实现 GET/PUT 返回 404；新增教材合同后通过 |
| 迁移初轮 | 暴露 SQLite 触发器引用旧表及旧数据夹具字段错误；修复后重跑，未记成通过 |
| 新删除端到端 Red | 2 FAIL，原删除链路遗留目标私有/整户私有定义；接 owner 清理后通过 |
| 新前端 Red | 4 FAIL，原页面没有 openCurriculum；实现后通过 |
| `uv run pytest tests/integration/test_canonical_deletion.py tests/integration/test_data_deletion.py tests/integration/test_canonical_knowledge_migration.py tests/integration/test_curriculum_preferences.py -q --tb=short` | PASS 18，6.26 秒；包括既有删除回归、兄弟引用/待处理保护、未归属保留、整户清理、教材级联、事务回滚、空库/旧库升级与回退拒绝、偏好分页上限/部分更新/重放/权限/快照 |
| `node --test tests/frontend/curriculum-preferences.test.js tests/frontend/settings-state.test.js` | PASS 19；新增 4 个状态/幂等/冲突/晚响应用例，加既有设置回归 |
| 本切片 Python Ruff check / format --check | PASS；50 个指定文件已格式化（含已有 children 与 migrations 文件） |
| mypy 指定 curriculum service/models、canonical_cleanup、persistence/models、database、data_management/worker，`--follow-imports=silent` | PASS，6 个源文件；不是全工程 mypy 结论 |
| eslint 指定 settings index/curriculum 与新增前端测试 | PASS |
| `uv run python tools/validate_miniprogram.py` | PASS，20 页，最近一次源码 1,485,326 bytes；并行文件仍可能改变总量，主会话最终重跑 |
| `node tools/check_themes.js` | PASS，六主题资源 141,499 bytes，最近一次源码 1,485,326 bytes；教材模块约 10.5 KB，未增加图片和框架 |
| `uv run python tools/check_architecture.py` | PASS，5 policies、223 modules，runtime/lazy DAG |
| 指定变更 `git diff --check` | PASS |

本切片未运行全工程测试；主会话负责整合后全量、独立评审和主文档合并。日志中的 Starlette/httpx 与 SQLite 日期适配弃用提示未作为失败或隐去。

## 真实 MySQL 5.7 隔离验证

使用本机新建、loopback 暴露、独立随机密码的 MySQL 5.7.44 容器；每例复用仓库 mysql_app fixture 创建和销毁独立随机测试数据库，未读取或改写用户数据库。Apple Silicon 上执行 amd64 镜像。连接 URL 只通过临时权限 0600 的本机元数据文件读取并注入子进程环境，未写入本证据/仓库/聊天。原有容器保持不动，新容器由主会话最终统一关闭。

实际命令为通过安全环境 wrapper 执行 `uv run pytest tests/integration/test_canonical_knowledge_mysql.py -q --tb=short`。

- 首次 3 项通过；补充带旧数据迁移后 4 项通过。
- 扩展自动保存和删除后首轮 7 PASS / 1 FAIL：刚创建任务第一次 process_one 返回 False。MySQL DATETIME 秒精度会使任务在下一秒才达到 available_at；测试改为至多 3 秒调用真实租约轮询，不改生产时间、任务或保存 SQL。
- 首版 8 PASS，43.86 秒：空库 Schema/readiness/非空唯一约束、教材收据重放、并发 revision 仅一方成功、规范键查询命中 `uq_knowledge_canonical_identity` 且 MySQL EXPLAIN `type=const`、0031 带旧数据升到 0032 并完整保留触发器、显式自动意图 guard、实际 worker 自动保存/收据重放/后续发生追加、档案及整户私有目录清理。

这些 MySQL 结果不代替身份 owner 的实际考点大规模读取验证。该 owner 已获得同一隔离服务器的安全读取路径，各自使用独立测试数据库。

## 原生与设备证据

使用 `tools/prepare_theme_native.py /private/tmp/push-kids-curriculum-native-20261212` 创建独立全离线副本，拒绝业务写入。官方 CLI `auto --auto-port 9638`，运行[教材原生脚本](intake-schema-20261212/native-curriculum.js)。生产 WXML/WXSS/主题配置保持原样，页面加载生命周期由合成 fixture 抑制；不是业务 E2E 或真机。

首轮实际 430×932、8 状态×6 主题的 48 组截图及节点位于 [first pass](intake-schema-20261212/native/430/matrix.json)。误传 390 时真实窗口为 430，脚本立即拒绝，不计为 390 通过。首轮自动边界/最小触区检查通过，但人工查看原始与深海夜色截图发现原生 button 默认 184px 宽覆盖弱选择器，关闭按钮过宽、返回设置样式与主按钮相同。已用宿主限定的 button 选择器修复，返回改为现有 ghost 语义，并增加关闭宽度/主按钮宽度断言。首轮结果只作为发现过程，不能代表最终验收。

修正后首次重采未启动 App，自动桥出现 theme 未就绪和等待超时。随后另一实施者确认是并行更新的 intake.wxml 实体表达式导致全 App 原生编译失败；其修复后重新 prepare/auto，430 矩阵已恢复采集，包含新增按钮宽度断言。此失败不计为原生通过。

随后补入真实设置科目行入口，宿主选择器将“教材”按钮约束为 56×44px，防止同类原生默认宽度问题；加入长科目名与真实原生 tap→读取失败→关闭，重新执行完整矩阵。

最终 [430×932 矩阵](intake-schema-20261212/native-r2/430/matrix.json) PASS：六主题×9状态共 54 组原生节点、54 PNG 及逐图 SHA-256，横向边界/最小触区/关闭按钮宽度/主按钮全宽检查 0 失败。六次原生入口操作打开正确科目，离线 API 按 fixture 返回读取错误；每次只发生一次 GET，关闭不增加请求。全部 54 PNG 的 SHA-256 重新计算一致。人工查看入口及修正后的原始与深色截图，入口 56×44px、关闭按钮为圆形、主操作全宽，返回为独立弱操作。[同批源码哈希](intake-schema-20261212/native-r2/430/source-sha256.json) 是该隔离副本的生产源清单，其中 7 个 settings 文件与最终生产源逐一匹配；不能冒充其他领域后续并行变更的快照。

主会话随后授权只读补测390。复核确认交接9638仍为 `/private/tmp/push-kids-curriculum-native-20261212` 的全离线synthetic副本，七份settings源及共享主题/样式与当前生产源匹配，原430全部54张PNG重算SHA一致。CUA在另一明确合成项目上读取AX、获取app及截图连续`timeoutReached`，重置会话后仍超时，未能安全选择实际390档。实际执行 `node specs/evidence/intake-schema-20261212/native-curriculum.js 390 9638` 后，真实原生窗口仍报告430×932，脚本以 `Unexpected native viewport` 拒绝采集，[失败日志](intake-schema-20261212/native390-blocked.log)保留。没有新增390 PNG或把430缩放算作390，也没有修改生产代码或开发工具私有配置。

后续在 9639 的同源离线项目执行 `node specs/evidence/intake-schema-20261212/native-curriculum.js 390 9639`。真实视口 [390×844](intake-schema-20261212/native-r3/390/matrix.json) 的 54 组节点与截图全部通过。与 430 档共 108 组，入口打开、请求失败及取消关闭动作在两档各执行六次。[尺寸、文件与 SHA 核验](design-intake-20261212/native-audit-03.json)。真机、读屏、键盘、大字及完整业务 E2E 未验。

## 当前状态与恢复条件

主会话已用官方 CLI 逐个关闭本任务的三个离线项目。本地实施，未部署或上传。相关 Spec 保留 VERIFYING / active。0032 同名异义、原库保留、触发器、回退与最新 head 的实测结果以及独立评审见[联调记录](EVD-20261212-INTAKE-01.md)。真实教材目录和 MCP 来源覆盖、真机与内容验收待执行。
