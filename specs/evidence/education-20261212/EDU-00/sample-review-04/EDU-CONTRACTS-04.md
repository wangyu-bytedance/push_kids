# EDU-CONTRACTS-04 · 单组连续取材增量

Status: DRAFT · 2026-12-12 · 关联 [EDU-00-SPEC-04 与 ADR-EDU-00-04](EDU-00-SPEC-04.md)

仅对 [03 冻结件](../FROZEN-03.md)增加 [一个操作与三个公开结构](sample-04.delta.json)。内部二结构禁止进入 HTTP 或通用收据查询。原有 46 路径、48 操作和 124 结构不改。候选合并后 47 路径、49 操作、127 公开结构。原[共同规则](../../../../education/EDU-CONTRACTS-01.md)继续有效，以下规定本操作的具体行为。

## 1. 传输与兼容

- `POST /api/v1/children/{child_id}/education/lists/{list_id}/review-samples`，operationId 和 command 均为 `sampleReviewList`。child_id、list_id 均为 Id。无查询参数。唯一 X-Client-Capabilities 头 ≤512 字符，逗号分隔，须含 education-2、education-2.1、education-list-sample-1。唯一 Idempotency-Key 头为 8..100 位 ASCII 字母、数字、点、下划线、冒号或短横，区分大小写、不得含个人信息。
- 调用方先按 03 读取 capabilities，要求 contract_revision=EDU-CONTRACTS-03 和现有可写授权，再读 readOrderedLists、readOrderedEntries。03 的 writable 仅是必要条件，不能视为已开通本命令。新能力独立显式装配，默认关，启用要求已有可写入口且 schema 就绪。无新增 Capabilities 字段，不改变旧操作和客户端。旧服务器 404 或开关关闭时直接停止，不转用每日题单、旧写接口或其他协议。未来若需 UI 探测新能力须另批。
- application/json 请求 ReviewSampleRequest 只含 snapshot 和 limit。snapshot 为同家庭、孩子、可见角色、list_id、first_order/id 排序、组 revision 与 next_order 绑定的 **条目页** Digest，沿用 list_entries 的 scope 算法。limit 为严格整数 1..20，必填。禁止上送空值、锚点、随机种子、成员、历史 previous、操作主体、学科或自报教材。拒绝重名键、浮点整型、布尔代整数及隐式转换。
- 成功 200，`{"schema_version":"edu.2","data":{"list_id":"…","snapshot":"…","items":[]}}`，Cache-Control no-store。snapshot 为首次选取时版本，只用于识别原样本。items 共 0..limit 项，包含锚点后首个可见项在内至多 20 项。每项仅 canonical_id、content_id、name、first_confirmed_order，字段同 ListEntry，按原首序严格递增，不重复成员。一次有界样本无翻页，详情仅经现有 readContent 单独鉴权取片。空选项也有收据。
- 既有 Error 封套。401 unauthenticated，403 forbidden，跨域或资源不存在 404 not_found，409 client_upgrade_required / capability_unavailable / idempotency_conflict / stale_revision，410 gone 仅已过期操作，413 needs_split，422 invalid_input，429 rate_limited，503 dependency_failed，500 internal_error。失败无输入、私有信息或跨域存在性泄露。临时失败或响应丢失仅可按原键原正文向本 POST 重放，最多两次。此次 POST 内先查原操作，原学习 GET 收据不承担找回。无已知操作键不可重建历史，禁止自动生成新键替代丢失请求。

## 2. 唯一写入者与重放

1. 02 的 sample_review_list 用例持一个短事务，只写该命令的操作与分片。沿用写锁序，先家庭及当前成员、孩子，再有效学习科目与组，按已有协议锁内再核 actor、角色 editor/manager、有效状态、归属、删除冻结、可见性与版本。viewer 只可执行已有 GET。所有 ID 按原规则精确比较，不能依赖 MySQL 排序规则折叠。bootstrap 仅注入 `Operations({"sampleReviewList"})`，02 只需 claim、advance。其他域不获该命令权限。
2. 关联资源 resource_id=list_id。按原 §8 的紧凑请求摘要与家庭操作键执行 claim，绑定实际路径、POST、actor、edu.2、snapshot、limit。无权者不得查重放。已授权同键不同 actor、孩子、路径、命令或正文均拒绝 idempotency_conflict。相同先走第 4 步，避免因组后来追加而误判过期。
3. 新键才比较条目 snapshot，变化则 stale_revision 并回滚。upper=next_order−1。为 0 时 anchor=null 且 items=[]，否则只用服务端安全随机数均匀取 1..upper 的整数锚点。按同组 active、first_order≥anchor 且 ≤upper 的索引后继取至多 limit 项，空洞不保证成员等概率，无后继则空，不回绕，不跨组。组与成员来源有冲突时失败回滚。复用 sample_entries 的单一算法，在同一次投影保留锚点与成员绑定，禁止二次抽取。预检成功封套与内部 DTO 后调用 advance(state=committed,status=200)，同事务提交。出错不留 processing、半份样本或部分收据。
4. 重放只接受已提交且完整的原绑定，按当前可见性一次批量复核同一个 list_id、member_id、first_order、规范定义、content_id 和完整 ListEntry 摘要。要求该成员仍有效且有该内容的有效出现关联。样本的对象是成员和内容，同一内容仍有其他有效出现时无需原 occurrence_id。新增排序更早的出现不能取代原 content_id。未选项变化、纯追加或原空样本不重抽。原项隐藏、内容不再关联、显示事实变化则整份 stale_revision，不补位，不返回部分旧数据，不写新收据。原组清理后 404。损坏的内部形状、摘要错配或状态不完整不能当空样本，拒绝并记录匿名错误。客户端须重新读当前列表并主动发起新请求才能改选。
5. 只读列表和已确认事实，禁止写入学习记录、内容、分组、发生、错题、题单、复习、反馈、排期或计费。没有外部调用或异步任务。内部投影不授予跨期、跨组、跨请求的内容读取权，不作为业务侧引用或阻止原删除。

## 3. 持久化与预算

- 不增加表、列、索引或迁移。沿用 edu_operations 的家庭操作键、actor、child、command、resource_id、digest、revision、state 和 edu_operation_parts 的请求/响应片。请求存规范 ReviewSampleRequest。内部响应 StoredReviewSample 仅含 list_id、snapshot、upper、anchor 和 0..limit 个 ReviewSampleBinding，每个含 member_id、canonical_id、content_id、first_confirmed_order 和 entry_digest。entry_digest 为完整 ListEntry.model_dump(mode="json") 按键排序、紧凑、ensure_ascii=false 的 UTF-8 SHA-256 小写十六进制，绑定当时名称与分组，原文不复制入收据。无图、签名、令牌、姓名正文或原始模型响应。内部引用按逻辑重验，不加 FK 阻塞业务清理。
- 正整数首序 ≤2147483647，upper 非负且不超过该上界。anchor 仅 upper=0 时为空，否则 1..upper。每个首序在 [anchor,upper] 内严格递增，member_id 不重复，选项数不得超过原 limit。Id 与 Digest 沿用原约束。见[正反样例](examples-04.json)，semantic_reject 尤需服务守卫。
- 内部投影生命周期与现有操作一致，不引入自动过期或独立历史接口。删除孩子或家庭由现有清理事务移除其操作片与根，单项解除后只余不可恢复内容的绑定。新键每次至少增加一个操作及请求/响应片，未发现可直接保证此入口配额的全局证据。生产启用前由 10 核对入口限流、增长与清理，未验证保持关闭。不得用全表计数临时充当限流。若需新的保留期限、限流存储或清理任务，须另呈审。
- 复用成员分页与出现关联索引，限定 ≤20 个成员后再批量检查内容。业务 SELECT ≤8，身份与事务控制单计，另计受限登记查询与片读写。禁 N+1、全量成员预读及数据库随机排序。大组和大量同成员出现均要查执行计划。请求、内部响应及 HTTP 响应各 ≤65536 UTF-8 字节，片 ≤32768 字节且 ≤3 片。超限在提交前拒绝。只允许匿名计数、耗时、状态、字节与失败码。
