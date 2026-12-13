# LITERAL-TEXT-SPEC-01-R2 · 原文回流与编辑命令

Status: DRAFT · 2026-12-13 · R3 · 待独立设计增核与具名批准

本稿与[原文字面案](../literal-text-01/LITERAL-TEXT-SPEC-01.md)及其中的 ADR 和 POLICY 共同呈审。只补[设计 R1](../../REVIEW-EDU-LITERAL-TEXT-DESIGN-R1.md) 两个缺口、旧严格入口和路径。原 [00467f5d 清单](../literal-text-01/DRAFT-LITERAL-TEXT-01.sha256) 2/2 保留。批准人、日期与消息待填。未改生产、测试、已批准合同或其它待审包，不重启 I01 分类器修补或实现复评。

## 1. LT-R1-01 · 正式名称重入模型

新增影响 [FEAT-004](../../../../../docs/domain/features/FEAT-004-daily-learning-suggestions.md) 和 [FEAT-014](../../../../../docs/domain/features/FEAT-014-daily-review-worksheet.md)。General.title、Poem.title、Math.problem_family 等可经 knowledge/textbook_definitions → learning/commit、save_results → KnowledgeItem.name 进入长期数据。读取已确认记录时仍是不可信文本。R1 只管教材入口不足。以下是接收范围变宽的**必要前置**，旧回退提供者也必须覆盖。

00 在 knowledge/content_contracts.py 保留 `validate_restricted_text(value:str) -> str`，按旧版本 55b946ed 的完整准入规则执行原协议、控制符及严格标记检查。原规则仅作兼容性限制，不声明它足以判断一切文本意图。明列正文与输出规则仍按 R1，不向正文恢复此检查。关键机器字段、外发候选和非正文的 AI 参考明确使用严格入口。不得在 guard 中增加按数学样例判别的分类器。模型和工具继续执行各自更严格的原规则、来源证明、固定地址、预算和隐私过滤。只有两道准入都满足才可发。对旧规则不能表示的紧凑数学，保留原文和本地操作，外发诚实不可用。

10 负责下表受信 worker 与 provider 的发送入口，04 负责学习编辑和持久事实，02/03 沿 R1 本域入口。路径相对 apps/api/src/push_kids。读取路径用于定位事实，只有“核验与写入落点”列授权增量修改，未授权其他业务规则。

| 场景与读取路径 | 核验与写入落点 | 被拒后的动作 |
|---|---|---|
| 同日、当日计划、历史候选。agent_processing/context.py 及 history_search.py 的知识名称、复习方法、历史证据片段 | 10 agent_processing/runner.py 收到历史查询结果及 pipeline.py 的 register_option、match.options、reuse.matches.selected。stage_provider.py 只在相应通信阶段逐字段复核最终有界数据；providers.py 旧 analyze / analyze_with_history 在 _prompt 拼接任务与同日候选前、每次历史工具结果加入上下文前及 responses.create 前复核候选。 | 不删除、替换、清洗或截短冲突候选来构造“新知识”。该次匹配/复用不能完成时，保留原记录与历史，走原不可自动匹配、人工复核或明确失败，禁止按 new 提交、自动等价、评分或生成额外排期。 |
| 覆盖比较。agent_processing/coverage_worker.py 从队列重取已确认新旧名称、类别、方法和证据；同步链也走 propose_coverage | 10 agent_processing/coverage_worker.py 在重新装载后、coverage.py 在组合 pairs.new/old 前及 stage_provider.py 的 coverage 最终载荷上核。 | 整次可选覆盖比较按现有不可用处理，不写覆盖、替代或掌握，不以缺失旧项判断新增，手动学习仍可用。 |
| FEAT-004。knowledge/learning_context.py 的已学集合→learning_suggestions/generation.py 的 bounded_context_json | 10 在 learning_suggestions/generation.py 形成模型专用任务前、learning_suggestions/worker.py 重新解析持久任务后、agent_processing/suggestion_provider.py 在 suggest 最终 responses.create 前核 knowledge[*].name/category 及由已确认学习派生的名称字段，原 previous/excluded 的隐私和准入不变。 | 不剔除历史条目使资格或覆盖看来有变化。走现有 generation_unavailable/失败路径，确定性拒绝不消耗外部调用、不自动重试同样无效的上下文。保留已批准 StudyTask 与家长记录入口。 |
| FEAT-014 旧现场题单。planning/worksheet_projection.selected_worksheet_items 读取 KnowledgeItem.name 与 review_method | 10 review_worksheets/worker.py 在 _claim_one 构造 WorksheetInput 时、原队列取回后，agent_processing/worksheet_provider.py 在 sanitize_review_text、match_public_topic 之前核原 knowledge_title/review_action，发检索前核准入和固定公开主题，最终 clean_items 组装后及实际发送前重核。 | 不把受限标题删到只剩可检索词。不调用搜索、生成或备用模型。沿原 input 非重试失败，保留原有效计划、题单与反馈，禁止以删项重选替代。 |
| FEAT-014 新备题和旧复习材料。agent_processing/review_material_worker.py 按已确认主题、规则与考点取回 | 10 在 review_material_worker.py 对与知识标题、规则和考点绑定的原工作项于净化前核，review_material_provider.py 在 exam_points/questions 与最终 responses.create 前核相应字段。保留现有隐私和更严输出限制。 | 沿原备题不可用或失败，不影响正常反馈，不创建替代材料。无生产调用的 legacy_review_points 仅保留兼容测试。 |
| 教材目录和课标、课次。继承 R1 | 03 负责 curriculum_kebiao.py 的 _source 与 textbook_chapter.py 的 _clean，10 负责 agent_processing/curriculum.py 的 _synthesis_payload、_generate 及 stage_provider.py 的 curriculum_select/curriculum_summarize 最终发送前核公开引用与目标名称、边界、教学片段。 | 原目录本地证据可按 R1 保真。未知来源/不满足旧外发要求留待核，禁止切到自由搜索。 |

原始照片、原始家长输入、工具 JSON 语法、系统提示和完整序列化字符串不纳入无差别扫描。校验针对上述固定语义槽，序列化前核最终**业务字段**，防止把 JSON 结构当成正文。先核派生前的原持久值，再核实际待发字段；缩写、去标识、切片、缓存和工具重试不得使原本不允许的内容变成允许。服务端对同一当前作用域和版本重新鉴权。拒绝时记录固定阶段和匿名错误，不保存输出原文、上下文、身份或命中值。未发现实际越权执行或发出的证据。没有可证明的完整守卫时，不能放开新正文写入。

### AI 独立参考

[AI-REFERENCE-SPEC-01](../ai-reference-01/AI-REFERENCE-SPEC-01.md) 的 expected、explanation 均不在明列正文中。若该独立案获批，05 在该案已限定的类型、写入、重放、读取和旧详情投影使用保留的 validate_restricted_text，按两个字段分别校验，严守各 1..500、总 4096 B、禁止标签形状和资源、拒绝重复键及原始载荷。批准本稿不授权 AI 参考迁移。若两案次序不同，须先保持 05 当前旧严格语义的可用入口，再拆分新正文，不能静默把原调用改成宽松校验。

## 2. LT-R1-02 · HTTP 新写拒绝且旧草稿可读

设计决定为新 `PUT .../aggregates/{aggregate_id}/draft` 的 EditDraft.name、goal、boundary 均按 R1 正文规则校验，含禁止协议或控制字符时返回 422 invalid_input 且不产生新操作。HTTP 即拒绝发生在鉴权和**原键同载荷重放判定之后**的首个新命令校验点，早于任何内容写、版本推进或批准行为。不能在所有旧 patch 共用的无条件 model_validate_json 路径先拒绝历史读取。原传输形状、额外字段、类型、重复键控制及已有限制不变。

1. 00 learning/education_contracts.py 在 EditDraft 增 `validate_new_text(self) -> None`，按固定三字段调用正文入口，不接受客户端豁免、来源布尔或启用参数。必须显式调用。现有 decode_request 负责原始 JSON 和严格形状，对这三字段仅凭 decode 成功不授予新写。04 learning/education_service.py 的实际 editAggregate 用例在 _snapshot 鉴权、registry.claim 确认非重放后立即重验整份 DraftChange 字典和三字段。原键同内容只返回原收据，异内容 409。新命令错误由原 learning/education_router.py 映射匿名 422，回滚 claim，绝不推进 patch、draft、内容、cancel、摘要、收据或正式数据。对非 HTTP 直接调用相同要求。
2. 04 learning/edit_drafts.edited_member 在 create=True、create=False 两分支均以原完整不可变目标的 model_dump 字典，合入服务端核过的 object、goal、boundary 及 content_id，**完整重构 TargetProposal**。先用原 ID 预验，再用实际存储 id 重验。不得依赖 model_copy、已构造实例自动重验、语义键相同或 target_supported 为真。商定 02 knowledge/content_templates.py 持有 `validated_target(value:TargetProposal) -> TargetProposal`，以完整 model_dump 后 strict model_validate 重新校验嵌套对象和数组。semantic_key 接非空 target、target_supported、target_matches_content 各权威入口都必须先完成此步骤，失败不得返回可信身份。04 复制原目标时直接对合并字典作等价严格重构，03 knowledge/textbook_definitions.py 在准入检查前沿用同一 02 守卫。保持原来源、权限、问题版本、教学任务、考点和身份校验。
3. 旧 patch 经 _draft 和 DraftView 原受权读取保留原文，已提交事实和原收据不被重写。发现历史曾通过三字段旧传输层但不满足现写策略时，仅可读、排除或以新合法编辑替换，不能直接确认、复用、合并、恢复为可自动提交或进入外发。04 在重建 overlay 及确认前先核新约束，不合法时返回原明确冲突待重核，不删 patch，不把损坏/越权包装为正常内容。禁止新增能够跳过检查的写法。历史协议外的损坏数据仍按原失败处理。

## 3. 时序及验收增量

```mermaid
sequenceDiagram
  participant E as 原编辑用例
  participant K as 02及04权威目标
  participant W as 受信任务
  participant P as 模型适配器
  E->>E: 鉴权及同键重放判定
  E->>K: 新正文与完整目标严格重构
  K->>K: 来源、身份及版本通过才可持久化
  W->>W: 队列或历史取回后按派生字段严验
  W->>P: 仅已准入上下文
  P->>P: 最终发送字段严验，拒绝则零请求
```

沿原架构图与状态。10 持有以上具名发送入口及队列守卫，不能由 00 直接修改这些文件。跨域按已有知识合同正向引用，不使 knowledge 导入 agent_processing 或 learning。以下仅补原 LT-01..05，原有正反矩阵、原生与兼容读仍待验。

- LT-06 合成新接受的明列标题经真实确认形成 KnowledgeItem，再分别走同日、计划、历史命中/续查/reuse、同步和队列覆盖、FEAT-004 生成及重领、FEAT-014 题单检索/拟题及备题。分别在入队前、队列读取后、末端 payload 变造时验证受限字段没有跨出 transport，正常对照应能到**隔离测试 transport**。不因候选减少误判新知识，不产生正式记录或排期副作用。另测已有严格 AI 参考文字与协议反例。无真实联网、工具、模型或费用授权。
- LT-07 原案反例 `boundary=https://example.invalid` 及 name/goal、数组篡改、继承实例、编辑重构后换 content_id、确认与旧 patch 重读。验证真实 HTTP 新写 422，事务内表与版本和新收据零变化、原键同内容可重放、旧 patch 可读可改不可直接提交，合法紧凑数学与标签字面原样回读。旧 scope、来源和时钟变化继续优先拒绝。
- 对应原案 §9 外增 tests/unit/{test_coverage_contract,test_stage_provider,test_worksheet_provider,test_review_material_provider,test_staged_analysis,test_analysis_agent_runner}.py 和 tests/integration/{test_education_confirmation,test_history_search,test_learning_suggestions,test_review_worksheet_worker_runtime,test_review_materials}.py。原有主会话文档合并增加 FEAT-004/014 兼容回退说明，不改标题上限、计划选题、支付或线上开关。

## 4. 证据

2026-12-13，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。原两项清单核验成功，原 46 依赖在独立报告时仅 36 项仍一致。[重绑基线](baseline-text-02.sha256) 初次 82/82，`shasum -a 256 -c --quiet` exit 0。按报告与上表用 rg 追踪 responses.create、generate_stage、knowledge_title、bounded_context_json、edited_member、DraftChange.model_validate_json；sed 读取 generation.py 108–169、worker.py 99–157、worksheet_provider.py 309–339/431–459、education_service.py 802–838/1342–1376/1478–1510、edit_drafts.py 276–342 和 education_contracts.py 204–240，exit 0。此为文档设计增量，原 I01 额外实现核对已用尽，代码、测试、provider、全链、双库、原生、实施 Review 与发布均 NOT_RUN。
