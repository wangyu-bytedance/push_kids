# 教材校准 Spec01 独立评审

- 评审：`/root/critical_reviewer`，`gpt-6-astra` medium，独立上下文只读。日期：2026-11-14。
- 范围：FEAT-001 本地增量，Git 基线 `760adeed5169c0ff53a8f145544c9de56499b497`，按根 [REVIEW.md](../../../REVIEW.md) R3 审核。
- 批准范围：`SPEC-20261114-TEXTBOOK-KNOWLEDGE-01`、`ARCH-20261114-TEXTBOOK-KNOWLEDGE-01`、`DREV-20261114-TEXTBOOK-KNOWLEDGE-01`。产品负责人 2026-11-14 回复「按照spec 完成代码编写」。[Spec](../../active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md) · [ADR](../../../docs/architecture/decisions/ADR-20261114-TEXTBOOK-SOURCE-ALIGNMENT.md)
- 首轮：`APPROVE_WITH_MINOR`，0 blocker、0 major、1 minor。[32 个代码与测试文件](review-round1-source-sha256.txt) · [含文档的 46 个文件快照](review-round1-files-sha256.txt)
- 第二轮：**`APPROVE`，本地实现 `PASS`**。CR-01 关闭，0 待处理发现、0 新发现。32 个最终文件的清单 SHA-256 为 `58cd584c53bb8f505160b7928c94e5494921a9a1b4c21b6dff01ef473756b757`，相对首轮恰有 5 个文件变化，增量清单 SHA-256 为 `118cd2ecf953eff5ff18ff508e7e924be08255948eee7e90be97d251efb1a3a9`。评审验证清单各文件摘要。[最终快照](task-source-sha256.txt) · [复验差异](review-round2-source-delta-sha256.txt)
- 置信范围：本地代码和确定性验证为高。真实 Custom Web API、启用后的固定分母内容回归、家长内容、设备上的辅助功能、实际微信入口和云交付待验。MySQL 结论由第二轮评审核对隔离库证据，评审自身未重复启动 MySQL。

## 发现与复验

| ID | 严重程度和场景 | 处置与结果 |
|---|---|---|
| CR-01 | MINOR。原测试缺少 20 条的确认请求体、历史详情体积和查询次数实测。首次补测发现已存在的确认序列化会把展示字段一并发回。 | `fixed`。确认页构造已有 API DTO，保留材料证据、知识 ID、复习身份/版本及编辑内容，删除冗余提取方法。高负载合成场景请求体 196,486 字节转为 94,866 字节，最终每条编辑字段使用 4 字节 Unicode 字符。读侧 SQLite 和隔离 MySQL 各返回 20 条说明，纯记录 SELECT 5/5、混合 6/5、纯复习 5/4，有说明时每种多 16,161 字节。 |

首轮独立运行教材 Python 定向集 35 项、前端教材定向集 5 项全部通过，并通过批准设计清单检查。第二轮独立运行 `node --test tests/frontend/curriculum-notes.test.js tests/frontend/learning-history.test.js` 所覆盖的教材与历史定向套件合计 27 项，以及 `uv run pytest tests/integration/test_curriculum_learning.py` 的 17 项，均通过。20 条查询测试种入有效的作用域和确认快照，实测历史响应，真实确认、并发和租约由独立用例覆盖。高负载请求场景与微信实际网络验收分别记录。[Red](confirmation-body-red.log) · [Green](confirmation-body-green.log) · [主执行证据](../EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)

## 文件必要性与职责

以下路径相对于已注明的目录。评审确认以下改动都属于批准范围，位置合适。第二轮仅复验带 † 的 5 个文件。

| 路径 | 改动和职责 |
|---|---|
| `apps/api/src/push_kids/agent_processing/context.py` | 更新，提供材料发生学年和档案正式年级的上下文。 |
| `apps/api/src/push_kids/agent_processing/contracts.py` | 更新，保留服务端私有说明和对旧提案的兼容。 |
| `apps/api/src/push_kids/agent_processing/curriculum.py` | 新增，组织公开词匹配、教材资料归属和输出校验。 |
| `apps/api/src/push_kids/agent_processing/curriculum_catalog.py` | 新增，拥有固定公开主题、学科、版本和来源目录。 |
| `apps/api/src/push_kids/agent_processing/curriculum_contracts.py` | 新增，集中定义说明字段、识别身份与容量。 |
| `apps/api/src/push_kids/agent_processing/curriculum_search.py` | 新增，拥有固定 HTTPS 端点和响应大小、关联 URL、错误的边界。 |
| `apps/api/src/push_kids/agent_processing/history_search.py` | 更新，共用现有索引检索原词和已校准等价词。 |
| `apps/api/src/push_kids/agent_processing/pipeline.py` | 更新，在原材料复核之后接入有界研究，在历史检索前保留名称与身份线索。 |
| `apps/api/src/push_kids/agent_processing/runner.py` | 更新，按配置接入同一个编排入口。 |
| `apps/api/src/push_kids/agent_processing/stage_provider.py` | 更新，遵守既有模型接口并限制两次结构化调用的重试。 |
| `apps/api/src/push_kids/agent_processing/worker.py` | 更新，沿原租约和写入边界处理带说明的草稿。 |
| `apps/api/src/push_kids/learning/curriculum.py` | 新增，校验、应用编辑并绑定实际确认的关联。 |
| `apps/api/src/push_kids/learning/history.py` | 更新，在原有作用域内投影可读关联，查询次数与说明条数独立。 |
| `apps/api/src/push_kids/learning/router.py` | 更新，传递新增可选请求字段。 |
| `apps/api/src/push_kids/learning/schemas.py` | 更新，声明有界只读响应和可编辑输入。 |
| `apps/api/src/push_kids/learning/service.py` | 更新，共用现有事务、幂等和学习／复习确认。 |
| `apps/api/src/push_kids/platform/config.py` | 更新，提供默认关闭开关及独立运行时搜索配置。 |
| `apps/miniprogram/pages/record-detail/index.wxml` | 更新，在实际记录宿主接入共享模板和状态。 |
| `apps/miniprogram/pages/record-detail/index.wxss` | 更新，加载共享样式。 |
| `apps/miniprogram/pages/submission/confirm.wxml` | 更新，在实际提交确认宿主接入共享模板和状态。 |
| `apps/miniprogram/pages/submission/confirm.wxss` | 更新，加载共享样式。 |
| `apps/miniprogram/pages/submission/curriculum.js` † | 新增，共用视图数据、编辑与引用复制，复验删除无人调用的旧请求过滤方法。 |
| `apps/miniprogram/pages/submission/curriculum.wxml` | 新增，共用说明、状态与编辑模板。 |
| `apps/miniprogram/pages/submission/curriculum.wxss` | 新增，用现有语义色和控件保持六主题。 |
| `apps/miniprogram/pages/submission/detail.js` | 更新，按身份绑定只读说明和来源。 |
| `apps/miniprogram/pages/submission/detail.wxml` | 更新，覆盖知识条目、匹配的复习和纯复习回看。 |
| `apps/miniprogram/pages/submission/draft.js` † | 更新，沿已有草稿控制器管理草稿状态并组装确认 DTO。 |
| `apps/miniprogram/pages/submission/draft.wxml` | 更新，在真实学习和复习项目中渲染共享说明。 |
| `tests/frontend/curriculum-notes.test.js` † | 新增，验证共享宿主入口、状态和 100 KB 请求包体。 |
| `tests/integration/test_curriculum_learning.py` † | 新增，走提交、确认、读边界和 SQLite 的容量与查询计数。 |
| `tests/integration/test_curriculum_mysql.py` † | 新增，用迁移后的 MySQL 核对并发确认及同一读侧预算。 |
| `tests/unit/test_curriculum_research.py` | 新增，验证外呼、来源、容量、课程词范围、关闭与超时回退。 |

首轮 46 文件清单中的其余 14 个文件分别承担现行架构、ADR、后端发布、设计说明和原型及批准清单、UI-001、行为、FEAT-001、测试策略、Spec 索引和状态、本 Spec、EVD 的当前事实和批准追溯。二次评审后仅同步结果及证据链接。原型导出单独由批准清单核验。

## 合同、设计与文档

| 核验项 | 当前结论 |
|---|---|
| AC-01 至 AC-03、教材与原始材料 | 本地 fixture 验证材料复核在先、仅公开词出站、引用归属、同范围命名及回退。真实教材覆盖和内容保留 `NOT_RUN`。 |
| AC-04、AC-05 和历史 ISS/REG | `learning` 的确认事务和 Worker 的租约拥有各自写入，隔离与晚到、本次发生和进度的关联均有定向验证。旧端可确认，手填独立。Schema 迁移 `N/A`。首轮基准核对了既有知识历史等价、明确来源、取消和就绪回归，最新运行结果见主证据。 |
| AC-06、FDB 和 FEC | `FDB-20261107-05`、`FEC-20261107-AGENT-DEVICE-MATRIX-03` 和 DREV 清单已核对。现有组件 token、长文案、交互命名、两档六主题及截图／节点证据符合本地范围。设备软键盘、系统字号、读屏为 `NOT_RUN`。运行动画、表格和分析事件无改动。 |
| 架构、删除与重复 | `agent_processing` 拥有查证闭合边界，`learning` 拥有持久化和回看。现有家长确认仍为写边界。两个页面复用展现层，保留各自主路径。第二轮删除旧请求序列化辅助，原 DTO、既有路由和数据库结构继续使用。 |
| 外呼安全、预算和日志 | 来源域、HTTPS、重定向、日志出站最小化、期限及降级的代码与夹具相符。两种数据库最多额外一次关联读取，前端包体和大批次请求的测量见主证据。真实网络效果计入 TP-06。 |
| FEAT-001、BHV、Architecture、UI 与部署指引 | 当前本地行为、输入与说明边界、关联、开关和交付状态已合并，Change Reference 含 Spec 和 EVD。未发现需要产品决定的文档冲突。前后端匹配云交付保持 `NOT_RUN`。 |

测试效果对照已有材料 Red、前端 Red 与最终 Green，真实搜索使用隔离 HTTP fixture 测网络和解析。合成来源不能测实际教材出版信息或命中。复验两宿主使用模拟器的生产视图、控制器和请求打包，把平台 API 响应限制在本地测试环境。[主执行证据](../EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md) · [批准 DREV](../../../docs/design/frontend/snapshots/UI-001/DREV-20261114-TEXTBOOK-KNOWLEDGE-01/APPROVAL.md)

开发状态保持 `VERIFYING`，Spec 留在 `specs/active/`。启用真实搜索的配置条件、内容／真机验收与两端云回执分别记录。
