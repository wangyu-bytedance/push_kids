# LITERAL-TEXT-SPEC-01 · 教学原文与执行边界

Status: DRAFT · 2026-12-13 · R3 · 一次独立设计候选，待用户具名批准

待确认 LITERAL-TEXT-SPEC-01、ADR-LITERAL-TEXT-01、POLICY-LITERAL-TEXT-01 及 §9 路径和验收差异。批准人、日期和消息待填。FEAT-001/016，05/08 错题仅验证相同呈现边界。现有 [EDU-CONTRACTS-02 §4](../../../../education/EDU-CONTRACTS-01.md)、[03](../FROZEN-03.md) 与 [02-TP-06](../../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md) 在批准前保持不动。无新 schema、URL、命令、实体、能力开关或交互设计。

## 1. 需要决定的行为

建议把“拒绝 HTML/脚本”具体化到**禁止解释、加载与执行**。在下列明列正文中允许与标签同形的可见字符，包括 `<b>文字</b>`、`<img src=x>` 或 `<script>1</script>`。它们在家长看到的原文中保留尖括号，不会变成粗体、图片或程序。明确改变原先仅凭形状判无效的输入政策，旧测试中相应断言须经批准后逐条迁移。仍拒实际资源字段、协议、控制字符、指令诱导、非授权模型输入及任何将正文转换为可执行节点的用途。能存储不意味着教学依据核验、可自动保存、可信教材或模型出站获准。

[限定复核](../../REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md) 120 组中 119 符合旧预期。四入口都拒绝 `1<x and x=2，y>0` 却接受 `1 < x and x = 2，y > 0`。未引号属性可吞掉 `2，y`，同一对尖括号可以有两种解释。批准的 `a<b>c` 已有相同歧义。根据空白、字母数、自然语言连接词或“看见闭合符”的规则均不能证明作者意图。原 102 组通过没有推翻此反例。原额外预算用完，I01 仍 MAJOR / REQUEST_CHANGES，停止实现与再评，不修改历史测试证明。

## 2. 实际读写与解释点

2026-12-13，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，[46 项输入清单](baseline-text-01.sha256)。本次为静态追踪，不主张未来消费者已安全，也未证实存在实际脚本执行。

| 位置 | 已读事实及风险 |
|---|---|
| 00、02、04 | material_analysis/contracts.decode_request → learning/education_contracts.DraftChange → knowledge/content_contracts.KnowledgeValue.safe_text 对字符串及数组统一调用 validate_plain_text。content_templates.validate_content、content_parts、read_content_view 与重组再次深查。ordered_collections 存 JSON，learning/edit_drafts、education_service、knowledge/education_targets 与 review_material_contracts 复读。必须一起覆盖写、旧读与多片回读。旧适配有长度和无损门槛，不因允许字面文本而移除。 |
| 03、06 | curriculum_directory_contracts 同样继承 KnowledgeValue。curriculum_kebiao.validate_public_entries 调 unsafe_public_text 并检查编号、章节、引用和完整性。KebiaoDirectory → TextbookResolver → curriculum_progress.domain.verify_directory 走本地快照。不能把显示安全当作来源有效或覆盖证明。 |
| 旧 MCP 和模型 | curriculum_kebiao._source 经 supports_standard 构建 SearchSource，curriculum._synthesis_payload 组合 source.text 与目标数据，约 518、567 行调用 _generate。textbook_chapter._clean 核课名、段落、目标与引文，约 550 行 _generate 仍消费教材文字。旧审查材料 review_material_provider 另有校验。不能仅修改公共校验器就让更多外部文本进入模型。 |
| HTTP、原生 | bootstrap/education 与 knowledge/education_router 使用 application/json，utils/api.js 单次解包。knowledge-content/index.wxml 使用 text 节点，question-source/index.wxml 的 quote 也用 text。mistakes/detail.facts.wxml 原答和规则用 text，submission/review-material.wxml 为 text/textarea。records/index.json 与 submission/confirm.json 有组件注册，但本次检索 WXML 未命中两组件标签。**仅注册不能证明真实宿主已使用或完整呈现**。 |
| 独立资源 | mcp_client._PinnedTransport 约 52 行固定 URL/Host。课标 URL 严格匹配，教材引文另有 _CITATION 白名单。旧 submission/curriculum.js 仅用户点击已分离的 citation.url 后检查 https 再复制，或按文本回退。预览仅消费受控下载能力或本地选择图片。未见正文被解引用。 |

## 3. ADR-LITERAL-TEXT-01

优先采用明列字段的纯文本语义。成本是必须对每个新消费者核对呈现和出站用途，并允许与标记相同的字符可见。不能把旧检查包装成通用 HTML 安全器。

备选为只接受有明确定义的数学语法，未能表示时保留原题和来源，把相应提案转入可编辑待核，家长修改后重验，不删除字符、不悄悄丢题。此方案需要定义中英文自然语言、边界与引文的语法、待核状态和交互，误拒仍可能存在，需新 DTO/状态和原生设计审批。本案不选择它。把小于号永久替换为全角、存 HTML 实体、剥标签或自动加空格会改变原文、引用偏移与摘要，均不采用。

## 4. POLICY-LITERAL-TEXT-01

1. **限明确正文**。六种 Content 及其嵌套诗行、句段的可见业务文字和数组，SummaryFallback.summary，Point.name/rule，TargetProposal.object/action/conditions/goal/boundary，DirectoryEntry.chapter_name/objective/quote，Citation.quote/objective，Candidate.name/difference，Origin.reason/difference，ListEntry.name/unit/theme 及 ListSummary.unit/theme。枚举、受限文字的原 pattern、字长、角色、模板与版本、ID/code、reference_id、所有 *_id / *_ids、教材查询范围与机器参数、签名、摘要、游标、字段名、未知模板写入规则都不放宽。机器字段继续原有严格检查，默认新增字段不进入正文集合。
2. **唯一正文语义**。00 的 validate_plain_text(str) → 原 str 只做通用字符与协议检查。KnowledgeValue.safe_text 按固定模型字段角色执行上项，嵌套和数组逐项验证。02 深查同一通用校验并重新走 DTO，不能跳过严格机器字段。删除正文的元素/属性猜测，不引入新的数学分类器或词例。保持 Unicode 原码点，包括半角、全角、空格、换行与实体字面；字长与现有分片、去重、语义匹配和完整性摘要各按原规则。禁止原文修剪、预转义或二次解码。拒绝 C0 除 LF、DEL、C1，现有不区分大小写的 http/https/ftp/javascript/vbscript/data/file 协议及协议相对资源形状继续拒绝。合法字段之外的 html、src、href、style、event、resource 或 URL 键仍一律拒绝。文本内出现相同字样永远不创建这些字段。
3. **解释点固定**。JSON 字符串只序列化/解析一次，正文仅可绑定原生 text、只读文本插值或受控 input/textarea.value，不开实体解码。禁止正文进入 rich-text、WebView、HTML/Markdown、动态模板、样式/类名、事件/动作、路由、导航、文件/资源、URI、预览或网络地址。位置框仅由校验坐标产生。禁止把正文拼入日志、URL、工具指令或可执行上下文。新解释型消费者默认无权接入，须另案给出独立输出编码、隔离和回归。原生宿主未实测前不得将静态扫描当作发布验收。
4. **公开材料与模型分开**。03 的 unsafe_public_text 在本地目录文字上执行正文规则并保留现有指令/隐私诱导、www、来源、引文、教材与证据守卫。对目录键仍走机器校验。supports_standard 的本地教学相关性可接受紧凑数学。外部响应、验证模型和旧调用不得自动继承放宽。把旧严格校验保留为**出站兼容门槛**，由 03 在 _source 与 textbook_chapter._clean 的原外部消费路径、模型载荷最终装配时单独执行。原先禁止送入外部模型的字面标签仍禁送，保留既有工具参数、来源白名单和模型前指令隔离。10 在 curriculum._synthesis_payload、两类 _generate 发送前核已准入的字段、身份、预算与来源，未核者不发，不把请求或题面拼进 MCP 搜索。模型返回仍须原独立证据核对。不得将外部受限分支的拒绝写回为数学输入无效，使用原不可查证/待核原因，保留原文字面。此门槛仅维持旧外发集合，不提供对任意文本执行的担保。
5. **混合版本**。协议形状不变，但老服务可能无法重读新接受的原文。10 先验证全体读者、重组、历史、旧适配及清理并部署兼容读，再允许新写。不能就绪则禁新写，不改现存数据。回退保留兼容读，不把新记录交给旧严格解码器后丢弃。收据重放、业务去重和授权不变。不增加客户端能力字段，有不兼容的实际读者时须单列版本准入，不能默许混跑。

## 5. 链路与状态

```mermaid
flowchart LR
  J[JSON 输入] --> D[00 字段角色与严格 DTO]
  D --> K[02 内容分片与回读]
  D --> P[03 本地目录证据]
  P --> G[06 来源与完整性核验]
  K --> A[JSON 输出]
  G --> A
  A --> W[原生文字节点]
  P --> E[独立出站守卫]
  E -->|仅既有准入| M[原受限工具或模型]
```

```mermaid
sequenceDiagram
  participant U as 家长或本地目录
  participant D as DTO
  participant K as 业务服务
  participant V as 展示
  U->>D: 原文字段与独立业务元数据
  D->>K: 校验类型、协议、控制符后保留字面
  K->>K: 另验来源、权限、版本与业务依据
  K->>V: JSON 文字值
  V->>V: 文字节点，不解释或加载
```

业务状态机沿原方案，无新状态。输入不合法按既有 invalid_input/invalid_evidence，来源不充分保持原待核或不可用，展示成功不触发任何状态转换。

## 9. 具名路径与 TP

- 00 仅 knowledge/content_contracts.py、knowledge/curriculum_directory_contracts.py、tests/contract/test_education_contracts.py。02 仅 knowledge/content_templates.py、tests/unit/test_knowledge_content_templates.py 与 tests/integration/test_ordered_knowledge_collections.py。03 仅 agent_processing/{curriculum_kebiao,textbook_chapter}.py、tests/contract/{test_education_curriculum_resolution,test_textbook_chapter_mcp}.py、tests/unit/{test_curriculum_kebiao,test_textbook_chapter}.py。10 仅 agent_processing/curriculum.py 的旧外发组装守卫及既有 transport 合成回归。Python 路径相对 apps/api/src/push_kids。04/06 仅消费联合回归。07/08/10 的 tests/frontend/education-{learning,mistakes,api}.test.js 及原生验证仅验证原文字面，不改现有设计或生产 UI。新增解释器、外发范围或宿主设计差异回新案。
- LT-01 重新建立批准后的预期矩阵，对原 120 组逐条区分正文、机器、资源、控制符与模型出站。加入多关系式、中文标点、空白等价、引号、实体、闭合/非闭合、数组、多片、直接 DTO 与 model_copy 重验。原失败紧凑式及空格式分别逐字符保真，不能靠过滤反例。
- LT-02 真实 decode_request(DraftChange) → validate_content → parts → 隔离双库存取 → 回读和旧适配，另测本地 unsafe_public_text → DirectoryEntry → 目录 → 进度、校验不变。明列字段中的标签字面保留，协议/控制符仍拒。脚本字面不得引入业务副作用、记账或可信教学资格。超额、未知字段、无权限及来源不符仍拒。
- LT-03 通过隔离 transport 捕获旧课标和课次模型、MCP 与预览参数。断言新可见的标签样文本不新增外发，无工具选择、URL、附件、指令覆盖、二次解码、日志泄漏或网络副作用。真实资料与外呼不在本案授权内。
- LT-04 前端自动检查真实模板和事件路径，组件注册不算宿主覆盖。六主题 390×844、430×932 旧新宿主、弹窗、来源引用、编辑回读、错题作答与旧复习材料做原生节点和截图验证。核等值、长文换行、没有新增图片/请求/事件。未接入的宿主明确列缺项。
- LT-05 兼容读先行、旧新并存拒绝不安全写、回退读、重试、错误脱敏、固定版本与独立实现 Review 另需明确恢复预算。原 02-TP-06 对 HTML 字面拒绝仅由批准后的 LT-01..04 替代，远程字段与实际执行的否定检查不得删除。不得借本案修改金标或既有评测阈值。

## 10. 证据

`shasum -a 256 -c` 初次 46/46，exit 0。`rg -n -i 'rich-text|web-view|innerhtml|openDocument|parseHTML|HTMLParser|navigateToMiniProgram|openEmbeddedMiniProgram|decode="' apps/miniprogram` 无结果，exit 1。`rg -n 'knowledge-content|question-source|<rich-text|<web-view|decode=' apps/miniprogram --glob '*.wxml'` 无结果，exit 1。后端限定目录检索 HTMLResponse、text/html、html.unescape、markdown、render_template、innerHTML、openDocument 命中两条禁止 Markdown 的提示，exit 0，未见解释器。按上述路径逐段阅读，无运行时保证。本轮没有重新执行数学矩阵、pytest、原生、双库、模型、出站或实现复评，均 NOT_RUN。没有变更现行合同、生产与历史快照，新增决策待审批。
