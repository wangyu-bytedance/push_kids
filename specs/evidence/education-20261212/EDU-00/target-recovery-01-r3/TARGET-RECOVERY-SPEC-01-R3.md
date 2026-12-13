# TARGET-RECOVERY-SPEC-01-R3 · 待协调决定是否送审

Status: DRAFT，2026-12-13，R3。未启动第三轮独立评审，未获具名批准。批准人、日期与消息待填。

与[原案](../target-recovery-01/TARGET-RECOVERY-SPEC-01.md)、[R2](../target-recovery-01-r2/TARGET-RECOVERY-SPEC-01-R2.md)合读。先见 [§8 共同前提反证](../target-recovery-01-preflight/PREMISES-03-05.md)。本次 ADR/PORT-TARGET-RECOVERY-01-R3 只替代 R2 §3、§4 首段和原 §5 对应物理调用、收尾签名及 R2 §5 历史诗稿分批语义，保留[第二轮](../../REVIEW-EDU-TARGET-RECOVERY-DESIGN-R2.md)已核的 TR01/02/04 和两表。无授权扩展、数据库增量、HTTP 变化、额外调用或预算变更。

## TR03 · 10 证明实际请求，01 独占账本

同一宿主只在当前 claim 活执行上下文持有不可变值。H、B、L、Claim、Bound、原计划和真实 DTO 继承 R2。类型及受信校验口在 01 material_analysis/target_recovery.py，10 仅以 bootstrap/analysis_completion.py 实现宿主协作和绑定，stage_provider.py 及已装配的教材调用包装负责生成与消费实际请求。01 不导入 10 或供应 SDK。01 的账本实例由 bootstrap/education.py 用固定只读核验口装配，禁止按来参指定核验器、价目、工具或模型。没有该口不能预留。所有类型均为严格冻结内部值，拒绝未知字段、非预期类型、越界、负数和混淆的布尔量，不对客户端或模型开放构造。

```text
Kind = generate | lookup | model_check
Scope = (S,actor_id,batch_id,input_id,revision,job_id,proposal_revision,decision_revision,
         cancel_revision,claim.run_id,claim.claim_digest,claim.phase,claim.shard,claim.attempt)
ImageCost = (page_alias,page_snapshot_digest,sent_bytes_digest,width,height,detail,tokens_upper)
BoundEvidence = (scope:Scope,ordinal:R,kind:Kind,request_digest:H,config_digest:H,
                 pricing_digest:H,algorithm_revision:ID,text_bytes:N,text_tokens_upper:N,
                 images:tuple[ImageCost,...],output_upper:N,timeout_ms:R,bound:Bound)
Ticket = (reservation_id:ID,evidence:BoundEvidence)
AcceptedTicket = (ticket:Ticket,response_digest:H)
History = tuple[AcceptedTicket,...]
verify_pending(evidence:BoundEvidence) -> BoundEvidence
reserve_generation_call(db,binding,L,*,claim:Claim,prior:History,evidence:BoundEvidence) -> Ticket
reserve_resolution_call(db,binding,L,*,claim:Claim,prior:History,evidence:BoundEvidence) -> Ticket
accept_generation_call(db,binding,L,*,claim:Claim,prior:History,received:AcceptedTicket) -> None
accept_resolution_call(db,binding,L,*,claim:Claim,prior:History,received:AcceptedTicket) -> None
finish_generation_piece(db,binding,L,*,claim:Claim,accepted:History,shard_id:ID,count:R,digest:H) -> None
finish_resolution_piece(db,binding,L,*,claim:Claim,accepted:History,ordinal:R,
                        request_digest:H,result_digest:H) -> None
```

### 调用前

1. 10 在 R2 已准入的真实生成、目录页或查证请求出口，**组装完成后**冻结唯一待发对象。含实际别名、系统提示、Schema、工具参数和页锚、模型参数、输出与推理上限及已核原图所对应的实际图像字节。按确定序列化计算请求摘要，图像以原序别名、发送字节 SHA256、MIME、尺寸和 detail 绑定。排除凭据和传输随机头。只在该调用的受控内存内持有原件，不写入表、缓存或日志。10 同时从冻结发布清单取得真实配置、计量实现、适配工具版本及非敏感单价。清单未冻结、无法证明上界、无法控制隐藏分页或 SDK 重试则无发送能力。合成 transport 仅在隔离测试装配。
2. 10 的固定 verify_pending 对该上下文中唯一尚未发送的原件现场重算，禁止仅凭传入数值或其摘要回显。依据冻结计量版本按最终完整请求含格式开销计文本，逐图按实际尺寸、detail 和原模型上界计量，输出预留包含推理；计费清单覆盖各计费项和固定费用，用整数最小计价单位合计后向上取分，无法给出上界即拒。实际输入上限为 text_tokens_upper 加逐图 tokens_upper 之和，输出等于 output_upper，elapsed_ms 为强制传输超时上界 timeout_ms。免费目录按清单允许零分、无图、零模型 tokens，仅记一次 lookup 和实际超时预留。查证只允许已准入公开字段及无图，生成至多 9 图。传输层必须据相同冻结请求和截止执行，不能重新读可变路径或换载荷。
3. 01 在原父锁和 claim 锁内先验本代历史，再取核验口返回的重算证据，逐项等于来参才可入账。该口只读本次内存与冻结配置，不读网络或库、不在锁内取图。01 从权威原件重建 Scope 和配置绑定，校验图片页与原快照、序号、输入加和、输出、超时与阶段限制，生成仅 generate，查证仅 lookup/model_check。用原总体及教材预算复算跨输入、重试和片累计，调用次数由种类决定。每票 fingerprint=H([固定协议版本,完整 BoundEvidence])，按 R2 固定 stage、shard、generation、金额和计数写入，绝不存载荷。主键来自实际预留行。只有预留提交后首次取得该票的调用者才可消费一次。发前再核原件、票、截止和单次使用，任何漂移停代，原账保留。不要求 01 根据摘要自行推断图片或模型定价。
4. 保留 R2 全部硬限与时间优先级。单次含图、提示、预留 ≤32768，输出 ≤4096，≤30 秒，租约保留 30 秒，全批含定位 ≤30 模型、240000/64000 tokens、240 秒、300 分。教材按全批首次教材预留起不重置，≤15 秒、6 查询、2 查证，响应 ≤256 KiB、公开模型载荷 ≤24 KiB、快照 ≤16 KiB。100 题、400 目标为容量上限，无法在更紧调用预算中完成时明确失败或原部分终态，不拆批逃逸。实际费用、图片计量版本与真实出口仍未授权。

### 逐票闭合与中断

- 每次操作重读活租约和原锁内状态。按 S/input/job、当前 generation、原片号和对应阶段族分别限量读取预留与接受行，各自至多 36 条，用第 37 条探溢。生成和查证分族，查证两种调用共用序列。不能将两类行合并截 37。按票主键与派生指纹精确比对集合，不按数据库返回顺序或计数推断。每项重核 Scope、kind、从 1 开始的连续 ordinal、stage、主键、状态、费用/耗时/计数列、完整 evidence 指纹及 H([reservation_id,预留指纹,response_digest]) 对应的唯一零费接受行。拒绝重复、移植、遗漏、额外行、错摘要或序号。接受记录的 response_digest 由 10 对该次通过验证的真实结构化响应及其终态、请求绑定计算，中间页包含真实页锚、来源版与完整有序项目。不得由模型提供。
- reserve 的 prior 包含该片本代**全部**已接受票，首次为空，库内两集合与 prior 精确一致且无待收票。下一 ordinal 必须是 len(prior)+1。accept 时同样核 prior，预留只许多一张对应 received 的未接收票，接受集合须与 prior 完全相同。接受成功后为 prior 追加 received，禁止改写。finish 的 accepted 覆盖两集合，不得有待收。原同值重放只从权威已成功片及证明读回，不再发票或补写接受。失败或接管沿 R2，失败入口不授予下一次调用权。
- 当前响应先保留为单份待接受值。当确有下一次**物理**请求时，在一个短事务中 accept 此票、flush、用追加后的 prior 预留下一票并提交。仅有本地计算、缓存页或数据转换时保持待接受，直到确定需要下一次物理调用或可以完成整片。最终一票的 accept、flush、02/03 本域实际结果、01 用完整 accepted 收尾均在同一短事务内。生成必须至少有真实完成票且符合 R2 终态。查证若完全本地，accepted=() 仅在零预留、零接受且 03 真实结果完整时可完成。任一失败回滚该事务，已提交的原预留不退款。丢提交回包、失去任一上下文、未知响应或换代都不得从接受摘要续拼。本代停止，按原高代领取规则核权威片，成功片跳过，未成功片重头按剩余预算计量。

```mermaid
sequenceDiagram
  participant A as 10实际调用适配器
  participant H as 10宿主
  participant M as 01账本
  A->>H: 固定首个实际请求和证据
  H->>M: 空历史预留并提交
  H->>A: 事务外消费一次
  A->>H: 已核页与响应摘要
  alt 还需物理请求
    H->>M: 同事务接受上票并带全历史预留下票
    H->>A: 提交后消费下一票
  else 全片就绪
    H->>M: 同事务接受末票、写入真实结果并核全历史收尾
  end
```

## TR05 · 每 20 个键共用历史内容分批

04 learning/education_service.py 的 _check_poem_history 用既有事务与原资格，适用于发布、编辑、拆分、合并、overlay 和确认。每组按原始字节的 (subject_id,semantic_key) 确定 1..20 个唯一键，给每个键固定组内序号。每键沿 R2 一条组合 SQL 内独立双 S、active、occurrence 关联、distinct content_id、稳定排序、LIMIT 401，外层 UNION ALL 结果按键序号、内容键字节排序。不得依赖分支默认顺序。最多 8020 对轻量关联，物化**仅**这些键和 ID 后关闭游标再调用 02，避免驱动无法在同一连接上并发流式查询。核每个键 Hk+当前稿数≤400、未知键、重复、溢出、字节/排序异常均整退。零历史键也要检查当前稿。

1. 把有序 (键序号,content_id) 连续流每 **20 对**切一批，不在键变更时截断。批内按真实 ID 去重后调用 R2 的 02 read_complete_contents，精确验证返回键集合和完整性。按原 20 对回填，重复 ID 仍按每个来源键分别验证类型、语义、实际版本和集合，不得将一个键的判断借给另一个。不得删除来源边。不同批间不建跨事务缓存。
2. 每个键在其全部历史和当前稿就绪后按原 compatible_poem_texts 对**整键**核 NFC、全文相等、所有节选连续相容。不能按内容批分别通过。稳定键序保证至多一个未结束的历史键跨批，结束后立刻释放其历史全文。及时丢弃每批 DTO、首片及原始行，不跨调用复用。峰值另含全部当前稿、至多 8020 个轻量关联、一键 ≤400 稿及当前批 ≤20×80 片重组的实际驱动和 Python 成本。不可用理论字节替代实测。
3. 每组历史附加 SELECT 上界为 1+2×ceil(ΣHk/20)，其中 1 为关联查询，2 为每批 _child 与完整 JOIN。无历史时只需 1，20 个稀疏键为 3，19 个稀疏加 399 篇为 43。多于 20 键分组后逐组相加。当前目标、映射、正式写前资格和锁读分别计量。沿 R2 双库分项 SQL、索引、临时表、读取行、字节、实测峰值与时限，不宣称总成本恒定。

## 增量验收与状态

原架构、状态机和 §9 文件保持，10 宿主验证口仅在原具名文件内装配。沿原 tests/integration 的 test_worker_resilience、test_material_analysis、test_education_textbook_resolution、test_education_end_to_end、test_education_confirmation。00 只编制本稿，无执行或实施授权。

- TR3-03。在新 Session 逐票推进两页及查证，页后只命中缓存、零票、末票回滚、接收/预留事务回包丢失、失去内存后旧代和新代重领分别验。伪同数换响应摘要、漏/乱序、跨 claim/输入/角色移植、漏图、降价、换配置、未绑定核验器、只给数字、发送前换图、两次消费或隐藏 SDK 重试均无新增外呼。确认连续编号、两组实账、总额、无原文泄露及真实 02/03 回滚，合成正常对照仅到隔离 transport。
- TR3-05。双库 20 个同科稀疏键、19 稀疏加 399 稿热键（热键在首、中、末）、0/19/20/21 对、21 键、跨批互斥全文与先节选后全文、同 ID 错配、大小写混淆、400/401、写后再读、overlay/合并与多项确认。实测 3/43 目标、驱动缓冲和峰值，记录两种查询计划，按阶段计 SQL，记录完整锁与回滚。不得跳过原 R2 TP。
- HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[新核对输入](baseline-recovery-03.sha256) 首次 shasum -a 256 -c 55/55 exit 0。原 R2 三项保留，实际只读命令与算术见前提记录。设计稿未实现，运行时、实际计量、真实材料与外呼、双库、原生、迁移、Review 与云交付均 NOT_RUN。独立 R2 两项仍 open，由主协调决定是否及何时发起下一次核对。
