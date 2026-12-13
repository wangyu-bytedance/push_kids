# MISTAKE-CARD-FACTS-01-R2 · 可核预览与分页一致性

Status: DRAFT · R3 · 2026-12-13。审批对象为本文 ADR/PORT-MISTAKE-CARD-FACTS-01-R2 和[原稿](../mistake-card-facts-01/MISTAKE-CARD-FACTS-01.md)的未改部分，批准人、消息及日期待填。保留[原件](../mistake-card-facts-01/DRAFT-MISTAKE-CARD-FACTS-01.sha256)。依据[独立 R1](../../REVIEW-EDU-CARD-FACTS-DESIGN-R1.md)改原 §2、§3.4、§9。分组仍需独立审批。**题卡和分组含复习状态的读行预算仍阻断**。作答历史与两接口快照可分开验收，不授权新 DDL 或正式实现。

## 1. CF01/02 · 预览不替代事实

1. 仅在 facts_v1，AttemptFacts.answer_preview 为必有 null 或 1..300 码点非空白正文，answer_truncated 严格布尔。null 唯一含义是“无可靠预览”，此时 answer_truncated=false 代表未返回截取片段，不能推断原值为空、短或未作答。只有同 S/qid/aid/版本的受信详情明确 student_answer、author=material、value.status=not_present 才能说明原材料未填；字段缺失、未核、uncertain、legacy_unknown、家长改写或原答为 NULL 均不能这样显示。教育版预览只取由原 material/present 形成的同一 Attempt.answer，不能把改写、参考、原因或上一条答案当作孩子原答。旧记录有值仅称“记录的答案”，不追认为原卷识别。
2. 仅 facts_v1 的 MistakeCardFacts.summary 覆盖继承定义，改为必有 null 或 1..300 码点非空白正文，null 同样意为无可靠题干预览。不得先构造要求非空的旧 MistakeCard 再补救。新类型按原其它字段独立严格建模，旧调用不改变形状。无可靠预览行保留真实 id、版次、日期、次数、逐项状态、组和锚，可点击原授权详情。不得丢行、伪造题干、填空串或整页拒绝。subject_name、concept_label、group_name、display_locator 若遇不能安全显示的存量标签，同版均允许 null 并显示名称/定位不可用，以独立 subject_id、match_state、group_id 判身份；原有“单一必有标签”仅适用于可可靠投影的名称。无效关联、混租户、未知状态枚举仍按原授权和数据损坏处理，不能借预览容错忽略。
3. 题干按原 8000、答案 4000 码点上限**检查完整值后才切片**。查询只对有界候选页及锚用二进制取最多 4×上限+1 字节。SQLite 确认为 UTF-8 的库用 substr(CAST(col AS BLOB),1,32001 或 16001)，MySQL 5.7 先核实际 utf8mb4 列及连接编码，按字节 SUBSTRING(CAST(col AS BINARY),1,同上)。无法确认编码则不给预览，不靠 SQLite TEXT length/substr 确定含 NUL 的长度。保留 SQL NULL，不把空串视为合法。按严格 UTF-8 解码，过字节、过码点、非法编码、首 300 全空白、原值任意位置有 C0 除 LF、DEL/C1、含协议不允许的可执行标记或远程资源等任一情况均只降该字段为 null。禁止 trim、换行归一化、替换字符及回写。与现有纯文本准入一致，不藉此放宽正文策略。合格才原序取前 300 码点，是否超过 300 由已核完整值决定，不按 JS UTF-16 单元截断。其它历史显示字符串同样逐字段受限处理，不对标识或枚举套用文字容错。
4. 先在库内用原排序和范围取 ≤51 键，再对已选键做同 SQL 受限列投影，别让大列进入全量排序、临时表或筛选。题干与答案不在同一列表查询叠加，单页 51 个题干最多 1632051 B 原二进制，答案最多 816051 B，另计标签、驱动及解码峰值。正文不能写入游标、日志、错误或计数路径。含转义 65536 B 信封照旧，按最后实际项续取。
5. 08 actions.js:evidence 和 index/detail/history 使用同一来源词表。marked→教师错标，ai_checked→已核的辅助判错，parent_confirmed→家长确认，parent/manual/numbers/regions/all 只按实际登记方式说明，legacy_unknown、未识别、未提供一律“依据未知”。未知值不默认为家长。无可靠预览使用已批准不可用状态及文字，若需新增展示态另经 DREV，不能冒充已获设计批准。

## 2. CF03 · 当前能兑现的边界

- **历史页**沿原 AttemptPageItemPage 另加 view、mistake_id、question_revision。删除原稿拟加的 review_state，不调用 pending_condition、pending_ids、完整 question ORM 或详情来拼此页。只取题键和版本标量，按现有 ix_mistake_attempt_page(S,question_id,occurred_at,id) 倒序续取，按精确 aid 关联必要 Detail/Entry，≤4 业务 SELECT（库存及复习钟、题、可选锚、≤51 行投影）。题版回退仅供旧历史显示，不变成可写的作答版本。既有 review_inventory_revision 仍参与游标，不从此钟推断该题是否在复习。前三个实质变化为历史页无题级复习状态、详情独立核实、作答历史不因缺预览失去续页。
- **题卡及组目录**的原题级 review_state 继续要求真实有效安排，不能置空、改称已记录、用订正或“存在历史学习”近似。现有 review_queries.pending_condition 先查每题全部尝试，再按 attempt_id 查 MistakeLearningLink，实际 learning_commit_id 存 LearningRecord.id，经 learning.mistake_queries 和 planning.effective_reviews 核活动知识点、学科、排期和实际资格。R1 的 1/100/10000 条无命中 164/1329/130029 VM 步已证现查询不满足长历史要求。原 §3.4 的 8 SELECT 只是往返上限，不能作为该部分性能证明。范围包括无筛选仍投影 pending、两种 review_state 筛选、总数、上海日计数、目录计数、组内及末页和详情复用该谓词的查询。
- 不能仅把 Attempt 换成 LearningLink 驱动后逐题扫描所有关联。题可有多个作答及独立学习，现唯一键按 attempt_id、event_key，关联数和失效历史没有既定题级上限。直接冗余 question_id 到 Link 仍不能界定“所有历史已失效”负例。简单物化一个 pending 布尔会因排期、清理、学习、覆盖或撤回而漂移。若 05 无法在已有授权下证明真实计划有界，须另呈含写入、回填、失效及一致性保障的具名数据方案，**当前关闭新题卡及受影响组目录，不回退冒充无复习或静默丢弃筛选**。原实现已有问题由主会话跟踪。新作答历史不依赖这一事实。
- 解阻 TP 要求双库单题 1/100/10k/100k 作答，纯旧无关联、最早唯一有效、全部失效、撤最后有效、多个有效、跨户同键、同秒及未来有效安排，含第一页/中间页/尾页、总数、带筛选或不带筛选。逐项提供实际执行计划、候选/关联逐表读行、排序/临时表、峰值、SQL、响应字节及时延。不得对每题或每页遍历整题作答/历史无效关联，不能替代 10-TP-04。

## 3. CF04 · 每个 GET 的一致读

10 bootstrap/education.py 将现有 readBatch 使用的 batch_read_snapshot 作为具名无写依赖传给 05 mistakes/router.build_router。仅 listMistakes、listAttempts 两个 GET（原形及 facts_v1 均覆盖），及组目录另批后的 listMistakeGroups 在各自路由的 dependencies 首读前使用。现 gate 与 05 guard 仅查配置、db.info 和入参；必须验证它们不提前 SELECT。FastAPI 依赖使用与 Actor、业务相同的缓存 get_db Session。若已有未受控事务或普通读在前，拒绝该接线，不在旧快照中途重启。

SQLite 在第一个鉴权 SELECT 前显式 BEGIN，兼容已存在的同一受控读取事务，禁止嵌套重复 BEGIN。MySQL 连接首读前设 REPEATABLE READ。身份、档案、库存、review_inventory_revision、筛选与资源检查、计数、锚、题/作答页、标签与 01 同批来源全部同一只读快照，01 不另建 Session。关窗前不允许 helper commit、rollback、强行刷新至新事务或混用当前锁读。响应在事务内构造，异常整体结束；禁止跨 HTTP 请求持锁。下一页重新鉴权，按原游标绑定核两钟、筛选和成员，变化则丢弃旧窗口。目录和组内是两次请求，首屏 member_snapshot 和组数按 MG 原案比对，不能假设跨请求同快照。失权清窗，过期刷新，404/422 按 MG-R2，协议能力缺失须有明确证据。

```mermaid
sequenceDiagram
  participant R as 10首读依赖
  participant M as 05列表
  participant D as 同一Session
  participant S as 01来源
  R->>D: 开启真实读快照，再校身份
  M->>D: 查库存、资源、锚与页键
  M->>D: 同版取投影，单字段安全降级
  M->>S: 仅已开题卡按物理键批量核图页
  S->>D: 同一快照
  M-->>R: 封装有界页，结束读事务
```

## 9. 责任与证据

原 §9 增 08 pages/mistakes/actions.js、10 bootstrap/education.py 与 tests/integration/{test_education_end_to_end,test_mistake_notebook_mysql}.py，05 在已列 router.py、education_queries.py 处理只读投影。review_queries、learning.mistake_queries 和 planning.effective_reviews 仅基线，不在本案新增数据或写路径。沿原调用图/状态，未解决的复习查询由 05/10 与主会话处置，00 不自批、更换验收或修改 DREV。

- CF03 每个旧字段分别测 299/300/301、4 字节、首 300 空白、NUL 首中尾、Tab、CRLF、LF、DEL/C1、未知依据、空原答、未核/存疑/家长改、确空与只含参考，正常行夹坏行、坏锚仍正确续取，两库和 08 真实字面语义。检查不可见数据不入响应与日志。
- CF04 SQLite WAL 与隔离 MySQL 5.7，两真实连接、同一 HTTP 请求内用屏障在授权/计数/取行/来源之间插入撤回最后项、追加、改组、权限变化、清理或改版。旧请求只能自洽旧版或全拒，新请求见新版或拒绝。禁止 1 题 0 行，不能误将空的续页当首屏。验证同 DB session、实际 BEGIN/隔离次序和原版兼容。
- [输入 72 项](baseline-02.sha256) 初验 exit 0。系统 python3 的类型联合不兼容，运行探针 exit 1。改用项目 .venv/bin/python -B [preview-probe.py](preview-probe.py)，Python 3.12.11、SQLite 3.50.4，合成内存 50 个 Unicode/边界检查通过，确认 TEXT substr 遇嵌入 NUL 只返回 1 字符，exit 0。仅验证字节读取和降级原理，未覆盖标记规则、正式 DTO 或业务性能。正式实现、MySQL、真实 HTTP 并发、原生、独立复核、发布均 NOT_RUN。
