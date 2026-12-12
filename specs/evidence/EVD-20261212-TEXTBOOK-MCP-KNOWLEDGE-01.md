# 教材版本与知识点 · 公开教材查询核对

- Evidence ID: EVD-20261212-TEXTBOOK-MCP-KNOWLEDGE-01
- 日期与环境：2026-12-12，上海时间 16:54。kebiao 1.2.0，MCP 2025-11-25，独立 Python/httpx 只读查询。项目代码基线 fdd14d497ec69dd7dabdb6dd25223e04a6b12d16 及本地在途增量。
- 范围：[第 ④、⑤ 项 Spec](../active/FEAT-001-TEXTBOOK-MCP-KNOWLEDGE.md) TK00。公开接口可达及反例已验证。应用内新增调用、模型生成质量、持久化和发布 NOT_RUN。
- 来源：[kebiao 智能体接入说明](https://www.kebiao.org/ai)及[数据与接口](https://www.kebiao.org/open-data)。下表为本次公开接口的观测，服务内容和排序可能变化。

## 方法与结果

独立进程用固定 HTTPS 地址 `https://www.kebiao.org/mcp`，不读取工程环境配置、数据库或用户材料。关闭环境代理和重定向，限制响应 256 KiB。以 `initialize`、`notifications/initialized`、`tools/list` 握手，分别为 HTTP 200、202、200。单页 10 个工具。现有应用的 [MCP 客户端](../../apps/api/src/push_kids/agent_processing/mcp_client.py) 只放行 `search_standards`。下列独立请求没有改变应用准入或开关。

章节查询工具 `find_textbook_chapter` 要求字符串 `query`，可附 `subject`、`edition`、`grade`、`volume`。本次传入五项，以表中课名为 query，年级用中文字符串。工具没有 limit 参数。复验时逐行发 `tools/call`，检查 `isError`、`structuredContent.understood`、`lessons` 和 `results` 中每条实际教材名及课名。将 `other_editions`、`elsewhere` 与本册命中分开。

| 学科、版本、年级与册次 | 公开课名 | 课次 / 章节数 | 实际观察和预期处置 |
| --- | --- | --- | --- |
| 语文 统编版 四年级上册 | 观潮 | 1 / 1 | 第一课与查询一致，课次提供 3 个课标要点候选。实际材料若只练一个目标，只保留对应范围 |
| 语文 统编版 三年级上册 | 观潮 | 0 / 0 | elsewhere 有 1 项，不可标成三年级上册命中 |
| 数学 人教版 五年级下册 | 分数的基本性质 | 2 / 1 | 两条课次均含 MA-S3-NA-01.3，标题层级不同。不能按返回行数建两份进度 |
| 数学 北师大版 五年级下册 | 分数的基本性质 | 4 / 1 | 课次全部来自人教版或苏教版，章节来自人教版，目标版本有效命中 0 |
| 数学 北师大版 五年级上册 | 分数的基本性质 | 4 / 1 | 同上，另有册次不符。有效命中 0 |
| 英语 人教版 三年级上册 | Hello | 0 / 0 | elsewhere 有 1 项。无本册命中不能推断该版本没有此知识 |

六组对照均 HTTP 200 且未报工具错误。另用语文第一组核对返回结构，复查两组北师大版全部候选，两组均复现错版。服务正确解析传入的版本和年级，也可能返回其他版本。必须核查实际条目，不能用解析回显、HTTP 成功、第一条或返回数量替代。课次对应关系按服务说明仍需核验。

## 现有工程基线

同日仅在隔离测试进程关闭通知通道，未修改本机配置。后端 17 项通过，1 条 TestClient 依赖弃用警告。前端 4 项通过。两次进程均退出 0。覆盖教材按档案和科目存取、版本冲突、只读、切换隔离、既有粒度、家庭定义的显式确认与结构复用。尚未覆盖本修订的章节检索和 AI 自动起草。

~~~bash
PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_NOTIFICATION_CHANNEL=disabled uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/integration/test_curriculum_preferences.py tests/unit/test_knowledge_identity.py tests/integration/test_knowledge_catalog.py
node --test tests/frontend/curriculum-preferences.test.js
~~~

本地基线的核心源文件和测试 SHA-256 如下。

~~~text
9104fbb20e6d7f923520fa53731924a3126ee21f2a9adf27563b05d1eefa4978  apps/api/src/push_kids/children/curriculum_preferences.py
af3d4833a36212a0d6d9d3c650d4ea1a558f24bb02e9d27336929ba57a454396  apps/api/src/push_kids/knowledge/identity.py
557e5f7964c75767224e6ffddebdb3235809ff2bed4d30015d0c53d349e2a385  apps/api/src/push_kids/knowledge/catalog_repository.py
b87e6896223f16fd17f8a10b94c81265e3a7d714a121166e664912f2b437baca  apps/miniprogram/pages/settings/curriculum.js
e991ce38f2d8e18196628011410046bec193c5f6b876f9b9114271e6d28cf012  tests/integration/test_curriculum_preferences.py
87030139ee33e835b70212593f73ea28109d17ca2cda1c8eb5eb77d987c832ef  tests/unit/test_knowledge_identity.py
47ca8a240b5907646bda8538508f64d6ac3d72074c7804f0e96a09b9ddc97b46  tests/integration/test_knowledge_catalog.py
9f96fde9f5da65bc5262184dd93047c59b1fdae75bc6a7a64301010c7812c642  tests/frontend/curriculum-preferences.test.js
~~~

## 分层验收

- 已证实接口可以接收教材版本、年级和册次。仅靠响应无法证明某个孩子已学、内容覆盖整个教材或课程目标与本次任务等价。
- 负例用于校验应用的错版排除、跨册拒绝、重复候选归并和未命中时的 AI 补充路径。回归应使用合成夹具，断言接纳边界，勿固定线上顺序或数量。不得记录原始响应、教材正文、图片或孩子信息。
- 该次核对无真实模型调用，无应用读写。AI 粒度、首次确认与复用仍须按新 Spec 分别验收。
