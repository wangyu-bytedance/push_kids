# FEAT-001 / FEAT-014 — 复用现有详情卡片与题目页

- Status: CANCELLED
- Spec revision: REUSE-DETAILS-SPEC-01
- Cancellation: 2026-12-07，用户要求不修改前端，并明确“按照这个方案修改”；Spec01 本地实现未上传/部署。当前范围由 [Spec02](../completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) 接续，以下为撤回前历史，不能当作当前运行时或发布状态。
- Architecture revision: REUSE-DETAILS-ARCH-01
- Risk: R2（知识材料只读API与跨宿主导航）；实施/文档owner：主会话；实施后必需独立reviewer。
- Created / updated: 2026-12-07
- User intent: 本聊天“复用现有功能，把规则和例子展示出来，报表里的每个条目也能查看明细和题目，不要重新做一套”。
- Approval: 产品负责人（用户），2026-12-07，本聊天“批准复用 Spec01 + Architecture01 + DREV02，按这个方案实施。”明确批准 REUSE-DETAILS-SPEC-01 + REUSE-DETAILS-ARCH-01 + DREV-20261207-REVIEW-DETAILS-02，实施前记录。
- Related: [前项Spec01](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)的数据库切片已生产交付；此修订仅接续其尚未实施的界面/读取范围。批准后替代旧Spec的目录原位展开、新review-details组件和独立review-details接口方案；数据库内容、回执与验收记录不变。接续批准后归档旧数据库Spec；旧设计仅追加Superseded by，冻结源/截图保持。
- Feature baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) `FEAT-STATE-20261207-CATALOG-DETAILS-01`；[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) `FEAT-014-CURRENT-20261207-CATALOG-DETAILS-01`。
- Feature merge owner: 主会话；实施后同步Feature/Behavior/Architecture/UI/测试/部署/Spec索引，核对当前正文冲突。
- Target delivery: 兼容后端正常部署 + 对应小程序开发版本上传分别取证；体验、提审、正式发布独立。当前尚无该增量云端交付。

## 1. 问题、事实与决定

家长已有查看详情/题目的使用习惯，只需让已补数据库的规则、例子实际可见，并让报表中的每条知识都能进入这些内容。

| 事实 | 源码/证据 |
| --- | --- |
| 当前生产124材料、354考点、648题；6项指定原资料缺口 | [数据库EVD](../evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md)，原rules、日期/进度保持；本次不再次回填 |
| 已有卡片显示rules.text/point.label，有编辑规则与例子的表单；materialView丢弃rule/example | `pages/submission/review-material.js/.wxml` |
| 已有题目页按knowledgeId/materialId取题、翻页、展开答案、失败重试及scope保护 | `pages/knowledge-questions/index.*`、`utils/review-materials.js:openQuestions` |
| 今日卡片只有摘要与查看题目入口；报表/独立计划共用inventory controller/content | `components/todo-card/*`、`pages/review-inventory/controller.js/content.wxml` |
| 已有提交材料接口可返回完整点字段，但重建材料submission_id为空、knowledge-bound | `knowledge/review_router.py`、`review_materials.py:material_view`；不能假造submission绑定来复用接口 |
| 已有按知识读题的接口不返回完整材料；现有摘要最多4份材料、12个名称，不能冒充完整正文 | `knowledge/review_queries.py:knowledge_questions/summaries` |

决定：复用现有WXML模板、materialView、openQuestions、knowledge-questions页面及题目接口；不增加运行时页面、review-details组件、正文存储或新框架。知识owner只补同一review-materials资源在知识点维度的有界读取。扩展现有提交材料只读卡片以显示rule/example。

无未解决的产品问题。未知项是现有云端客户端版本是否匹配本地新代码，必须以本增量部署/上传取证解决，不能借旧包宣称可见。

## 2. 可观察结果与边界

| 入口/状态 | 目标行为 |
| --- | --- |
| 报表内目录、独立编辑计划；按时间/科目/次数 | 每条保留标题、日期/次数与原调整操作；增加“查看明细与题目”，通过现有openQuestions打开同一knowledge-questions页；列表不预取全部正文 |
| 原提交草稿/只读详情卡片 | 保留要点和考点，考点名称下增加具体规则、例子；空例子不占空行；原编辑表单、确认、版本保护保持 |
| 已确认记录中的摘要回退、今日复习卡 | 原摘要保持，不把摘要名称当完整规则；沿已有入口打开同一明细/题目页；不向dashboard/整份记录批量附加长正文 |
| 同一knowledge-questions页 | 顶部保留知识名称/科目；先读一份材料的要点、考点规则、例子，再用原区块显示题目；题目答案解析沿用原折叠行为 |
| 多份历史材料 | 正文以材料为单位显式上一页/下一页替换，显示本页状态和“还有更多资料”；不只取最新一份冒充完整，不无限堆积正文节点 |
| 题目翻页/正文翻页 | 两条分页状态独立；正文翻页不改变已加载题目和答案开关，题目加载失败不清除已读正文；原题目10条/40窗口保持 |
| 读取中/失败/无材料 | 正文单独显示加载、重读或“暂无复习明细”；题目独立可用；两个请求并行，不因一个失败阻断另一个 |
| needs_confirmation/failed/queued | 已有可读规则例子照常显示，真实缺来源/状态保留；不伪造完整，不在读取时生成材料或触发重试 |
| viewer/归档 | 复用服务端只读规则可查看材料和题目；重试/编辑按既有权限受限 |
| 替代/删除/跨家庭 | 知识读取沿现有knowledge_scope的承接与拒绝规则；跨scope、删除中返回拒绝，客户端清除旧正文/题目 |
| 孩子/家庭/角色切换、页面隐藏、迟到请求 | 沿现有boundScope/sequence保护，正文同样作废和清空；不把旧孩子内容带回新scope |

不变项：数据库内容和学习身份、日期、进度、已选题、题目生成、排期、反馈、正式学习确认、六主题和原有返回导航。无评分/掌握判断，无儿童正文持久化或日志。

## 3. 前端设计与工程批准

- Frontend impact / engineering impact: yes / yes；UI-001；[当前UI](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)。
- Approved FDB: FDB-20261107-05；FEC: FEC-20261107-AGENT-DEVICE-MATRIX-03，未申请工程例外。
- Approved DREV: DREV-20261207-REVIEW-DETAILS-02；Status: APPROVED；批准引用同上。源与120精确视口/36辅助导出冻结。
- [可交互设计源](../../docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/index.html) · [设计说明](../../docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/FRONTEND-SPEC.md) · [导出/SHA清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md)。具体源SHA见清单。
- 视觉方向：沿用现有要点/考点卡片与题目页的单列层级、语义token和胶囊动作，不新增视觉体系。模式为Read（复习内容）与Operate（查看/翻页）。
- 六主题由registry派生；390×844、430×932。设计十态：报表入口、完整明细、答案展开、原记录卡片、今日入口、读取中、失败、缺原资料、只读长文、空材料。
- 实施后覆盖报表与独立计划两宿主、提交卡片实际宿主和题目页；两视口×六主题，含长文、分页、菜单、反馈弹层和导航的原生节点/截图。不以HTML替代原生；真机、系统大字、读屏独立记实际结果。
- 正文≥14px、触控≥44px；语义token、自然换行、深色对比度；无隐藏溢出。图片/插画不变，新增非资源源码目标≤20KB，总量≤1,500,000 bytes；主题payload≤32,000 bytes、偏好≤256 bytes。
- FEC-PERF-READ-001..004：列表不取明细全文；正文一份/页、独立游标绑定scope与generation；页面数据有界；无全历史下载。无新计时器/轮询/业务缓存。沿用纯文本绑定、错误类别和AI草稿标签，无儿童正文遥测。
- 表单：原编辑表单和未保存输入保留；无新表单。图表/媒体/动效：N/A，未修改。语言简体中文，日期沿服务器上海时区。

## 4. 调用图、顺序与状态

```mermaid
flowchart LR
  I[报表/独立计划共用controller] --> O[已有openQuestions]
  T[今日已有入口] --> O
  H[记录已有入口] --> O
  O --> P[已有knowledge-questions页]
  P --> Q[已有questions接口/分页/答案]
  P --> M[同资源knowledge维度review-materials读取]
  P --> W[已有review-material模板/映射]
  H --> W
  D[草稿与只读提交] --> W
```

```mermaid
sequenceDiagram
  actor U as 家长
  participant I as 报表条目
  participant P as 已有题目页
  participant K as knowledge
  U->>I: 查看明细与题目
  I->>P: 现有导航 + knowledgeId
  par 材料读取
    P->>K: GET knowledge/{id}/review-materials
    K-->>P: 一份完整材料 + 续页
  and 原题目读取
    P->>K: GET knowledge/{id}/review-materials/questions
    K-->>P: 原题目有界页
  end
  P-->>U: 规则/例子 + 原题目/折叠答案
  U->>P: 下一页资料或查看答案
  P-->>U: 仅更新相应阅读状态，零学习/反馈写入
```

```mermaid
stateDiagram-v2
  [*] --> Loading
  Loading --> Readable: 有材料
  Loading --> Empty: 无材料
  Loading --> Error: 读取失败
  Error --> Loading: 重读
  Readable --> Loading: 资料翻页
  Readable --> NeedsSource: 本材料有缺来源
  NeedsSource --> Loading: 翻页或刷新
  Loading --> Cleared: scope改变/隐藏
  Readable --> Cleared: scope改变/隐藏
  Error --> Cleared: scope改变/隐藏
```

题目状态机沿原页面独立运行；不复制一套答案/重试控制器。

## 5. 架构、API与预算

```mermaid
flowchart LR
  Page[现有小程序页面/模板] --> API[已有api客户端]
  API --> Router[knowledge薄路由]
  Router --> Read[knowledge材料读取]
  Read --> Scope[既有knowledge_scope/material_scope]
  Read --> Models[既有ReviewMaterial]
```

knowledge拥有材料读取、scope与游标；原review_queries继续拥有题目和摘要。新增材料读取函数优先置于职责单一的`knowledge/review_details.py`（只读材料分页，不负责题目/排期/生成），复用现有`material_view`和平台pagination；现有review_router只校验传输/委派。无跨域表写或knowledge→planning/题单依赖，无Schema。组件职责留在已有`review-material`模板/映射与`knowledge-questions`页，禁止新平行详情页/业务controller；前端生产新增文件预期0。

| 路由 | 合同 |
| --- | --- |
| 新增 `GET /api/v1/knowledge/{knowledge_id}/review-materials?cursor=...` | 同一review-materials资源的知识点维度读取，使用已有Actor/family、knowledge_scope；一份材料/页，最多12规则/12考点；返回完整rule/example、状态、revision/edit_version及next_cursor；空集合显式返回 |
| 新增 `GET /api/v1/review-materials/{material_id}` | 题目页处于草稿materialId模式时，直接复用同owner material_scope与material_view返回单份内容与只读标记；不依赖上页内存、URL正文或本地存储，支持重入/刷新 |
| 原题目两条GET、PATCH编辑、POST重试 | 路径/默认字段/分页和写权限保持；不因读详情改写题目接口 |

上述两个入口使用同一材料序列化，不产生新数据源或另一套材料模型；前者解决一个知识点多份材料的分页，后者解决未确认草稿尚无knowledge_id时的单份读取。

材料游标复用平台encode/decode协议及1500字符上限、非法400/过期409；绑定family/child/请求knowledge与承接后knowledge/页面版本、首屏上界及当前anchor的id/created_at/revision/edit_version。稳定(created_at DESC,id DESC)全序、SQL limit2；后续页核验首屏/当前anchor仍在且版本匹配，否则409要求重新读取。翻页期间新插入的更晚材料不挤入旧窗口，刷新后可见；各页是实时材料版本，不承诺全历史原子快照，未翻页材料编辑在读取该页时呈现最新版本。客户端新增有界游标历史栈支持资料上一页/下一页，内存最多40个游标，达到窗口时提示返回资料首页，不能无限堆积。拒绝跨scope或删改anchor，不用cursor代替授权。

单材料序列化≤65,536 UTF-8 bytes，超限显式返回内容不可用而非静默截断。知识维度请求SQL≤6（含scope承接、anchor验证和有界列表）；单材料请求SQL≤4。查询tenant-leading现有材料索引，SQLite/MySQL5.7真实explain与大历史规模证明；不新增分页总数count或全历史扫描。原题目10条/页、20上限和40窗口保持。正文与题目请求并行；正文翻页不重新获取题目。

扩展策略closed：本轮两个只读入口及现有展示，任意资料导出/富文本/搜索/批量编辑deferred。无新通用抽象或插件。ADR N/A：无新数据/部署/信任边界，设计与取舍由本完整R2 Spec记录。

| 方案 | 收益/取舍 |
| --- | --- |
| 推荐：现有题目页显示正文，现有卡片补字段，报表导航接入 | 复用一套题目交互；目录保持短列表；需要两个窄材料读取入口和一次页面导航 |
| 旧Spec01目录内另做全套展开/练习 | 少一次导航，但重复已有题目功能，增加宿主状态/节点和维护，不采用 |
| 报表跳原提交详情 | 表面改动少，但knowledge-bound材料无submission_id、历史可多来源，不能保证内容全，不采用 |
| 把所有rule/example塞入库存/dashboard | 首屏响应和节点随范围增长，摘要冒充全量，不采用 |

## 6. 修改/保留清单

| 文件 | 修改目的/替换 |
| --- | --- |
| `pages/submission/review-material.js/.wxml/.wxss` | 保留映射的rule/example；同一模板补纯正文渲染区，现有card调用它；保留编辑/查看题目行为，题目页调用纯正文避免自跳转 |
| `pages/knowledge-questions/index.js/.wxml/.wxss` | 原页接入材料读取/独立分页状态，复用上述模板/纯映射；原答案/题目分页/轮询不复制；新增材料状态沿现有scope清理 |
| `pages/review-inventory/controller.js/content.wxml/content.wxss` | 两个现有宿主共享查看入口，复用openQuestions；按当前页/孩子/可见资源核对，不另建controller |
| `components/todo-card/index.wxml/.wxss` | 原题目入口文案调整为“查看明细与题目”，宽度随文案自然适配批准设计；复用原事件和路由，保留摘要/反馈 |
| `knowledge/review_router.py`、`knowledge/review_details.py` | 同owner两个材料读取入口与有界查询，复用scope/material_view；不改题目生成或数据库 |
| 既有frontend/integration/scale测试 | 覆盖真实入口、只读/迟到/分页/兼容与查询预算，先诚实Red |
| Feature001/014、Behavior、Architecture、UI、测试策略、Spec/索引/部署证据 | 按实际实现与交付替换当前描述；旧冻结设计仅追加Superseded by指针 |

保留原questions页面和接口、题目模板/答案开关、material编辑器、六主题、数据回填服务/回执。运行时无临时并行路径、无新flag；旧Spec尚未落地的组件/API不再创建。无已部署旧路径需要迁移删除。

## 7. 验收与验证计划

| TP | 可失败结果/命令或环境 |
| --- | --- |
| R-01 内容可见 | 新前端行为测试在旧materialView丢字段时Red；真实WXML接线/原生实例确认规则、例子文字可读；空示例不留空占位，草稿编辑输入/确认仍工作 |
| R-02 报表复用 | 两个inventory宿主、三视图、viewer/归档正常条目点击同一现有题目页；长标题、调整菜单/删除弹层与返回保持；scope切换/隐藏期间不得导航旧孩子 |
| R-03 只读边界 | 两材料API的SQLite/MySQL集成：合法manager/editor/viewer、归档、删除中、跨家庭/孩子、替代与不存在/损坏材料、disabled能力；读取前后业务表摘要无写 |
| R-04 分页一致 | 多材料超过一页/末页/空页、相同created_at、非法/错scope/anchor删除编辑、翻页新插入；前端正文/题目分页彼此独立，错误保留另一块；重复/迟到响应与409清理 |
| R-05 有界/兼容 | 两库大历史真实SQL计数/tenant索引explain、单材料65,536 bytes和12点上限；旧题目API回归、不额外物化全部历史；源码/主题payload/存储预算 |
| R-06 六主题原生 | registry派生两视口×六主题，报表/独立计划、原记录卡和题目页的加载/空/错误/缺资料/只读/长文/分页/答案、菜单/导航与实际动作；保留原生节点及截图、正文14px/触控44px/无越界；真机/读屏/大字实际记载 |
| R-07 自动质量/评审 | `uv run pytest tests/unit tests/integration tests/contract -q`；隔离MySQL专题；`npm test`、`npm run lint:miniapp`、Ruff/format、mypy、architecture、validate_design_evidence、validate_miniprogram、check_themes及主题生成幂等；完整固定快照R2独立review |
| R-08 交付 | 按deploy README，匹配后端正常部署与小程序开发上传后真实入口读正文/题目；开发/体验/审核/正式分记，不能把本地或旧版本记为交付 |

先跑原题目/材料/inventory相邻Baseline；新行为在旧代码诚实Red，坏夹具不算。仅设计导出可在批准前执行，不为准备批准修改生产代码/功能测试。所有TP实施后逐项记录PASS/FAIL/NOT_RUN和恢复条件，禁止借数据库切片的旧检查冒充本轮。

## 8. 实施、回退与闭环

1. 确认本Spec/Architecture/DREV02后记录批准，先实现有界材料读取并验证scope/规模/只读。
2. 原卡片保留rule/example，原题目页接入同模板/独立正文分页并做Red→Green，原题目功能回归；再接报表两宿主及今日入口文案。
3. 六主题双视口原生验收/包体/全量适用检查，固定任务快照独立R2评审，按REVIEW.md增量复评。
4. 按发布手册先兼容后端、后匹配客户端；实际云端版本及证据覆盖才标开发DONE/迁移completed；验收缺项保持真实状态。
5. 本项批准后，前项Spec保留已交付数据事实，明确其未实施UI/API范围由本修订接续，按GOV-002评估数据切片DONE归档并修索引；不得在未批准本修订时静默删除原范围。

回退：还原本轮代码到原卡片/题目页，原题目API不变；新后端材料GET是可加的，旧客户端忽略。数据库无需回退，已补正文及排期/进度不动。部署失败或未经原生/评审门禁不得扩大流量/上传；必需人工操作按部署标准块停止，凭据不进入聊天。

当前证据：[实施EVD](../evidence/EVD-20261207-REUSE-REVIEW-DETAILS-IMPLEMENTATION.md)与[发布候选](../../docs/deploy/releases/20261207-reuse-review-details.md)。R01映射/模板、原编辑确认回归与内容原生节点PASS，原生编辑保存NOT_RUN；R02两宿主三视图和来源/返回PASS；R03–05双库只读边界/游标/10,003历史预算PASS；R06两视口六主题312状态组及120动作行PASS，真机/读屏/系统大字NOT_RUN。

R07默认全Python1474PASS/157条件SKIP、真实MySQL26另跑、Node440及静态/预算PASS；snapshot04本地实现独立复评APPROVE，RD001关闭。R03范围内修正MySQL测试自身开关前提后，外层false仍26PASS/0skip；生产零变化，snapshot05增量复评APPROVE、0新增问题。附加迁移完整MySQL诊断为8FAIL/1617PASS/6SKIP，8项全为诊断通知配置前提冲突，默认通知1项及隔离runtime9项实际重跑通过；整轮仍保留FAIL，初次漏迁移诊断和其他试跑也不改标。

R08两种安全身份已复用，生产只读Schema、隔离迁移、冻结包容器及官方dry-run通过；发布入口600秒超时未越过，工具与时限未改。官方确认旧048发布任务2859796仍running、048 normal/100%、PUBLIC关闭，需负责人核对结单；本轮未修改旧单/流量或创建候选。真实双账号/owner未验，无匹配两端云交付。具体Spec/Architecture/DREV02批准保持，未执行项不改标。Spec保持APPROVED/active，恢复条件是完成旧发布单人工核验、其余发布门禁及实际匹配后端部署、客户端开发版上传，再按GOV002评估DONE归档。

