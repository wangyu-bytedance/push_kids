# Education 公共合同 · 具体修订 03

- Contract revision: EDU-CONTRACTS-03 / ADR-EDU-00-03，APPROVED · FROZEN。2026-12-12 产品负责人答复“批准上述03修订及对应接线，继续实施”。[生效记录](../evidence/education-20261212/EDU-00/FROZEN-03.md)与[具名增量](../evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md)为本文组成部分。
- 下面保留 02 基底。03 按双能力协商优先覆盖 §2、6、8、9 的取消时钟与四版本、两种有界排除选择、按批找回本 actor 根收据及配套列和索引。03 共 46 路径、48 操作、124 结构。[增量字典](../evidence/education-20261212/EDU-00/contract-03.delta.json)未列项沿用 02。原始提案的 DRAFT 和暂停文字仅供审计。旧请求不能用 Version 绕过 03 取消守卫。

## 02 基底与原批准记录
- Status: APPROVED
- Freeze: FROZEN。2026-12-12，产品负责人在主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2` 对集中审阅包原话“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。”。见[执行记录](EDU-SESSION-EXECUTION-20261212.md)和[冻结清单](../evidence/education-20261212/EDU-00/FROZEN-02.sha256)。
- Architecture: EDU-MP-ARCH-01 主范围，具体决定 ADR-EDU-00-02 APPROVED。2026-12-12。
- 归属 [00-SPEC-02](../active/EDU-00-CONTRACTS-AND-DATA.md)，承接 [01 原稿](../evidence/education-20261212/EDU-00/EDU-CONTRACTS-01.txt)。保留既有文件路径以保护引用。旧 Spec 中写明的 01 不自动升级。本文及 00 路径已批准，外部准入和各域新增权限仍受单独约束，未部署。
- [OpenAPI 3.1 冻结快照](../evidence/education-20261212/EDU-00/EDU-CONTRACTS-02.openapi.json) 是本修订的逐字段字典，含内部 DTO。本文规定跨字段、数据、授权与失败约束，两者已共同审定。冲突时停止相关实现并交 00 修订。见[合成样例](../evidence/education-20261212/EDU-00/examples-02.json)与[交接](../evidence/education-20261212/EDU-00/HANDOFF.md)。
- 审批重点为输入版本与草稿分离、每次最多 100 项且每 20 项一个事务、逐题错题无伪科目、可靠目录证据门禁与补录撤销、资源封顶及迁移兼容。仍按[总方案](../EDUCATION-MINIPROGRAM-20261212.md)处理主题、09 延期与发布。未通过前禁止按本稿接生产边界。

## 1. 数据所有权与依赖 DAG

```mermaid
flowchart TD
  B[bootstrap 装配与完成接线] --> L[learning 确认事务]
  B --> W[mistakes 作答与纠正]
  B --> A[agent_processing 外部执行]
  B --> P[curriculum_progress 进度补录]
  L --> K[knowledge 身份和内容公共合同]
  W --> K
  P --> K
  P --> L
  A --> K
  A --> M[material_analysis 题目证据合同]
  L --> M
  L --> A
  W --> L
  W --> A
  W --> M
  M --> F[media 私有媒体合同]
  L --> R[planning 正常复习公共合同]
```

- material_analysis 只拥有材料/页/题/小问/来源和版本，不拥有已学、错题是否收录、知识身份或排期。
- knowledge 拥有规范定义/考点、内容模板与有序字词分组，不调用模型、learning、mistakes 或 curriculum_progress。
- agent_processing 是 provider/编排适配；外部 I/O 在事务外，结果持久化前验证 scope/revision/lease。不得把完成回调藏成反向领域 import；bootstrap 接线。
- curriculum_progress 的纯政策不依赖 provider；应用服务通过注入的公开目录读取 port 获取冻结目录。这个公共port与目录DTO由knowledge拥有（拟新增knowledge/curriculum_directory_contracts.py），适配实现由agent_processing提供；agent_processing不得反向导入curriculum_progress。写已学通过learning的补录命令，不直接写其表。这也避免curriculum_progress→learning→agent_processing→curriculum_progress形成包级环。
- planning 保持纯日期政策，无模型、材料、MCP 依赖。跨领域事务由正式写入用例 owner 持有（含 04 的补录事务），不逐个 service 自行 commit。
- 箭头表示包依赖，包含 learning → agent_processing 的既有边；不得新增 agent_processing → curriculum_progress 或 learning → curriculum_progress。所有消费者只用公开 contract/service，不导入对方私有函数。00/10 用现有架构检查及新增边界测试防循环；不创建通用 common/utils 包。


### ADR-EDU-00-02 · 已批准决定

沿用已批领域与原命令服务。新的传输形状走显式协商的子资源，旧 /api/v1 请求继续原合同。材料来源按提交内介质和输入快照寻址，身份按结构绑定，正式发生与错题作答分别写入。代价是需要版本化关联表、兼容读及拆页。放弃把全部证据塞进一次 JSON、只用题号或数组下标关联、把章检索当全册目录、把学习和订正合在同一命令。前两者在重号、跨页及 64 KiB 处丢失归属，后两者会把不明范围写成正式事实。回退与停止条件见 §9。覆盖 00 的合同决策，10 的实际迁移与安全 ADR 按其独立批准执行。

00 负责纯结构，01 负责题源，02 负责内容，03 实现外部读取，04 定义正式提交语义，05 持有错题决策，06 持有进度和选择。学习公共 DTO 拟增 learning/education_contracts.py，错题 DTO 拟增 mistakes/education_contracts.py，均获批归 00。knowledge 不引用材料实体，只接收已校验的来源键。ResolveRequest 在编排侧组装，材料层不 import 学习或知识。公共 DTO 不导入 router、ORM、provider。学习与错题无需 import curriculum_progress。10 注入适配器与回调，不把公共路由做成第二套服务。

## 2. 共同规则与材料

- OpenAPI 对象均关闭额外字段。required 内允许 null 的字段必须显式给 null，唯一可省略的正文选项 review_opt_in 默认 false。字符串长度按 Unicode 码点，非空业务文字拒绝纯空白与控制符（正文换行和分段空格除外）。拒绝重复 JSON 键、NaN、浮点整型、布尔冒充整数、隐式转换、含时区缺失的时刻。时刻为 RFC 3339，服务端 UTC 存储，上海日比较，occurred_at 不晚于当前时刻，created_at 由服务器生成。ID 区分大小写，非授权凭据。真实签名、版本和身份均由服务端绑定。
- 每个入口每次检查现有身份、成员、家庭、孩子、科目、冻结/归档及资源归属。viewer 只读，editor/manager 写。补传、结束上传、未决决定、重试和取消还核对发起人。沿用现有只读历史例外。ActorScope 来自服务端，不接受请求自报。查询逐表校验作用域，客户端选择、游标、图片顺序或模型输出均不授予权限。
- batch_id = learning_submissions.id，media_id = submission_media.id，必须同提交。media_object_id 可空，不能代替它。每图保留上传内容摘要、解码后定向像素摘要、尺寸和页序。页序按 sort_order、created_at、id 冻结为 1..9，重排或换图换版本。image-N 只在本版本有效。普通学习新批沿用 UI04 当日及教材设置。expected_media_count=0 仅学习文字非空，直接入队。照片等待实际数量吻合及 finalize 或明确 recognize。auto 恰与 save_intent=true 同现，需能力和本批明确授权。手动录入不依赖模型。
- region 采用实际上传、定向后画布，左上原点，整数 [left,top,right,bottom]，0..1000，左上严格小于右下。旧 [x,y,w,h] 在单位方框内，左上向下取整、右下向上取整，按同一画布换算。裁片/旋转衍生需保留 crop、rotation、transform_version，在已解码定向像素的半开边界上先裁、按 mirror_before_rotation 水平镜像，再顺时针旋转、缩放，逆序反算，映回上传画布时左上 floor、右下 ceil。已应用方向不重复旋转。FEAT-016 本机裁剪前图未上传，不承诺还原其内容。TextRef 在本批 text-1 上取零起点半开码点区间，quote 必须逐字相等。ImageRef 只在纯图示或不可辨时允许空引文。改写另存父母文字，不覆盖原引文、原答或原图。
- QuestionKey 绑定批、输入 revision、question_id、item_key 和来源白名单。题号只展示。父题仅一层，同批同版，禁止自指、环、跨父借源。共享题干及图示只经明确父边继承，作答和批注不得继承。重号选择还须页键，同页仍不唯一时待核。StageBinding 区分两套 locate。只接受服务端发给该片的键集合，每键一次。伪造/漏/重键、跨题引用隔离到可确定的题，否则整片失败，其余片保留。读图、抄录和标记均不授权判题。
- Batch.revision 是输入快照版本，proposal_revision 是当前候选集合版本，初始 0，完成发布从 1 开始。题目纠正、合拆、改科或重分配以输入版本 CAS 发布新不可变快照，未改题沿用逻辑键，拆并生成新键。已提交快照不可改，已存项不能重新作为未决。依赖结果 stale，撤销本次自动授权，保存旧家长编辑供比对。重试只替换未决，已发布草稿用 expected_proposal_revision + expected_draft_revision 防覆盖。独立的进度、错题决定、作答、选择、收据各用自身 revision，详见 §5–9。

## 3. 目标、身份、聚合与提交

1. RESOLVE-TARGETS 是内部服务 resolve(ActorScope, ResolveRequest) → ResolveResult，按题目与真实目标投影分片，最多 20 目标。不得把题面、家长文字、图片、作答或私有定义发送给 MCP。StageBinding 按技能、版本、阶段、提示与输入快照校验。首次 locate 只发本批页/文本别名、页序、作用域内片键和授权选区，不给未分配的题键。宿主核对位置后分配 QuestionKey，后续仅能引用本阶段菜单和已分配键。
2. 每个 TargetProposal 的 question_ids 和 source_ids 是实际边的去重投影。Member 逐条给出 target、题、输入版本、source、point_code 与 support_group。后两者同空表示仅支持目标。每个观察考点至少一处支持，按组核完整证据，考点的提交和复核均按登记序、code、support_group 排序并比较实际关联集合，不能因模型顺序不同而改写或丢弃，先后出现的“写清、认清”按同一字、不同考点留两组。禁止对题、来源、动作做笛卡尔积。一个目标可关联多题，一题可有多目标。多于 20 个来源时切为额外目标片并保留同一语义关联，聚合后逐页取回成员、来源与考点，任何引用缺失均不能标可提交。
3. Resolution.identity_state 是身份判断。origin.lookup 是查证状态，reason_code 是原因，coverage_eligible 仅表示经核可用于匹配教材的资格，正式覆盖仍需 §6。resolution 为旧提案摘要，已有唯一等价优先 existing_equivalent，然后是歧义/缺料、可核新定义 verified_new、待首次定义、最后是查询失败类型。verified_new 也不授写权。candidate_id 绑定 actor 可见范围、学科、目标、版本、菜单及当前题证据。相似检索仅供选择，每目标最多 20 个，溢出待核，不取首个。单课可验证而全册不完整。ai_personal 可同时保留失败原因，未核教材资格固定 false。
4. 规范化只用于比较，不改展示和原始证据。v1 保持 knowledge.identity.definition_signature 的 JSON 与 cn: 前缀、旧 public/family scope 和原进度键。v2 的 semantic_key = SHA256(紧凑 UTF-8 JSON ["edu-sem-2",subject_name,kind,§4有序语义元组])。仅 NFC，集合按 NFC 后 UTF-8 字节序去重排序，数组有序，保留否定、标点、大小写，只有已核普通英语词元可用登记基本形。v2 定义签名另取 SHA256(["edu-def-2",scope_key,semantic_key])，新键 cn2: + 64 位小写十六进制。scope_key 继续 public 或 family: + SHA256(family_id)。比较前核真实科目和作用域。缺必要条件不生成签名。可唯一映射 v1 时绑定既有 concept 和 identity_key，保留旧签名、别名与进度。多个旧候选、数例与数域难分、受保护旧进度冲突均需核对，禁止按名称重建、批量覆盖或猜测合并。
5. LEARN-PREVIEW 返回聚合摘要，拆/合/编辑/排除/选已有写独立草稿并复核，草稿 0 表示从未编辑。复用要求当前候选（含唯一等价项的候选键）。合并仅限同科唯一等价，拆分仅拆真实成员，重叠、空集和未消歧的同签名不能变成两份进度。单独确认定义由 03 prepare + confirm 领域命令执行，不能写学习。LEARN-CONFIRM 同次明确提供 confirmed_learned 和逐项 definition_decision，首次新增必须 confirm_new.confirmed=true，有近似项时 independent_from 必填。普通学习使用冻结 occurred_at，不打开教材补录选项。无论手动/自动，同一事件同身份仅一条正式发生，自动只限已批 auto 的原批次、已确认且唯一等价项，不含首次定义、歧义和任何补录。
6. 每次选择 1..100 个不同 ID，按服务端首次题序、目标序、ID 排序，至多 5 个连续原子片，每片至多 20 项，适配旧 source_index=0..19、槽与记录服务，按科目建记录。提交前查历史与权限，在同一事务写定义、考点、发生、证据、有序表、适用排期、逐项关联及收据。整片失败零写，前片保留。SaveLine.item_id 对应 aggregate_id 或补录 candidate_id，accepted 必有 commit/record/knowledge/occurrence，review_id 可空，其他行不得伪造正式 ID。剩余项 pending、明确拒绝 rejected、需确认 needs_confirmation、过期 stale。已保存只看正式收据。先前收据可查，后续另记一次必须显式 record_another_event，生成新事件。相同像素只合并证据指纹，不能抹去真实发生。

## 4. 内容版本、等价语义和有序表

OpenAPI 的 Content 是写入判别联合。ContentView 的 content_revision 与 template_version、作品版本、身份版本及材料版本各自独立。缺值放 null 或空数组并在 unknown_fields 列出字段名，未要求放 unasked_fields，两者不交叠。其余空数组才表示已知无项。缺关键事实只允许待核。已核观察用 Point，空观察列表不产生考点。仅未知只读版本可用 summary_only，独立验证摘要或 null，read_only=true，拒绝拿旧 concept 自动认定 general。所有文本只当数据，拒绝可执行标记和远程资源字段。

| kind | v2 语义元组（按列内顺序） | 细节 |
|---|---|---|
| hanzi | [character] | NFC 单个 U+3400..U+9FFF，不自动繁简/异体归并。规范印刷字与原笔迹分列，认、写、听写、组词、笔顺仅按实际证据立点。 |
| word | [language,lemma,sense,必要词性或null,proper_name] | 确有词义任务的中英文独立词条。拼音词格保留词界，单字动作另立。无据不从例句拆词，不把词形语法归为词义；专名、必要义项不明待核。 |
| poem | [title,author,work_part或null,text_version] | 作者未知与有据佚名分开。同名组诗须能唯一消歧。line_no 为观察片段从 1 递增的序号，跨分片连续。题名默写无已核正文时 lines=[]，节选范围未知用 null。正文、题面空白、原答分列。 |
| sentence | [language,function,canonical_pattern,必要槽位条件集合] | 中文组句、扩句，英语能力、许可等按任务区分。segments 含显式空格、标点，逐字拼接须等于核实句，无已核句时 null 与 [] 同现，保留任务不解题。 |
| math | [problem_family,对象角色集合,关系集合,必要条件集合,求解动作] | 分合与数位、相向与追及、数线段与三角形分开。数例不入键，明确数域、方向、限制必须入键。图源、可见边、未知边分开，遮挡不补推。 |
| general | [object,action,必要条件集合,goal,boundary] | 仅有据的其他独立目标，例如谚语理解。拒绝用泛称吞掉专用结构或整章代替目标。 |

仅教材、册次及单元/主题至少一项核实才入表。分组摘要取 [subject_id,book,kind,unit或null,theme或null]，同词跨主题可入多表。02 在 04 正式事务内按范围锁定序号，首次按提交顺序，同批页序、题序、条目序及键裁决。Word.order 只代表材料顺序。新增发生只追加出现关联，最后一次有效出现移除后隐藏成员，合规保留时重确认恢复原序，清理后不恢复私人数据。连续取材由服务端在同组首序上界内均匀抽整数锚点，索引向后找首个可见项，再取至多 20 个可见邻项，不跨组不回绕，空洞时不保证成员等概率。按既有取材请求键复用实际选项，不修改排期、反馈或完成状态。

## 5. 错题

- 批次 subject_hint_id 可空，不写伪科目。question_id 为材料逻辑题键，item_id 为输入核对项，mistake_id 为独立题库题，attempt_id 为一次作答。归科须已配置和有据，否则待核，其他题继续。source_mode 按题派生，家长指定优先，其次老师清晰标记，主动 assisted 仅对剩余无标记、未指定且完整作答生效。regions 或 numbers 模式恰有对应非空数组，其他数组空。all 恰与 confirmed_all=true 同现。手动指定和手填继续旧入口。
- 学习永不判题。assisted 默认关闭，需主动本批操作、开关、执行前与写回时权限/租约均有效。指定按家长决定，明确错标可收、对勾排除，标注冲突先核。仅获授权的未标题可盲解后独立读图核验。数学同题可见首错必须含原文连续引文、规则及同题 source_id，无过程则 first_error=null、error_kind=unknown。小问沿用前错只填 inherited_from。答案正确但过程错单列两种 verdict，不能单凭过程自动收录，交家长核对。无判题授权时 not_checked，不能为判断冲突追加求解。禁止打分、推断掌握或薄弱。
- student_answer、working、teacher_annotation、correction、reference_answer、ai_reference、diagram、parent_note 分角色读取。present 要可见非空，not_present 要确认为空且 text=""，uncertain/legacy_unknown 要 null。材料原答不可由 AI、批改或订正替代。家长改写保留 author，禁止借此自报 verified_reference。mark_corrected/clear_correction 只改 corrected_at，withdraw 只撤指定作答，最后一次退出列表，旧整理、独立学习、反馈和正常复习不回滚。另行确认已学仍用旧 learning-command 的显式授权与范围。
- 结果页分 saved / needs_review / missing_material / excluded，同筛选同版本四计数之和为该范围内独立作答单元总数（outcome 仅过滤展示行）。纯共享父题不另计，未扫描范围通过 Batch.continuation 标出。不可辨、开放歧义、多解/单位或依赖异常不能定错。多题均排除须实际逐题完成，失败不能报全对。仅 saved 有正式 ID。决定同时校验输入 revision 与 decision_revision，重试期间 job_busy，失败恢复逐题操作。撤销/订正检查 attempt_revision。旧 3B review_state 独立按本题有效安排派生。scope_deferred 时必须读对应作答范围后再确认。

## 6. 目录、进度与补录

### 03 → knowledge → 06

- knowledge.curriculum_directory_contracts.PublicDirectory.read(DirectoryRequest) → DirectoryPage，03 实现，10 注入。只允许公开字段。UI04 的 option_id、偏好 revision、上海学期和书目版本只提供上下文。必须在逐册原始书目行核得同一 edition_id、出版方、版别、明确修订、起点、年级、册次和 data_version 后冻结，不能 zip 已拆开排序的两个数组。全一册须有证据。旧批不得套当前设置，读取偏好不联网。
- 延续[教材 ADR](../../docs/architecture/decisions/ADR-20261212-TEXTBOOK-MCP-KNOWLEDGE.md)，当前只允许已有 search_standards 和可选 find_textbook_chapter，固定已有地址/参数白名单，不接受自由词、任意 URL、重定向或模型指定工具。前者仅课标，后者仅核实课次。list_standards、get_standard、get_textbook_links 和新目录外呼均未准入。新 port 仅消费经审批可证明完整的同版快照，受控合成源可先测。没有该来源时返回 lookup_unavailable，progress 能力禁用。开放真实发现/全册需 03/10 补具体源与隐私证据、具名修订批准。不能通过反推、搜索摘要或网页回退补齐。
- 提议宿主先按合法公开菜单锁定唯一父项，indicator 与 align 各最多一次模型调用。多父项不能消歧则待核。键按批、题版、目标、阶段、父项、目录版及菜单摘要绑定，逐目标回查同题引文、实际课次和独立 objective，支持同能力的 1..2 条出处。错版剔除，材料与设置矛盾待核。仅完整有效、同范围且全部核查均无匹配才 no_reference_match。超时、缺页、无效响应、目录漂移、缺章、未查和预算耗尽分别返回，不追加查询。教材失败可按已批开关保留 ai_personal 及失败原因。
- DirectoryProof 仅在同 scope、同 source_revision、同一冻结源的有序章节和全部原子条目核齐后生成。目录摘要取 [scope,source_revision,按章序/条序/entry_id排序的全部条目]。拒绝重复条目、错序/缺章、重复游标、total 不一致、末页仍有余量、身份未知或版本切换。每页 1..50，最多 40 页、2000 条，任一不足即 partial 或预算/依赖错误，禁选择和写入，不影响独立已核课次。缓存仅公有完整页，键含上述范围、来源/工具版本、父项与页，最多 128 键、600 秒，失败与私人映射不缓存。

### 06 → learning

1. 仅凭该批已核目标提出最远章，家长确认/调整或 withdraw 只改进度版本。按已确认章严格之前的目录做差集。同一语义键跨章全选只记一次，按最早章定位，指定章在该章范围内先去重；选择摘要保留全部出处。未确认进度、目录不全或仅见“第六单元”均不能列出确定缺项，更不能判断未学。
2. 04 持有 learning.backfill_commands.coverage(ActorScope,CoverageRequest) → CoverageResult 及批量 SQL 差集查询。coverage_revision 为孩子和科目内单调版本，涵盖普通、部分已提交、补录、导入、复用、撤销、删除、纠正及身份映射变化。历史若未核完返回 legacy_unknown。仅有真实有效发生且规范映射可核并具教材证据才 covered，AI 个人建议、同名、Review、资料文本或未决提案都不代表覆盖。legacy_unknown 展示待核并排除选择。数据库关联已核映射，列表不得按候选逐行回调或扫描历史。版本写入者未覆盖时禁用确认。
3. 默认不选。Select 选 1..100 个明确候选、章或全部，经服务端完整差集冻结集合。snapshot 绑定 family、child、subject、输入、教材、学年、目录、进度、覆盖版本和筛选。range_digest = SHA256([snapshot,选择方式,有序去重候选ID及语义键])。selection_token 为服务端 HMAC-SHA256 的 32 字节输出，采用无填充 base64url。密钥由 10 在受管密钥库隔离管理，签名输入为 [用途 edu-selection-2、随机 selection_id、S、actor、progress_revision、coverage_revision、selection_revision、range_digest、expires_at] 的紧凑 UTF-8 JSON。只存 key_version、输入字段及 token_digest，恒时比较。签名输入按选择行不可变，续片新建行并同事务将旧行置 consumed。响应丢失时按原 operation 绑定的 selection_id 和原 key_version 重算相同句柄，不延期、不复活、不另签。轮换保留验证和重建能力至原有效期结束，密钥不可用则零写，既有收据仍可读，失效后重新选择。凭据绑定 actor 和范围，有效 15 分钟，仅请求体传送。取消选择只使未使用余量失效。过期须重新取差集并主动选择，不能将新条目混进旧选择。
4. 家长明确选发生时间且 confirmed_learned=true，每次只处理展示的 next_count=min(100,count)，review_opt_in 默认 false。06 调用 04 的 commit_backfill(ActorScope,BackfillChunk) → ChunkResult。04 持有同一短事务，06 通过 04 定义的回调在该事务内锁选项并更新本域，不自行 commit，双方只写各自表。每片核范围、学习版本和差集，重复收据重放优先。来源 parent_textbook_backfill，无图无虚构题源。false 不新建或移除排期，true 仅在缺少安排时调用原确定性政策，历史只生成当前检查，不追造旧 Todo。已有进度、反馈不动，未新排期允许 review_id=null。
5. 逐原子片递增并记录本次产生的覆盖版本，原选择 CAS 前移。跨请求余量只签原未提交集合，例如 101 项按 5×20 成功后仅签剩余 1 项。BackfillConfirm.expected_revision 检查 selection_revision，expected_progress_revision 检查进度。旧凭据消费后不同操作不得再写。一次请求中断时以已保存片的真实新版本和原未决集合恢复，不能同时开放 resume 与第二张有效凭据。外部新增或删除学习、改书、进度、输入或目录变化使新写 409，旧收据只读。取消未提交余量不撤已保存。
6. 撤销提议由 04 的 compensate_backfill(ActorScope,CompensateChunk) → ChunkResult 处理，仅原有写权且为该操作发起人、明确 confirmed 的整片。核归属和预期版本。后续发生、反馈、题单选择、独立引用、非本片新增排期或无法证明安全时拒绝 in_use，转受保护纠正。安全时以补偿标记排除本片发生、仅撤本片新建且未使用的安排，保留审计与原收据，推进覆盖版本。不得硬删历史、复用的知识或既有排期。04 现有范围未授权补偿和历史读过滤，需 04/10 单列受影响 owner 与修订后启用，此前该写口关闭。

## 7. 状态、执行与失败预算

```mermaid
stateDiagram-v2
  [*] --> uploading
  [*] --> queued: 文字批
  uploading --> queued: 数量一致且已授权
  queued --> processing: 有效租约
  processing --> ready
  processing --> partial
  processing --> failed
  failed --> queued: 仅重试可恢复项
  partial --> queued: 仅未决项
  ready --> partial: 存在余量
  ready --> committed: 全部有决定
  partial --> committed: 无余量
  ready --> stale: 新输入版本
  partial --> stale: 新输入版本
  processing --> cancelled
  queued --> cancelled
  uploading --> cancelled
  partial --> cancelled
  ready --> cancelled
```

- 仅批次投影使用上述状态。旧正式快照、有效收据、已收录作答不随取消或失效删除。stale/cancelled/committed 不复活，重建另版。失败仅在剩余预算允许时重新领取。任务 checkpoint 独立于正式题源。重试前后复核输入、媒体摘要、作用域、成员、授权、冻结、租约与 attempt。BHV-025 允许归档前既有普通学习草稿确认和已上传学习收尾，禁止新输入、补录及新错题写入。清理冻结优先。
- 一批 0..9 图，错题至少 1 图，FEAT-016 尺寸/格式限制不放宽。100 个题节点包含共享父题，另报独立作答单元数。每片最多 20 个节点和 20 目标，已核父题仅以只读键跨片引用。每父最多 20 小问，第 21 个显式 needs_split。每原子片段 1..4 个目标，第 5 个另片，聚合前总量上限 400。题正文 8000 码点，单题来源及考点各 20。先按容量和编码字节拆片，遇超额保留成功范围、Continuation 和剩余未知标记。不可仅报去重后数量或将未扫描当零。达批硬上限由家长另选范围新建，未完成不自动写入。
- 新 JSON 请求及每响应含信封、游标与转义均 ≤65536 UTF-8 字节。输入超额 413，分页超额先少取并续页。单条按字段或内容片拆，单个 ContentView ≤48 KiB，最多 80 片，诗行或段落按边界续取，完整拼接后校验，超额待拆不截行。单个 MySQL TEXT 实际 ≤65535 字节，各新 JSON 列另限 48 KiB，超出拆到子行；不得拼进旧 proposal_json。列表页业务 SELECT ≤8（身份与事务控制单计）、limit+1 探尾、聚合在数据库完成，默认 20、最大 50。10 在隔离 SQLite/MySQL 5.7 按 1/100/10000 历史实测计划与响应。10-TP-04 的 10k/50k、5 万题/10 万作答另跑，不得减量。
- 旧缓存上限仍为 18 键/作业、65535 字节/键、512 KiB 合计、24 小时。新流水线只写滚动进度引用与摘要，最多 8 键、4 KiB/键，不与旧满载混跑。业务题片持久化去重，重启由库内版本恢复。调用不得在写事务内。沿用 300 秒租约和 30 秒写回保留、进程共享双请求槽、作业最多 3 次领取（含初次）。仅暂时网络/容量故障在账本余量内退避 2、8 秒，取消、越权、无效结构和过期结果不重放。失败留明示人工恢复，不依赖云响应后 CPU。
- **获批保护上限，不授权消费**。同一批所有分片/重试合计，学习最多 30 次、错题最多 20 次模型请求。单次上下文含图片折算、提示与输出预留 ≤32768 tokens，输出 ≤4096（旧阶段取更低值），单次 ≤30 秒。全批输入 ≤240000、输出 ≤64000 tokens。学习累计执行 ≤240 秒，错题转录、盲解、复核及分析合计 ≤90 秒。教材子预算按原 ADR 单来源、15 秒、去重查询 ≤6、模型查证 ≤2、外部响应 ≤256 KiB、公开模型载荷 ≤24 KiB、快照 ≤16 KiB，含冷缓存与所有重试。单次服务请求目标 p95 ≤2 秒，12 秒前结束或返回已持久化状态，模型任务独立。超限 partial/failed，禁止通过换键重置费用。
- 两链每批费用均提议 ≤300 分人民币，每个 arm × skill × trial × layer 独立整轮 ≤30000 分。按 10 在运行前冻结的模型单价清单并计图片、推理、失败和重试，向上取分。缺单价或无法预留上界不启动计费调用。此为封顶保护，无实测或付费授权。评测用 EvaluationRow，manifest_sha 指向版本/参数/提示/金标分组及成本清单。报告按 EDU-CORE-TEST-01 全部既有指标、三次分别报告，p50/p95、分母与拒绝项独立列出。真实材料、密钥、原始响应及儿童资料不入库或日志。

## 8. HTTP、游标与并发

前缀 `/api/v1/children/{child_id}/education`。所有调用带 X-Client-Capabilities 中的 education-2。成功为 `{"schema_version":"edu.2","data":…}`。先读 capabilities，404、缺版本、能力关闭或不兼容时回旧入口，不能把已提交操作换协议重发。! 表示必填查询参数，未知参数拒绝。写请求均需 Idempotency-Key，8..100 个 ASCII 字符。operation_id 就是此键，禁止嵌入个人信息。上传沿用原 POST /api/v1/media/upload-tickets 与 /api/v1/media/claims 及私有上传，旧入口仅作传输，不能绕过新 finalize/recognize 守卫。预览承接原媒体鉴权和限流，短链禁止缓存和日志；无图、越权、已清理分别拒绝。

| 方法与路径 | 请求 DTO | 查询 | 成功与 data DTO |
|---|---|---|---|
| `GET /capabilities` | — | — | 200 Capabilities |
| `POST /learning-batches` | LearningStart | — | 202 Batch |
| `POST /mistake-batches` | MistakeStart | — | 201 Batch |
| `GET /batches/{batch_id}` | — | — | 200 Batch |
| `POST /batches/{batch_id}/finalize` | Version | — | 202 Batch |
| `POST /batches/{batch_id}/recognize` | Recognize | — | 202 Batch |
| `POST /batches/{batch_id}/retry` | Retry | — | 202 Batch |
| `POST /batches/{batch_id}/cancel` | Version | — | 200 Batch |
| `GET /batches/{batch_id}/questions` | — | limit, cursor, !revision, subject_id | 200 QuestionPage |
| `GET /batches/{batch_id}/questions/{question_id}` | — | !revision | 200 QuestionDetail |
| `PATCH /batches/{batch_id}/questions/{question_id}` | QuestionEdit | — | 200 Batch |
| `GET /batches/{batch_id}/questions/{question_id}/fields/{role}` | — | !revision | 200 FieldValue |
| `GET /batches/{batch_id}/questions/{question_id}/sources` | — | limit, cursor, !revision | 200 SourceRefPage |
| `GET /batches/{batch_id}/questions/{question_id}/sources/{source_id}/preview` | — | !revision | 200 PreviewLink |
| `GET /content/{content_id}` | — | part | 200 ContentView |
| `GET /occurrences/{occurrence_id}/sources` | — | limit, cursor | 200 LearnedEvidencePage |
| `GET /lists/{list_id}/entries` | — | limit, cursor | 200 ListEntryPage |
| `GET /batches/{batch_id}/aggregates` | — | limit, cursor, !revision, subject_id | 200 AggregatePage |
| `GET /batches/{batch_id}/aggregates/{aggregate_id}` | — | !revision | 200 AggregateDetail |
| `GET /batches/{batch_id}/aggregates/{aggregate_id}/members` | — | limit, cursor, !revision | 200 MemberPage |
| `GET /batches/{batch_id}/aggregates/{aggregate_id}/points` | — | limit, cursor, !revision | 200 PointPage |
| `GET /batches/{batch_id}/aggregates/{aggregate_id}/resolutions` | — | limit, cursor, !revision | 200 ResolutionPage |
| `PUT /batches/{batch_id}/aggregates/{aggregate_id}/draft` | DraftChange | — | 200 Batch |
| `GET /batches/{batch_id}/aggregates/{aggregate_id}/draft` | — | !revision | 200 DraftView |
| `POST /batches/{batch_id}/confirm` | LearningConfirm | — | 200 SaveReceipt |
| `GET /receipts/{operation_id}` | — | — | 200 SaveReceipt |
| `POST /receipts/{operation_id}/actions` | ContinueSave | — | 200 SaveReceipt |
| `GET /batches/{batch_id}/mistake-results` | — | limit, cursor, !revision, outcome, subject_id, !decision_revision | 200 MistakeEntryPage |
| `GET /batches/{batch_id}/mistake-results/{item_id}` | — | !revision | 200 Observation |
| `POST /batches/{batch_id}/mistake-results/{item_id}/decisions` | Decide | — | 200 MistakeEntry |
| `GET /mistakes` | — | limit, cursor, subject_id, concept_id, unmatched, review_state, from, to, group_by | 200 MistakeCardPage |
| `GET /mistakes/{mistake_id}/attempts/{attempt_id}` | — | — | 200 Observation |
| `GET /mistakes/{mistake_id}/attempts/{attempt_id}/fields/{role}` | — | — | 200 FieldValue |
| `GET /mistakes/{mistake_id}/attempts/{attempt_id}/links` | — | limit, cursor | 200 StudyReferencePage |
| `POST /mistakes/{mistake_id}/attempts/{attempt_id}/actions` | AttemptAction | — | 200 ActionReceipt |
| `GET /progress` | — | limit, cursor, subject_id | 200 ProgressPage |
| `GET /progress/{progress_id}/chapters` | — | limit, cursor, !revision | 200 ChapterPage |
| `POST /progress/{progress_id}/decisions` | ProgressChange | — | 200 Progress |
| `GET /progress/{progress_id}/candidates` | — | limit, cursor, !revision, chapter_id | 200 BackfillCandidatePage |
| `POST /progress/{progress_id}/selections` | Select | — | 201 SelectionReceipt |
| `POST /progress/{progress_id}/confirm` | BackfillConfirm | — | 200 SaveReceipt |
| `POST /progress/{progress_id}/corrections` | UndoBackfill | — | 200 SaveReceipt |
| `GET /lists` | — | limit, cursor, subject_id | 200 ListSummaryPage |
| `POST /progress/{progress_id}/selections/cancel` | CurrentSelection | — | 200 CancelledSelection |
| `GET /mistakes/{mistake_id}/attempts` | — | limit, cursor | 200 AttemptPageItemPage |
| `GET /mistakes/{mistake_id}/attempts/{attempt_id}/sources` | — | limit, cursor | 200 SourceRefPage |
| `GET /mistakes/{mistake_id}/attempts/{attempt_id}/eligibility` | — | — | 200 Eligibility |

资源版本约定如下。

- GET 的 revision 是材料输入或进度版本，decision_revision 单独绑定核对结果版本。Decide.expected_revision 取 decision_revision，expected_input_revision 取输入版本。AttemptAction.expected_revision 取对应作答 revision。旧作答经 Observation.legacy=true 降级时允许无材料键及题版本，保留原详情和原来源预览入口。
- DraftChange、LearningConfirm、Version、Recognize、Retry、QuestionEdit 的 expected_revision 取输入版本。Retry 的空 question_ids 只重试同一输入中所有可重试的未决题片，非空只能选未决子集。DraftChange 编辑已有内容还须 expected_content_revision，未有内容或非编辑命令为 null。修改后先读 Batch 获取当前提案版本，各页必须按同一草稿快照合并。
- ProgressChange、Select 取进度版本，CurrentSelection 取选择版本，UndoBackfill 取待纠正原收据版本。ContinueSave 的路径与 prior_operation_id 必须相同，expected_revision 取原收据当前版本。请求未携带的主体、材料、版本和已授权操作一律由服务端绑定，不能用猜测默认值替代。

### 游标

- 使用 platform.pagination 的版本化 codec，游标 1..1500 字符。作用域含家庭、孩子、角色可见性、资源 ID、版本、过滤条件、排序和快照摘要。锚点只放非敏感排序键，校验键数、类型、范围和归属；不把 base64 当签名或授权。过滤变化、重分、编辑、增加、删除或安排版本变化须刷新，旧页无重复拼接。空页及末页 next_cursor=null。页长 1..50，不接受 offset。
- 全序均以唯一行 id 收尾。题/核对项按 reading_order，来源按 ordinal，聚合按 first_order，成员按 reading_order、target_id、point_code、source_id，考点按 code、support_group，resolution 按 target_id，内容表按首录序，列表和进度按 subject_id、id，目录按 chapter_order、entry_order，已学证据按题序和来源序。未注明均升序。错题及作答按 occurred_at、id 降序；时间窗 [from,to)，按知识分组时每个已核 concept 一行关联，未匹配单列，先按 group_id 升序、组内时间倒序。group_count 为过滤后组内去重题数，total_questions 跨组去重。unmatched=true 与 concept_id 互斥。旧 state 不映射订正或 review_state。
- 每页重新鉴权并在同一读快照计算行与计数，预览回看历史只限仍有有效授权关系的不可变快照。默认页仅给摘要、版本与计数，详情按角色、来源、内容片取。故障和晚到页不能冲掉当前选择。

### 事务与错误

- 写锁按 family → child → 相关 job → submission → 进度/选择或聚合/作答 → operation → 身份/正式写入与片收据，同层按 ID 排序，省略无关对象。单独 claim 不反取上层锁，外呼前释放事务。SQLite 使用已有 BEGIN IMMEDIATE，MySQL 5.7 采用行锁、唯一键和 CAS。冲突回滚后重读，不因唯一键异常而无条件成功。
- 先鉴权及核对主体、资源归属，再查同家庭操作键与输入摘要。摘要为 SHA256(UTF-8 紧凑 JSON [协议、方法、实际路径、actor、规范请求])，键排序，默认值展开，集合按 ID 排序且拒绝重复，有序数组保序，时间统一 UTC，保留正文原样，敏感选择凭据只参与摘要。重复键须同 actor、孩子、命令、路径、摘要，重放已落收据，不因自身写入导致的版本变化拒绝。不同请求 409，不跨权限返回。新键才检查当前版本和所有条件。首片前固定 operation 与请求范围，片后同事务推进收据与余量。收到超时先查原操作；resume 使用新键及当前收据版本和原操作 ID，只允许未决范围。过期或删除后的敏感内容不复活。GET 收据不下发新授权，凭据重放依旧受消费与失效守卫。
- Error 使用现有 error.code/message 加匿名 request_id、retryable。401 unauthenticated，403 forbidden，跨域或伪造资源 404 not_found。409 stale_revision、selection_conflict、idempotency_conflict、client_upgrade_required、capability_unavailable、consent_required、in_use、job_busy。410 gone 为已失效预览或选择。413 needs_split，422 invalid_input、invalid_cursor、invalid_evidence，429 rate_limited，503 lookup_unavailable / dependency_failed，500 internal_error。仅限明确可重试的 429、503 和临时网关失败最多重放两次同键，job_busy 先读状态。题级失败返回 200 和具体 issue，外部查证失败不冒充无匹配。错误响应不回显输入。

## 9. ER、迁移与兼容

下表给出物理列提案，供 10 对照真实 Schema 后编写唯一 expand 迁移。全部新增，除非明确说“旧”。非生产 DDL。

```mermaid
erDiagram
  learning_submissions ||--o{ edu_inputs : versions
  edu_inputs ||--o{ edu_pages : freezes
  edu_inputs ||--o{ edu_questions : locates
  edu_questions ||--o{ edu_sources : owns
  edu_sources ||--o{ edu_support : proves
  edu_targets ||--|{ edu_support : requires
  edu_targets ||--o{ edu_members : belongs
  edu_aggregates ||--|{ edu_members : groups
  edu_operations ||--o{ edu_save_lines : receipts
  knowledge_occurrences ||--o{ edu_occurrence_sources : preserves
  mistake_attempts ||--o| edu_attempt_details : extends
  edu_directories ||--|{ edu_entries : ordered
  edu_progress ||--o{ edu_selections : freezes
  edu_selections ||--|{ edu_selection_items : chooses
```

**约定。** 表名补前缀 edu_。每个租户表隐含 S=(family_id:V80,child_id:ID) 及 id:ID PK、created_at:T，S 也是每个 U 唯一键、I 索引的前缀，另有 U(S,id) 供子 FK。例外为明确标注的全局定义与操作键。ID=V36，Vn=VARCHAR(n)，H=CHAR(64) 小写 SHA256，N=非负有符号 INT，R=1..2147483647 INT，B=布尔，T=UTCDateTime，J(X)=TEXT 校验为 X 且 ≤48 KiB。? 仅该列可空，其余 NOT NULL，无隐含默认。状态为同名 DTO 枚举，未列外部的状态仅限本节。ID/键/摘要精确二进制比对，MySQL 保持外键字符集及排序规则一致。新字符串索引优先 ASCII 摘要或紧凑数字键，长复合键按实际 InnoDB 字节限额验证，不截前缀做唯一性。5.7 不靠 CHECK 执行语义，必须 DTO + 服务守卫并双库反例。

**引用。** 表中 → 为真实 FK 到 id，租户内新表之间使用 (S,外键) → (S,id)。S 中 child_id → children.id，服务及事务另验该 child.family_id。旧表外键指原 PK，按所属提交/题/记录/孩子重核 S。submission_id → learning_submissions，subject_id → subjects，concept_id → knowledge_concept_definitions，knowledge_id → knowledge_items，occurrence_id → knowledge_occurrences，record_id → learning_records，review_id → review_items，commit_id → learning_commit_receipts，均为 ID。持久对象默认 RESTRICT，所属纯子行在下文明确时 CASCADE。每个子 FK 均加 S 前导检索索引，旧 PK 单列引用另备数据库所需 FK 索引。旧 FK 保持原字符集及排序规则，服务端再逐字节验证 ID。operation_id 单独用 ASCII 二进制排序和 SQLite BINARY，双库必须实测 A/a 区分及合法重放。动态 JSON 内引用不作外键，按关系行或冻结白名单复核。

投影去重规则：结构快照保留当时事实，字段相同的当前状态按列及关联记录重算，不能从历史 JSON 回写权限、主键、订正或排期。inputs 保存每版，active 在原提交行锁及版本 CAS 下切换。S 以外的跨域 FK 只在迁移中用表名引用，不形成 Python 反向 import。operations 与 operation_parts 是各命令的统一幂等索引及恢复记录，拟由 10 在现有持久化层提供受限登记接口，不拥有业务决定；每命令只允许对应领域在本事务写入。旧学习/错题正式收据继续是正式结果权威。新增共享路径需 10 的具名修订和确认。

### 9.1 01 材料，03 解析，04 聚合

| 表 | 额外列 | 唯一与访问 |
|---|---|---|
| inputs | submission_id, revision:R, proposal_revision:N, decision_revision:N, actor_id:ID, authorization:V24, digest:H, phase:V24, text_snapshot:V4000?, issue:V40?, continuation:J(Continuation)?, active:B | U(submission_id,revision)，I(submission_id,active,revision)。当前指针由 submission 锁下切换，单批最多一个 active。发生/创建时间仍归原提交 |
| books | input_id:ID→inputs, subject_id, snapshot:J(BookSnapshot)?, binding_digest:H, issue:V40? | U(input_id,subject_id)，缺绑定须给原因 |
| pages | input_id:ID→inputs, media_id:ID→submission_media, ordinal:R, snapshot:J(SourceSnapshot) | U(input_id,ordinal)，U(input_id,media_id)，I(media_id,input_id) |
| questions | input_id:ID→inputs, question_id:ID, parent_id:ID?→questions, reading_order:R, locator:V80?, subject_id?, subject_resolution:V24, transcription_status:V32, statement:V8000?, issue:V40? | U(input_id,question_id)，U(input_id,reading_order)，I(input_id,subject_id,reading_order,id)，I(parent_id,reading_order,id)。parent_id 指同版物理行 |
| sources | question_row_id:ID→questions, page_id:ID?→pages, ordinal:R, source_ref:J(SourceRef) | U(question_row_id,ordinal)，I(question_row_id,ordinal,id)，source_id=id，页为空仅文本 |
| fields | question_row_id:ID→questions, role:V24, value:J(FieldValue) | U(question_row_id,role)，同版不可改 |
| runs | input_id:ID→inputs, job_id:ID→agent_jobs, stage:V40, shard:R, fingerprint:H, state:V16, generation:R, lease_until:T?, attempts:N, issue:V40?, input_tokens:N, output_tokens:N, cost_fen:N, elapsed_ms:N, model_calls:N, lookup_calls:N | U(input_id,stage,shard,fingerprint)，I(job_id,state,shard,id)。queued/running/succeeded/failed/cancelled，计费前锁输入累计预留 |
| targets | input_id:ID→inputs, proposal_revision:R, subject_id, ordinal:R, semantic_key:H?, content_id:ID→contents, proposal:J(TargetProposal), resolution:J(Resolution) | U(input_id,proposal_revision,ordinal)，I(input_id,proposal_revision,subject_id,semantic_key,id)。target_id=id |
| support | target_id:ID→targets, question_row_id:ID→questions, source_id:ID→sources, support_group:ID?, point_code:V80?, edge_digest:H, reading_order:R | U(target_id,edge_digest)，摘要含题/来源/组/考点（含 null）。I(target_id,reading_order,source_id,id)，I(source_id,target_id) |
| aggregates | input_id:ID→inputs, proposal_revision:R, first_order:R, subject_id, semantic_key:H?, concept_id?, state:V24, summary:J(AggregateDetail) | U(input_id,proposal_revision,first_order)，I(input_id,proposal_revision,subject_id,first_order,id)，I(input_id,proposal_revision,first_order,id)。aggregate_id=id |
| members | aggregate_id:ID→aggregates, target_id:ID→targets, proposal_revision:R | U(target_id,proposal_revision)，I(aggregate_id,target_id,id)。成员证据由 support 边 join，不存来源数组并集 |
| edits | aggregate_id:ID→aggregates, revision:R, actor_id:ID, expected_input:R, expected_proposal:R, patch:J(DraftChange)?, state:V16, updated_at:T | U(aggregate_id)，edited/stale/consumed。旧 learning_edited_drafts 不覆盖，已用空稿保留单调版本 |

### 9.2 02 内容、04 正式写入与收据

| 表 | 额外列 | 唯一与访问 |
|---|---|---|
| definition_map（非租户表，仅规范定义，id、created_at 同上） | scope_key:V80, subject_name:V40, signature_version:R, semantic_key:H, concept_id, original_signature:H, reviewed:B | U(scope_key,subject_name,signature_version,semantic_key)，I(scope_key,subject_name,concept_id)。仅明确唯一且已复核的映射入表，未映射按旧读。不得含儿童证据 |
| contents | revision:R, kind:V16, template_version:R, digest:H, part_count:R | I(kind,revision,id)。内容实例不可变，新版本新 id，content_id=id |
| content_parts | content_id:ID→contents, part:R, value:J(ContentView) | U(content_id,part)，随 contents CASCADE |
| lists | subject_id, group_digest:H, book:J(BookSnapshot), kind:V16, unit:V80?, theme:V80?, next_order:R, revision:R | U(subject_id,group_digest)，I(subject_id,id) |
| list_members | list_id:ID→lists, knowledge_id, first_order:R, active:B | U(list_id,knowledge_id)，U(list_id,first_order)，I(list_id,active,first_order,id) |
| list_occurrences | member_id:ID→list_members, occurrence_id, content_id:ID→contents | U(member_id,occurrence_id)，I(occurrence_id,member_id) |
| operations | actor_id:ID, operation_id:V100, command:V48, resource_id:ID, digest:H, state:V16, revision:R, next_chunk:R, request_digest:H, response_status:R, expires_at:T? | **U(family_id,operation_id)**，I(actor_id,created_at,id)。state 沿用 SaveReceipt，非提交命令以 committed 表示已完成，resource_id 按命令解析并核验，操作单据按发起域持有 |
| operation_parts | operation_row_id:ID→operations, role:V16, part:R, fragment:TEXT | U(operation_row_id,role,part)，随主行 CASCADE。role=request/response，每片 ≤32 KiB，最多各 3 片，规范数据按 UTF-8 完整边界分片。只存已校验命令与收据，敏感选择令牌只保留摘要及可重建句柄，禁止存原始模型载荷 |
| save_lines | operation_row_id:ID→operations, ordinal:R, chunk:R, aggregate_id:ID?→aggregates, candidate_id:ID?→candidates, state:V24, issue:V40?, commit_id?, record_id?, knowledge_id?, occurrence_id?, review_id? | U(operation_row_id,ordinal)，I(operation_row_id,chunk,ordinal,id)，I(commit_id,id)。两种 item 引用恰选一，逐行可定位，不依赖 review_ids 下标 |
| events | submission_id, subject_id, event_digest:H, identity_key:V120, occurrence_id, commit_id, origin:V32, covered:B, semantic_key:H?, active:B | U(subject_id,event_digest,identity_key)，U(occurrence_id)，I(subject_id,semantic_key,active,covered,id)。event_digest 取冻结的原事件键，跨操作/分片不变。反向读取须排除已补偿行 |
| occurrence_sources | occurrence_id, support_id:ID→support, point_id:ID?→knowledge_exam_point_definitions, content_id:ID→contents | U(occurrence_id,support_id)，I(occurrence_id,id)。补录由选择和目录出处关联，不造此行 |
| coverage_clock | subject_id, revision:N, reconciled:B | U(subject_id)，未核齐旧集合前禁止将缺行当作确定缺项 |
| reversals | original_commit_id:ID→learning_commit_receipts, operation_row_id:ID→operations, actor_id:ID, reason:V40 | U(original_commit_id)，U(operation_row_id)，仅补录，保留受保护历史 |

复用旧知识定义的 scope_key/subject_name/definition_signature 与 concept_code 两个唯一键、知识项的 family/child/subject/identity_key 唯一键、观察点知识+考点唯一键及证据 occurrence+point+fragment_key 唯一键。复用旧 learning_resolution_slots、learning_commit_receipts 的原唯一键。segment_key 由事件、输入版本、命令、片选项有序摘要生成，单片将 ≤20 个槽和显式边转为原服务输入。不同片/操作最终仍由 events 和现有知识唯一键兜底。旧 source_index 只在片内有效，不作为跨片引用。

### 9.3 05 错题，06 教材进度

| 表 | 额外列 | 唯一与访问 |
|---|---|---|
| mistake_inputs（旧表） | subject_id 从 V36 NOT NULL 放宽为 V36?，旧行不改；新增 contract_version:V12?，旧行为 null | 原 PK 及索引保留。只有 edu.2 才允许缺 hint，已收录 mistake_questions.subject_id 仍必填 |
| mistake_entries | input_id:ID→inputs, question_row_id:ID→questions, reading_order:R, subject_id?, outcome:V24, decision_revision:R, attempt_id:ID?→mistake_attempts, observation:J(Observation) | U(input_id,question_row_id)，I(input_id,outcome,reading_order,id)，I(input_id,reading_order,id)，I(input_id,subject_id,reading_order,id)。item_id=id，撤回后清除当前引用 |
| attempt_details | attempt_id:ID→mistake_attempts, entry_id:ID→mistake_entries, event_id:ID, evidence_digest:H, subject_id, revision:R, corrected_at:T?, snapshot:J(Observation) | U(attempt_id)，U(event_id,entry_id)，I(subject_id,evidence_digest,id)。随作答 CASCADE。仅存不可变观察，动态订正/复习/权限与版本从权威记录实时投影 |
| attempt_sources | attempt_id:ID→mistake_attempts, source_id:ID→sources, ordinal:R | U(attempt_id,source_id)，I(attempt_id,ordinal,id)，I(source_id,attempt_id)。随作答 CASCADE，绘图时再验材料归属 |
| directories | subject_id, book:J(BookSnapshot), directory_revision:H, proof:J(DirectoryProof)?, status:V32 | U(subject_id,directory_revision)，I(subject_id,status,id)，仅有完整证明才可用于补录 |
| entries | directory_id:ID→directories, entry_digest:H, chapter_order:R, entry_order:R, semantic_key:H?, concept_id?, detail:J(DirectoryEntry) | U(directory_id,entry_digest)，U(directory_id,chapter_order,entry_order)，I(directory_id,semantic_key,chapter_order,entry_order,id) |
| progress | subject_id, book_digest:H, directory_id:ID?→directories, source_target_id:ID?→targets, proposed_order:R?, confirmed_order:R?, revision:R, status:V32, updated_at:T | U(subject_id,book_digest)，I(subject_id,id)，book_digest 含教材、学年、学期、偏好版及目录版 |
| candidates | progress_id:ID→progress, progress_revision:R, coverage_revision:N, snapshot:H, entry_id:ID→entries, semantic_key:H, chapter_order:R, entry_order:R, coverage:V16 | U(progress_id,snapshot,entry_id)，I(progress_id,snapshot,chapter_order,entry_order,id)，I(progress_id,snapshot,semantic_key,id)，candidate_id=id |
| selections | progress_id:ID→progress, actor_id:ID, progress_revision:R, coverage_revision:N, snapshot:H, range_digest:H, key_version:V36, token_digest:H, expires_at:T, state:V16, revision:R, next_ordinal:R, operation_row_id:ID?→operations | U(token_digest)，I(progress_id,state,expires_at,id)，selection_id=id，active/claimed/consumed/expired/cancelled/stale，过期不自动续时 |
| selection_items | selection_id:ID→selections, candidate_id:ID→candidates, semantic_key:H, ordinal:R | U(selection_id,semantic_key)，U(selection_id,ordinal)，I(selection_id,ordinal,id)，随选择 CASCADE，正式引用保留时禁止清理父行 |

- 旧 mistake_attempts 的 family/child/input_id/input_revision/source_item_key 唯一键保持，source_item_key = SHA256([服务端题键,冻结范围摘要])，存 64 位小写十六进制，不取展示号。mistake_sources.media_id 按同一 submission_media 重验。事件按同孩子、上海发生日、授权模式、材料、指定范围、逐题证据及另记 nonce 去重；同像素不同文件不增加独立错误证据。原始题面哈希只提示相似，不自动合并题库 Question。普通回看现有错题及关联不要求伪造新题键。
- 清理时由现有 owner 先冻结并检查引用，按子到父清除未决/已获准删除的关联，再删除源页/输入并交原媒体清单处理。删除单题或撤作答先摘当前关联和对应私有作答，保留仍用的父题和共享页。独立学习、其他题与已提交片段不随取消删除。新子表不能使旧删除流程失效，旧父表 CASCADE 前先清 RESTRICT 引用，已删除对象回执仅返回失效，不回显原文。过期令牌、缓存按期限清理，未提交候选无引用时随原草稿清理。授权保留期内已确认快照受原学习、错题、档案/家庭删除政策保护，无新增永久保留承诺。10 须覆盖 data_management、原媒体和档案删除验证。
- 在既有 0035 精确版本检查基础上，10 先提供可同时识别旧版和指定 expand 版且逐项校验列、索引的兼容版本，再串行迁移和双读。禁止 revision>= 放行。旧 writer、旧作业消费者全部停写并验证 readiness 后才启用 edu.2，包括 subject_id=null 新写。旧请求只走原 DTO 与授权。具名同源路由仍包括 POST /api/v1/submissions、/api/v1/submissions/photo-drafts、/api/v1/submissions/{submission_id}/confirm、/api/v1/children/{child_id}/mistake-inputs、/api/v1/mistake-inputs/{sid}/recognize、/api/v1/mistakes/{qid}/learning-command。学习旧 manual_confirm/auto 和选择旧 numbers/regions/marked/all/manual/assisted 不升权。对 edu.2 混批，不经旧单科处理函数和旧 worker。旧批无题号、未核单科或缺坐标时按历史原样，未知过程、首错与旧 null 标 legacy_unknown。旧草稿、旧收据、编辑版本、手填和已确认授权原样保留。旧 confirm 只可处理可无损投影的原计划余量。旧材料 12 条要点/考点、名称 100、ID 36、每次 40 份等上限独立保留，超限、混科无法表达或未决新类型返回 client_upgrade_required，禁止截断再写。
- 兼容读可按原角色展示安全摘要，关闭新开关后禁止新写但保留受控历史读取、任务收尾与已存收据。旧版本看不懂已有数据时停写并停留在兼容版本，不回滚到未识别 Schema 的旧 writer。出现跨域、串题、误收、重复进度、媒体误删或保护摘要变化立即停新能力，按 10 恢复演练复核。新客户端交付后第 7 日由 10 盘点旧客户端、活动草稿与回退证据，未清零时记录续期，不能删旧数据或直接 drop。

## 10. 扩展、反例与验证

- 内容模板由 knowledge 以 kind + template_version 注册。新模板须有严格读写、旧版适配、逐字段证据、容量、未知类型与卸载回退测试，按 kind 仅记匿名计数。MCP 适配由 agent_processing 管理，接口可扩展，实际工具准入关闭，新增须独立审批、隐私出站捕获、来源重放、预算与卸载验证。新学段 closed，五主题迁移和独立错题排期 deferred。
- 先用[合成结构与业务反例](../evidence/education-20261212/EDU-00/examples-02.json)核对结构，按 00-TP-01..05 加入 Pydantic、JS、跨题与跨孩子、并发、数据库和容量行为测试。另测 01 的重号和 21 问、02 六类成对反例、03 D1..D9、04 逆序考点与描述式分合、05 答案对过程错和错题订正、06 101 项及补偿、07/08 切换与回看。不可把 JSON 校验、已有通过或提案当作这些测试的结果。无新金标，无调整 EDU-CORE-TEST-01 的门槛。
