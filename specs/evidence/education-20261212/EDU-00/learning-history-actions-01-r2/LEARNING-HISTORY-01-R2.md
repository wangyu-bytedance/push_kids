# H · LEARNING-HISTORY-01-R2 · 已采纳题源与图像位置

Status: DRAFT · 2026-12-13 · 风险 R3 · ADR/PORT-LEARNING-HISTORY-01-R2。批准人、日期、消息待填。仅 H，替换[原 H §3 及 H 的相关验收和归属](../learning-history-actions-01/LEARNING-HISTORY-ACTIONS-01.md)，保留原 §1、§2、§9 未变项。[HA-R1-01](../../REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R1.md) 要求在外部检查完成后重核。V、A 各自独立，不借新正文或动作权限。

## 1. 建议分开决定

**H 仅提供题源文本与位置。** 当前 media/store.py:224–245 在同一 preview_url 中先外部 HEAD 再生成 60 秒 GET 地址，仅核大小。看不到绑定不可覆盖版本及下载有效期的端到端证据。身份快照可能早于撤权，框也无法挡住同页其它儿童资料。本修订移除原 H 的 /preview 与 /content 开放请求，包括本地整页。H 的批准不包含整页、裁切图片、URL、下载、本地文件访问或媒体授权。原普通 active 输入、错题及旧 cancelled 媒体访问规则不动。按第 3 节另议整页，未单独决定前两个图像 GET 均不注册，切勿显示可打开原图的入口。历史图像回看仍属未完成范围。

- 保留原 records/{record_id}/occurrences 的 all 入口、原记录和批次绑定、0..20 行、探 21、排序、≤3 业务查询与原 GET 路径。它只列正式发生与知识，不能据此取得题源、正文或任意同批材料。
- 第二个 GET 保留原 H 来源路径、过滤、显式翻页、物理边顺序、≤50、limit+1、预算及完整的身份复核。响应改为 `{snapshot:H,items:[{edge_id:Id,evidence:LearnedEvidence,ref:HistoryRef}],next_cursor:Cursor?}`。HistoryRef 是严格 TextRef、ParentRef 或 ImagePosition。后者只有 `{source_id:Id,question_id:Id,role:ImageRef.role,page_ordinal:1..9,coordinate_space:"uploaded_1000",region:Box,transform_version:R}`，Box 及 role 按冻结 02。无 quote、media_id、路径、图像、content_id、正文、签名、缩略图或下载参数。时间、题序与定位只指原输入。游标及快照固定独立域 history-position-v1，拒旧形、跨域、换人和失锚。不自动转普通材料查看或拼接另一个批次。正文另走 V 的已验精确键投影。H 未授权任何内容键，V 无须 H。
- 07 仅在已授权的历史行和单独的 HistoryRef 分支展示。文字保留原引文，图像只给原页与已核位置，无底图不得显示伪造题图或以坐标推断题意。组件遇 ImagePosition 不能进入普通 ImageRef 下载、点击、长按或缓存逻辑。原组件需要可见变化时先做对应 DREV/FEC。未提供设计批准时仅准备后端合同，不声明前端可达。

## 2. 有界来源取证

04 保留原活动正式链、accepted、唯一行、commit、知识和原 G，科目 active 和归档孩子沿原 H。无原始关系拒绝。先核同 S、I、P、成员和真实支持，再由 01 原题投影，任何位置不符整页拒绝，无回退。03 在 knowledge/education_targets.py 增加固定 `read_history_support(db,family_id,child_id,*,input_id,proposal_revision,subject_id,support_ids)`。仅受信服务参数，S、I、科目均为真实服务端值，P 正整数，1..50 个唯一支持。原 read_occurrence_support 的同域严格七元组及一条 SQL 不改。新窄函数沿用其谓词、支持摘要及精确集合，额外同查 P，按 T 严格解析 ≤48 KiB 的原 proposal，核提案 T、科目、sid/code/group 在 _edges、B/R 及逻辑题集合。返回按 support_id 键控的原七项加 B、R、P、question_ids，只供 04 核 commit 和原题，不回传 proposal 或正文。与 V 同时获批时 03 复用同一原始支持校验，不引第二套规则。H 单独时不依赖 V 的多个新类型或原件授权。

01 固定 learning_history_refs 签名沿原稿，只对确切的 (source_id,question_row_id) 取同 S、I、B、R 的 MaterialSource、Question、Input、Submission 和按需 MaterialPage。禁止用新版或同页补齐。逐个重建原 SourceRef，再检查 S、物理题、qid、source_id、reading_order、ordinal、原版和范围。TextRef 要求原 text_snapshot[start:end] 逐字相等。ParentRef 仅用已采纳目标的直接支持原件，保留当时存储的 quote，不用编辑历史或 statement 补齐超过 300 的部分。ImageRef 必须有同版 MaterialPage 和合法 SourceSnapshot，核实际输入、页号、SubmissionMedia.id、页变换及框。只映射到 ImagePosition，禁止复用普通完整图片 DTO 序列化。04 核 qid 属原目标题集和 01 实际题行，保留前缀、点码及逐边分组。历史每页 7/8 个业务 SELECT，04 正式链、科目、G、可选锚、边页、成员，03 支持与 01 来源各一次。读取前开启新快照，原身份另计。无新增按源循环。回退仅关 H。

## 3. 整页另议的必要前置

本节记录未授权的后续选项和拒绝条件，禁止随 H 实施。家庭可读者是否能看整张含未确认同页内容的原图，以及撤权后已签链接可能保留最多 60 秒，需分别明确决定。若不接受其中任何一项，须另审服务器裁切或每次鉴权代理，不能靠客户端画框、隐藏按钮或清缓存消除剩余授权。

1. 如果两项获准，10 以后需在 media/store.py 将外部 HEAD/对象版本和签名准备同纯本地签发分离，不能直接复用 preview_url。先限流和短读事务核原 actor、S、发生、提交、题源及唯一 E，01 核 MaterialPage、SubmissionMedia、claimed MediaObject 的真实归属、sha256 和 snapshot.content_digest。保存精确比较值，仅请求内存。结束第一次事务并释放连接，不携业务锁访问外部。HEAD、预取临时凭据、确认私有不可覆盖对象或不可变版本、真实字节摘要绑定、最短剩余有效期、MIME 和大小，全部在此阶段完成。仅有路径、长度、ETag 或过期缓存不充分。
2. 外部结束后，10 用全新 Session 及新快照从原受信请求重新认证并重查成员、绑定、家庭、角色、孩子、清理状态、科目、开关和原正式链，04 重验同一 O/E、G、commit、输入版及 03 支持，01 重验同题、同源、页、变换、对象、键、版本和摘要。全部与首读逐字绑定，任何变化、鉴权失败、超时或资料撤回立即丢弃，中止且不签名。不得重用原 RR、ORM 或旧 ActorScope。每阶段 ≤8 业务 SELECT，总数和耗时单列。新鲜授权完成后只允许同一受控步骤内的本地签名，不能再等待网络、刷新凭据、重试或在队列延迟签发。若服务还需外部动作则整次拒绝。若要求与并发撤权严格串行，必须另证短锁覆盖所有撤销写者与本地签名顺序，不能把普通快照宣称为原子撤权。
3. 只签该版本一个对象的 GET，时长 1..60 秒且受实际凭证及对象更早截止限制。不能证明对象不可被替换、存储版本与摘要、真实有效期、缓存策略和下载绑定时，云图持续关闭。本地也需逐次重鉴权，在受控同一句柄上校验字节并交付。权限切换清理临时文件和迟到响应。不得记录凭据、路径、正文、图、原请求或响应。外部检查后若已失权，签发器调用数必须为 0。签发后的撤权风险不作“立即失效”承诺。

```mermaid
sequenceDiagram
  participant U as 07 历史页
  participant L as 04 正式关系
  participant K as 03 原目标
  participant M as 01 原题
  U->>L: record 后选 O 和游标
  L->>K: 同版有界支持
  L->>M: 同一输入和真实题源
  L-->>U: 仅原引文或位置，无下载能力
```
调用图沿原 H 去掉媒体边。页状态仅未载入、已授权页、失效清窗，整页无可达状态。

## 9. 交接与 TP

原 H §9 去掉 10 api.js 的本地下载与任何媒体改动，07 仅已批准历史入口的安全渲染。03 增 knowledge/education_targets.py 与 tests/integration/test_education_textbook_resolution.py。01、04、10 及原测试归属沿原 H，无新消费者。media/store.py 仅为调查基线，未授权修改。H01 保留原记录和范围矩阵，补同 S 错 P、T、同页未绑定源、位置 DTO 无 quote/media_id、父编辑仅保留直接引文、伪造旧游标拒绝。H02 在普通用户和 viewer 的历史入口均断言无媒体 GET、无签名和下载，无原始内容键，重开/换人/迟到无旧窗。整页另案须以模拟 HEAD 屏障，另一真实连接分别撤权、删档、冻结、撤发生、换边与对象，恢复后零签发。验证一次成功只签相同版本及到期，核 59/60/61 秒、地址滞留和到期后拒绝，不能拿本案无外呼代替未来正例。

[输入](baseline-ha2.sha256) 96 项，旧 74 项保全，复核 59/74。静态 DRAFT，原 H 的整页建议已撤出本次范围，历史图片缺口明确保留。未获批、无生产改动、未跑 TP。
