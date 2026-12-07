# OPS-20261207 — 删除旺仔旧学习存量、重建126项目录及分批复习计划

- Status: DONE
- Delivery / acceptance: 生产维护已verified并解冻；目录/清理/日期/微信读取PASS，完整题库与缺图内容PARTIAL，真机及实际隔离恢复NOT_RUN。
- Risk: R3（生产永久删除、跨领域清理及私有学习媒体删除）。
- Spec revision: `SPEC-20261207-CLEAN-REBUILD-02`
- Architecture revision: [ARCH-20261207-CLEAN-REBUILD-02](../../docs/architecture/decisions/ADR-20261207-CLEAN-REBUILD.md)
- Revision history: 01仅为未获批清理草案；用户随后要求“在这个表的基础上上重新设计复习计划”，02合并新首检计划。不得按旧01提前执行删除或追认本修订已批准。
- Template: [FEATURE-SPEC](../_templates/FEATURE-SPEC.md)，按一次性生产维护任务填写适用视图。
- Created / Last updated: 2026-12-07 / 2026-12-07
- Owner / Implementer / Verifier / Feature merge owner: 主会话。
- Reviewer: 固定任务快照后的新上下文只读critical_reviewer；实现前设计必要时补独立核对。
- User scope confirmation: 当前聊天先要求“不保留历史、删除存量”，随后明确选择“只保留获批的126项（语文52、数学19、英语55），删除其余旧条目及旧学习、复习历史，复习进度从零开始”，并选择“旧学习提交、照片和原始资料也一起删除”。
- User confirmation of this revision: 2026-12-07，产品负责人在本聊天明确回复“执行02，删除旧存量，只保留126项，按新复习计划重建。”批准`SPEC-20261207-CLEAN-REBUILD-02`及关联`ARCH-20261207-CLEAN-REBUILD-02`，包括既定旧学习媒体删除和确定性首检安排；沿用已有备份指令。
- Affected Features: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) `FEAT-STATE-20261207-CATALOG-02`、[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) `FEAT-014-CURRENT-20261207-CATALOG-02`、[FEAT-006](../../docs/domain/features/FEAT-006-data-cleanup-and-family-reset.md) `FEAT-STATE-20261207-DATA-CLEANUP-CATALOG-02`。
- Related behaviors: 正式学习/历史查询、复习反馈/计划、报表及学习媒体清理；原三科刷新BHV-005/006/032/034。
- Target delivery: 生产0031的限定维护操作。若需要运行时源码更新，遵循后端发布手册交付匹配版本；不提前认定旧048覆盖新增运行时代码。
- Frontend impact / Frontend engineering impact: no / no。只改变获批业务数据，复用既有报表、历史与库存页面；不修改UI、交互、客户端代码、工具链或主题。UI/Design/FEC及新视口设计为N/A；真实微信读取验收仍必需。

## 1. 问题与当前证据

12:50执行的[原三科Spec](../completed/OPS-20261206-THREE-SUBJECT-CATALOG-REFRESH.md)按当时批准保留历史。现在用户改变目标，要求物理清理旧学习存量并从新目录重新开始。本Spec只取代该孩子后续数据保留决定，不改写此前执行事实或追认其历史不曾存在。

2026-12-07本聊天生产只读聚合：知识365、Review365、LearningRecord120、Occurrence270、Feedback449、计划头80、计划项748、学习提交131。当前有效语文59/数学20/英语55；历史已替代231。真实微信`report?days=100`为语文142/英语67/数学61，确为Occurrence统计；当前库存接口则为59/55/20，均200。执行前必须重新固定数量、版本、媒体清单和摘要，漂移拒绝，不能仅凭本段旧计数强删。

代码权威：`reporting/service.py`按Occurrence聚合；`learning/history.py`读取正式记录及提交；`planning/deletion.py`单条删除会自行commit且保留原提交/媒体，不适合直接循环承担本次全量事务；`PlanningService.purge_data`、`LearningService.purge_data`、`review_worksheets.service.purge_data`及`media/cleanup.py`已有各域清理能力。现有孩子/家庭删除worker会删除档案，不能直接发起该删除请求。

## 2. 确定范围和验收结果

| 对象 | 目标 |
|---|---|
| 固定作用域 | 原manifest已核验的同一家庭、旺仔档案、数学/语文/英语；同时清理该档案旧学习提交的依赖。不得按孩子称呼作删除条件 |
| 新目录 | 仅原批准表一/表二126项：语文52、数学19、英语55；名称、已确认范围和考点使用原manifest，不重新让模型推断 |
| 旧知识与进度 | 删除全部旧365个知识及旧Review身份，包含231已替代和8待核保留；126目标重建新身份，不沿用31个旧身份的次数、阶段或日期 |
| 旧学习与反馈 | 删除旧120正式学习、270出现关联、449反馈、历史链接、反馈幂等请求/完成回执及相应引用；实际数量按冻结清单核对 |
| 旧提交与学习媒体 | 删除旧学习提交（当前131，包括原始输入/草稿/分析依赖）、对应学习照片/原件及上传分配路径；只按精确媒体归属清理，不删共享或其他业务对象 |
| 旧排期与题单 | 删除旧学习复习计划及项、旧预约/调整、题单/选题记录；若计划头混有不在学习范围的事项，必须保留这些事项并重算，不能扩大删除 |
| 原题库与缓存 | 删除旧学习题库、备题任务和知识/提交相关历史缓存、恢复日志；重建126项后按现有备题合同重新排队，旧worker不可迟到复活旧数据 |
| 新正式学习 | 建立3份“家长确认目录重建”的新学习提交及正式记录（每科1份），126条Occurrence（每条新知识恰好1条） |
| 日期 | 新提交/记录/Occurrence的occurred_at与created_at记录本次家长确认重建的时间；明确是重建登记，不声称是原始学习日期，不伪造过去事件 |
| 新复习 | 126份Review次数/阶段为0、无last_reviewed、无反馈；本修订确定性分批首检政策初始化建议日，后续沿用curve_heat_v1，不制造过去待办、不把126项全塞入同一天 |
| 报表 | 写后`report?days=100`为语文52/数学19/英语55，合计126；这是126条新目录登记关联，不虚构126次原始学习或复习 |
| 库存与历史 | normal126、superseded0；旧学习/复习历史及旧提交不存在，新历史仅3份清楚标注的目录重建记录；旧图片不可再访问 |
| 保持 | 孩子档案/年级、家庭成员权限、科目配置、其他孩子和家庭、课外活动、每日任务、日历/旅行、成长相册和相册图片保持；通知disabled和平台发布阶段保持 |

此前用户确认已备份且“不用备份了”，本任务沿用该指令，不再次创建备份。现有备份详情/真实隔离恢复仍NOT_RUN；数据库备份是否覆盖旧云对象未核验，不承诺本次永久删除可一键撤销。不得在业务库新增完整旧内容恢复日志与“删除历史”的目标相抵触；外部原备份和此前私有证据不自动销毁。

### 2.1 新复习计划：30分钟、分批首检、动态返场

生产只读确认旺仔为小学一年级、`daily_budget_minutes=30`。本稿沿用此预算，不修改档案的年级或每日时长。完整126项A/B编号、逐日首检建议见本聊天私有产物`旺仔-126项新复习计划-设计稿02.md`及`review-plan-blueprint02.private.json`；孩子详细内容不复制进仓库。

- 普通日约15分钟首检（目标3项）＋15分钟到期返场；每项时间包含家长核对/反馈。每7天的第7天不释放新首检项，用于集中回顾；没到期项时可提前结束。
- 首检释放蓝图为7周×6天×3项＝126项。第1—6周每周语文7/英语8/数学3，第7周语文10/英语7/数学1，合计52/55/19，无重复或漏项。数学在返场时段继续复习，不人为增加新知识凑配额。
- 顺序按原已学内容的基础辨认/规则→运用→综合组织。宽泛词表、方法或篇目每次只检查明确子范围，首检不等于检查完全部范围，也不等于掌握。由家长给反馈，AI不评分。
- 起点T0为本修订获批后家长指定的启动日；未指定时取实际重建确认日的次日，上海时区。纯函数将固定表中第w周第d天映射为`T0 + 7*(w-1) + (d-1)`；不得由模型自由填写具体due_date。
- 新Review的首次due_date按固定释放表初始化，真实occurred_at/created_at仍为重建登记时间，不伪造分批“学习发生日期”。纯政策入口`catalog-reset-first-pass-v1`只用于此次已批准目录初始化，不改普通学习的initial_review_state。
- 后续日期沿用现有`curve_heat_v1`，基准1/3/7/14/30/60/90天及热度/实际间隔调整；跳过不增加完成次数，部分完成/需巩固保守调整。首次/返场选择继续复用`daily-plan-fair-v2`，不承诺每天恰好3＋3或某条一定在建议日入选。
- 不引入新的全局“巩固优先”算法。家长可通过既有安排入口干预，默认选择仍执行现有科目覆盖、等待公平和首次/返场平衡。问题较多时先减少或暂停首检；不凭模型自动判定掌握或编造反馈。
- 本自动计划遵守30分钟预算；家长额外手动预约保持现有合同（可显示超预算），不偷偷丢掉预约。未执行、缺图或需巩固时实际首检可晚于蓝图，7周是容量目标，不是硬完成期限。
- 普通日返场约126个位置，加7个回顾日约42个位置，合计约168；不足以承诺126项的所有后续轮次在7周结束。蓝图首检全部覆盖后，继续按家长真实反馈滚动安排。
- 删除旧学习图片后，看图说话、图形、线段、火柴题等必须补足新完整题图，或只检查可独立作答的文字子范围。所需材料未齐则候补顺延，不能保留旧图引用或猜图。

静态生成器仅检查本设计的126项覆盖、唯一编号、各科数量、42个首检日及7个回顾日，无数据库连接或写入。它不证明尚未实施的运行时日期、预算、反馈和媒体可用性校验通过。

## 3. 推荐架构、替代方案与代价

推荐由`data_management`拥有一次性限定目录重建用例，CLI仅加载私有固定清单、校验摘要、调服务及输出脱敏回执；各域服务清自己的数据，重建由学习确认/知识/规划现有规则承担。复用各域purge能力，补齐事务内专用合同，不把业务SQL堆在CLI，不把含commit的单条删除循环当原子批次。

替代一：只改报表过滤，旧数据仍在库且进度不归零，不符合用户决定。替代二：删除孩子再建档，牵连活动、相册和权限等，扩大范围。替代三：单条删除循环，原提交和媒体仍保留且中途失败会部分提交。推荐方案改动较多，但给出完整依赖顺序、失败终态和精确租户边界。

### 调用/链接图

```mermaid
flowchart LR
  CLI[限定维护CLI] --> O[data_management目录重建服务]
  O --> C[children作用域及维护冻结]
  O --> M[media既有清理合同]
  O --> W[review_worksheets清理合同]
  O --> P[planning清理与确定性初始化]
  O --> L[learning清理与家长确认目录导入]
  L --> K[knowledge已确认内容与备题合同]
  O --> N[相关通知及上下文失效合同]
  O --> V[只读逐项对账]
```

### 架构/信任边界

```mermaid
flowchart TB
  subgraph Local[本地受控维护入口]
    Manifest[固定126项清单及摘要] --> Service[一次性用例编排]
  end
  Service --> DB[(MySQL0031: 作用域锁及业务事务)]
  Service --> Media[私有学习媒体存储: 精确归属删除]
  WX[既有微信授权入口] --> API[既有库存/报表/历史API]
  API --> DB
```

依赖保持有向无环；编排只依赖域服务，域不反向依赖data_management。新扩展点closed：只服务本次固定126项目录，无通用任意SQL/任意孩子删除接口。Schema/API变更暂不需要；若实际需新增持久化状态或公开接口，先修订Spec再批准。学习媒体删除复用官方SDK/既有store，不绕过站点访问策略。

### 顺序与失败语义

```mermaid
sequenceDiagram
  participant U as 管理员
  participant O as 维护编排
  participant D as MySQL
  participant M as 私有媒体
  U->>O: 批准本修订及固定清单
  O->>D: 校验家庭/孩子/版本/租约并冻结目标写入
  O->>M: 精确清单分批删除旧学习对象
  M-->>O: 每批回执或错误
  O->>D: 单事务清旧依赖并重建3记录/126知识/126Review
  O->>D: 事务内逐项对账、通过才提交pending_verify，保持冻结
  O->>M: 提交后独立HEAD及精确前缀复列
  O->>D: 独立连接核验新事实与保护摘要
  O->>D: 第三事务标verified并解除冻结
  O->>D: 幂等重跑仅复核，不重置新反馈
  O-->>U: 微信报表/库存/历史验证及实际缺项
```

```mermaid
stateDiagram-v2
  [*] --> prepared
  prepared --> frozen: 批准且基线匹配
  frozen --> media_clearing
  media_clearing --> db_rebuilding: 全部清理回执通过
  media_clearing --> failed_frozen: 删除失败
  db_rebuilding --> failed_frozen: SQL或断言失败且业务事务回滚
  failed_frozen --> media_clearing: 未提交批次固定清单安全重试
  db_rebuilding --> pending_verify: 提交且保持冻结
  pending_verify --> failed_frozen: 独立复验失败
  failed_frozen --> pending_verify: 已提交批次只重试复验
  pending_verify --> verified: 独立复验通过后第三事务解冻
```

媒体和SQL无法组成一个事务。媒体删后SQL失败不能自动回滚媒体；必须如实报告failed_frozen，不解冻假成功；恢复取决于已有真实备份。维护状态复用现有档案写入冻结机制，不能派发会删除整个孩子的DeletionRequest。使用家庭→孩子→作业/提交的现有锁顺序，等待或拒绝活动反馈、分析、备题及题单租约；无法确认迟到写隔离时停止执行。只存不含孩子内容的有界进度/摘要，执行脚本和回执须留档，禁止仅用未保存内联断言作为唯一证据。

实现细化仍属02已批准范围：先保存固定私有清单并在savepoint完整演练SQL后回滚，冻结单独提交；第二事务按Family→Child→旧Jobs→全部旧Submissions→媒体行持锁，覆盖精确重核、SDK删除/HEAD、各域purge/rebuild/逐项断言至提交。提交时仍冻结，复用HistoricalReviewBatch只存kind/digest/新IDs/阶段及时间的无旧内容回执（pending_verify），外部对象及独立连接复验通过后第三事务标verified并解除冻结。重试pending只复验，verified不重置家长后续进度。冻结触发的目标queue/early-slot派生变化不当作学习事实漂移，其他作用域的派生行仍严格保护，最终投影另验。

长期终态的孤立上传票据不通过修改state绕校验：至少超过24小时到期且提交/票据无近期变化、无排队分析/有效租约/共享引用，官方SDK两次HEAD稳定且存在对象LastModified早于阈值；持锁重核后才精确清理。此依据只适用于正常客户端与worker，不声称撤销COS写权限；提交前后独立复验，晚到对象须精确重清并核验，失败保持冻结。prepare确认必须同上海日、两小时内且T0在未来，否则不可逆步骤前拒绝并重新prepare。

若未提交的失败批次已冻结并跨日/超过两小时，可用限定`reconfirm`：旧sealed清单/作用域/租约/共享引用和两套基线必须仍匹配，仅更新真实确认时间与未来T0，保存不同新文件及supersedes摘要，完整savepoint演练后仍保持冻结。已提交pending/verified不得重新确认或清理，只能用原清单复验。

兼容现网048的后台领取行为：126份材料先保持queued但available_at为9999-01-01，直到verified/解除冻结的同一事务才设为当前可领取，避免旧worker看到冻结档案而取消新材料。新126知识在coverage job owner登记cancelled/parent_catalog_fixed，表示家长固定目录跳过额外AI覆盖推断，不声称模型成功完成，也不影响普通确认。旧知识在冻结时由同owner补齐缺失job并取消queued任务，running拒绝；prepare保存原基线及savepoint暂停后的frozen_baseline，freeze/重建前严格比对对应基线，不宽松忽略业务变化。补齐标记ID/available_at由知识ID与固定确认时刻稳定生成。

KnowledgeCoverageScan是无孩子归属的单行全局单调发现游标，允许既有runtime正常前进，不纳入孩子业务逐字段保持摘要；维护入口不写该游标。所有既有其他家庭job及业务事实仍受保护，目标旧/新knowledge均有终态coverage标记，scanner不会为它们再创建可领取推断任务。

## 4. 文件范围与替换责任

批准后允许的实现路径：

- `tools/reset_learning_catalog.py`：专用prepare/dry-run/apply/verify入口，不承载跨域写SQL。
- `apps/api/src/push_kids/data_management/catalog_reset.py`：限定用例、维护阶段、事务与恢复状态；必要的参数/结果类型留在本模块。
- `apps/api/src/push_kids/learning/`：精确清旧学习与3份家长确认目录导入合同；仍使用现有知识确认及课程/材料验证。
- `apps/api/src/push_kids/planning/`：复用/补齐清理、126初始Review与队列合同，不改日常规划政策。
- `apps/api/src/push_kids/planning/catalog_release.py`：新增闭合的纯首检释放政策及固定清单校验，不依赖FastAPI/SQLAlchemy/settings/provider；初始化服务持久化其输出，不把排期算法塞在CLI或模型里。
- `apps/api/src/push_kids/knowledge/`、`review_worksheets/`、`media/`：清理遗漏依赖和恢复日志、旧材料/选题及原件；复用稳定owner。
- `learning_suggestions/`、`notifications/`：只在发现旧学习引用时经域合同清理，不能清空其他业务数据。
- `tests/integration/test_catalog_reset.py`、`test_catalog_reset_mysql.py`、必要单测：覆盖下表，旧刷新保留历史测试继续有效于其原功能。
- 本Spec/ADR、Feature001/006/014、Behavior Catalog、Architecture、测试策略、发布记录、Spec索引和新EVD/Review：按实际结果同步。旧已完成Spec保持历史，不静默改成“当时已删”。

不得夹带当前工作树其他未提交功能、前端变更或新模型提示词。批准后进入实现及隔离验证，生产执行结果逐项另记。

## 5. 必需验证、评审与交付

| ID | 必需测试点 | 层级/命令或方法 |
|---|---|---|
| TP-01 | 365旧知识/120记录/270关联/449反馈及依赖清理后，仅126知识、126初始Review、3新记录、126新关联；历史链接及旧ID为0 | SQLite行为Red→Green；`uv run pytest tests/integration/test_catalog_reset.py -q` |
| TP-02 | 其他家庭、兄弟孩子、活动/每日任务/相册/旅行/科目配置逐字段保持；共享媒体引用拒绝误删 | 集成正负夹具 |
| TP-03 | 真MySQL5.7外键/触发器/锁顺序/回滚、租约漂移、幂等、重复请求、迟到worker不复活旧数据 | `uv run pytest tests/integration/test_catalog_reset_mysql.py -q`，隔离实例且不得skip冒充通过 |
| TP-04 | 媒体分页有界、原件/分配路径覆盖、部分失败和不存在对象幂等；失败保持冻结、状态不假成功 | fake store故障注入 + 实际官方删除回执/访问检查 |
| TP-05 | 报表100天52/19/55；库存normal126、superseded0；历史仅3新登记；复习次数/阶段0/无旧反馈 | 服务/API集成 + 真实微信同路径E2E |
| TP-06 | due由现有政策生成、过去无待办债；新材料无旧图引用，需原图的内容明确缺图，不拼图或伪造答案 | 定向规划/材料合同及内容核对 |
| TP-07 | 同事务逐项不变量、独立连接复查、重复apply无变化；固定脚本与摘要、其他作用域计数/校验和留证 | 私有脚本/结果，不入库孩子内容/凭据 |
| TP-08 | 适用lint/类型/架构、既有清理/确认/报表/题库回归；维护代码及运行时代码分别绑定快照 | ruff、mypy、`tools/check_architecture.py`及受影响测试；具体实际命令入EVD |
| TP-09 | 固定126个A/B编号唯一覆盖，学科52/19/55，42个普通日/7回顾日；分批due由T0和偏移计算且不修改学习事实时间，普通确认初始化不变 | 纯政策及批次集成PASS；生产126份due与蓝图逐项匹配，登记时间保持真实确认时间 |
| TP-10 | 未反馈、跳过、部分完成、需巩固、日期跨日、缺材料/缺图、首检顺延、每自动计划预算≤30分钟和手动预约合同；七周不误报全轮完成/掌握 | 定向纯政策/选择器/实际材料可用性集成；不得仅用静态表代替 |

全部必需点按实际PASS/FAIL/NOT_RUN记录。固定提交或完整任务快照后执行R3独立只读评审，修正后复评。生产前执行完整dry-run与范围对账；需要运行时代码交付则按[后端与数据库发布手册](../../docs/deploy/BACKEND-RELEASE.md)先发布验证，不借旧048交付新增范围。不新增客户端上传或自动推进体验/审核/正式发布。后台建议题完成与内容验收单独标记，不能因目录成功而写成题库全通过。

## 6. 收尾与状态

02已获批准并完成生产交付，依GOV-002设DONE并归档completed。最终新增82项、相关回归85项及真实MySQL5.7七项测试、类型/格式/架构通过；固定31文件快照R3复评APPROVE，0未解决问题。生产完整savepoint演练、冻结、精确媒体删除、SQL重建、独立存储/数据库复验及解冻均PASS。批次digest `2d2e99653af21a872a1dd1e806dae73d4a5cd6e03adbddb97284baa55e1ba75f`；确认时间2026-12-07 14:27:03上海时间，14:30完成verified。

最终知识/Review各126、记录/提交各3、Occurrence126、旧身份0、反馈0、全部零进度，保护摘要一致；203媒体路径均不存在（原188存在/15不存在），旧媒体行0。T0=2026-12-08，末批首检2027-01-24，126日期逐项匹配。真实微信100天报表语文52/英语55/数学19，normal三页126唯一项、superseded0，历史3及3份提交详情200。重复apply返回already_applied，不重建或重置。048/0031/API/客户端及微信发布阶段未改变。

完整证据见[EVD](../evidence/EVD-20261207-CLEAN-REBUILD.md)及[维护交付](../../docs/deploy/releases/20261207-clean-rebuild-learning-catalog.md)。Feature001/006/014、Behavior、Architecture、UI、测试策略、发布记录和Spec索引已同步；代码与当前正文未发现本次范围冲突。新126项完整目录与逐日复习表已生成私有review产物，旧表标注已被取代。新备题采样queued125/running1，内容及缺图材料仍PARTIAL；需新完整题图或可独立回答文字范围。真机、旧备份真实隔离恢复NOT_RUN，未新增备份，不把这些缺项计为通过。
