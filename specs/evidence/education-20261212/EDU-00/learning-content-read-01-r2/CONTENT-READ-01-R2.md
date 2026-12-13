# V · CONTENT-READ-01-R2 · 以当前引用定位正文

Status: DRAFT · 2026-12-13 · R3。批准人、日期及消息待填。仅 V 的 ADR/PORT-CONTENT-READ-01-R2。保留[原 V](../learning-history-actions-01/CONTENT-READ-01.md)及[原 5 项清单](../learning-history-actions-01/DRAFT-LEARNING-HISTORY-ACTIONS-01.sha256)。本文替换原 V §2 裸读/历史定位、§3 见证选取与科目权限、§9 对应增量。不批准 H、A、题卡、取材、媒体、写权限或其他新案。[R1 两项意见](../../REVIEW-EDU-CONTENT-READ-DESIGN-R1.md)尚待独立复核。适用原文未变约束。

## 1. 失效、损坏与兼容

反例是同 S、同一不可变正文 C 有一条已失效和一条有效关系，旧关系排前。按 content_id 取第一行失败只能说明该行不能作证。先对所有历史 JOIN 再 LIMIT 1 仍可能扫描长失效前缀。反向逐条走、换排序和把已确认权授给编辑权限均不可取。本案采用**已有条目的确切定位**，不增加权限表。H 完全关闭时同样可用。

- 通用首步沿 V1 身份和快照。失权、清理、跨作用域、内容自身损坏、不可验证的类型或存储片损坏、事务错误都是整次失败，不改走其它授权分支。跨户的其他数据不能作为本 S 的候选。选中关系存在错挂、归属矛盾、伪造子键、明确的版本冲突或违反唯一性属于数据损坏，拒绝该次受影响读取并留匿名错误。**正常失效**包括撤销、合法删除关系后不存在、非活跃历史事件、过期提案、已替换版本、仅 stage 未发布、原入口已不再选中该内容。这些不是正文损坏，也不能否定相同正文另有独立合法引用。已知无权关系不能被其它关系抬为有权。
- 明确上下文逐项重验，只从请求指定的有效绑定取得正文。定位失败返回原 404，当前主体仍有权的聚合版本变化才 409。指定请求绝不转裸读、其它类别、同题新版本或另一发生。**合法读保证针对可以指明的实际存活关系**。新消费者发起第一次请求就带当前页面所知定位，不依赖先尝试一个歧义裸 ID。缺少可见引用的旧缓存重新从原授权页面进入，不能靠缓存 ID 遍历。
- 只带 id 和 part 的 02 裸读保留为受限兼容读。按 02 列表、04 正式、03 已发布原始目标三个互相独立的索引前缀分别探至多两个**未过滤**候选，再在固定范围内核各自见证。两行探测按索引直接取，不额外对未索引列排序，允许数据库任一顺序。唯一候选可核时按原规则读。多行时只要本次有已核合法见证也可读。只见正常失效、不可见或多义时，继续检查其它类别，不能提前断言无权。都无可核见证时统一 404，不暴露是否还存在其它版本或未读候选。次数与历史总长度无关，不能循环分页。为控制预算，单类两个候选用同一批 SQL/受限 JOIN 复核，不逐个调用服务。
- 此取舍明确收窄仅凭裸 ID 对歧义旧数据的兼容，**不承诺任意裸 ID 找全**。即使裸读因长失效前缀无法建立见证，以下精确路径必须命中存活关系。无上下文的旧客户端仍可读取有明确见证的原稿和已存正文，未决副本必须升级。在仍依赖歧义裸读的旧调用方迁移或提供明确升级处理前，不宣称兼容验收。不得回退到旧同户无条件读取。若产品要求所有历史裸 ID 必达，需要单独审批受维护的活动引用索引和生命周期写入，本稿未授权。

## 2. 精确路径和实际调用方

原 readContent 成功仍为 ContentView。身份、S、no-store、片 1..80、未知和重复参数拒绝、每片新快照及原解码守卫不变。禁止原 V 的 HTTP 形状互相混用。所有新增定位以服务端已授权关系为准，不允许自报角色、raw input 或反查自由搜索。

### L · 02 正式字词表

`GET /content/{content_id}?view=list_entry_v1&list_id=L&first_confirmed_order=K&part=P`，L:Id、K:R 必填，P 默认 1。此分支只需原 education-2，沿现有 /lists/{L}/entries 的可见性；客户端已经知道路径 L，原 ListEntry 已有 first_confirmed_order 与 content_id，无须增加 ListEntry 字段或借用 H。此定位明确指向**该列表当前展示的该条**。不是任意一次往期取材或已移除成员的重放。

1. 复用 _get_list 核同 S、真实学习科目、列名和列表。按 uq_edu_list_members_order(S,list_id,first_order) 恰查一位成员并核 active、knowledge_id、科目和同租户已确认行。禁止用 start=K、limit=1 跳到下一位。K 不是分页偏移。依旧走该列表的现有定义可见、身份与成员守卫，不通过首次确认顺序取任意孩子的同序行。
2. 对**该成员**沿现有 _members 的 uq_edu_list_occurrences_event(S,member_id,occurrence_id)，按 occurrence_id ASC 精确前缀首行。这一步重放当前展示的唯一选择函数，不是从多条不明历史推断“存在”。02 remove_occurrence 先物理删除所撤关联再重算 active；保留的旧 inactive member 在第一步就已排除。不同成员/其它列表再多失效引用均不能影响本次选择。原 ID 若与该条当前选中 content_id 不同即 404，重载列表。不得在该条下向后扫描相同内容，不能把未被列表选中的旧样本当作当前条目。
3. 对该**确切** ListOccurrence 核 S、member_id、occurrence_id、content_id 与真实 KnowledgeOccurrence、LearningRecord、KnowledgeItem、科目同域同身份。生产 10 固定注入 04 verify_list_occurrence 核同一 occurrence 的教育状态，无 edu 事件时按纯旧原关系核。若有已撤教育事件仍留下同一列表边，这是清理一致性异常，不能伪装成旧关系或挑下一项；该错误列表项禁止返回，独立合法条目仍能凭自身定位读取。启用前验证所有撤回均与 remove_occurrence 同事务断开；若实际保留无效前缀，必须先修复同事务移除和既有异常，不能用旧边支持 V。纯 02 独立装配无教育表时只允许经实际受信配置验证的纯旧关系，生产缺依赖一律关闭。
4. L 同时覆盖停用科目和归档孩子。按 ordered_collections._subject 只读分支、_get_list、_check_binding 的真实范围核 kind=learning、同 S、成员和发生。**不要求 Subject.active 或 Child.active**，但必须非 deleting、有效家庭/成员、当前列表和真实关联。此例外只允许读取该正式列表含正文全部分片，不给新写、任意未决稿、来源媒体或 04 其它读分支。生产 04 verify_list_occurrence 在本用途按 S、发生、知识、正式列表关系核实，不得复用 subject_scope(active=True) 或整条 H 的 active 科目条件。原 _child(lock=True)、_subject(write_name=...) 写入拒绝保持。纯旧独立列表 getter 的无定位与精确定位都沿此历史规则。

### O · 04 正式事件正文

- 原 `view=occurrence_v1&occurrence_id=O&edge_id=E` 与 exact edge 规则不变。为避免依赖 H，引入 **仅 V 的定位投影**。既有 `GET /occurrences/{O}/sources?view=content_keys_v1&limit=20&cursor=…`，双 03 头，允许参数仅 view、原 limit、原 cursor。只有明确选择时返回 `{view:"content_keys_v1",snapshot:H,items:[{evidence:LearnedEvidence,edge_id:Id,content_id:Id}],next_cursor:Cursor?}`。不带 view 维持 02/03 的七字段原页。仅原 readOccurrenceSources 已授权的同一发生及每条已核边，额外两键直接来自同一已验 OccurrenceSource 行，原定向 04 服务已取得，无额外 SELECT，游标与快照分别绑定新 view，按原 8 SELECT 和 65536 B 缩页规则。无 SourceRef、题干、媒体、整页、新发生目录或他人收据。
- 客户端从已有可读 SaveLine.occurrence_id 或实际授权发生进入。每个展示项可取同一行的 E、C 再读正文，不需 H，也不要求看到某个目标后遍历其它来源。定向 O/E 按 S+id 点查，核 occurrence、content_id、S 和正式链、成员/支持、原版本。即使前面有十万条不同发生的失效旧边，也不从 C 反查。撤其中一次会立即拒其原 O/E，其余有效 O/E 仍可读。仅有列表条目的消费者用 L，不去寻找 O/E。

### G · 当前原稿和编辑

- 07 已有 B、revision、proposal_revision、aggregate_id、draft_revision、content_revision 与 C，按 V1 aggregate_v1 传递。04 从授权当前聚合定位，原始目标先按 ix_edu_members_target(S,aggregate_id,target_id,id) 确定同版真实成员 ≤400，401 探溢。03 从这批确切成员按 S、当前 input、proposal、科目及 content_id 一次限定，逐项比对取到的实际键和严格目标；不能复用 C 反查首行。只需一个匹配成员，按给定成员 PK 驱动，探测 ≤400 项，禁止按历史 C 前缀后过滤。返回严格绑定的已核目标身份。可用的原始提案与其同名已过期版本互不代替。02 取正文前 01 和 04 仍核当前可读学习输入/已发布提案。未决覆盖编辑只按 V1 精确当前副本规则，不能用原稿 C 冒认家长编辑内容。已正式接受的原聚合须取与其确切 S、已接受行/事件绑定的正文，不能使用任意另一条正式边。无原件或冲突不得降级。
- 03 original_content_target 改用 `(db:Session, family_id:str, child_id:str, *, content_id:Id, binding:OriginalBinding|None)`。绑定由 04 核出真实 subject_id、input_id、proposal_revision 与 1..400 个唯一 target_ids；None 仅用于受限裸读。返回 `tuple[OriginalContentTarget,...]`，定向 ≤1，裸读 ≤2。04 经实际成员和原 input 交叉验证。03 只用服务端 family_id、child_id，禁止从知识域新增材料 ActorScope 导入，原领域依赖方向不变。03 受限见证不替换正式 read_targets 的 ≤20 完整目标读取，也不产生查证、提案、编辑或确认资格。

## 3. 成本、归属与验收

- 02 的 L 只在本域校验，04 的 verify_list_occurrence 仅核已选真实关系，原授权回调不得从普通 context 读取任意列表。04 的 G/O 沿注入端口，不跨域查私表。裸读的两候选列表校验按同 S 受限批量见证实现，04 接 `verify_list_occurrences(db,actor,*,bindings:tuple[ListBinding,...]) -> tuple[ListBinding,...]`，1..2 个唯一 (occurrence_id,knowledge_id,content_id)，只返回当前通过的输入子集，替代 V1 单条函数。O 的多边列表页不调用该函数。按原 V 的 12 条详情 SELECT 上限，L 目标 ≤8，O ≤10，G ≤12，裸读 ≤12。每类先孤立有界候选再批量核，禁止在大量失效历史后 LIMIT。实际计划、行数和点查上限均须举证，否则保持关闭。
- 额外路径仅 04 learning/{education_contracts,education_router}.py 的 opt-in 来源键投影，02 knowledge/content_contracts.py 的列表定位、03 knowledge/education_targets.py 的窄类型；其它沿原 V。同一 02 原 ListEntry 响应不变。10 负责两个 GET 的读快照先于身份查询和生产固定装配。07 仅原提交页 G 接线。现无小程序正式 /lists 逐条读正文调用者，L 与 O 先用真实 API 合同验收，不宣称 UI 已可达。不改已审 H 或 02 取材契约。新增、变更消费端另按门禁。
- V04 同 C 跨多个正式 O、多个 L、多个 G 及三类交叠。首失效尾有效、反序、两条失效后有效、1/100/10000/100000 长失效前缀，分别检验真实 L、O、G 精确读，不依赖 H。撤销后旧绑定拒绝，另一路合法绑定仍可读。裸读单类未证时允许核下一类，全部无证拒绝，不以失效当作损坏。跨 S、假挂、错键、错误 digest、损坏正文及清理不容错。核无额外遍历、无盲重试、错误与游标隔离。旧 02 客户端单关系裸读和未携上下文的编辑拒绝均测。
- V05 复用 tests/integration/test_ordered_knowledge_collections.py:747–762 的纯旧夹具，分别令科目停用、孩子归档、二者同时成立，读列表、条目、裸 GET 及 L 指定正文首片与实际末片。若该类字词内容按现行切片只能一片，末片就是第 1 片，另取真实多片正例验逐次授权，不造不合法汉字模板。撤一条保另一、撤末条、删档冻结、失权后第二片拒绝。原 append_occurrence/改写逐一拒绝。启用教育整库下也测 04 verifier 对纯旧列表不要求 active。V06 受控 G 原稿/未决、正式 O、同 C 正式与未决并存、旧七字段及 opt-in 续页、断链、取消和降权，按 V1 双库 HTTP 及规模执行。
- [重绑输入](baseline-v2.sha256) 89 项首验 exit 0，原 V [5 项](../learning-history-actions-01/DRAFT-LEARNING-HISTORY-ACTIONS-01.sha256)保全。核读 02 _members、remove_occurrence、_get_list、旧表夹具及 03 EducationTarget、04 AggregateMember/OccurrenceSource 的实际唯一键。仅设计修订，无生产、双库、前端、用户批准或独立复核结果。
