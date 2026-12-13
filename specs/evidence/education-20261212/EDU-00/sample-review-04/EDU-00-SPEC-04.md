# EDU-00-SPEC-04 · 有序字词表的复习取材请求

Status: DRAFT · 2026-12-12 · R3 · 独立候选，待主会话集中呈审

- 对应 FEAT-001 的已确认内容和 EDU-02 同组取材。FEAT-014 / BHV-047 仅作兼容保护。拟一并确认本文、下方 ADR-EDU-00-04、[EDU-CONTRACTS-04](EDU-CONTRACTS-04.md)、[字段与路径](sample-04.delta.json)、[样例](examples-04.json)及 §9 的 02/10 接线范围。批准人、日期、消息均未填写。批准前仅作只读核证与设计演算。
- 继承[03 活动 Spec](../../../../active/EDU-00-CONTRACTS-AND-DATA.md)及[冻结基线](../FROZEN-03.sha256)，SHA-256 `bb2e4e8f8c898dd5a10416fac82ccd67f030fb24666c9db548daa52e8bc303f6`。未列章节、测试及原门禁不变。03 继续有效。本文不计入 03 实现复评。
- 父会话要求核证 [§4](../../../../education/EDU-CONTRACTS-01.md) 的“既有取材请求键”。[02 §9](../../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md)目前只授权三条 GET，[02 EVD](../../EDU-02/EVD-02-IMPLEMENTATION-02.md) 明确缺持久请求。目标是为已认证且有写权的显式调用者在同一字词组抽一次连续材料，丢响应后同键可恢复。只交付受限后端能力。没有已批准的小程序触发入口，前端、题单、自动出题、学习确认、复习反馈及排期均无改动。若要求用户可见闭环，需另定入口和 DREV。

## 1. 已核事实与具体消费者

以下路径相对 apps/api/src/push_kids 或 apps/miniprogram，源码版本见[只读清单](baseline-04.sha256)。

| 调用链 | 证据与结论 |
|---|---|
| knowledge/education_router.py → ordered_collections.list_summaries / list_entries / read_content_part | GET 可以取 list_id、分组、内容和按可见性隔离的条目快照，无法提交取材请求。sample_entries 由测试调用，previous 只是本次进程收到的可信选项。当前复查已支持较早排序的新出现加入后仍按原序与原 content_id 取回。缺少跨请求持久入口。 |
| pages/today/index.js:419、pages/review-worksheet/index.js:150 → review_worksheets/router.py → service.today → bank.snapshot | 旧接口有日期、计划及重试次数。bank.py:58 按计划取题，models.py:62 的 BankWorksheetPick 唯一键是家庭、孩子、日期、knowledge_id，绑定非空题与计划项。没有 list_id、请求、成员序列与锚点。同一知识可以出现在多组，不能由当日选题反推。非题库分支也按原计划生成。 |
| pages/today/focused-review.js:61、pages/submission/review-material.js:83/200 → 旧 observed-points / review-materials | 前者按一个知识读观察点，后者按提交读写复习材料。knowledge/review_models.py 的 ReviewMaterial 按来源键与知识绑定，不能承载多成员请求。 |
| bootstrap/education.py → persistence/education_operations.py | 当前 16 个受限命令无取材。claim 仅接受 POST/PATCH/PUT，绑定 actor、家庭、孩子、资源、命令、实际路径与正文。advance 可在同一事务持久化小型结果。可复用存储，不能借用其他命令、GET 或 SaveReceipt 语义。 |

## 2. ADR-EDU-00-04 · 建议选择 B

| 选项 | 收益与代价 |
|---|---|
| A. 只保留现有函数，延后 | 无新增接口，可继续验证单次抽样。跨请求取回无权威来源，§4 的重放保持未交付。 |
| B. 新增一个 02 取材 POST，复用 10 的受限登记与清理 | 明确授权和重放范围，单短事务，无新表、列、索引、迁移或独立收据查询。每个不同键增加操作记录和分片，需要防止无限发新键。没有新 UI。 |
| C. 改现有每日题单，或新建样本表 | 前者必须定义题与多组材料映射、触发、保留、反馈和兼容，改变 FEAT-014。后者在有独立历史检索、按组过期等目标时才有必要。两者超出当前最小缺口。 |

## 3. 架构、调用与状态

```mermaid
flowchart LR
  B[10 bootstrap] --> R[02 knowledge.education_router]
  B --> O[10 受限 Operations]
  R --> C[02 ordered_collections 取材用例]
  C --> D[00 knowledge 公共 DTO]
  C --> L[02 现有字词表读取]
  C --> P[02 受限登记协议]
  O -.注入.-> P
```

```mermaid
sequenceDiagram
  participant A as 已授权调用者
  participant K as knowledge
  participant O as Operations
  A->>K: GET lists 和指定组 entries
  K-->>A: list_id 和条目 snapshot
  A->>K: POST 新键或原键及原请求
  K->>K: 同一事务锁定与复核主体及组
  K->>O: claim
  alt 原键一致
    O-->>K: 内部绑定
    K->>K: 批量复核原选项
  else 新键
    K->>K: 比对快照并选取，预检实际响应
    K->>O: advance committed
  end
  K-->>A: 提交后返回材料，冲突则不重抽
```

```mermaid
stateDiagram-v2
  [*] --> Processing: 鉴权成功且新键
  Processing --> Committed: 抽取与收据同事务提交
  Processing --> [*]: 失败回滚
  Committed --> Committed: 原键原请求且选项有效
  Committed --> Committed: 异请求或失效拒绝且保留原收据
  Committed --> [*]: 既有孩子或家庭清理
```

## 9. 待批 owner 与路径

- 00 在 knowledge/curriculum_directory_contracts.py 补三个公开 DTO，tests/contract/test_education_contracts.py 补形状与反例。既有开放字段和 03 快照不变。
- 02 在 knowledge/ordered_collections.py 负责唯一用例、内部绑定、窄登记协议、鉴权与事务，抽样和重放共用现有成员投影。knowledge/education_router.py 仅校验传输与委派。tests/integration/test_ordered_knowledge_collections.py 增加双库、并发、回滚、查询预算。无需 knowledge → learning、review_worksheets、agent_processing 或 bootstrap 新依赖。
- 10 在 persistence/education_operations.py 仅增一条允许的命令，在 bootstrap/education.py 注入单命令实例与默认关闭的装配参数。tests/integration/test_education_operations.py、test_education_end_to_end.py 覆盖真实注册与故障。既有 /receipts 与 page_roots 不接收采样收据。若须新增共享路径或改变全局开关，另列批准。
- 批准后各 owner 先更新本人活动 Spec 与批准记录，主会话合并 Feature、Behavior、Architecture、API 与执行索引。无可见 diff，UI/DREV 与发布文档现行事实不变。

## 10. 验收与停用

| TP | 可证伪验收，当前实现均 NOT_RUN |
|---|---|
| 04-01 | 严格对象、整数、摘要、协议、键和未知参数拒绝。02/03 旧请求与能力响应逐字段不变。禁止旧命令取回内部投影。 |
| 04-02 | 空、首尾、空洞、1/20 上限、同词跨表、隐藏恢复、同成员多发生，随机锚点只在新键生成。确认不产生题单、反馈、学习、到期、内容或列表写入。 |
| 04-03 | 同键双并发、提交前异常、提交后丢响应、异 actor/路径/限额/摘要、撤权、删档、跨户、大小写、冻结、后加成员、已选内容解绑、内部损坏，均按合同拒绝或精确重放。 |
| 04-04 | SQLite / MySQL 5.7 的 1、100、10000 规模和多出现倾斜组做 EXPLAIN 与字节计量，禁逐项 SQL。10 原有 10k/50k 及 5 万题/10 万作答门槛另保留。旧题单开关双态和材料读回、清理、回退重启须验证。 |

仅在具名确认后才运行实施 Red、Green、静态及架构、独立实现 Review。失败停用新命令，保留现存收据，不删除旧数据。未授权真实材料、付费、上传、发布。无云交付，03 活动状态不变。
