---
id: "ISS-20261212-EDUCATION-BACKFILL-RECOVERY"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-06 / EDU-04 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2 + EDU-06 review-local-04"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R1.md"
regression_case: "PENDING: EDU06-R1-01/02/03/05"
closure_evidence: "PENDING"
observation_evidence: "隔离SQLite/合成故障注入，无生产访问"
prevention_control: "PENDING: 当前视图恢复、撤回再决定、冻结范围重算和取消版本回归"
closure_reason: "PENDING"
---

# Education 补录恢复和冻结范围完整性

[独立 R3 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R1.md) 确认本域三项 MAJOR、一项 MINOR：成功补录后的最新候选无法读；撤回同书进度后永久锁死；库内冻结项整体替换未重算已签范围；取消回执版本与存储不一致。目录比较式依赖另沿 EDU03-R2-02 / EDU00-I01 追踪。

主要逃逸原因是仅验证过期拒绝，未验证当前视图恢复；签名测试只改请求字段，未测冻结明细和范围摘要一致。明细替换是合成完整性故障注入，未发现客户端改表入口，不夸称远程攻击。没有实际历史丢失、跨户数据泄漏或真实清理证据。

06 修复，04 核正式事务、取消后原收据及部分成功，10 提供既有登记用途内受限原范围读取并验证宿主时钟和批级汇总。旧令牌不复活、已保存发生保留、不自动恢复家长确认。新增数据/权限若现行存储无法支持另回具体修订。

[独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-06-IMPLEMENTATION-R2.md)已完成：本域R1-01/02/03/05 fixed；27项和重叠7项通过，额外原签发登记移植及投影后异常零写/时钟回滚探针通过。本域42/42及6/6稳定，但跨域多处漂移；共享R1-04/00I01仍MAJOR、整体REQUEST_CHANGES。保持open，余第三轮只核未来获批共享修复和最终宿主/登记版本。全覆盖写入者、同输入同书聚全、MySQL双家长与2000行投影容量、客户端历史partial不可继续提示、真实全册与云交付尚未闭环，不把局部fixed写成全链通过。
