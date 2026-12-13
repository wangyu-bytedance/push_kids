---
id: "ISS-20261213-EDUCATION-SCHEMA-AND-SNAPSHOT"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-10 REVIEW-05c and EDU-01 implementation-07"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "隔离 SQLite 0037 启动、真实旧作业领取、登记和 WAL 并发 HTTP"
prevention_control: "PENDING: 版本化库建表前检查、类型和唯一约束、读取事务"
closure_reason: "PENDING"
---

# Education 结构残缺与批次视图不一致

[独立评审](../../../specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R1.md)复现了启动顺序破坏隔离、登记表结构漂移和批次版本混读。旧作业依赖新版输入行做排除，补一张空表无法恢复该事实。仅检查列名和空值属性也不能保证登记版本仍可更新。SQLite Session 在首次读取时可能尚未启动驱动读事务。

[第二轮评审](../../../specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R2.md)确认原四项已修。新发现健康复检临时降级可能造成旧处理器误领任务、删除受保护媒体，兼容列默认值漂移会导致旧端写入后仍收到冲突。隔离测试使用模拟删除，无生产事故证据。补查首次启动、检查中、失败、恢复后的新旧会话、合法 0035、0037、默认值漂移及旧端重放。[本地双库修正验证](../../../specs/evidence/education-20261212/EDU-10/EVD-10-BACKEND-R2-07.md)和[独立第三轮](../../../specs/evidence/education-20261212/REVIEW-EDU-10-BACKEND-R3.md)已确认修复。[07d 扩面](../../../specs/evidence/education-20261212/PRIMARY-SQLITE-03.md)补测旧版本戳和本地启动。保留跨版本回归跟踪，未将早先的 MySQL 结果外推到后续版本。
