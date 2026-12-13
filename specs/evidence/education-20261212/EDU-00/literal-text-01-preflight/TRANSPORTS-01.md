# LITERAL · §8 出站前提与有限实现清单

2026-12-13。先核[独立 R2](../../REVIEW-EDU-LITERAL-TEXT-DESIGN-R2.md)、[原稿 3 项](../literal-text-01-r2/DRAFT-LITERAL-TEXT-01-R2.sha256)及 10 本轮只读回报，再决定修订。原前提“覆盖常用模型生成 API 就能覆盖所有已确认名称的出口”被实际 SystemOne 独立 HTTP POST 推翻。另一个前提“到 runner 时仍有原始历史证据”被 history_search._contexts 的 4000 字符切片推翻。归为 Spec 缺陷，LT01 仍 open。无需给字面正文补分类器。

按 ARC-017/018，持久知识权威为 knowledge 原记录，人工编辑与确认仍由原用例控制。10 的任务读取者负责派生和切片前查原值，实际发送者负责最后一个业务对象。任何一层失败都不能删除候选、改写知识或跳过原权限。协议变更须另审，不用前一层的成功代替后一层。本页只记录静态可达性，未见真实越权发送证据。

## 双向核对

检查范围为当前 apps/api/src/push_kids 本地产品代码。00 用 Python3 ast 遍历 299 个 py 文件，按调用后缀 responses.create/delete、handle_async_request、stream、urlopen、send、COS 对象操作、getaddrinfo 和 completions.create 列出 15 个文件，排除 request.stream 入站，exit 0。另用 rg 查 import、异步/同步 HTTP、SDK、网络、动态 provider 与 worker 组装并用 sed 回溯真实参数，exit 0。10 另行按装配和业务字段核出同一组 5 个当前、2 个兼容调用点，已对照。以下未注明前缀的路径相对 agent_processing。读取实装版本以本次新基线为准。

| 当前或兼容调用点 | 实际可达值与先前入口 |
|---|---|
| stage_provider.py 211 | context 的当日与同日，history_search._contexts 254、runner.execute、pipeline.register_option 755–778、match.options、reuse.matches.selected。coverage_worker 160–182 和 pipeline 1126 经 coverage 69/75 的 pairs.new/old，名称、方法、历史证据。重试仍经同口。 |
| system_one_provider.py 93 | platform/config.py 125 默认开关，stage_provider 47–49 装配。contracts 529–540/554–569 复用正式名称，worker 481–500 再验，proposal_acceptance 97–124/151–162/199–215 的 final_items.i*.name、r*.name。按每 128 问分次，POST 有图 state[0].text 或无图 state。 |
| suggestion_provider.py 55 | knowledge/learning_context 168 起，learning_suggestions/generation、worker 119 的 knowledge 数组，名称、类别。generation 在 24 KiB 限制处会缩小集合。 |
| worksheet_provider.py 283 | planning/worksheet_projection 58、review_worksheets/worker、worksheet_provider 323–336、449、468 的 items 知识标题及复习动作。404 的搜索同口只发注册主题，必须在净化与选主题前核原值。 |
| review_material_provider.py 213 | knowledge/review_materials 133–160/188–195、learning/commit 272、review_material_input 82/94/223/339、review_material_worker 241/275，备题两阶段 topic、规则与考点。证据打包可能在入队时 strip 和切至 300，不能仅看净化后的 Work。 |
| providers.py 344 与 529 | runner.py 55–60 动态 analyze / analyze_with_history，_prompt 851–869 的 today_review_plan 与 same_day_knowledge_refs，工具结果 686。当前默认 StagedArkProvider，回退仍有这些接口。286 delete 只发会话 ID。 |

其余调用均追至参数来源。pipeline 713 的教材对齐早于本次历史装入。curriculum.py 205 和 textbook_chapter 550 经 stage_provider，仍限旧准入。textbook_chapter 140/490/515 的课次 query 可能采用完全被词表覆盖的本次 point.name，不能把 MCP 全部视为常量；curriculum_kebiao 的词表参数及 MCP 走 mcp_client 433/99 的固定传输。curriculum_search 149 的条件由 curriculum_catalog 236 注册词生成，curriculum_options 243 为科目年级。mistake_extraction 307 仅错题任务，footprint_provider 49 与 footprints/map_provider 20 仅足迹图片或位置。notifications/service 836、providers 139 的复习提醒使用 notifications/domain 225 起的孩子、待复习数量和科目，未传知识名。media/store 129、179–258 为平台请求、授权媒体及 COS 操作。无新授权或新传输点。此结论不涵盖未来适配器、脚本、家长重新键入或纯字面同名。

可证伪方式为同一正式名称在七个调用点的隔离捕获，以及仅在打包前后改值，原证据第 4001 字符或净化后才消失的受限输入，分别验证零次违规请求和合法对照。缺任一真实装配、终端或派生前原件就不能宣称出站策略成立。当前未跑实施验证。
