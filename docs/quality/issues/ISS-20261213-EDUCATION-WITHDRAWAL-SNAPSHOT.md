---
id: "ISS-20261213-EDUCATION-WITHDRAWAL-SNAPSHOT"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-05 / EDU-10 / EDU-08 / EDU-00
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + MISTAKE-QUESTION-MODE-01 draft 27978622"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-QUESTION-MODE-DESIGN-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "MySQL 5.7.44 七个隔离迁移库双请求重放，另有控制器合成冲突重试"
prevention_control: "PENDING: 题锁内当前读幸存者、登记和响应片，前端绑定实际作答"
closure_reason: "PENDING"
---

# 撤回与另一位家长追加作答相遇时的快照风险

2026-12-13 [修复后实测](../../../specs/evidence/education-20261212/EDU-05/EVD-05-QM-05.md)在题锁内排除当前作答、按时间与 ID 锁读幸存者。新旧两个入口的四个追加场景均保留唯一新作答，题版本为 3，最新作答与手填收据相符。独立学习和复习未变。并发同键三例仍为 200/404，整组退出 1，暂不关闭。

[题级模式评审](../../../specs/evidence/education-20261212/REVIEW-EDU-QUESTION-MODE-DESIGN-R1.md)发现，当前锁读题后再普通读剩余作答，可能读到早期快照。05 用[双连接探针](../../../specs/evidence/education-20261212/EDU-05/qm_rr_05.py)在隔离 MySQL 5.7.44 重现。旧版和教育版各测早日期、同秒两种时序，手填 201、撤回 200 后题和新增作答均消失，手填收据仍在。并发同键的两种同摘要与一种异摘要场景均返回 200/404。串行重放、409 冲突与撤权 403 正常。独立学习和复习前后像未变。临时实例已移除，未确认线上损失。前端另有合成重应用错绑新作答请求。

05 与 10 应在一次性本地 MySQL 5.7 隔离库验证追加、撤回与收据重放。覆盖用户绑定产生旧快照、相同和不同家长、同秒或较早日期追加、最后一条和仍有余项、同键同内容和冲突、删除冻结与撤权。08 重应用前必须核对原作答。应核真实幸存项、题版、最新作答、计数、库存、收据与独立学习。设计批准、实现验证和交付分开记录。
