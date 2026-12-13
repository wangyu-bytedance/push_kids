# LITERAL-TEXT-SPEC-01-R3 · 业务字段出站闭合

Status: DRAFT · 2026-12-13 · R3，待主协调决定是否送审，批准人、消息和时间待填。

与[原案](../literal-text-01/LITERAL-TEXT-SPEC-01.md)、[R2](../literal-text-01-r2/LITERAL-TEXT-SPEC-01-R2.md)合读。ADR/POLICY-LITERAL-TEXT-01-R3 仅增补 LT01 的兼容出口与派生前校验及 §9，不改变已拟定的正文范围、旧严格准入、HTTP 形状、AI 参考、权限和预算。依据[§8 反证与 10 对照清单](../literal-text-01-preflight/TRANSPORTS-01.md)和[第二轮独立核对](../../REVIEW-EDU-LITERAL-TEXT-DESIGN-R2.md)。LT02 已在设计中覆盖，02 content_templates.py 当前 target_matches_content、target_supported、semantic_key 已有完整目标重验时，优先复用原入口，不重复造验证器。历史只读及同键同内容重放仍按 R2。

## 1. 独立 HTTP 终端

10 在 agent_processing/proposal_acceptance.py 的 accept_proposal 判断已有 provider、时限与原能力后，_questions 组装过程中及得到 state 后，先核实际 final_items 中 i 项 name/category/review_method，r 项 name。名称仅凭别名无法区分新候选和服务端已替换的名称，对这两个固定业务项的名称一致使用 R2 validate_restricted_text，字段存在性、可空性、类型和计数沿原 AnalysisProposal、TodoCandidate 与内部状态约束。旧来路的课程名称及复习方法仍沿其更严规则。别名来自原枚举序号，与输入项一一对应。原数组上限、问数限制、字节限制不变。拒绝意外变形，不能将损坏的业务槽识别为“无历史”。旧 provider 为 None 时仍按 disabled 返回，不触发新请求。

10 在 agent_processing/system_one_provider.py 的 evaluate 每次使用**将要发送**的结构重新检查，不依赖上游已经核过。无图定位 body.state.final_items；有图只取 body.state[0] 的 type=text 业务对象 text.final_items。禁止从其它材料块替代该对象。在进入任何等待前取本次业务状态私有快照，生成问题块和图像载荷后，在每次 client.stream POST 之前对最终业务对象作结构与原快照的精确比对和字段严验，避免等槽、打包或下一问块时被换值。传输只消费已核、无共享可变引用的同一份请求。测试专用通用 provider 合成输入沿原契约，生产 accept_proposal 路径必须绑定原 final_items，缺失时不得退回通用路径。实现应置于既有单向依赖方向，由双方已导入的 agent_processing/decision_contracts.py 增加纯函数 validate_final_items(items)，只核固定别名及上述业务字段，沿 R2 调用受限入口。调用侧将校验失败映射到原 StageFailure。全产品源码只有 proposal_acceptance 调用 evaluate。原测试的独立通用字典不属于正式提案，正式路径不得按 final_items 缺失转成通用态。禁止两侧互相导入或另开 HTTP 实现。

在第一个不满足条件的调用前抛原非重试 StageFailure(validation)，由 accept_proposal 转成 unavailable 和 MANUAL_CHECK。原有提案、关联和家长编辑保留，任何已返回的前块也不能部分变为通过。首块即失败为零请求。后块被改时禁止该块和其后调用，已发出的合法前块如实计量。不能触发备用 provider、追加重试、假新知识、删除匹配项、确认学习、打分或排期。原照片、家长原始文字、提示词、传输 JSON、任意图片 base64、问题的固定说明不做全文扫描。只对特定受限业务槽执行既定规则。原授权、请求数、并发槽、超时、日志脱敏与配置开关不变。

## 2. 派生值与历史证据

- 10 在 agent_processing/history_search.py 的 _contexts 同时处理普通检索和 identity_lookup，**在** ORM 值转上下文及任何切片前核 KnowledgeItem.name、category、review_method 与完整 evidence_json。沿现有存储上限先限字节，按真实历史证据格式读结构，验证业务 detail，拒重复键、非法形状及来源不明。没有证据按原可空语义，不能把解析失败装成空。不能对 JSON 串本身作正文判断。保留原业务身份、顺序及 coverage_evidence_complete 真值。无法完整证明或不能形成可验证的有界末端字段时，本次匹配明确不可用；不得把已截断的 JSON 当作用于证明的完整原件。历史兼容格式未确定也走不可用，不凭猜测放行。禁按 4000 字符先切再查。history_search 仅影响现有模型候选读取，搜索索引构建、人工选项和本地读不改。
- 10 的 runner、pipeline.register_option、bound_history_payload、providers 回退工具结果与 coverage_worker 中 k.evidence_json、old.evidence_json 在切片、净化或截前 20 项之前核完整受限字段。末端保留原限制，完整前置检查后仍必须能验证实际发出的证据业务字段。如需缩短只能用原协议可表达且可验的内容，无法证明则停止该次外发。禁止用删候选、截去受限尾部或略过工具结果换取可发送性。FEAT-004 在 generation 缩小数组前核原有界知识集合，任务重读与末端继续核。
- 备题复核实际 name 从 knowledge/review_materials.new_material 和 retitle 链完整保留至 Work.topic。10 在原 review_material_worker 取回完整持久标题、规则和考点时先核，再净化。入队时 new_material 对 evidence 有 strip 和 300 字符截断。为避免放宽字段经派生规则回流，拟由 10 协调知识域原 owner 在 knowledge/review_materials.py 的 new_material 对**将进入自动备题的派生业务证据**在 strip、切片前按旧准入核验，知识名同样在自动备题前核。校验失败时不抛出导致提交学习回滚的异常，沿原 needs_confirmation 仅停止自动生成、保留原知识和证据，禁止删成可调用的子集。既有重置或重新入队操作若不能证明原始受限派生值，继续不可外发。旧队列仅在原件可验证时继续，不能凭短规则重构证据。不得扫描家长原始录入全文。此具名落点须随本案批准，未确认前不放开正文写入。
- 全清单的其它 6 个确认名发送点沿 R2 逐个保留，所有生成、旧回退与重试均在最终业务字段上核验。兼容 _prompt 等字符串出站时从经过校验的私有槽即时组成内容，发前与同槽确定性重建结果等值，不反解析整段提示。课程 MCP 的现有词表、固定工具、隐私和题图隔离不放宽。独立 AI 参考两个字段只沿旧受限入口。任何路径缺实现证据都不能开启新的正文许可。

## 3. 时序、位置和回归

```mermaid
sequenceDiagram
  participant S as 历史候选读取
  participant M as 匹配与复用
  participant A as 提案核对
  participant T as SystemOne
  S->>S: 在截断前校完整受限字段
  S->>M: 原顺序候选
  M->>A: 复用服务端已核名称
  A->>A: 校验所有最终项目
  loop 受限问块
    A->>T: 有图或无图业务状态
    T->>T: 私有最终对象与业务槽逐次重核
    T-->>A: 合法才传输，否则不可用并保留提案
  end
```

原架构、状态、R2 §9 和 LT-01..07 不变，新增具名修改范围为 10 agent_processing/{history_search,proposal_acceptance,system_one_provider,decision_contracts}.py 及由 10 负责的上述 knowledge/review_materials.py 中 new_material、retitle_material、reset_job 的受限入队点。新增 tests/unit/{test_proposal_acceptance,test_system_one_provider}.py，沿用 R2 test_history_search、test_review_materials。现有测试与控制组不得用桩绕过真实装配。主会话按实际结果合并 FEAT-001/004/014/017。旧稿“组件只注册”仅为历史，现有 pages/submission/confirm.wxml 6、20 已 import 并使用 intake.education.wxml，后者 29、36 直接消费 question-source、knowledge-content。此处只更新验收定位，不改宿主或 UI。原生、双视口、六主题、资源和实际文本呈现仍待验。

- LT-08 真实 validate_proposal 替换 name 与 knowledge_name 后分别测 i/r 项、无图/有图、单块/跨 128 问、默认启用/关闭、首块打包后及次块间替换、丢字段、未授权和 transport 异常。隔离 httpx transport 仅检查计数与合成槽，不落原始报文。合法状态按原授权到隔离端点。违规首块零请求，次块无新增调用，保原提案、人工提示、无错判新增或正式副作用。
- LT-09 完整历史串第 4001 字符后含受限值、错误 JSON、合法 Unicode 边界、普通及身份检索、覆盖旧新侧、FEAT-004 数组预算裁剪、规则 300 字后受限、队列重置与历史原件不齐。七个调用点均验正常与变造，拒绝时无泄露、无绕行、不因漏候选伪造新知识，原始家长文字或固定提示中合法比较符不能单独触发误判。
- HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[基线](baseline-text-03.sha256) 首次 110/110，另附[共用协议入口](baseline-decision-03.sha256) 1/1，shasum -a 256 -c --quiet exit 0，原 R2 三项不变。仅静态检查及清单核对，所有新增实施测试、原生与真机、真实网络、模型、双库、独立实现 Review 与交付 NOT_RUN。I01 预算不重启。
