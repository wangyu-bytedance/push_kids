# REUSE-DETAILS-SPEC-02 — 独立R2评审

- Reviewer: /root/old_paths_restoration_review，reviewer角色，gpt-6.1-sol / high；新上下文、只读，未派发其他代理。
- Date: 2026-12-07；Policy: REVIEW-20261028-01。
- Scope: REUSE-DETAILS-SPEC-02 / ARCH-02；基线566d3d257f569aa715f6a985faddc3c9bfe43cc7。非Spec01原实施复评。
- 原始完整报告已在本聊天由reviewer回传；本文件保存版本、逐类文件审计、确认问题及处置。模型用量/速度未由工具提供，成本对照NOT_MEASURED。

## 首轮

- Snapshot: [237路径清单](no-frontend-20261207/snapshot.json)，SHA256 `47afa8bf4212eb06e47fd1306567d13b0051c44b15f546374bc6544cb564d44d`，独立逐项重算全部一致。
- Verdict: **APPROVE_WITH_MINOR**；0 BLOCKER、0 MAJOR、1 MINOR（RD02-001）；0已确认运行时功能问题。
- Confidence: 源码恢复high；真实端到端可达性medium。HTTP/原生真机、读屏/大字、双账号和家长内容验收未执行。

### 文件必要性/放置/删除审计

| 文件/范围 | 必要性与结论 |
| --- | --- |
| review_router.py | 必要撤回新GET/import；=HEAD及048，位置正确、无残留 |
| todo-card/index.wxml、index.wxss | 必要恢复旧题目入口/样式；=HEAD |
| knowledge-questions/index.js、json、wxml、wxss | 必要撤回正文请求/状态/接线/样式；=HEAD |
| review-inventory/content.wxml、content.wxss、controller.js | 必要撤回报表新入口；=HEAD |
| submission/review-material.js、wxml、wxss | 必要恢复字段投影/呈现/样式；=HEAD |
| tests/frontend/review-materials.test.js | 必要恢复原协议断言，旧合同测试保留 |
| review_details.py与三个Python专题、reuse-review-details.test.js | 必要撤出；5文件不存在、仓库外归档SHA匹配，无消费者残留 |
| Architecture、Feature001/014、Behavior、UI current-state | 必要当前事实闭环；正确区分原字段/题目、无报表入口、不伪造submission |
| docs/deploy/README.md | 必要；RD02-001见下 |
| catalog-review-details、existing-review-paths、reuse-review-details发布记录 | 必要；取消候选/数据交付/无新发布区分正确 |
| TEST-STRATEGY及两旧ISS/ISS索引 | 必要；历史结果不追认本轮 |
| Spec02、Spec01 rejected、数据库completed Spec、README/STATUS | 必要；批准/取消/归档阶段清楚，最终迁移后须更新引用 |
| 本轮EVD、source-baseline、old-reads、withdrawal、checks和snapshot | 必要；独立重算源码/归档及两日志SHA一致 |
| 两旧实现EVD/评审 | 必要补历史标识，保留旧失败和未验结果 |

上述每项均necessary、correct/acceptable，无questionable/unnecessary/misplaced实现。准确路径分别见snapshot和withdrawal清单；前端为apps/miniprogram下既有文件，后端为apps/api/src/push_kids/knowledge。

### 验收、正确性与测试有效性

| TP/维度 | 独立结论 |
| --- | --- |
| O-01 | PASS：209客户端文件集合/哈希=0.1.23；14恢复文件=HEAD；3读取文件=048；5新文件不存在 |
| O-02 | PASS（服务/数据库范围）：阅读私有核验脚本，明确READ ONLY、原summary分组与题目分页、全部字段和考点集合比较；reviewer未连接生产 |
| O-03 | PASS（证据审核）：两日志SHA一致，npm435/435、定向Python44通过；旧测试覆盖实际路由、答案/分页/scope及无反馈写入，未重新跑全库 |
| O-04 | MINOR：发布README一处当前事实残留 |
| O-05 | PASS：最终无新增运行时差异、无新交付要求，不推进体验/审核/正式 |
| owner/依赖/性能/权限 | 恢复原scope/sequence/有界分页与owner，未引入新抽象或授权边界 |
| 数据/隐私/回退 | 无新写入/Schema；归档索引无密钥或儿童正文；补丁/文件完整可恢复 |
| 前端设计 | 209文件精确匹配，无新增六主题/两视口呈现差异；新DREV及新增原生矩阵N/A，旧真机缺口仍NOT_RUN |

### RD02-001 — MINOR — 当前发布手册残留旧范围

- 位置：docs/deploy/README.md:7，首轮仍说“后续API/UI由获批复用Spec接管，正本地实施验证”，与同页当前Spec02撤回声明相反。
- 影响：维护者可能继续已取消的候选；未发现运行时影响。Owner主会话；源自本轮文档闭环遗漏。
- 处置：主会话按获批Spec02修正为未发布API/UI已撤回、旧接口兼容核验完成；数据库交付及PARTIAL/NOT_RUN保留。关联[ISS](../../docs/quality/issues/ISS-20261207-OLD-PATHS-DOCUMENT-STATE.md)。
- 增量复评：第2轮APPROVE，RD02-001 fixed，可关闭；0个未解决已确认问题。未重审源码或重复435/44测试。

### Reviewer归档结论

Spec02可在闭环后DONE/completed，无需为相同源码重新上传/部署。最终运行范围精确对应已上传0.1.23和048读取源码，内容已有数据库交付；不存在旧包未覆盖的新运行时增量。必须明确本轮零上传、零部署、零数据写入；HTTP/真机NOT_RUN、六缺来源PARTIAL、旧048单未结和实际微信阶段保持。Spec01为CANCELLED，不追认交付。

## 第二轮（增量）

- Decision: **APPROVE**；BLOCKER/MAJOR/MINOR均为0，RD02-001 fixed、关闭条件已满足。
- Target: [snapshot02](no-frontend-20261207/snapshot02.json)，245路径；SHA256 `a9a6ec17488967c54014558611d5c384e2349e1282043e9ae9939182bd49cd08`。Reviewer独立重算全匹配；运行源码/测试相对首轮无变化。
- 审计增量：发布README残留修正、Spec02 DONE/completed及索引/引用、ISS/评审/EVD、两份DREV02 Superseded by指针、历史设计EVD/后端证据引用与版本产物；全部necessary、correct/acceptable，无questionable/unnecessary/misplaced增量。
- 冻结历史核验：去除新增指针后FRONTEND-SPEC和APPROVAL原文SHA均与snapshot05相同，另外161个设计源/导出/辅助文件SHA全部相同；未改写批准内容。原active链接明确登记为冻结历史，有效新指针指向两个实际归档位置。
- 实际检查：245路径哈希、两轮源码/测试比对、冻结设计原文及161文件比对、27文档940本地链接、git diff --check；当前链接无缺失，唯一失效为明确登记的冻结历史引用。
- 生命周期：认可Spec02无新运行时增量、既有精确同源码交付覆盖保留范围；本轮零上传/部署/生产写入。Spec01仍CANCELLED/rejected，未追认交付。
- 剩余风险：HTTP/原生真机/读屏/大字/双账号NOT_RUN，6缺资料和家长内容验收PARTIAL，旧048单未由本轮结单，微信体验/审核/正式阶段未推进。
- Reviewer明确：后续仅转录结论、关闭ISS及更新索引，无新增事实/范围时无需第三轮。此处按该许可收尾，未扩展代码/发布范围。
