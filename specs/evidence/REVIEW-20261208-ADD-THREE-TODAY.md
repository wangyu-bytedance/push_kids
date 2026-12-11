# ADD-THREE-TODAY-SPEC-02 — Independent Review

## 首轮 — REQUEST_CHANGES

- Reviewer: 独立reviewer，Sol6.1/high，只读、新上下文；未改文件、未访问外部/生产数据库、未派代理。
- Policy: REVIEW-20261028-01；关联FEAT001/014、BHV005/006/032/034/047，REG-20261124-CORE-TRANSACTION-REPAIR。
- Target: add-three-today-20261208/snapshot01.json，28/28哈希匹配；manifest SHA256 `abce62200cef6f1060391a780b03d43f3224c17494e25717e02a782714a9c766`；base `566d3d257f569aa715f6a985faddc3c9bfe43cc7`。
- Verdict: 2 confirmed，0BLOCKER/2MAJOR/0MINOR；REQUEST_CHANGES，禁止生产apply。两项由主会话接受；不是发布许可。
- Reviewer验证：禁字节码及cache的SQLite核心/CLI42PASS/6.77s；纯内存真实apply探针复现等锁后跨日；读取MySQL13PASS日志，未自行运行MySQL。

| ID | 位置 / 触发 / 后果 | 验证和修复要求 |
| --- | --- | --- |
| TDAY-001 MAJOR introduced | planning/catalog_today_arrangement.py apply只在_collect持锁前核日期；等锁跨午夜后仍写过期DAY | reviewer真实内存探针返回applied、新增3pending；持锁收集后、写前再查日期，跨日零写回归 |
| TDAY-002 MAJOR introduced | CLI mutation/dry-run锁前check_protected普通SELECT固定MySQL RR快照；等Family锁时题单owner提交picks；后续旧快照看不到，rollback删新增plan item时CASCADE删新picks | 静态完整因果链确认，主会话独立复核接受；去掉锁前审计，apply/rollback锁后必需protect、写后再核；真实MySQL题单竞争Red/Green |

核心正常追加、scope、预算、原三条全字段保护、故障回滚、幂等和有界性在已测范围通过；跨日及并发题目保护FAIL。隐私/0600静态通过；HTTP/原生/真机NOT_RUN，生产零提交，Spec02APPROVED/active正确，Spec01过期不能执行。

## 逐文件必要性、放置及文档

原28路径均necessary、correct/acceptable，无questionable/unnecessary/misplaced或安全删除项：

| 文件（路径前缀见快照） | 作用及审查 |
| --- | --- |
| planning/catalog_today_arrangement.py | 日期/计划/审计/投影属planning；TDAY001及锁后保护需修 |
| tools/arrange_catalog_reviews_today.py | 私有封套/事务/跨owner摘要属CLI；TDAY002需修 |
| test_catalog_today_arrangement.py | 成功、拒绝、故障、幂等、回退、有界性；缺新竞争 |
| test_catalog_today_arrangement_cli.py | guard失败回滚、提交后pending、真实题单保护；缺RR竞争 |
| test_catalog_today_arrangement_mysql.py | RR review/material、重复apply；缺CLI题单竞争 |
| test_catalog_reschedule.py | 本次仅原日期+1天故障注入；不改旧生产合同 |
| OPS-20261208-ADD-THREE-REVIEWS-TODAY.md | 明确批准Spec02、日期/三候选/原三项保护及门禁 |
| OPS-20261207-ADD-THREE-REVIEWS-TODAY.md | 旧批准和过期零提交历史 |
| EVD-20261208-ADD-THREE-TODAY.md | 真实区分失败/重测/干跑/交付 |
| specs/README.md、STATUS.md | 当前Spec索引与未交付active状态 |
| FEAT001/014、Behavior、Architecture | 当前维护段与本地/零提交、owner一致 |
| UI-001-parent-miniapp.md | 无前端修改，不冒称真机通过 |
| TEST-STRATEGY.md、deploy/README.md | 历史失败、当前门禁及旧封套禁止执行 |
| ISS-20261208-TODAY-APPEND-TEST-ORDER.md、issues/README.md | 真实失败归因及问题索引 |
| red、targeted、targeted-current、mysql-checks、mysql-current、mypy、architecture、ruff日志 | 均必要版本证据，旧失败未被覆盖 |

新维护路径closed，未复制普通排期/题单业务控制器，材料经knowledge owner，CLI复用现有审计；无Schema/API/前端/运行设置增量。正常路径架构及放置合理，修复集中锁后验证无需换owner。新增维护文档与真实本地/生产零提交一致；未发现需人工裁决的语义歧义；用户批准来源明确但不推断提交者身份。新DREV/FEC/六主题/视口导出N/A，旧真机证据不代替本次。

首轮剩余风险：TDAY001/002；最终全量终态、真实RR竞争回归及HTTP/真机未覆盖。复评聚焦两稳定finding、修复增量、受影响调用链和新快照。原三条全字段比较及旧测试日期+1天修复有效，没有放松断言。

## 第二轮

**APPROVE，本地代码复评，0个未解决/0个新增确认问题。** TDAY001/002均fixed；不代表生产已交付或真机通过。

Reviewer同首轮，Sol6.1/high，新上下文只读，未改文件/外部DB/生产/派代理。target snapshot02.json：39/39路径及manifest匹配，SHA256 `0bce05bb7d437a93cf715e97cc1ccc7305033189d5f1c0d78e1a4bcec44ba13f`，base不变。原28路径21项内容不变沿用首轮；本轮新增/变化18项均necessary/correct或acceptable，无可疑/不应修改/误放/可安全删除项。

逐文件增量：planning核心必需protect及锁后日期；CLI去锁前审计；SQLite调用适配及跨日/缺guard拒绝；MySQL真实题单竞争；Spec02保护时机/已有备份事实；EVD真实Red/Green；ISS索引；首轮Review；锁保护ISS；review-date-red、mysql-race-red、review-green、mysql-final、python-default、ruff-final、mypy-final、architecture-final、targeted-final日志。全部作用、owner及位置合理；旧普通排期/题单路径保持，无新公开能力、Schema、运行配置或无消费者抽象。

| Finding | 处置与复核 |
| --- | --- |
| TDAY001 MAJOR | fixed；scope锁及protect后、所有写前重核DAY，reviewer独立真实内存探针在protect期间跨午夜，拒绝且全库逐字段相同 |
| TDAY002 MAJOR | fixed；全部mutation/dryrun不再锁前审计，apply必需锁后protect，rollback锁后/删除后保护保留；真实题单owner竞争Red/Green |

MySQL测试父线程持Family/Child，监听维护线程到Family FOR UPDATE后调用真实worksheets.today创建并提交picks。修后状态逐字段相同、新picks数量保留，能抓原apply提交/rollback级联删除。没有mock题单写入，没有吞异常、隐藏失败、删除测试或放松断言。apply调用均显式guard，唯一不传guard测试证明protection_required零写。

| 第二轮验证 | 结果及来源 |
| --- | --- |
| 39路径及manifest | reviewer独立核对PASS |
| SQLite/CLI | reviewer独立43PASS/7.04s |
| protect期间跨日探针 | reviewer内存库PASS、全库零写 |
| 最终MySQL | reviewer核日志15PASS/43.48s，主会话exit0；SHA `8ee8b9584c062cf94278b6eaabd7d1266a1a03fcb9cd5ac1381f59676ab923bb` |
| 最终全量 | reviewer核日志1492PASS/146SKIP/254.51s，主会话exit0；SHA `ae6c332ebdb4ae4656984bcf3212437ffe8f554946475dba6ed6b7750e09e603` |
| Ruff/format、mypy、DAG | 全库1312、204源码、204模块/5政策日志PASS |
| 历史404诊断 | reviewer核historical-404-diagnosis.md，SHA `e1a4cf64421daea79cb226e3384c2562ce64ab2f009fad86e793d579ea1756bc`；PARTIAL/根因未确证，历史FAIL不覆盖 |

A01原三条保护及追加、A02跨日/scope/预算、A03原子/幂等/题目保护、A04双库/有界在已测范围PASS。A05当前代码通过、旧404诊断PARTIAL；146SKIP不当通过，MySQL专题另跑。A06生产尚未提交的冻结时点，待执行及独立复读。原生/HTTP/真机/实际备份恢复NOT_RUN，新DREV/FEC/六主题导出N/A。

Spec、EVD、ISS及当前维护段在冻结时点与“本地实现、干跑回滚、零提交、APPROVED/active”一致。既有“不用备份了 已经备份过了”来源已核对，不冒称恢复实测PASS；无新人工语义裁决或未批产品范围。生产交付后应同步真实状态/归档，旧Spec01不能恢复执行。生产后纯事实文档可定向复核，任何代码/操作范围变化需新快照及适用验证。

**第二轮签核：本快照本地代码APPROVE；不追认生产或真机验收。**

## 第三轮 — 纯事实与文档收尾APPROVE

Reviewer同前，只读，无生产/外部DB访问、无测试重跑、无文件修改。snapshot03 SHA `45df95328385a255fff0eb7cd6546ef4dda7139ab546fdb0f885d5426020eb0b`及45/45路径核对，6代码与第二轮完全一致。另复核Architecture单文件精确化，新SHA `e89a92da06f8529edd19cfb69f785030df3e8ed2000bce1f2f503d9f4afdc01b`。

TDAY001/002 fixed保持；TDAY003 MINOR（本次文档增量）：Architecture“任何写前重核DAY”范围过宽，现明确仅apply/dry-run核日期，rollback维持后续家长操作和前后像保护，无DAY门禁；fixed。0未解决，第三轮APPROVE并关闭。

安全回执哈希、applied/verified、already_applied及独立READ ONLY与正文一致：原3complete、新3pending，总6项/30分钟、待复习15分钟，3卡/14题。Spec02 DONE/completed、Spec01 CANCELLED/rejected与真实交付一致，旧批准/失败/零提交保留。Feature/Behavior/Architecture/UI/测试/发布记录及索引已同步，无确认的代码/文档冲突；第二轮报告转录准确。reviewer核874个本地Markdown链接全存在，旧active引用0。各增量均必要、放置合理。

HTTP/原生/真机/家长内容review/实际备份恢复NOT_RUN、历史404诊断PARTIAL及根因未确证保持。生产结论来自封存安全回执及主会话复验，reviewer未直接核验生产或私有前像。Reviewer明确仅转录签核/ISS及最终哈希清单无需再次评审，无新增事实或代码变化。
