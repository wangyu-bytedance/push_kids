# 复用明细与题目 — 独立R2评审

历史状态说明（2026-12-07）：本文记录Spec01本地实现/检查，用户随后要求保留旧前端和旧接口；相关未发布增量已撤出，Spec01取消。以下历史结果不追认当前源码，当前核验见 REUSE-DETAILS-SPEC-02。

## 第一轮（固定snapshot01）

- Reviewer: 独立只读reviewer，2026-12-07，`REVIEW-20261028-01`。
- Approved: REUSE-DETAILS-SPEC-01 / REUSE-DETAILS-ARCH-01 / DREV-20261207-REVIEW-DETAILS-02。
- Base: 566d3d257f569aa715f6a985faddc3c9bfe43cc7。
- Snapshot: [snapshot01](reuse-details-20261207/snapshot01.json)，605文件全部哈希匹配，manifest `3b812b2ee88c9f0c7f936bd030a1cf76d33dcea6be50f2e49401e34c7061b71b`。
- Verdict: **APPROVE_WITH_MINOR**；已确认1个MINOR、0 MAJOR、0 BLOCKER。整体原生验收/发布NOT VERIFIED，不据此发布。

Reviewer先独立审查实现、scope/cursor/容量、前端并行分页/迟到/导航与测试，再核对BACKEND证据。未修改文件/派发代理。新增后端owner文件/两GET、既有前端卡片/题目页/两inventory宿主/今日文案及相关测试均necessary、correct，未确认可疑、不应修改、位置不当或可安全删除项。前任务维护只作为依赖上下文，不重复裁定。

| 审查维度 | 结论 |
| --- | --- |
| R01内容/原编辑 | 映射保留rule/example、同文件正文模板有原卡与原题目页两个真实消费者；静态/状态PASS，原生节点待验 |
| R02导航 | visible/readScope/family/child/当前items限定，同controller覆盖两宿主；原生三视图动作待验 |
| R03权限/无写 | 复用Actor和knowledge_scope/material_scope，归档/viewer只读；SELECT-only SQLite PASS；MySQL证据已读、未自行重跑 |
| R04独立分页 | 独立序号、最多40游标、409清理本块、隐藏清空两块，定向PASS |
| R05容量/规模 | LIMIT2、两锚校验、12规则/12点、65KiB拒绝损坏，SQLite10,003历史真实SQL/EXPLAIN PASS |
| 结构/必要性 | 无新前端文件/页面/组件/flag，无平行题目逻辑；owner/依赖方向正确，无Schema或生成/排期写入扩展 |
| Feature/Architecture/UI/Spec/EVD | 固定快照当前正文aligned，进行中与未交付保持诚实；Behavior表格有RD001 |
| 设计/FEC | 已批准源/SHA有效，语义token/纯文本/状态接线PASS；两档六主题原生/真机/读屏/大字未核验 |
| 质量/交付 | 仅首轮已提供部分证据；最终全量/原生/云端待增量复核 |

### RD-001

MINOR/pre-existing，Behavior BHV-047当前表格仍称042/flag off/worker pending，与Feature014/048当前事实冲突。代码不受影响，但混淆原题库与新材料GET/UI交付状态。主会话已按明确证据修正文表，关联[ISS](../../docs/quality/issues/ISS-20261207-REUSE-DETAILS-DOCUMENT-STATE.md)，后续复评。

### Reviewer实际检查

- Snapshot605/605哈希匹配；初用`python`不可用，改`python3`重跑通过。
- Node定向13 PASS/0fail/0skip。
- SQLite接口/规模26 PASS/6.81s，显式关闭通知scheduler，`PYTHONDONTWRITEBYTECODE=1`，不写cache。
- DREV02指定manifest `DESIGN_EVIDENCE_VALID`，抽看原始390与夜色430设计图；未用HTML设计代替原生。
- BACKEND实际56相邻/26真实MySQL证据已读，非reviewer独立执行；初次全量前端/静态已读，进行中结果不记PASS。

Reviewer要求最终复评聚焦RD001、snapshot01后增量、原生模板确实产生规则/例子节点、两宿主动作和最终门禁。代码边界与定向自动化confidence high，原生与实际交付未核验。完整逐文件必要性表及原报告已由reviewer在本聊天返回，以上为主会话持久化结论和证据索引。

## 第二轮增量（最终本地snapshot04）

- Verdict：**APPROVE本地固定实现与证据；0 BLOCKER / 0 MAJOR / 0 MINOR；0未解决已确认问题**。RD001已独立核实修复，关联ISS可关闭。
- Fixed target：[snapshot04](reuse-details-20261207/snapshot04.json)，1403文件；SHA `08f4a183a6c8d9689754f558ccec6ecc2aff45c287cb8197d04b7e3b78dbfbb3`。Reviewer分别核实snapshot02的1241、03的1399及04的1403文件全部匹配。
- Production diff：相对首轮仅todo-card/index.wxss的94px→auto；03/04相对02生产零变化。新入口自然宽度符合DREV02，原来源入口122px保持；无新页面/组件/业务controller、框架、缓存、正文存储或flag。
- Mode：独立只读、未编辑/派发，未重复执行未变更后端全量；本地confidence high，云端/真机未验。

首轮逐文件审计继续适用。新增CSS为批准布局落实；Behavior/Architecture的RD001及历史044描述修正必要；UI、测试策略、部署、Spec/索引、EVD和ISS均是当前事实闭环，未发现误改。native-runner、312组JSON/PNG、120行动作、来源/质量日志与预算测量为证据专用；native-trials保存失真夹具和重采来源，不计终态分母、不进入运行包。Questionable / unnecessary / misplaced / 可安全删除运行时项均0。

| Reviewer独立核对 | 结果 |
| --- | --- |
| 最终1403文件SHA | 全匹配 |
| 原生source与客户端candidate映射 | 209/209相同且逐项匹配生产；候选f27304ae… |
| 独立字节求和 | 1,454,030 bytes |
| 终态matrix/JSON/PNG | 每档156、每主题26态，共312组；全部来源/SHA/计数一致，无记录的validation/overflow/screenshot错误 |
| 原生实际动作 | 两档各60、共120行；仅GET，答案展开保留、m1→m2→m1、两目录三视图及记录/确认/今日进入同一题目页并返回 |
| 节点与排版 | 规则/例子实际节点字体最小14px；受影响触控两维最小44px；同排分页宽差≤1px、间距≥8px |
| 六主题图片抽查 | 明细/长文/菜单；两档Today入口滚动后可见且单行，未发现已确认设计偏差 |
| 最终前端/Python日志 | 已读440PASS/0FAIL/0SKIP及1474PASS/157条件SKIP/128warnings，非本轮reviewer重跑 |
| 静态/主题/真实MySQL | 审阅实际证据，非本轮reviewer执行；首轮独立13前端/26SQLite/DREV校验保持其版本范围 |

两项证据问题已修正，未认定生产缺陷：报表组件跨上下文数组导致条目与空态并存，只在私有副本组件自身上下文JSON.parse后setData，60组重采验证result-head存在/empty缺省及正确数量；Today夹具漏todo_count，只补合成计数，36组重采后抽看390/430海洋入口已无旧空态。旧report冲突图保留trial，最终SHA替换，不把初轮失真当完整呈现PASS。

R01–06在声明的本地自动化/合成原生范围PASS；R07最终本地质量与R2评审PASS。R08仍进行中/NOT_RUN：后端前置检查运行，客户端真实双账号/图片owner未验，尚无匹配新部署/上传。原生动作不能证明云端真实授权或业务写入E2E；原生编辑保存、真实重启偏好恢复、真机/读屏/系统大字继续NOT_RUN。6项原资料缺口仍PARTIAL。

文档联合核对：Behavior与Feature014/048一致；Architecture的044限定历史；UI/Spec/EVD诚实说明合成范围；旧数据库DONE不替代新API/UI。新Spec APPROVED/active正确，无未批准扩展。后续仅增加云端回执可按实际阶段更新文档；生产变化须提供新快照并复验。此APPROVE不是云端、完整内容或真机验收。

## 第三轮增量（测试夹具snapshot05）

- Verdict：**APPROVE本次测试夹具修正；0新增已确认问题**。生产与snapshot04完全相同，不代表全量MySQL发布诊断通过，不授权部署或上传。
- 固定[snapshot05](reuse-details-20261207/snapshot05.json)：1407文件，SHA `fb396914f249a9fd9eb3029e89a2768cfa36d6aba5cbce56a572c90dbf379947`；Reviewer逐项核验1407/1407匹配。
- 必要修改：`test_review_details_mysql.py::app`用同一个monkeypatch明确开启本测试所需能力，再委派原有逐例创建/迁移/销毁数据库fixture；无断言削弱、生产默认、API、Schema或发布时限变更。BACKEND初始快照标历史，保留有效Red、无效setup试跑和Green证据。
- Reviewer实际验证：不接数据库/网络的内存检查证明外层false、委派fixture及真实Settings读到true，yield/teardown传递且monkeypatch结束恢复false；Ruff check/format独立执行PASS。真实MySQL26项未由Reviewer重跑，仅审核固定日志与结果JSON：26PASS/0skip/109.03s，进程117.37s。
- 原因及证据：[BACKEND修正](reuse-details-20261207/BACKEND.md#release-diagnostic-correction)。有效Red为HTTP404“复习资料未启用”；初次unknown-database setup失败单独保留，不算Red。既有disabled拒绝断言仍在。
- 逐文件必要性/位置正确；无questionable、unnecessary、misplaced或可删除运行时代码。首轮RD001继续关闭。本轮限定R03测试前提，其他全量错误、600秒超时、真实双账号/owner和云交付仍独立受阻。Spec APPROVED/active不变；后续修复复评须按REVIEW.md明确新假设、范围与预算。
