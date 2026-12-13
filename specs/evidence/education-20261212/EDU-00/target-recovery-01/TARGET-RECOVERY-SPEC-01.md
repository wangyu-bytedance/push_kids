# TARGET-RECOVERY-SPEC-01 · 生成与查证之间的跨租约恢复

Status: DRAFT · 2026-12-13 · R3 · 单独待审

待确认本文、ADR-TARGET-RECOVERY-01、ER-TARGET-RECOVERY-01、PORT-TARGET-RECOVERY-01 及 §9 接线。批准人、日期和消息待填。FEAT-001/016，沿 FEAT-005/006 原权限与清理。与 AI 参考、取材、计数、归档、纯文本各案独立。未改 [FROZEN-03](../FROZEN-03.md)、外部 DTO、HTTP、UI、正式写政策、旧迁移或生产代码。默认关闭是临时保护，不计为完成。

## 1. 事实与验收缺口

[合同 §7–9](../../../../education/EDU-CONTRACTS-01.md) 规定题片持久去重、重启按库内版本恢复。[01 §3 第6项](../../../../active/EDU-01-QUESTION-SEGMENTATION.md) 只重跑失败片。[10-TP-06](../../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) 要求崩溃、缩容与恢复演练。见[执行记录](../../../../education/EDU-SESSION-EXECUTION-20261212.md#全目标证明的终态与恢复边界)和[01 证据](../../EDU-01/EVD-EDU-01-TARGETS-06.md)。

- 01 的定位、题目/原图、教材冻结、租约、累计预留、target_complete 与 03 的有序目标、支持边，以及 04 的发布和逐片授权均可复用。10 的 _TargetPlan 只在内存。同题产生 t,a，查证落库仅 t 后进程退出，与原本只产生 t 无从区分。read_target_manifest 一次查至 401 并验证连续次序，仍不能自证尾项。冻结后的分片和全序在生产源码仅见两个宿主函数定义，直接调用见合成测试，实际生成器与触发链未验。
- 零目标无需新增存储。必须重核 locate_complete、1..100 个物理节点全体 status 与 issue 同为 no_learning_target、无独立题、无生成或查证未决、无已登记目标，方可复用空 target_complete 保留 partial 提示。03 allow_empty=True 仅真实 SQL 零行，严禁吞并坏行或作用域错误。无任何 ResolveRequest/Result，不建聚合或自动授权。普通题无结果或父题有材料但缺结论均不得走空路径。
- 定位未封口、已发布后家长重试与既有收据续写仍分别归原 01、04、10。此增量针对已定位、未发布的普通学习生成与查证，解决重领同一作业的崩溃窗口。用户明确的重试会推进 cancel_revision，不能自动套用旧计划。定位前恢复、终态重提及可用云执行器各须另验，不以此稿代替。

## 2. ADR-TARGET-RECOVERY-01

建议新增 01 的有序生成任务行及 03 的不可变待查证目标行，分别保存“必须完成哪些题片”与“每片确实产出了什么”。只保存已校验学习 DTO、内容及教材引用。复用 edu_runs 的限定计量与封口、02 内容原件、03 查证结果和 04 正式收据。增加两张窄表及跨域校验，换取无反向导入、可查证的完整性和已成功片零重调。

| 备选 | 拒用原因 |
|---|---|
| 重启显式重新完整生成 | 可能花费二次预算、改变同题目标及顺序，无法继承成功片。仅当尚无成功片且原租约和预算规则允许时可重新执行未决调用。 |
| 复用 edu_targets 等待查证 | resolution 非空，旧读取默认已解析。放宽为空或使用伪失败会污染既有消费者。 |
| 只在 edu_runs 写摘要、复用旧缓存、operations 或输入 continuation | 摘要无法恢复尚未落库的目标。新缓存只允 8×4 KiB 的滚动引用，命令分片只限已核请求/收据，续点不是业务存储。 |
| 只存全量生成后的一份快照 | 崩溃在第 2 片时第 1 片成功结果无法恢复。按片保留加全计划封口才能区分成功、未决和缺尾。 |

## 3. ER-TARGET-RECOVERY-01

沿合同 §9 的 S、ID、H、N、R、T、J、默认 NOT NULL、id PK、created_at、U(S,id)、孩子 FK 和精确字节比较。下列 U、I 和新表间 FK 均含 S 前缀。旧 FK 保持原排序规则且另建单列索引。所有删除 RESTRICT，原清理事务显式子先父。旧行无回填。

| 表与 owner | 额外列 | 约束 |
|---|---|---|
| edu_generation_shards · 01 | input_id:ID→inputs, proposal_revision:R, job_id:ID→agent_jobs, shard:R, initial_attempt:R, decision_revision:N, cancel_revision:N, question_ids:J(list[ID]), request_digest:H, output_count:R?, output_digest:H? | U(input_id,proposal_revision,shard)，I(job_id,input_id,proposal_revision,shard)。1..400 片，片号连续。question_ids 为 1..20 个有序无重复独立题键。output 两列同空或同时首次写入，成功后不变。 |
| edu_expected_targets · 03 | generation_shard_id:ID→generation_shards, position:R, resolve_group:R, subject_id:ID→subjects, content_id:ID→contents, content_revision:R, content_digest:H, book_id:ID?→books, book_digest:H, proposal:J(TargetProposal) | U(generation_shard_id,position)，I(subject_id)，I(content_id)，I(book_id)。id 取服务端分配的 target_id，同值用于将来 edu_targets.id，不反向 FK。每生成片位置 1..20。resolve_group 为片内从 1 开始连续的分组号。 |

01 的问题键由同输入同物理题权威服务全验，JSON 内不造 FK。03 只通过 01 冻结教材公开读取得 id、binding_digest 和快照。book_id 空仅在请求 book=null，book_digest=H([null,subject_id,原缺书原因])，无教材不得换新偏好重建。非空绑定 H([book_id,binding_digest,BookSnapshot])，必须属于原 S/input/subject。02 提供不可变内容 id、revision、digest 窄读，严验同 S 与版本。单个 proposal 的紧凑 UTF-8 ≤48 KiB，400 条理论正文上限 18.75 MiB，不拼接进单列、网络响应或日志。内部按片读，每片最多 20 个目标、20 个题节点，单次正文最多 960 KiB，先按实际字节与全批模型预算拆片。教材、原文内容、结果都不在此重复存储。

## 4. 有序计划与不可变依据

H 是 SHA-256 小写十六进制，输入为严格 UTF-8 紧凑 JSON，键排序、列表保序、显式 null、不做文本归一化。写回前按固定版本校验。原始模型响应、识别图、凭据、任意字典、提示正文与可执行脚本禁止写入。

1. 01 在原锁内完成定位后、首次生成前，10 按原题顺序/同科与字节预算切完整计划。Q 为锁内独立题原序，题键只能来自当前定位。每片 1..20，拼接必须精确等于 Q。父干仅作受限背景，不能当作独立题、借父作答或冒领来源。每生成片输出可含同题多个目标，目标原子每片≤4，第五项另拆为原已批原子子片，生成调用合计≤20 目标。输出超出计划或尚有模型续点时该调用不得伪称终结，使用原 needs_split/续点协议，不裁掉尾项。一天然题需多次生成且首轮不能确定终态时不认其片成功。整体硬限 400 目标、100 题、原计费限制均保留。
2. B 为 [协议版本1,S,actor,batch,input,input_revision,input_digest,p+1,decision_revision,cancel_revision,authorization,job_id,initial_attempt,locate_complete.fingerprint]。request_digest=H([B,shard,question_ids,逐题有序来源与合法父背景摘要,生成器版本,提示/Schema摘要,模型配置摘要])。01 将完整任务及 edu_runs.stage=target_schedule、shard=p+1、fingerprint=H([B,片数,有序request_digest]) 同次写入。唯一性除 U 外，在父锁下额外拒绝同版第二个同阶段封口。无任何片时仅允许 §1 全零分支。
3. 每次生成调用用原账本预留。仅在 10 核供应端**真实成功终止、完整解析、无截断/错误/续点**且绑定预期片与实际来源后，02 存内容，03 写目标原件，01 在同事务把该片 output_count 与 output_digest 首次置实、完成对应生成 run。逐片独立题覆盖必须精确相等，逐题不得缺目标。每个分组重建为唯一 ResolveRequest(batch_id,revision,targets,book)，与实际待发 DTO 逐字段相等。保留分组边界、题序、目标顺序、内容版本、原教材绑定。output_digest=H([request_digest,成功终止类型,目标数,按position的[分组号,完整TargetProposal,content_revision,content_digest,book_id,book_digest],有序ResolveRequest摘要])。成功终止类型固定为 normalized_complete，只有已核真实终止分支可生成，不采信客户端布尔。丢失终止依据则调用未成功。
4. 全片成功后重新逐片核验，串接分片号与 position 得全局 ordinal，片内分组按首次位置顺序得全局查证片号。全局 id 唯一，非空 1..400。01 写 target_plan_complete，shard=p+1，fingerprint=H([schedule摘要,有序[片号,output_count,output_digest],目标总数,全部有序查证请求摘要])。必须先于首次 resolve 和 stage。任何缺件拒绝，不许借已 stage 行补原件。调度/计划封口与原 target_complete 均为零调用零费用的独立阶段。
5. 03 成功结果仍只写原 edu_targets/support。同片全部目标、对应结果、来源边和 01 的 resolve 成功状态及结果证明必须同事务写。在 edu_runs 另写零耗用 target_resolved，shard=全局查证片号，fingerprint=H([plan摘要,查证片号,请求摘要,按请求顺序的完整Resolution,原semantic_key和有序精确来源边摘要])。查证失败不得提前落入成功集合。重读按原顺序比对 ID、题键、规范内容、book、proposal、resolution 与支持边，每个成功片须有唯一有效证明，未决片不得有孤行。允许成功片在全局排序中留洞，恢复期间按已知目标键读，**仅全量最终对比**才用要求 1..N 连续的 read_target_manifest。单题多目标、遗漏同题末项都必须可检测。
6. 受信任的是终态写入时实际核对的原始结构，摘要用于意外损坏与错配检测，不能防任意数据库写者。若无生成器提供明确完整终结信号，本案也不能推导出模型没有遗漏语义内容。

## 5. PORT-TARGET-RECOVERY-01

均为固定内部调用。参数 db:Session、binding:InputBinding，L=(job_id:ID,attempt:1..3,lease:UTC,expected_cancel_revision:N) 是服务器当前领取的不可变值，禁止由请求直接提供。01 内部不导入 knowledge。10 事务宿主按以下具名操作协调，禁止通用 action/stage 字符串、自由搜索、跨域 ORM 或自提交。

- 01 material_analysis.target_recovery 的 begin_generation(db,binding,L,pieces:tuple[GenerationPiece,...]) → tuple[GenerationRef,...]、resume_generation(db,binding,L) → tuple[GenerationRef,...]。Piece=(question_ids:tuple[ID,...],request_digest:H)，Ref=(id,shard,Piece,output_count?,output_digest?)。只在 begin 原子建全计划，resume 取原 1..400 片并验 401 探尾及全序。另设 finish_generation_piece(db,binding,L,shard_id,count,digest)、seal_target_plan(db,binding,L,request_digests:tuple[H,...]) → H、finish_resolution_piece(db,binding,L,ordinal,request_digest,result_digest) → None。01 复算可由本域取得的摘要与锁、原件、run 状态，10 同事务先用 03 验证真实载荷后传结果摘要。各完成操作相同绑定同值幂等，异值拒绝。
- 03 knowledge.expected_targets 的 write_expected(db,scope:KnowledgeScope,shard_id,rows:tuple[ExpectedTarget,...]) 和 read_expected(db,scope,shard_id) → tuple[ExpectedTarget,...]。ExpectedTarget 为上表除 S、行时间及分片键外的强类型值。入参 shard_id 必须由 01 刚核的当前 Ref 提供。通过 input、科目、题证据与来源的精确核对防跨批挪用。每片一次有界主查询 LIMIT 21。02 knowledge.ordered_collections.content_versions(db,family_id,child_id,content_ids:tuple[ID,...]) → tuple[(ID,R,H),...]，上限 20，缺项或错版拒绝。01 material_analysis.books.read_bound_book 按现有 read_book 同权威锁另返回 (book_id?,binding_digest?,BookSnapshot?,issue?)，不读取新偏好。无行与有行缺书在摘要中用不同原因区别。
- 10 只在当前 job 活租约用固定宿主恢复，01 沿原预留规则提供 reserve_generation、reserve_resolution 与对应 fail_generation、fail_resolution。预留签名沿 reserve_shard 的 db,binding,job_id,attempt,lease,shard,fingerprint,input_tokens,output_tokens,cost_fen,elapsed_ms，追加 expected_cancel_revision 和模型/查询次数，按实际单次调用预留，失败沿 fail_shard 增同一取消版本。生成和查证分别使用固定 generate_target、resolve_target，按原作业+版本+片号+请求指纹记累计量，禁止旧 locate 分支代领。每个片内多次调用仍须逐次预留并累计，未成功片按整体重试，不冲回已预留成本。
- 所有读写先锁家庭→孩子→提交与原作业→活动输入→计划与分片。复核成员、原授权、输入媒体、定位、原始时钟、提案、决定与取消版、未删除/未取消、原限时及剩余预算。原始 initial_attempt 保持，接管只允许同 job 的更高有效代际，原领取已结束或过期，当前 lease 精确相等。旧代际不得写回。所有外呼在短事务外，写回再核。只重领未成功且确属中断/暂时错误的片。同代际并发领取拒绝。成功后响应丢失从权威结果恢复，不能再次计费。响应已到但成功事务未提交时是未决，原预留仍计入总额，不承诺供应商恰好调用一次。
- 10 最后按原锁核计划、成功片与 03 原全序，04 publish_aggregates + 01 finish_analysis(verified_targets=...) + 作业成功同事务。最终 target_complete 绑定**当前**领取代际，原计划的 initial_attempt 不改，04 每片另核原授权。已终结从原收据恢复，不再生成。只复用同版同 job 的崩溃重领，绝不将旧计划转交新输入、已取消批、已改题或版本已推进的重试。无法恢复时保留未决/明确失败、费用及人工路径，无自动提交。

## 6. 依赖、时序与状态

```mermaid
flowchart LR
  H[10 受信宿主] --> M[01 作业与题片]
  H --> K[03 预期目标与查证]
  H --> C[02 不可变内容]
  H --> L[04 发布与提交]
  M --> R[(运行账及生成任务)]
  K --> E[(预期目标和原查证结果)]
```

```mermaid
sequenceDiagram
  participant H as 10 宿主
  participant M as 01
  participant K as 02和03
  H->>M: 锁内核完整定位并存全生成计划
  loop 每未决生成片
    H->>M: 预留并提交
    H->>H: 事务外调用并核真实终结
    H->>K: 锁内存内容与预期目标
    H->>M: 同事务核片成功并提交
  end
  H->>M: 核全部原件后封存查证计划
  H->>K: 仅续未决片并逐片校验原结果
  H->>M: 与全序发布同事务写最终证明
```

```mermaid
stateDiagram-v2
  Located --> Scheduled: 非空计划
  Located --> NoTarget: 全体明示无目标
  Scheduled --> Generating
  Generating --> Generating: 原计划重领未决片
  Generating --> Planned: 有完整终结原件
  Planned --> Resolving
  Resolving --> Resolving: 重核成功片只续未决
  Resolving --> Published: 全量一致才提交
  Generating --> Blocked: 超界或失效
  Resolving --> Blocked: 损坏或失效
```

## 7. 兼容、回退、时限与清理

- 10 在唯一已批准 head 后新增独立 expand 迁移（AI 参考先行则接其后），禁止改写 0036/37。单 head、精确 ready、表/索引和新 writer 能力同时满足才可启用。0035、0036、0037 与其它无新表版本不得访问两表。旧版有进行中作业但无原件时不从前缀回填。回退先停新写和领取，保留新表、计费与已提交读，用同一支持新表清理的兼容 reader。未验证回退与清理前不得开放。
- 原 300 秒租约、30 秒保留、至多 3 次领取、总学习 30 次/240 秒、输入 240000/输出 64000 tokens、300 分及每一子预算跨重启累计，不扩外呼或付费权限。无单价或无剩余上界时不启动。作业过期、来源失效、计费不足、权限撤销或终态不得再取回业务原件作新用途。计划与原题同保留及删除范围，不新增保留期、定时器、外发或日志。仅记录固定错误、阶段、耗用与数量。
- 清理复用原冻结权限与事务，03 purge_education 在 02 内容与 01 分片前清预期目标，01 purge_education 在输入前清任务。禁止跨孩子误删、媒体清理后复活或把归档当成删除。未授权任何真实清理。归档例外依赖独立证明案，未批不放宽。

## 9. 具名范围及 Required Test Points

路径相对 apps/api/src/push_kids。01 仅 material_analysis/{models,target_recovery,service,execution,books}.py，02 仅 knowledge/ordered_collections.py，03 仅 knowledge/{expected_targets,education_targets}.py。10 仅 bootstrap/analysis_completion.py、agent_processing/worker.py 原领取调用、platform/database.py、data_management/worker.py、apps/api/migrations/{env.py,versions/单一后继迁移}。04 仅复用既有公开发布与提交，不新增正式写入或重试语义。00 仅本稿。测试限 tests/integration/{test_material_analysis,test_education_textbook_resolution,test_education_confirmation,test_education_end_to_end,test_education_migration,test_data_deletion,test_worker_resilience}.py。主会话合并事实、核新实体注册与既有 worker 入口。无新增出站提供方、云触发器或 UI。

| TP | 隔离 SQLite、MySQL 5.7 与真实执行环境分别验收 |
|---|---|
| TR-01 | 同题 t,a 分两查证片，生成第 1 片成功、第 2 片失败，重领只调用未决。另测生成全成未封口、封口未查证、仅 t 入库、乱序并行成功留洞、全部成功未发布、发布回滚及提交后丢响应。分阶段断进程、换连接，不复用内存。 |
| TR-02 | 缺尾、删生成片、清空目标、重排同科跨科、错误生成终止、换书/内容版/父边/题键/来源、移植摘要、坏结果、成功无证明与未决有孤行全拒。普通题不能走零，全部明示无目标保持 partial 且零正式写。 |
| TR-03 | 原代际迟到、双领取、取消/删档/撤权/换输入、同户他孩、跨户、大小写混淆、已推进 cancel 修订拒写。费用按实际保守累计含中断，最后一次领取或预算耗尽明示失败。 |
| TR-04 | 1/20/21 节点与目标、100/101 题、400/401 目标、48 KiB 与加一、重复父题、同题五目标拆片。轻量计划有界查询、每片常数次批读、不得逐目标 N+1。双库 SQL/EXPLAIN、内存、索引、全链耗时及扩大前后回退演练。 |
| TR-05 | 真正终结信号→宿主→01/02/03/04→原收据，旧库无新表 SQL，新版清理回滚重试与共用媒体，恢复进程不输出儿童文本。另按 10-TP-06 验云缩容、触发与隔离恢复。 |

## 10. 证据

初稿后重核原基线 29/35，exit 1。变化为 03/10 Spec、04 education_service 与 education_intake 及 03/04 集成测试。保留原单并另取[呈审输入](review-input-01.sha256)，含两项额外测试，首次 37/37。仅固定查阅版本，不能作为实现或回归证据。相对链接存在性检查 0 缺失。

HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，[35 项基线](baseline-recovery-01.sha256)。`shasum -a 256 -c` 首次 35/35，exit 0。只读 `rg -n 'freeze_learning_targets|publish_learning_targets' apps/api/src/` 与 `rg -n '重启|租约|重试' specs/education/EDU-CONTRACTS-01.md specs/active/EDU-{01,10}*.md`、逐段核定位、运行、目标和清理代码。并行更新已见 03 allow_empty 与 10 显式传参。早期查找不存在的独立 EDU-CONTRACTS-02.md 及 content_service.py 未命中，实际以冻结清单指向的 EDU-CONTRACTS-01.md 和 ordered_collections.py 为准。所有实现 TP、真实触发、双库、演练、独立实现 Review 与发布均 NOT_RUN。合版实施前须重绑。
