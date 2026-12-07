---
created: "2026-11-14"
updated: "2026-11-14"
type: evidence
status: measured
owner: Codex
---

# EVD-20261114-FEAT014-DISCOVERY-01

- Requirement: [FEAT-014](../active/FEAT-014-DAILY-REVIEW-WORKSHEET.md)，TP-03 联网能力 Discovery。
- spec_revision: FEAT-014-SPEC-01（评审候选）。
- subject_revision: Git 760adeed5169c0ff53a8f145544c9de56499b497 的平台配置，工作区已有差异无 apps 源码变动。
- 方法: 工作区使用 PYTHONPATH=apps/api/src uv run --no-sync python，通过 Settings 读现有配置，httpx 0.28.1 向已核对的 Ark 北京标准 Responses 端点发起合成输入请求。凭据从 Settings 直接用于 Authorization，请求使用 store=false 和禁用深度思考。记录代码、状态、耗时和公开域名。
- result: passed（本机已配置模型的普通推理、搜索与结构化引用）。

## 输入和结果

环境为本机现有项目配置，模型为项目默认的 doubao-seed-2-1-pro-260628。输入使用通用「小学三年级数学，同分母分数大小比较」，没有访问家庭、孩子、业务数据库或真实学习记录。未输出密钥、原始响应、提示上下文或 URL 参数。

| 探针 | 实际 HTTP 和响应 | 搜索工具 | 引用 | 耗时 |
|---|---|---|---|---:|
| 一句纯模型规则说明，无 tools | 200，completed，有正文 | 0 个调用项 | 0 | 3,489 ms |
| 要求检索公开题型，加 web_search / search_engine / max_keyword=1 / limit=3 / max_tool_calls=1 | 200，completed，有正文 | 1 个调用项，usage 记录 1 次 | 3 条 HTTPS 引用，域名 mip.21cnjy.com、www.21cnjy.com、www.zxxk.com | 6,303 ms |
| 同类搜索加入严格 JSON Schema | 200，completed，结构化结果通过本地 DTO 验证 | 1 个调用项，usage 记录 1 次 | 3 条 HTTPS 引用，1 条参考 URL 与原生引用精确相符 | 11,739 ms |

本轮三项探针均一次成功。两个搜索请求同时检查 output 中的 web_search_call 与 usage.tool_usage.web_search，结构化探针再将输出 JSON 里的 reference URL 与 output_text.annotations 中的 HTTPS url_citation 做精确匹配。可通过相同配置、输入和限制复测。接口字段见 [火山方舟联网搜索](https://docs.volcengine.com/docs/ark/web-search?lang=zh)及[创建 Response](https://console.volcengine.com/ark/region:cn-beijing/docs/create-model-responses-api)。

## 验证范围

- 本次探针证明当前本机能够用项目配置真实搜索公开练习参考，并获得能与结构化摘要关联的出处。
- 云托管目标运行身份、正式题单内容可用性、接入后的限流/降级和线上成功率均为 NOT_RUN，后续见任务 TP-03、TP-04、TP-08。
- Coding slice: N/A。此阶段只做 Discovery，未改生产代码、测试、数据库结构或云端状态。

## 跨科拟题实验

同一本机配置用一轮搜索加一轮纯拟题测试三个合成知识点。公开搜索阶段 HTTP 200 / completed，用时 24,113 ms，实际工具调用 1 次，有 3 条 HTTPS 引用。拟题阶段 HTTP 200 / completed，用时 14,939 ms，工具调用 0 次。三题都返回题干、答案、解析，以输入别名按顺序对齐且在字段长度限制内。合成样例涵盖同分母分数比较、部首查字和名词规则复数，答案分别是 5/8 大于 3/8、草字头后检 4 画、boxes。

整套结果中实际标注引用的题为 0。此样例证明分离请求可以出成套题，只有上面的独立结构化搜索探针验证了摘要与 URL 引用匹配。它没有覆盖从搜索参考到题级引用落地。人工读样发现语文题把查字步骤写进了题干，直接揭示了大半答案；实现的内容验收需检查题干只给完成问题所需条件，题型步骤留在解析。两次请求本轮共用时约 39 秒，体现后台执行的必要性。该样例不计入 TP-04 的 12 个实施验收用例。

## 候选设计证据

- python3 docs/design/frontend/prototypes/DREV-20261114-REVIEW-WORKSHEET-01/render.py：首轮发现完成态展开按钮的横向触区不足 44px。在原型补齐后重跑，六主题 × 两视口 × 20 个状态共 240 张导出通过，另跑 12 组键盘及编辑流程，最低抽样正文对比 4.74:1。
- uv run --no-sync python tools/validate_design_evidence.py --check-current-policy --allow-pending --manifest docs/design/frontend/snapshots/UI-001/DREV-20261114-REVIEW-WORKSHEET-01/APPROVAL.md：DESIGN_EVIDENCE_VALID。状态仍是 AWAITING_APPROVAL。
- 设计导出脚本 Ruff 检查和格式校验通过。候选 Markdown 的本地相对链接核对通过。原生节点、真机、读屏和实现测试未执行。
