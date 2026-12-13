# MISTAKE-GROUPS-SPEC-01 · 错题知识目录和上海日计数

Status: DRAFT · 2026-12-13 · R3 · 未批准、未实施

待确认本文、ADR-MISTAKE-GROUPS-01、CONTRACT-MISTAKE-GROUPS-01、[增量字典](groups-01.delta.json)、[合成例](examples-01.json) 与 §9 接线。批准人、日期及消息待填。FEAT-017、BHV-048、UI-019。[05](../../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md) 和 [08-TP-03](../../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) 原目标不变。[已批 DREV](../../../../../docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html) 253–271 行原件不变。本案仅补 [EDU08-R1-04](../../REVIEW-EDU-08-IMPLEMENTATION-R1.md) 的接口差距，不代替孩子隔离、作答一致、时间显示、依据与判定的其它修复。无新表、写操作、知识绑定或归档授权。

## 1. ADR-MISTAKE-GROUPS-01

原 `GET /mistakes?group_by=knowledge` 返回每题每 concept 一张题卡。05 education_queries.py `2eb8eaa7` 的真实 51 题同组用例说明，一页 50 题仍不能确定下一目录项。旧 `/mistake-concepts` 仅 family/child/after → id/name，无现筛选、未匹配、版本或组计数。不能扫描题卡、逐组查询、页内凑数或改用旧筛选器。时间分支当前以空 gid 排序，投影为 null/null/1，无法支撑跨页同一天计数。

建议新增一个只读目录 GET，复用现有题卡 GET 的 concept_id / unmatched 组内分页与原 snapshot。时间分支只增加可选查询，不改旧调用。将目录塞进题卡会制造假题、假作答和无效跳转。给每个目录项返回完整预览题或长游标增加字节且不符合设计中的组入口。单独增加一条组内操作也无必要。

## 2. CONTRACT-MISTAKE-GROUPS-01

沿原 `/api/v1/children/{child_id}/education` 前缀，X-Client-Capabilities 含 education-2，复用 edu.2 成功信封、权限、只读/删除、no-store 及错误。不得改变 [02/03](../FROZEN-03.md) 已有调用。10 先覆盖服务端再交付 08，按原 mistake 可读门禁，目录操作及时间参数一起就绪。新客户端进入分组先使用目录首屏这一真实请求。旧服务无该路由或拒绝新参数时按原能力不兼容处理，保留旧版入口，不伪造组数。不可把资源 404、权限变化、离线或旧游标一律当作旧服务。目录接口不得用于探测任意孩子。

### 知识点目录

`GET /mistake-groups`，operationId=listMistakeGroups。只接受原 listMistakes 的 limit、cursor、subject_id、concept_id、unmatched、review_state、from、to。group_by 和 time_bucket 不在本操作。时间戳必须带时区，区间 [from,to)，拒绝 from≥to。unmatched 为 true/false，省略等于 false，true 与 concept_id 互斥。review_state 只取 recorded / pending_review。拒未知、重复、空参数、offset。默认 20、1..50、limit+1。每条非空组恰一项。

| 200 data · MistakeGroupPage | 必填值 |
|---|---|
| snapshot | Digest，64 位小写十六进制。本目录筛选、版本与顺序的摘要 |
| items | 0..50 个 MistakeGroup，组键唯一，空或末页 next_cursor=null |
| next_cursor | 原 Cursor 或 null |
| total_questions | 0..2147483647，过滤后跨组去重题总数，不能把各组相加 |

MistakeGroup 所有键必填，额外字段拒绝。concept_id 为真实 Id 或 null。name 为 1..120 码点非空白规范组名。subject_id 为 Id 或 null，subject_name 为 1..40 非空白字符或 null，均取真实同作用域题科。group_count 为 1..2147483647 且不超过 total_questions。member_snapshot 为 Digest。已核组 concept_id、subject_id、subject_name 不为空。未匹配组固定 null、null、null，name=未匹配知识点，允许不同科同组。无题不返回此组。不得将 UI 占位符 ! 作为 ID。一个规范 concept 在本过滤范围下出现不同科目键或缺失来源时拒错误数据。显示名从同组原始已核 Link.name 和题科快照稳定取值，存在历史名称差异时取按 occurred_at、题 id 倒序的首题，对其多个考点同 concept 取二进制最小 name。不发明词表、诗篇或例题身份，缺类型不由名称反推。

1. F 是服务端授权同家庭、孩子、当前可见题，按 Question.occurred_at、subject、review_state 和归类过滤。最新作答须同户、同孩子、同题且与 latest_id 相等，断链不得让计数与题页不一致。仅按有效尝试和有效正式关联的 pending_condition 判复习，订正与复习独立。Link 只用同范围已核规范概念。未匹配为没有任何有效 Link，不能将被某概念过滤掉的题变成未匹配。筛选特定概念时仅返回该组，不展开同题其它组。
2. 在库内先以 (题键,concept_id) 去重，多个 point 不重复计题，按 concept 统计去重题数。同题可入多个不同组。目录先已核概念按字节键升序，再唯一未匹配组。续锚为 (is_unmatched,concept_id_or_null)，严格校验类型、归属及当前可见性。组内仍按原 occurred_at DESC,id DESC。旧未筛选的 knowledge 题卡次序不改。
3. 组内直接请求 `GET /mistakes?group_by=knowledge`，保持 subject、review_state、from、to，替换归类筛选为该 concept_id 或 unmatched=true，二者必有且仅有一个。**无需新增父快照查询参数**。服务端在目录响应使用同一只读快照和原 cards 作用域计算函数，逐组在内存计算首屏预期 member_snapshot，零额外查库。实际值为原 digest(["cards",family_id,child_id,member_id,role,inventory.version,review_inventory_revision,subject_id或null,组concept或null,是否未匹配,review_state或null,原起时isoformat或null,原止时isoformat或null,"knowledge"])。两端使用同一原参数时间表示，禁止单方转换时区。目录自身使用不同域标识 mistake-groups-1、同主体/两版本/原筛选和目录排序版。两类游标绝不复用。
4. 08 接纳首屏和续页前，先核当前家庭、成员、角色、孩子、请求代际、模式、筛选及选中组。再核 page.snapshot=member_snapshot、total_questions=group_count、所有卡片的 group_id 与计数匹配，题键无重复。首屏不一致即丢弃，明确刷新目录，不与旧窗口拼接。此摘要不授权。目录切组或应用筛选先清旧组请求，下一页暂时失败保留原页，返回重核原快照。每活动视图每次 20、窗口最多 100，禁止后台循环取完。筛选面板按 DREV 明确应用后请求，取消不改当前结果。

### 时间题卡

沿 `GET /mistakes?group_by=time` 新增可选 `time_bucket=shanghai_day`，只允许 time（缺省亦为 time）。传其它值或与 knowledge 并用返回 422 invalid_input。未传参数保持旧 shape 和语义。time_bucket 进入独立游标与快照域，原同秒稳定序严格是 Question.occurred_at DESC,id DESC。**不能让 _resume 使用 group > gid 去续日期倒序**。SQL 锚仅用实际时刻和题键，内部 group 继续空常量，日键只作响应投影。

- 卡片 group_id 为该题发生时在 Asia/Shanghai 的 YYYY-MM-DD，group_name 为无补零的 M 月 D 日，跨年由完整日期键区分。group_count 为 F 中同上海日的去重题数，跨页一致，局部时间窗只算交集。total_questions 是 F 的全部题数。同题多次作答只随 Question.occurred_at 计一次。不从 created_at、作答条数、设备时区或筛选范围日数推导。08 用服务器日键消除跨页重复标题，换窗口首行重显标题，禁止日期键用作 concept_id。
- 05 用平台 Asia/Shanghai 计算本页出现的最多 50 个日键和每天两个本地零点转换的 UTC 半开边界，与 [from,to) 相交。不得把本日 time.max 当排他上界或对任意历史上海日硬加 86400 秒。对这些互斥区间生成一次有界 CASE/分组聚合，原租户和筛选条件及 occurred_at 范围在库端应用。防止逐日 SELECT、依赖 MySQL 时区表或截 UTC 日期。极端时间须先验证上海日可表示，不得溢出回显。
- 沿用 MistakeCard 现有字段。本案仅补组数与分页。DREV 中的作答次数、题号/页、词表主题等需真实来源才能显示。现题卡没有这些字段，不能按摘要推造，亦不能每行另取详情。本案不宣称上述其它视觉字段齐备。如需新投影应单独定来源和精确授权后纳入，不擅改 DREV。

## 3. 一致性、性能和错误

每次读使用单一一致数据库快照，重用 _inventory 中两时钟和当前身份。回归覆盖每一处影响题、作答、归类、状态的写入在同事务推进其中一个时钟，若有写路径漏推进先修且不得开放。使用原 platform.pagination，1..1500 字符，锚点无正文，base64 不授权。跨户、错孩子、伪锚、错组、过滤变化、时钟变化不拼页。沿原错误 401/403、404 not_found、409 capability_unavailable、422 invalid_input / invalid_cursor、413 needs_split。旧 anchor 删除走 invalid_cursor，成员页 200 但与父摘要不同在客户端按过期处理，不能覆盖窗口。异主体先清空私有数据再请求。

- 每页业务 SELECT ≤8。目录示例为库存、总数与过滤归属、可选续锚校验、分组 limit+1、本页组名/科目一次有界代表行投影。代表行用相关有序 LIMIT 1 或确定性库内二次聚合，每组最多一行，不能把全部题 ID 拉回。时间与组内为库存、总数与归属、可选续锚、卡片、一次组计数。身份/事务另计。每层带 S，ID 精确比较兼顾租户前导索引，沿 ix_mistake_day、ix_mistake_subject、ix_mistake_concept 及原复习关联索引，必须双库验计划。现阶段不新增索引，若实测不足另呈精确迁移。
- 每响应含转义、游标、信封 ≤65536 UTF-8 字节。先按实际编码缩短，游标取最后实际返回项，单项超额显式拒绝。不传题文到目录，不在日志或游标存儿童内容。失效或空组不构造虚假项。

## 4. 调用、架构与状态

```mermaid
flowchart LR
  UI[08 错题页] --> A[10 原 API 传输和门禁]
  A --> R[05 错题路由]
  R --> F[同范围题与筛选谓词]
  F --> G[知识目录]
  F --> C[组内和时间卡片]
  G --> DB[(原题与已核关联)]
  C --> DB
```

```mermaid
sequenceDiagram
  participant U as 08
  participant S as 05
  U->>S: 分组目录与已应用筛选
  S-->>U: 总题数、每组计数、成员预期快照
  U->>S: 选中组的原题卡查询
  S-->>U: 题页和本次真实快照
  U->>U: 比较主体和两版本后显示或刷新
```

```mermaid
stateDiagram-v2
  Directory --> Members: 选已核组或未匹配
  Members --> Directory: 返回并核快照
  Directory --> Time: 切时间
  Time --> Directory: 切知识点
  Members --> Stale: 原题或复习版本改变
  Stale --> Directory: 刷新
```

## 9. 路径与验收

00 仅 mistakes/education_contracts.py 与 tests/contract/test_education_contracts.py。05 仅 mistakes/{router,education_queries}.py、tests/integration/test_education_mistakes.py。10 仅 bootstrap/education.py 的既有门禁接入核验、tests/integration/test_education_end_to_end.py 及原压测。08 仅 apps/miniprogram/pages/mistakes/index.{groups.js,js,wxml,wxss}、tests/frontend/education-mistakes.test.js，保持原设计，不修改其它会话 UI。后端相对 apps/api/src/push_kids。共享文档由协调合并。

- MG-01 双库筛选，A 同概念多考点、B 多概念、C 无匹配、跨科、同名异概念、状态与订正分离。大组 51 题不阻塞第二目录项，多于 50 组、未匹配末组、空窗、组内同秒跨页均准确。
- MG-02 窗内同日跨页、跨年、上海零点前后 1 微秒、UTC 设备、区间截日、同题追加与撤回，标题和组数精确，无失题重题。时间续页以题键时间序实证。
- MG-03 首屏前改一题但总数不变、复习变化、撤权、角色/孩子切换、归档、清理、游标互换与篡改。断言跨主体零残留、同一页失败保留、不同版本不合并。
- MG-04 SQLite/MySQL 5.7 1/100/10000 与 10-TP-04 5 万题/10 万作答，逐页 SQL/EXPLAIN、字节缩页、冷/热耗时、包体预算、旧调用完全兼容。08 用真实 05 返回联测原 DREV 两视口与六主题，原生与设备验收另列。
- 未批准前全部实现、真实 DB、原生与独立实现评审 NOT_RUN，不得因结构演算消除 R1。

## 10. 可复现证据

HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，[基线](baseline-groups-01.sha256) 27/27 初次 exit 0。已核 05 文件摘要 2eb8eaa7、DREV 2e69ecba、原接口/旧 concepts、实际宿主和 08 R1。仅合成结构验证，独立叠加 03 后 47 路径、49 操作、126 结构，3 正、8 反、另 51 项超长拒绝，3 个形状合法的语义反例留实现。未纳入其它未决案。命令 exit 0。

```bash
uv run --no-project --offline --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python - <<'PY'
from pathlib import Path
from copy import deepcopy
import json,runpy,hashlib
D=Path('specs/evidence/education-20261212/EDU-00/mistake-groups-01')
ctx=runpy.run_path(str(D.parent/'verify_delta_03.py'))
doc,valid=ctx['doc'],ctx['valid']
delta=json.loads((D/'groups-01.delta.json').read_bytes())
assert hashlib.sha256((D.parent/'FROZEN-03.sha256').read_bytes()).hexdigest()==delta['base_frozen_sha256']
a=delta['add']
base=ctx['operations'][a['template']]
new=deepcopy(base)
new['operationId']=a['operationId']
new['parameters']=[p for p in new['parameters'] if p['name']!=a['omit_query']]
ctx['data_schema'](new)['data']={'$ref':'#/components/schemas/'+a['response']}
assert a['path'] not in doc['paths']
doc['paths'][a['path']]={'get':new}
doc['components']['schemas'].update(delta['schemas'])
base['parameters'].append(delta['append_query'])
doc['info']['version']=delta['version']
ctx['validate'](doc)
cases=json.loads((D/'examples-01.json').read_bytes())
for label,expected in [('pass',True),('fail',False),('semantic_fail',True)]:
    for i,(name,data) in enumerate(cases[label]):
        assert valid(name,data)==expected,(label,i)
page=cases['pass'][0][1]
assert not valid('MistakeGroupPage',page|{'items':[page['items'][0]]*51})
print(len(doc['paths']),sum(map(len,doc['paths'].values())),len(doc['components']['schemas']),[len(x) for x in cases.values()])
PY
```
