---
id: "ISS-20261212-EDUCATION-MATERIAL-COMPLETENESS"
type: issue
created: "2026-12-12"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-01 / EDU-04 / EDU-05 / EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-01 implementation-03c"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "隔离合成SQLite/定位器，无生产访问"
prevention_control: "PENDING: 整批完成资格、父题投影、明确空白与真实重排回归"
closure_reason: "PENDING"
---

# Education 材料完整性与正式写入资格

[独立 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R1.md) 确认一个BLOCKER、三个MAJOR。预算耗尽且存在未知未扫描工作，finish只写issue而无continuation，01授权仍auto，04实际服务在合成事务中创建1条正式学习和1条复习；另有父题来源键与页集合不一致丢题、明确空白批注被拒、成功片+未知失败片无法经正常retryPending重排。无线上影响证据。

根因是01/04对完整性、01/05对来源/空白各自解释；单域构造夹具和预留拒绝测试未覆盖真实消费者副作用。01持有有据定位封口、全阶段状态、原账本计量/失败；04每片正式自动写同事务再次核完整资格；05使用独立作答和明确空白证据；10装配同一完整路径。超时不伪装容量拆分，已有成功/保存工作不重做，预算不足不靠重试清账。

按已批行为修复，保留旧快照和真实Red。整批成功正例与各硬上限/失败零正式写、父题白名单、空白/未知矩阵、实际入队领取恢复、取消/并发/旧媒体保留须同版复评。新增协议/ER另回具体批准。当前主执行器关闭，Spec仍active，未云交付，issue不因实现者自验关闭。

补充[04独立R1](../../../specs/evidence/education-20261212/REVIEW-EDU-04-IMPLEMENTATION-R1.md) EDU04-R1-01：两个已落目标仅发布一个，仍产生正式学习与复习。03完整清单可拒已落库漏传，但不能证明未落尾片或同题第二目标。01/10终态证明只允许同一活租约保有独立完整生成终结原件和预期计划，逐片真实结果/清单一致后一次封口；重启丢原件、普通题无结果、仅数据库前缀均不得推断完整。跨重启未完成计划恢复尚无已批承载，执行器保持关闭并单列缺口，不以终态摘要冒充可恢复计划。04每自动片复核原全序；原合法手动子集不被此自动完整性规则替代。

[01独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R2.md) 对 implementation06 的24/24同版复评：原父题/明确空白及原自动写入BLOCKER已修；40通过、1隔离MySQL条件跳过。整体仍REQUEST_CHANGES、2MAJOR：EDU01-R1-04在首次零题全失败、proposal_revision=0的重领成功后清issue，未登记新片可预留；新EDU01-R2-01在较早provider_timeout与较晚needs_split/budget_exhausted混合时丢续点，而重试又按全部硬限拒绝。两组真实SQLite服务反例，无外呼/付费。现有成功片、费用均保留，不能将本轮原BLOCKER修复误记整体关闭。01按既有范围绑定原失败片重领集合，并统一整批失败终结/恢复判断；10合并当前事实，最后默认R3须固定修复及真实消费者。跨重启原件恢复仍独立未批准，不借此放开执行器。

[01独立R3](../../../specs/evidence/education-20261212/REVIEW-EDU-01-IMPLEMENTATION-R3.md)已APPROVE限定implementation07本地修复：24实施+24依赖三次48/48，54通过1排除，另6种故障全排列与0/1/2失败片三类真实重领探针。01原全部finding fixed，原范围/指纹在恢复前中后不能扩、成功不多扣费；全部硬限稳定优先且续点绑定真实末来源。总ISS仍open：相邻域、真实任务领取/生成器、跨重启原件恢复、双库/规模/真实66图与云交付未闭合。本地01通过不自动关闭其他owner或启用执行器，不将Spec改DONE；默认三轮已用尽，无自动第四轮。
