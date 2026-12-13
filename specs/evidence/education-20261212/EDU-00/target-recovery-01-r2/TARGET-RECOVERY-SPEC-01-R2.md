# TARGET-RECOVERY-SPEC-01-R2 · 有界重领与原件复验

Status: DRAFT · 2026-12-13 · R3 · 待独立设计增核、用户具名批准

审批对象为[原案](../target-recovery-01/TARGET-RECOVERY-SPEC-01.md)及本稿 ADR/ER/PORT-TARGET-RECOVERY-01-R2。下文替代原案 §4–5 中生成/领取、摘要、查证预留、混合终态与 §9 路径、预算的对应部分。原两表不变，不增加自由 stage、外部路由、模型授权、自动资格或云执行承诺。原件 [3dbb2132](../target-recovery-01/DRAFT-TARGET-RECOVERY-01.sha256) 保留。批准人、时间及消息待填。[R1 五项](../../REVIEW-EDU-TARGET-RECOVERY-DESIGN-R1.md) 未关闭。

## 1. TR-R1-01 · 真实处理入口和完成依据

旧 AnalysisWorker.process_one 排除全部 edu，旧 AnalysisProposal 和 review_step 不能接学习目标生成。保持原排除和循环。新增下列一次性内部运行边界，唯一入口由 10 在 bootstrap/app.py 创建 worker 时调用 bootstrap/education.py 的 build_learning_recovery 构造，依赖未满足返回 None。只向受信本地任务调用方注入，不挂 HTTP、不自动放进 run、review_step、请求后线程、定时器或云函数。原已批准云执行器及云缩容另验。

- 10 agent_processing/worker.py 增 `async process_one_education_learning(self) -> bool`。未装配、未 ready、版本不兼容、无可领取工作时 False、无副作用。以已授权本地任务范围 S、job、submission、input 为候选，扫描只取候选键、按 available_at,created_at,id LIMIT 1，不先锁 job。01 提供 `claim_located_learning(db, *, now) -> LearningLease | None` 复核范围。原子父锁顺序严格为 family → 非 local 的 member/binding → child → job → submission → active input → 计划/片。仅同户同孩子、发起人有效、已授权 learning、有效定位封口、无取消/删除、非终态、到期可领的 queued 或已过期 running（不抢活租约）。原提交 queued/analyzing 与活动输入 queued/processing 的配对须一致。在同锁核 attempt < min(3,max_attempts)、三钟和媒体，CAS 加一并设 running、analyzing、processing 和 300 秒 lease。耗尽只落原失败终态，不继续选同一耗尽项。提交后新 Session 回读真实 DB lease，避免时间精度差异。LearningLease=(InputBinding,input_id,decision_revision,L)，L 沿原案，绑定实际 job、attempt、lease、expected_cancel_revision。领取过期但尚无 schedule 时，从已核定位构建初始计划。该入口只负责定位后，定位执行者在原有效租约已完定位时从同一运行函数接入，不二次领取。
- 10 agent_processing/pipeline.py 独立 `run_located_learning(claim:LearningLease, generator:LearningTargetGenerator, host:LearningRecoveryHost) -> None`。agent_processing/completion_contracts.py 定义固定 host 协议，bootstrap/analysis_completion.py 实装下列计划、读片、计量、写片、恢复、解析与最终发布协作。只由宿主开启短事务并提交，工作者不导入 bootstrap。01 提供锁内 begin/resume/claim/reserve/accept/finish/fail，02/03/04 各写本域，不自行提交。无原件的旧前缀、拒绝处理的异常或配置不可恢复走明确失败，不能继续领取死循环。
- 10 agent_processing/stage_contracts.py 和 stage_provider.py 限定 `LearningTargetGenerator.generate(request:GenerationRequest, *, images:tuple[BoundImage,...], deadline:float) -> CompletedGeneration` 为 async。只有固定 `education_targets_v1` 适配器或显式 test 本地合成适配器，均不得由客户端指定。GenerationRequest 是只读内部值 (request_digest:H, generator_version:ID, shard:R, subject:已核学科名, questions:1..20 有序别名节点)。每节点=(q_alias,可见任务文字,允许的 s_alias/角色/原文片段/图框，单独只读的直接父题干及图背景)。原真实 ID、儿童身份、令牌、路径、旧作答、批注和订正不得混入别名或出站参数。被授权的题图仅可走原专用图像通道，非 MCP。父背景不得生成独立目标或替代子题直接依据。
- 严格响应体只含 `items`（1..20）和 `continuation`（必有且值为 null 才能接受），无额外属性。每项由 `question_aliases,source_aliases,kind,object,action,conditions,goal,boundary,focus,content` 组成。别名为 q1..q20、s1..s400 的已签发子集，去重、有序且分别 1..20 个。沿 TargetProposal 对字段长度、类型和 focus 的限制，content 沿六种 Content 严格联合，kind 一致。所有嵌套 source_ids 使用同片可验证别名，focus.support_group 仅允许片内 g1..g20，宿主分配真实组键。别名基于固定物理题/来源顺序分配，不接受模型生成的 actor、batch、版本、科目、目标/内容 ID、身份归属或任何可信标志。拒绝未知字段、重复 JSON 键、非有限数、非法类型、无直接来源、其它题借边、截断与额外未处理输出。所有独立题至少被有效目标覆盖，题序、点证据、来源、字段及完整内容复核后，宿主生成目标键，02 分片写实际内容返回 id，再形成原 TargetProposal 和精确 ResolveRequest 原件。
- `CompletedGeneration=(request_digest:H,stage_revision:ID,items:tuple[ValidatedCandidate,...],finish:Literal["completed"])` 只由受信适配器在**实际供应响应元数据**为 completed、无 incomplete_details、拒答、工具调用、续点或截断、恰一完整结构化文本、输出通过严格校验并与本次真实请求匹配后创建。finish 是内部结果类型，模型输出无此字段。缺状态、任意 true、空对象、未知响应、多段拼接、输出过限或超时都不能产生该结果。沿原 StageFailure 分开 config、capacity、incomplete、validation 与暂时网络故障，错误日志不得带原文或模型响应。模型单次 ≤30 秒、输出 ≤4096 tokens、上下文含图和预留 ≤32768、输入 JSON ≤512 KiB，≤9 图，先用更紧的原限额。受信离线实现仅用于合成测试。未绑定参数清单、真实提示/Schema、模型及价目、原有授权和实际受支持触发器时禁止真实调用。不能以合成实现冒充上线能力。

### 图像、几何与权限

01 的 ImageRef 只有原 media_id、题键、页序、角色、可空 quote、uploaded_1000 框及 transform_version。FieldValue 只有角色、值、来源、作者。PageImage/SourceSnapshot 另有尺寸、版本、原字节与解码像素摘要及变换。diagram 没有逐边真值。01 的定位、readable、图片存在、图框、引用“图一”、单独的 AB、模型给的 visible_edges/relations 或可信布尔，均不能证明边、闭合或共线关系。

1. 10 在 01 _lease/_pages 同锁核授权和该批 submission_media.id，只用原 media_store.materialize 的受控上下文获取本批对象。事务外校上传字节、尺寸、EXIF 朝向后的解码像素、版本和变换，与原快照精确比对后按顺序绑定 BoundImage=(page_alias,受控本地句柄,原页快照摘要,别名框列表)。损坏、更换媒体、删除、模糊、不可解码或变换缺失不得为有效几何依据。离开调用上下文释放临时材料，写回前同锁重验，禁止长期缓存路径、图或原响应。
2. 本案只消费已有可核的同题明示文字关系。02 在 content_templates 中逐声明核原题任务与明确原文字证，03 在查证、定义映射前核同一材料全题、明确端点/关系和内容，04 每次确认按原授权再核。原文提供的明确陈述只能支持该陈述，不证明图中另有边。无独立证据的图形描述保持可编辑待核与 unknown_edges，不能进入已核定义、自动等价或教材覆盖。不得把有图的题一律当作已核或一律忽略文字可证部分。既有家长首次定义确认和已学授权仍分开，不能用自动或单次确认越过原资格。
3. 本稿不批准新增逐边事实、视觉验证者或图形判定。如要将无明示文字的图变为可验证证据，须单独审批 **GEOMETRY-EVIDENCE-SPEC-01**，当前仅标识依赖。至少需要独立于生成候选的原图核验、逐边/关系及端点、局部清晰度、页版与变换、真实题/来源、验证者与版本、歧义和冲突状态、可重读绑定与清理，不能藏入 quote 或私有布尔。本次此类新增验证调用预算为零。未来获批的视觉复核也必须在全批原 30 次、240 秒、tokens 与费用内预留，不挪用教材查证次数。真实图形效果、66 图和三次评测另验。

## 2. TR-R1-02 · 跨代际可重算

替代原先调用方直接传 request_digest 的 GenerationPiece。生成器版本由 10 受控发布清单唯一确定，同一计划同一份配置。10 同时提供当前可复原的生成器、提示、别名算法、Schema 与非敏感模型配置内容，按规范序列化实际内容计算摘要，不能仅从旧行抄 hash。旧配置无法重新取得或不再允许时拒恢复。原模型密钥、用户凭据不入摘要材料。

```text
Config = (generator_version:ID, prompt_sha:H, schema_sha:H, model_config_sha:H)
GenerationPiece = (question_ids:tuple[ID,...])
GenerationRef = (id,shard,question_ids,initial_attempt,request_digest,output_count?,output_digest?)
begin_generation(db,binding,L,*,pieces:tuple[GenerationPiece,...],config:Config) -> tuple[GenerationRef,...]
resume_generation(db,binding,L,*,config:Config) -> tuple[GenerationRef,...]
```

01 重读原 job、actor、媒体、输入、原题定位、三钟，所有片 initial_attempt 一致，1≤initial_attempt≤本次 L.attempt≤3。初建取 L.attempt；恢复只取原行的 initial_attempt 与有序切片，拒绝换片、断序和重复。01 从真实 locate_complete 取 fingerprint 复验完整定位。按独立题原序切同科连续片，总片数≤100，问答节点及直接父上下文各依原合同限制，不能为分科重排。每片 source_sha=H([逐题物理键与业务键、题版本、题序、父键、科目与判定、转录状态和问题、原任务文字、按角色排序的字段、按来源序的物理来源与引用、父题合法背景、相关各页按页序的 SourceSnapshot、文本快照摘要])。数组内使用固定 DTO JSON，缺项显式 null，排序相同时用物理键的原始字节裁决，敏感原文仅在内存计算。对外只给已准入视图。

```text
B = [1,[family_id,child_id],actor_id,batch_id,input_id,revision,input_digest,
     p+1,decision_revision,cancel_revision,authorization,job_id,initial_attempt,
     locate_complete.fingerprint]
request_digest = H([B,shard,question_ids,source_sha,generator_version,prompt_sha,schema_sha,model_config_sha])
schedule = H([B,片数,全部按片号有序的 request_digest])
```

01 在初建和恢复都亲自计算并按原单一封口核对。高代只接管执行，不写回 initial_attempt、原 B 或请求摘要。10 按已核请求重建实际 payload，物理调用摘要另计。完整原件仍按 R1 输出摘要与计划封口复验。终态 proof 绑定当前代际。若存在旧数据无初始配置、任务头缺失、摘要错误或同一 job 本代出现多个目标 p，拒绝，不能把变化解释为新任务。

## 3. TR-R1-03 · 片领取、每次调用与结果分离

取代 R1 reserve_generation/resolve 整片预留。复用 01 edu_runs，阶段全部固定。01 仅经下列内部入口处理，L 每次必须重验。

```text
claim_generation(db,binding,L,*,shard_id:ID) -> Claim | AlreadyComplete
claim_resolution(db,binding,L,*,ordinal:R,request_digest:H) -> Claim | AlreadyComplete
reserve_generation_call(db,binding,L,*,claim:Claim,call_ordinal:R,request_digest:H,bound:Bound) -> Ticket
reserve_resolution_call(db,binding,L,*,claim:Claim,kind:"lookup"|"model_check",
                        call_ordinal:R,request_digest:H,bound:Bound) -> Ticket
accept_generation_call(db,binding,L,*,ticket:Ticket,response_digest:H) -> None
accept_resolution_call(db,binding,L,*,ticket:Ticket,response_digest:H) -> None
```

- Claim=(run_id,claim_digest,phase,shard,attempt)。phase 固定 generate_target 或 resolve_target。claim_digest=H([阶段,B,对应 schedule 或 plan 摘要,片序,该片请求摘要])。每输入/提案/任务/阶段/片序恰一个 claim。job 每代只处理一个 p。复用原行并在父锁和片锁下按 CAS 接管过期中断/暂错；原代失效，同代双领拒。成功片必须查实际结果与证明，禁止重算或重领。claim 本身费用与次数为零。原失败 claim 由合法接管更新，不遗留另一条失败记录阻断 finish 和 get_authorization。
- Bound=(input_tokens:N,output_tokens:N,cost_fen:N,elapsed_ms:R)。Ticket=(reservation_id,claim_digest,attempt,kind,call_ordinal,request_digest,bound)。01 由入口及种类固定为 reserve_generate、reserve_lookup 或 reserve_check。shard=原片序，generation=当前 attempt，fingerprint=H([claim_digest,attempt,kind,call_ordinal,实际请求摘要,Bound])。预留行 state=succeeded 只代表预留已入账，不代表收到输出。预留前从对应精确请求及固定价目、图片折算与上界重新验算，调用方不能传自报次数或零费用覆盖模型。lookup 允许 tokens=0、免费时 cost=0，lookup_calls=1、model_calls=0。其余 model_calls=1、lookup_calls=0，check 同时记教材模型配额。调用前先提交预留，释放事务，单个 Ticket 仅供获本次首次提交返回的执行方发一次请求，禁止 SDK 隐式重试或隐藏分页。
- 同一片本代跨 kind 串行从 1 递增。按 S/input/job/阶段集合/片号/generation 锁内统计全部预留，核连续序号，已用序号即使更换摘要也不得重发。每次真实调用都核当前 lease 与 30 秒预留。响应通过最小边界校验后写零费用 accept_generate / accept_lookup / accept_check，shard 与 generation 同票，fingerprint=H([reservation_id,预留fingerprint,response_digest])。以预留主键定位并重核；只有前一票确切接受的同一执行上下文才能领下一号。不能靠计数自行跳过缺失响应。接收重复、不同摘要与上一票未接受都拒。调用回执与预留为不可变已入账事实，均不单独证明整片成功。
- 预留事务返回丢失、调用超时或响应不明时停本代，保留原额与未决 claim，不将超时当零调用。新代只有在重新核查暂错/中断及预算后才可从原未成功片开始，重新预留。不得重用旧票或撤旧账。对最后一票，accept、实际成功 DTO、02/03 数据、结果摘要及 finish_*_piece 必须同事务。中间页响应只在此次活执行上下文暂存，重启若片未成不得猜后页。无书、本地已核缓存等零调用路径仍有真实 claim 与 03 结果和目标证明，但不得凭空记 model 或 lookup。无合法结果不写成功。
- 03 textbook_chapter.TextbookResolver._read 的实际分页每次调目录 port 经 10 计量包装，逻辑目录请求仍受原最多 6 条约束。可靠本地缓存命中不新增物理调用，保留本地页数与上限。以原公共查询规范 H([来源版本,获准工具,精确参数,页锚]) 去重，同一活调用中共享成功结果。重启未成功片需再次外呼也重新计量，不能借相同摘要免付成本。跨版本按原 submission 汇总全部 edu_runs，含已失败或取消的预留。学习模型≤30、输入≤240000、输出≤64000、耗时≤240000 ms、费用≤300 分，教材物理查询≤6、模型查证≤2、教材累计≤15000 ms，首个教材预留 created_at+15 秒与当前有效租约保留后截止取较早值。计入原定位用量，查询及查证分别由固定 stage 汇总，检查模型同时占全批模型，时间与费用不双计。执行前、返回后都核。期限届满不补发，不重启教材时钟。未获批新的工具、查证提供者或出口时禁止实例化真实外呼。
- 在承认片完成前校本代全部票与接收证明、无待收票、真实 DTO、原请求、书目、结果和同版支持边。新代不用旧代接收记录证明新调用。失败用 fail_generation / fail_resolution 按同一 claim 与 L 更新为失败，不发成功证，不留孤儿行。重领不跳过原累计计量。过期、取消、清理或撤权优先。

## 4. TR-R1-04 · 混合材料终态

上节的已接受票序仅在原活代的同一执行上下文中继续。每次预留下一号前，宿主持有该片本代全部已接受票及其响应摘要，01 在锁内按现存票主键、摘要、数量与连续序号逐一比对。上下文丢失就停止本代，不企图反解 fingerprint。设备或进程重启只允许新代按原片结果与新 claim 接管。预留与接受记录的物理行数上界沿全批调用与查询限额，单代查询按阶段合计探至 37 行，出现超额按损坏拒绝。

01 在 location.independent_units 和 execution.finish_analysis、target_completion 的共同锁读中，按原物理序读取 1..100 行并用第 101 行探溢。只允许 status 与 issue **同时**为 no_learning_target 的节点进入 N。普通独立题集 Q 排除 N 和纯共享父。父子关系、来源和真正可读状态另验。拒绝状态/原因单边、异常父子、普通题无输出。不得从首个 issue 推断全批。任何其它未知或未解决错误优先，仍走原局部失败/续点，不写完整终结或自动资格。

| 已核条件 | 同锁结果 |
|---|---|
| Q 非空、N 空且原任务全部成功 | 原完整终结，仍须原始授权、完整映射和每片资格才可自动。 |
| Q 非空、N 非空，只有明确无目标这一提示，Q 已全量成功 | 仅发布 Q 的全部合法人工提案，`partial / no_learning_target`，无未知续点。保留 N 原题与警告，不写可自动使用的 target_complete。04 允许原手动查看、编辑、逐项确认，get_authorization 继续因 issue 拒自动，06 不把局部结果当完整教材进度。 |
| Q 空，全部物理题都在 N，已定位且无其它未决 | 复用空终结，partial、无正式写。无须任务表、resolve 或假目标。 |
| 空材料、缺页、仅父、隐式缺题、N 外另有异常或缺任何原件 | 不得解释为零或可信混合终结。按原缺项处理，不发布可自动结果。 |

混合终态也先逐片比对全期望和 03 已登记全序，核 claim 与全部成功结果，使用原 04 publish_aggregates 和 01 finish_analysis 的受信同事务分支，不可先提交人工草稿再检查混合资格。终结后同一 job 不再重新生成。不得顺手改变家长首次定义确认与复习授权。

## 5. TR-R1-05 · 完整批读与实际计量边界

02 `knowledge.ordered_collections.read_complete_contents(db:Session,family_id:str,child_id:str,content_ids:Sequence[str]) -> dict[str,tuple[ContentView,Content]]`。1..20 个不同真实 ID，先 _child 1 次，再双 S 限定 contents/parts JOIN 1 次，按 content_id、part 读至 80×n+1。精确字节比较原键集合、每项连续片序、1..80 数量、单片≤48 KiB、digest、revision、kind、模板版本、原首片与 reassemble_content 全校。无权或缺 ID 为 NotFound，坏尾/缺片/换版为 Conflict，整片回滚。保持单读原有语义，内部共用逐项核验。禁止一次 .all() 保留全部大 JSON，流式按键处理，逐 ID 重组后释放原始行，确认驱动是否真正流式。理论 20×80×48 KiB=75 MiB 是一次最坏读取量，不能当作真实峰值。批读版本摘要不能代替完整语义。

- 04 education_service._load_members 按科目沿原每 20 目标先去重批读，再按 03 原序回填。保留每项目标、来源、考点、内容分片、semantic_key 与 stored 一致核查。同一内容不同目标不得共享业务判断。每片内容读取 2 SELECT，目标、支持边、序号、科目、源归属和业务锁另记，原 source_owners 仍每≤400 键、总≤2000。
- 04 _check_poem_history 在发布、编辑/拆分、合并校验、overlay、确认所有入口统一。每≤20 个唯一 (subject,semantic) 用双 S 的 active events 与 occurrence_sources 关联，逐键 distinct content_id，各键 LIMIT 401，SQLite/MySQL 5.7 有界派生子查询 UNION ALL 或等价单 SQL。每键历史去重 Hk + 当前稿≤400，不能全局 401 截断。历史各键按≤20 ID 完整读，逐篇验版本、语义、全文/节选相容，当前写后失效。按键释放时一组额外 SELECT 上界为 1+2×Σceil(Hk/20)。核 ix_edu_events_coverage、ix_edu_occurrence_sources_page、临时表、排序、兼容性和峰值。
- 04 resolutions.match_reviewed_groups → prepare_member 不能对每目标再取一次内容和题。按当前同科≤20 目标去重读完整模板，题键按≤20 复用 01 get_context(lock=True)，核实际输入、决定版、所有题干指令/父背景和直接来源，不能只查选中引文。03 增 `knowledge.textbook_definitions.prepare_education_definitions(db,scope,*,items:Sequence[DefinitionInput],lock:bool) -> tuple[DefinitionKey|None,...]` 1..20 项原序，DefinitionInput=(target:TargetProposal,view:ContentView,target_sources:按来源键的题键与原文绑定)。03 用 02 完整批读复核真实 view、target_supported、来源、内容、points、语义与锁内已核映射，批查 reviewed_identities 和未命中歧义/撤销/冲突，禁止拿 04 传入内容冒充权威。仅业务“无可用已核映射”返回 None 并保留原提案；损坏、越权和错版仍抛错。既有正式定义确认及实际写前各项资格检查不合并，不跨事务缓存。
- 分项计量。恢复先 1 条任务行批读，另核父授权/定位、按生成片 1 条 expected、每≤20 内容批 2 条完整读与有界版本读，按查证片批读原目标和边、原计量与封口。查证写回每片保留完整事务锁、claim、实际物理调用预留/接受、目标和支持边写。最终发布按科目、每 20 目标、每 20 题、每 400 来源、映射组与诗史 Hk 计，分别测 SQL、读取行、实际编码字节、回滚及峰值。**不承诺整批恒定 SQL**。仅对每次有界批读和原列表页维持其各自上限。避免目标数驱动的 N+1，不省锁或资格校验。任一预算无证据时不开放，不降低原要求。

## 6. 实际链路与状态增量

```mermaid
flowchart LR
  A[10 app与education本地装配] --> W[一次性EDU工作者]
  W --> P[独立pipeline]
  P --> G[受限生成器]
  P --> H[10宿主协议]
  H --> M[01题片与预留]
  H --> K[02完整批读与03目标]
  H --> L[04发布]
  L --> K
```

```mermaid
sequenceDiagram
  participant W as 本地一次任务
  participant H as 宿主与01
  participant G as 固定阶段
  W->>H: 原锁领取并提交，回读有效租约
  W->>H: 用初代证据重核计划，领未决片
  loop 该片零至多次真实调用
    H->>H: 预留本代下一票并提交
    W->>G: 事务外调用
    G-->>W: 实际终态与受限数据
    W->>H: 复验当前代并接受响应
  end
  H->>H: 原件与成功证明原子落库
  H->>H: 全片重核，按Q和N选择终态
```

```mermaid
stateDiagram-v2
  Pending --> Claimed
  Claimed --> Reserved
  Reserved --> Accepted
  Accepted --> Reserved: 下一物理调用
  Accepted --> Stored: 最后一票与片结果同事务
  Claimed --> Stored: 有证明的本地零外呼查证
  Reserved --> Interrupted: 未知响应
  Interrupted --> Claimed: 新代与剩余预算
  Stored --> ManualPartial: 明示混合无目标
  Stored --> Complete: 原全量条件满足
```

## 9. §9 增量与 TP

初稿后基线复核 50/52，exit 1，10 Spec 与 02 content_templates.py 并行变化。保留原候选采样，本案不覆盖其逐边事实修复，实施和独立复核应按新依赖重绑。

继承 R1 路径，追加 10 bootstrap/{app,education}.py、agent_processing/{pipeline,completion_contracts,stage_contracts,stage_provider}.py，01 material_analysis/{location,target_completion}.py，03 agent_processing/textbook_chapter.py、knowledge/textbook_definitions.py，04 learning/{education_service,resolutions}.py。02 完整批读在原 ordered_collections.py。几何仅沿原职责做现有知识证据校验，无新图形证明或授权。未改旧 AnalysisProposal、正式提交政策与其它域私有表。01/02/03/04 只经具名服务协作。追加 tests/contract/test_education_curriculum_resolution.py、tests/integration/test_ordered_knowledge_collections.py、tests/unit/test_knowledge_content_templates.py，受信执行器与适配器合成故障放原 test_worker_resilience.py 及 test_education_end_to_end.py。

- TR2-01 走实际本地装配、领取、独立 pipeline 与受信离线 transport。旧 worker 排除、scope/配置/触发缺失零调用，completed 之外、空、伪 true、拒答、工具、截断、错别名、续点、图版替换、仅图一或 AB 无关系全部不得证明。有效同题明确文字与几何未知分开验证。
- TR2-02 清内存换代，从初始 attempt 重算；换题序、父引用、像素、提示、配置、三钟、错 p 或旧租约拒绝。恢复第 1 片成功、第 2 片中断、已有一题多目标及原结果完整性。
- TR2-03 零实际外呼、二页查证、模型与查询交替、并发重复票、错序、已扣丢响应、最后一票回滚，跨输入换代验证 15 秒、6 查询、2 模型、总预算与旧定位，确认不遗留失败 run 堵死合法接管。
- TR2-04 Q/N 两种排列、第三种异常、缺题、纯父、全零、混合人工可见、自动与 06 拒、无未经确认的正式记录及排期。
- TR2-05 1/20/21 个键、20×80 最坏片、共享 ID、跨 S、错版/尾、映射命中与撤销、399/400/401 诗史、互斥全文与跨片、overlay/合并/多项确认，分阶段双库实测 SQL、EXPLAIN、读取量、峰值、耗时和事务回滚。
- 01/02/04/10 只读意见与[R1 核对基线](baseline-recovery-02.sha256)所列路径一致。HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。读 worker.py 251–295、app.py 80–122、stage_provider.py 96–125/185–238、textbook_chapter.py 613–664、execution.py 159–237/301–545、access.py 41/179/213、ordered_collections.py 178–218、education_service.py 379–521、resolutions.py 395–546、textbook_definitions.py 431–499，exit 0。原清单 3/3，本稿首次 52/52，`shasum -a 256 -c` exit 0。并行变化实施前重绑。本稿暂无运行时修改，所有新增 TP、云恢复、双库、真实图核、外发、独立实现 Review、迁移和交付均 NOT_RUN。
