---
id: "ISS-20261212-EDUCATION-MISTAKE-INTAKE"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-01 / EDU-05 / EDU-08 / EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-05 REVIEW-02"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "隔离合成SQLite/模拟求解，无真实模型或生产访问"
prevention_control: "PENDING: 授权唯一性、图形准入、证据保留/去重、有界读取及补选"
closure_reason: "PENDING"
---

# Education 错题录入授权、证据与读取

2026-12-13 [第二轮独立核对](../../../specs/evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R2.md)确认原 01、02、06、07 修复，复现 03 缺图自动判错与 05 重复父子题。[06 修复候选](../../../specs/evidence/education-20261212/EDU-05/EVD-05-R2-06.md)补求解与写回两处守卫及真实父子图文摘要，末版定向 16 过。只涵盖已测表达，待独立复评。04 参考依据仍缺失。撤回事务的幸存者修复与并发同键回放另见[并发记录](ISS-20261213-EDUCATION-WITHDRAWAL-SNAPSHOT.md)。

[独立 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-05-IMPLEMENTATION-R1.md) 确认2BLOCKER、5MAJOR：同页重号把一次家长指定扩大为五条保存；不确定图形被当无图并自动判错；共享父题误作作答/正式页来源不全；AI独立结果依据未保存；同事件重复像素/区域产生两卡；合法列表75233B导致413且来源查询10SELECT超8；已排除题无法被家长显式补选。均是新本地实现，未观察真实用户数据误收。

01提供整版封口后的独立作答/父干图白名单，05在求解前与写回前核权威证据，08保持已批补选/依据展示，10接实际执行器和有界页预算。图形存疑须零求解零正式写，重号不唯一待核。AI参考不能借用家长错因、卷面参考或后写不可变题面；需要新增载体时先具体修订。重复事件保持首作答与两个来源，明确另记仍独立。列表按编码字节续页，不调大原预算。

真实Red/Green、所有7ID、同版01→05→08链、MySQL/并发、媒体保留及SQL/字节计划复评后评估关闭；当前自动执行器关闭，真实金标/三轮内容评测/原生/云交付未执行。局部82项通过不是问题关闭证据。
