# FEAT-001 / FEAT-014 — 每个学习条目都有可直接使用的复习明细

后续范围：Spec01曾获批准接管未实施的API/UI，但用户随后要求不修改前端，并批准保留旧页面/旧接口；其未发布增量已取消并撤出。[Spec01历史](../rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md) · [Spec02](../completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)。本Spec数据库切片已交付、DONE/completed，内容验收PARTIAL与历史证据保持；不表示完整rule/example已在旧只读UI显示。

- Status: DONE
- Completed: 2026-12-07；数据库已生产交付，未实施API/UI由上述获批接续Spec负责；验收PARTIAL。
- Risk: R2；涉及知识内容回填、读取API和三个前端宿主，不涉及删除、身份权限变更或Schema迁移。
- Spec revision: `CATALOG-DETAILS-SPEC-01`
- Architecture revision: `CATALOG-DETAILS-ARCH-01`
- Created / Last updated: 2026-12-07
- Spec / implementation / verification / Feature merge owner: 主会话；实现后由独立reviewer只读评审固定快照。
- User requirement: 本聊天用户“你需要在每一个条目后面补充明细，没有明细只有标题如何复习。”
- User confirmation: 产品负责人于2026-12-07在本聊天对唯一待确认的Spec01 + Architecture01 + DREV01回复“好的 把内容补充到数据库”，明确批准本方案并要求优先完成数据库补充。记录本消息为批准引用；先实施和交付内容回填切片，前端/接口按同一已批方案跟进，不将数据写入冒称界面已发布。
- Affected Feature IDs / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) `FEAT-STATE-20261207-REVIEW-TODAY-01`；[FEAT-014](../../docs/domain/features/FEAT-014-daily-review-worksheet.md) `FEAT-014-CURRENT-20261207-REVIEW-TODAY-01`。
- Target release: 批准、实现与验证后，按既有后端/前端发布流程交付；未自动获得体验、审核或正式发布批准。

## 1. 问题与已核实事实

家长需要在每个条目下看到具体复习内容；标题、日期、“按原材料复习”和考点名称不能满足要求。

| 事实 | 依据 |
| --- | --- |
| 原维护清单126项；本次实时只读核对原ID仍在124项，全部normal；A01和B50不存在 | [调查EVD](../evidence/EVD-20261207-CATALOG-DETAILS-DISCOVERY.md)，私有审计摘要与内容哈希 |
| 批准前124份材料：ready116、failed3、needs_confirmation5；303考点、588道建议题 | 同一生产只读调查事务；这是修改前存量，非当前交付数量，最终结果见第8节 |
| 每个现存条目有考点，但6项没有任何题、9个考点无对应题、2个考点无示例 | 同上；部分内容仍指向已删除的“原范围”，不得记为有效明细 |
| 目录API不返回明细；今日/历史摘要只输出rules和考点label；详情materialView再舍弃rule/example | `planning/inventory.py`、`knowledge/review_queries.py:summaries`、`pages/submission/review-material.js:materialView` |
| 重建材料knowledge-bound，submission_id为空；不能只依赖按提交读取的review-materials接口 | `learning/catalog_import.py`、`knowledge/review_materials.py:enqueue_historical` |

本次写入对象取实时仍在的原目录ID交集；初始为124。不存在的A01/B50不自动恢复，不新增LearningRecord、Occurrence、Review或学习事实。若执行前集合改变则重新生成差异并停止该次apply，不能用旧126回执覆盖家长操作。

## 2. 目标与内容合同

每个现存条目标题下先显示具体范围摘要，并可原位展开完整明细。三个宿主为报表内/独立编辑计划、记录详情、今日复习；读同一个知识领域合同，不把考点规则与示例截成名称。

每项逐节提供：①具体复习对象/规则分支；②条件、正确用法或答案要求；③至少一个可实际作答的典型例和答案；④代表性新练习、参考答案和解释。覆盖分支按条目实际范围确定，不以“一条规则一题”宣称完整。字词、篇目、谚语必须列出具体对象；时刻、图形、火柴题必须有充分题面。知识卡正文直接显示；练习参考答案与解析默认折叠，家长点开核对。

AI补写仍是可编辑建议。已确认范围保持原含义；新增通用例子或讲解不当成孩子已学事实，不自动产生复习完成、评分或掌握结论。指定原文、字词表或原图无法核实时明确缺什么，不猜造教材原文；先从已有允许使用的私有材料核实。若确实无法恢复，形成逐项待核清单及可用通用讲解，与确认范围分开；不得将该项记为内容完成。

范围内优先复用已有303考点和588题，逐项核对空泛说明、范围、答案和题面，再补缺与必要修正；不对所有条目盲目重生成。普通已学内容不按当前一年级标签删除，例如原目录已有三位数加法和乘法口诀。

### 行为矩阵

| 场景 | 结果 / 禁止副作用 |
| --- | --- |
| 报表目录翻页 | 当前有界页每项均有范围摘要与明细入口；展开在标题之后；不下载全部历史 |
| 展开、翻明细页 | 当前知识点范围内读具体规则、例子和题目；无反馈写入，答案默认折叠 |
| 记录/今日相同知识点 | 内容版本一致；原题目入口、安排和反馈继续工作，不克隆业务控制器 |
| 备题失败或缺资料 | 已有可读正文保留，错误/具体缺项和重试入口明确；不显示假成功 |
| viewer、归档档案 | 沿既有只读访问规则；不出现写操作；删除中或跨家庭拒绝并清空陈旧内容 |
| 切换孩子、家庭、筛选或跨日 | 请求绑定资源和generation；迟到响应不回填旧孩子；不改变排期 |
| 并发编辑/后台任务 | 版本/lease不匹配拒绝整批回填；不得覆盖新编辑或让迟到worker重写新内容 |
| 重复apply/内容回退 | 已应用同摘要零重复效果；仅能回退本批仍未被后续编辑的内容 |

## 3. 前端设计与工程门禁

- Frontend impact / engineering impact: yes / yes；新增目录原位明细及已有卡片具体正文，修改客户端读取状态。
- UI: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)。Approved baseline: `FDB-20261107-05`；FEC: `FEC-20261107-AGENT-DEVICE-MATRIX-03`。
- Existing Design: `DREV-20261115-KNOWLEDGE-EXAM-QUESTIONS-01`和目录既有设计；新`DREV-20261207-REVIEW-DETAILS-01`只接管本次明细区域，其余批准设计不变。
- [设计源/预览](../../docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/index.html)、[前端Spec](../../docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/FRONTEND-SPEC.md)、[SHA清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-01/APPROVAL.md)。源和导出SHA以该清单为准。
- Prototype status: APPROVED；Task Spec / DREV / architecture批准证据为2026-12-07本聊天“好的 把内容补充到数据库”，无工程偏差豁免。
- 每项默认有摘要，不再只有标题；目录详情默认折叠以控制长列表长度，展开留在该条目下；记录/今日使用同一明细组件。每个宿主同一时刻只保留一个打开的明细，切换时取消/丢弃过期请求。
- 六主题从权威registry派生；390×844及430×932。设计覆盖目录摘要、展开答案、记录、今日、读取中、失败、缺来源、只读长文案八态。
- 完整生产原生验收包含三个实际宿主、六主题两档及相关状态，深色对比度、长正文、操作菜单/反馈弹层和导航；HTML导出只作批准输入。
- 正文≥14px、热区≥44px，不隐藏越界；语义token、原生文本绑定，无新运行时框架。每个明细材料页最多12条要点、12个考点；题目沿既有游标页，不把全部588题塞进page.data。明细翻页替换当前材料页，保留显式上一页/下一页，不无限累积节点。
- 源码≤1,500,000 bytes；现有主题资源、32,000-byte主题payload、256-byte偏好预算保持。新增非资源源码目标≤30KB，无新增插画。记录实际资源/源码字节、切换同步、偏好恢复。

## 4. 调用链、数据和架构

```mermaid
flowchart LR
  I[目录有界页] --> P[planning库存服务]
  P --> S[knowledge摘要合同]
  I --> C[共享review-details展示]
  H[记录详情] --> C
  T[今日复习] --> C
  C --> R[knowledge只读明细路由]
  R --> Q[knowledge明细查询]
  Q --> M[(ReviewMaterial / ReviewQuestion)]
  O[限定私有内容manifest] --> W[knowledge回填服务]
  W --> M
```

```mermaid
sequenceDiagram
  participant U as 家长
  participant UI as 当前条目
  participant K as knowledge服务
  participant DB as 内容库
  U->>UI: 展开复习明细
  UI->>K: knowledge ID + 绑定作用域的cursor
  K->>DB: 租户/孩子验证 + 有界材料与题目查询
  DB-->>K: 原确认范围 / 规则 / 例子 / 建议题
  K-->>UI: 版本、状态、正文、续页信息
  UI-->>U: 标题后的具体明细，答案折叠
  U->>UI: 查看答案
  UI-->>U: 参考答案与解析，零复习反馈写入
```

```mermaid
stateDiagram-v2
  [*] --> Collapsed
  Collapsed --> Loading: 展开
  Loading --> Readable: 有正文
  Loading --> NeedsMaterial: 指定资料不全
  Loading --> Error: 读取失败
  Error --> Loading: 重试
  Readable --> Collapsed: 收起或打开另一条
  NeedsMaterial --> Collapsed: 收起
  Loading --> Collapsed: 作用域切换
```

```mermaid
flowchart LR
  Router[薄路由] --> Read[knowledge查询与合同]
  Maintenance[限定维护CLI] --> Write[knowledge内容回填事务]
  Planning[planning库存] --> Read
  Learning[learning历史] --> Read
  Read --> Models[knowledge已有材料/题目模型]
  Write --> Models
```

已批准 `CATALOG-DETAILS-ARCH-01`：knowledge继续独占复习正文与题目；planning只消费窄摘要，不写内容。新增职责明确的只读明细查询/回填模块和一个共享呈现组件，不引入泛用utils或第二套知识库。复用当前ReviewMaterial的rules/point.rule/example及ReviewQuestion，不预设新Schema；确需增加字段/改变边界则修订批准后再做。跨域依赖遵循现有合同，无knowledge→planning反向引用。

扩展点closed：固定明细协议和本次目录内容维护；任意批量SQL、运行时Skill发现及全量历史恢复deferred。本次R2不新增ADR，设计理由、依赖和恢复都在本Spec。架构批准同上。

| 方案 | 取舍 |
| --- | --- |
| 推荐：具体内容复核补缺 + 原位明细 + knowledge唯一来源 | 同时修复可读性与空泛内容；需前后端兼容和本批数据审计 |
| 只填rules长字符串 | 上线快；目录仍无内容、规则/题目关系丢失，不满足逐项复习 |
| 只做独立Markdown | 可供临时核对；小程序条目仍不可直接复习，只作本次批准输入 |
| 全量重新生成并重建126项 | 重复成本，覆盖编辑和删除结果、重置身份风险，不采用 |

## 5. 接口、预算与维护事务

拟新增 `GET /api/v1/knowledge/{knowledge_id}/review-details?cursor=...`，使用已有Actor/family与knowledge_scope授权。一次返回1份材料（最多12条规则/12考点）及其版本、缺项和稳定续页；按created_at/id全序；游标绑定家庭、孩子、知识、快照、页面版本。跨作用域/非法或过期cursor拒绝；空页与无材料明确区分，避免静默漏正文。已替代项沿既有受限承接规则。新接口是可加性的；旧摘要字段保持兼容。

单材料明细响应UTF-8≤65,536 bytes，单明细请求SQL≤6且不随历史长度增加。既有题目读取游标/限额沿用，不另下载所有题；代表题按明确考点可加载，失败不清除正文。库存默认20/最大50条保持；每项摘要≤160码点，增加的摘要总响应≤64KiB，新增SQL≤2且O(1)。查询按tenant-leading索引；SQLite与MySQL5.7实测执行计划和规模验证，超预算不能以截断且不提示冒充完整。

回填采用私有manifest：固定现存目标ID、源确认范围摘要、原material/point/question身份及revision/edit_version、拟议内容和内容SHA；只在knowledge owner服务内校验及写入。prepare零写，dry-run完整事务回滚；apply锁定Child和目标材料/任务，校验lease/版本、现存ID集合和保护摘要；任一漂移整批拒绝。题目/旧考点身份若正被今日抽题引用须保留稳定引用或在同事务通过题单owner处理，不能直接删掉已选题。合法重复apply幂等。保持created_at/occurred_at、ReviewItem进度/日期、计划和反馈、同批外数据；不重新登记学习、不修改家长已确认范围。后台运行任务必须安全排空或由owner取消并阻止迟到写入，不直接改status假成功。

失败、needs_confirmation与ready分别按真实结果保存；不能仅为了显示齐全把失败状态改成ready。审计/回退内容0600放仓库外，不输出凭据、模型原包或儿童素材。回退只还原本批内容且版本前像匹配，家长后续编辑则拒绝自动覆盖。无数据删除、旧图恢复或备份变更。

## 6. 预期文件变化与替换

| 文件/区域 | 改动与权威 |
| --- | --- |
| `knowledge/review_queries.py`、`review_material_contracts.py`、`review_router.py` | 增量明细读合同；不破坏旧摘要消费者 |
| `knowledge/review_details.py`（按职责新建） | 有界材料页/正文读取；不混入生成/排期 |
| `knowledge/catalog_detail_backfill.py`、`tools/backfill_catalog_review_details.py` | 固定目录内容维护及CLI；若已有owner扩展可清楚承载则优先就地修改 |
| `review_worksheets/catalog_details.py` | 题单owner注入已选题保护callback；knowledge不反向依赖题单表 |
| `planning/inventory.py` | 通过knowledge合同附加简短范围摘要；无跨域表写 |
| `components/review-details/` | 三宿主统一正文、例子、答案和读取状态；代替考点只渲染label的明细区域 |
| `pages/review-inventory/content.wxml` / controller / styles | 两个既有目录宿主共享原位展开，不复制控制器 |
| `pages/submission/review-material.*`、`components/todo-card/*` | 接入同一明细组件，保留现有草稿编辑、题目、反馈和来源合同 |
| 相应backend/frontend/scale测试、Feature001/014、Behavior、Architecture、UI、测试策略/部署/索引 | 验证后替换冲突当前事实，绑定本次范围和版本 |

不删除旧合法客户端字段；新界面不再把label列表冒充完整明细。不创建长期并行正文存储、页面/主题副本或新功能开关。

## 7. 验收与测试点

| TP / AC | 要求 / 可失败验证 |
| --- | --- |
| TP-01 / AC-01 每项内容 | 私有当前124项完整覆盖/唯一ID；303原考点逐项核对，空泛说明/缺词表/缺原文/无答案不能算完成；逐题解题、逐规则检查例子、明确缺额。AI与家长内容结论分别记录 |
| TP-02 / AC-02 原位显示 | 修复前诚实Red：inventory无摘要，历史materialView丢rule/example；新前端行为测试验证三个真实宿主获取和渲染具体规则/例子，展开答案不写反馈 |
| TP-03 / AC-03 只读边界 | API/SQLite/MySQL覆盖跨家庭/孩子、viewer、归档/删除中、替代、空/损坏内容、过期cursor、源版本变化、迟到响应和页面翻页 |
| TP-04 / AC-04 安全回填 | SQLite和隔离MySQL：prepare零写、dry-run回滚、幂等、版本/lease/清单漂移拒绝；现存124与缺失2保护；原学习/日期/进度/反馈/其他租户摘要不变；今日已选题稳定和恢复拒绝覆盖后改内容 |
| TP-05 / AC-05 有界读取 | 库存默认20/最大50；海量材料时明细页SQL≤6、摘要新增SQL≤2、65,536-byte明细响应、64KiB摘要增量；真实两库explain，历史分页不静默漏项 |
| TP-06 / AC-06 六主题 | 两视口×六主题×受影响三个宿主及状态，原生节点/截图、深色对比度、长文、菜单/反馈弹层/导航；无凭据截图，系统大字/读屏/真机单记实际状态 |
| TP-07 / AC-07 质量/交付 | 适用pytest unit/integration/contract，npm test、lint、Ruff/format、mypy、architecture、design evidence和miniprogram检查；固定完整任务快照后R2独立review并复评；按部署手册匹配两端发布/生产读取 |

建议新测试文件 `tests/integration/test_knowledge_review_details.py`、`test_catalog_detail_backfill.py` / MySQL对应、`tests/frontend/review-details.test.js`、`tests/performance/test_review_details_scale.py`；实际批准实现可在同职责既有测试内补充，不写逐字镜像测试。具体命令、Red/Baseline、Green、失败重试和未运行项进版本化EVD，不能将旧55项或已有588题当本修复通过。

## 8. 实施、评审、发布与回退

1. 用户已批准本Spec+Architecture+DREV并要求优先补数据库。先完成内容维护切片和真实Red/相邻Baseline；有界读取与三个宿主同源明细随后按本Spec实施，届时替换只名称映射。
2. 逐项复用/修正/补齐私有内容稿，锁定回填manifest、内容质量结论和未能核实项。任何缺项不误报全量完成。
3. CLI和owner服务通过隔离事务/幂等/漂移/恢复验证；固定基线、路径、哈希、任务新增文件清单，独立reviewer按REVIEW.md与REVIEW-REPORT模板验收。
4. 后端若有新运行时先按发布手册交付兼容代码并健康验证；生产内容维护dry-run后限定apply、独立复读验内容与不变量；再上传匹配客户端，真实微信读取及原生验证。人工门禁按部署标准块停在相应位置，发布阶段单独记。
5. 内容不适用或前像变动即停止；代码可回前一兼容版本，数据仅按本批有条件回退，不重建目录或改动复习进度。

数据库切片已生产交付：私有内容稿04为124项/354考点/648题，118ready/6needs_confirmation，六项原资料缺口保留。固定snapshot03第二轮独立复评APPROVE后，生产完整事务干跑回滚、正式apply、新session verify、幂等already_applied和独立原始SQL只读逐字段后像比较均通过；原rules、303旧考点/588旧题ID、日期/进度/计划/反馈及其他数据保护摘要保持。2026-12-07 19:08上海时间完成复验。[当前证据](../evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md)

TP-01内容验收PARTIAL（六项指定原资料缺口，家长内容确认未执行）；TP-04数据库安全回填PASS；TP-07数据库测试/静态/独立评审/生产交付PASS（SQLite34、真实MySQL18、相邻58、全Python1449PASS/131条件SKIP、npm435及适用静态）。TP-02/03/05/06的旧明细API/UI与原生验收未按本方案实施，后续Spec01曾接管，但其未发布增量现已取消；当前Spec02保留旧前端和原接口，完整独立正文/报表新入口暂缓。本Spec数据库开发DONE/completed，不能把数据交付当作客户端已发布。

## 9. 修订记录

2026-12-07：Spec01依据家长“每个条目后补明细”与实时124项调查形成；本聊天“好的 把内容补充到数据库”明确批准Spec01/Architecture01/DREV01，并指定数据库先行。内容维护切片经两轮独立评审，04生产提交与独立复读完成，未借用上次清理或改期批准；读取API/UI尚未实现。此处仅记录获批范围内实施与验收状态，未改变批准的范围或设计。
