# Issue Learning Records

[TK-R1-01 复数练习误归水果词义](ISS-20261212-TEXTBOOK-GRAMMAR.md)、[KD-R3-01 部分确认后复用旧草稿版本](ISS-20261212-EDITED-DRAFT-VERSION.md)、[TK-BATCH-01 单科上传未使用本批教材覆盖](ISS-20261212-TEXTBOOK-BATCH-EDITION.md)。

[NAV-R1](ISS-20261212-NAV-LEARNING-ENTRY.md) 学习入口与草稿保护、[AI-R3-01](ISS-20261212-MISTAKE-RETRY-DECISIONS.md) 重试失败后的家长决定、[AI-R3-02](ISS-20261212-MISTAKE-HISTORY-BASIS.md) 历次作答的判错来源。

[删除同批单题](ISS-20261212-MISTAKE-PARTIAL-DELETE.md)覆盖待核项、排除项和专用图片边界。

[错题知识依据来源](ISS-20261212-MISTAKE-EVIDENCE.md)记录照片被误记为家长文字的问题和跨页证据修复。

[跨端学习身份与分段保存](ISS-20261212-INTAKE-IDENTITY.md)追踪 R124-01 至 04 的规范知识、同名异义、单字证据及旧客户端重放。

[独立足迹页系统返回](ISS-20261212-DIARY-SYSTEM-BACK.md)记录 6A 首轮评审发现的面板退出保护缺失，已本地修复并增加原生返回回归。

[MCP HTTP 日志](ISS-20261212-MCP-HTTP-LOGS.md)记录发布前发现的状态短语与会话头日志问题，已在本地修复并加入 INFO/DEBUG 回归。

[内存SQLite与通知调度测试竞争](ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE.md)：OPEN；无调用代码清理验证中捕获孩子行消失/提交404，删除前基线与当前源码均在可用recording通道及scheduler开启时复现。夹具未修复，隔离本机配置不等于永久修复；原两轮全量FAIL保留。

[今日追加等锁保护](ISS-20261208-TODAY-APPEND-LOCK-GUARDS.md)：CLOSED，TDAY001/002 MAJOR经真实日期/题单竞争Red→Green、最终全量及MySQL验证，独立第二轮APPROVE；随后限定生产提交及保护复读通过。

[今日追加三条测试顺序](ISS-20261208-TODAY-APPEND-TEST-ORDER.md)：CLOSED，原三条全字段比对及原日期+1天保证故障注入有效，最终MySQL/全量及独立复评通过。

Owner：项目维护者。人工检查、AI Review、验收/测试、用户反馈、安全检查及线上
故障的可行动问题使用稳定ISS ID，从[问题模板](ISSUE-TEMPLATE.md)创建。
已有工单、历史Spec和 `docs/quality/evidence/` 继续作为来源；这里只存脱敏摘要、
根因、版本和防复发链接，不复制工单/事故/发布台账。

## Capture and retrieval

- [旧接口保留范围文档](ISS-20261207-OLD-PATHS-DOCUMENT-STATE.md)：Spec02独立评审发现发布手册相邻段残留已取消API/UI实施状态；修正后第2轮APPROVE，RD02-001 fixed/resolved，0未解决问题。

- [明细MySQL测试夹具](ISS-20261207-REVIEW-DETAILS-MYSQL-FIXTURE.md)：外部命令开启能力掩盖fixture前提缺失；批准R03范围内修正、外层false的真实26项及snapshot05独立复评通过，本地resolved；完整发布与诊断错误独立保留。

- [复用明细当前文档状态](ISS-20261207-REUSE-DETAILS-DOCUMENT-STATE.md)：原BHV-047题库/worker状态矛盾已修正并独立复评关闭；随后Spec01未发布GET/UI按用户要求撤回，当前Spec02保留旧前端/旧接口。真机/缩零未验保持。

- [目录复习明细内容](ISS-20261207-CATALOG-DETAIL-CONTENT.md)：R2回填前拦截继承题算术、观察条件和新口诀用字；04重新冻结、独立复评与生产逐字段复读通过，RESOLVED；原资料缺项及API/UI继续单列。

- [限定目录改期测试](ISS-20261207-CATALOG-RESCHEDULE-TESTS.md)：独立Review在生产写入前拦截固定日期fixture和新入口保护测试缺口，按原Spec补齐，结果见对应EVD。

- [限定目录清理并发与恢复](ISS-20261207-CATALOG-RESET-CONCURRENCY.md)：R3执行前复现并修复，含冻结超时恢复、新备题领取和全局发现游标；线上结果见对应EVD。

- [照片生成失败与数学重复复习](ISS-20261130-KG-MATH.md) 跟踪 044 的失败记录、新候选质量与上线观察。

当前发布验证两项测试ISS已本地resolved：[SDK字节测试deadline](ISS-20261105-SDK-BYTE-TEST-DEADLINE.md)、[MySQL旧head断言](ISS-20261105-MYSQL-HEAD-ASSERTION.md)，批准OPS01后988/48及独立Review通过，不将原失败改标或视为已发布。[固定40材料/科目期望冲突](ISS-20261105-FIXED40-SUBJECT-TRUTH.md)在Spec07获批后新增v2唯一词汇补充，独立材料Review与完整单轮40/40通过，记本地resolved；原40/37FAIL保持，生产未变，内容review及其余发布门禁仍独立。

当前辅助验收边界：事务[ISS](ISS-20261105-ACCEPTANCE-DB-TRANSACTION.md)、同目标提示[ISS](ISS-20261105-ACCEPTANCE-HINT-GROUPING.md)、归档术语[ISS](ISS-20261105-ACCEPTANCE-ARCHIVE-TERMINOLOGY.md)。获批Spec06本地修复及独立复核，关联可执行[REG](../regressions/REG-20261105-SYSTEM-ONE-ACCEPTANCE.md)；未云交付，不将线上观察改PASS。

当前缓存问题：[ISS-20261101-FINAL-REFUSAL-CACHE-RETRY](ISS-20261101-FINAL-REFUSAL-CACHE-RETRY.md)记录生产失败来源、本地确定性Red及获批Spec02的终态/明确retry恢复；本地resolved、未部署观察，不能closed。内容失败沿既有内容ISS独立跟踪。

- Discovery/Review按Feature、模块及失效类别检索本目录和[REG](../regressions/README.md)，
  选择相关测试进入Spec required test points，不加载全部历史。
- 记录发生了什么、因果链、应拦截层、漏检原因、修复Spec、真实测试、REG/EVD和
  最靠近根因的控制。复发保留版本/次数并关联原ID，根因不同则另建。
- 紧急问题按已有授权先止损再补档；无授权不能借问题记录扩大操作权限。
- 文档语义歧义使用[专项模板](DOC-AMBIGUITY-TEMPLATE.md)，提问前备齐原/新来源
  和推荐方案，按根[REVIEW](../../../REVIEW.md)第7节执行；不新建平行裁决台账。

## Lifecycle and closure

`open → triaged → fixing → resolved → closed`；`mitigated`只表示止损。
无法继续时保留真实状态、Owner、阻碍及复查日期。

- disposition：unresolved / confirmed / false_positive / intentional / duplicate。
- resolved说明修复已验证，不代表已发布或长期防复发完成。
- closed+confirmed需关联active REG、真实关闭EVD、防复发控制和适用上线观察。
  修复及规则修改仍需Spec批准；测试本身可作为控制，不为闭环制造额外流程。
- false_positive/intentional/duplicate需理由及证据；重复项指向原问题，有害误报
  可进入审查器负例，不能靠关闭重复项掩盖根因。
- 文档裁决的decision_status独立为pending/answered/applied/verified；answered不
  算应用，verified后仍须通用关闭条件。契约/版本改变需重核裁决适用性。
- 未知项用NEEDS_VERIFICATION，不能把未复现写已修复。秘密、儿童数据及原始
  生产载荷不入库。机器只查字段/路径/状态，不能证明远程来源或语义正确。

模板建立时未批量追认历史问题关闭或制造事故记录；后续实例按真实来源追加。旧Spec状态保持原样；
GOV-002开发DONE与ISS是否closed是独立维度。

## Current records

- [家庭写入、通知投递和档案输入缺陷](ISS-20261124-CORE-TRANSACTION-REPAIR.md)已复现并本地修复，关联 SQLite、MySQL 5.7 和 API 回归。上线观察待补。
- FEAT-014 本地修复记录：[拟题脱敏与学段](ISS-20261114-WORKSHEET-PROVIDER-SCOPE.md)、[题单持久状态与响应](ISS-20261114-WORKSHEET-SAVED-STATE.md)、[客户端范围与原生导航](ISS-20261114-WORKSHEET-CLIENT-SCOPE.md)、[前台跨日撤回题单](ISS-20261114-WORKSHEET-DAY-ROLLOVER.md)，关联同一专项 REG。云端和真机验收仍独立。
- [学习记录索引漂移](ISS-20261105-LEARNING-RECORD-INDEX-DRIFT.md)：工作日任务全库Alembic check发现，隔离0025/0026同样四个旧索引差异；triaged，未修复，工作日两表无新增漂移不等于全库门禁通过。

- [匹配不确定缓存空转](ISS-20261105-MATCH-UNCERTAINTY-CACHE.md)：成功率Spec04真实回放与无模型探针确认；获批Spec05本地修复，Spec06保留并完成独立代码复核，云观察未完成，triaged/open；不将机制测试PASS或停止重试当产出成功。
- [素材局部纠正来源](ISS-20261101-AUDITED-SOURCE-CORRECTION-SCOPE.md)和[实际请求字节](ISS-20261101-REQUEST-BODY-BYTE-ACCOUNTING.md)：内容Spec03独立Review发现，12/15本地resolved；真实Red/Green与既有active机制REG相连，未云观察/未closed。
- [知识生成机制](ISS-20261031-KNOWLEDGE-GENERATION-MECHANISMS.md)：resolved-local，关联真实Red/Green与active REG；不代表内容验收或部署。
- [知识生成内容](ISS-20261031-KNOWLEDGE-GENERATION-CONTENT.md)：open，固定真实素材评测失败保留。
- [Review重试上限](ISS-20261031-REVIEW-STAGE-RETRY-BOUND.md)：历史Spec02证据，当前review/reuse仍每位置一次。
