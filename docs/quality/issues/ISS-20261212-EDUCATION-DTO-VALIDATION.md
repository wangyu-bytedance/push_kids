---
id: "ISS-20261212-EDUCATION-DTO-VALIDATION"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-00 / EDU-02 / EDU-05 / EDU-06 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2 + EDU-00 implementation-03 snapshot"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "本地隔离合成输入；无生产访问"
prevention_control: "PENDING: 数学纯文本、UTC边界、观察投影及控制符正反回归"
closure_reason: "PENDING"
---

# Education DTO 语义和边界校验

独立 R3 [R1](../../../specs/evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R1.md) 确认两项 MAJOR、两项 MINOR：数学比较式误判为标签；极端偏移日期在 UTC 转换溢出；非 saved 错题详情可携正式 ID 而摘要拒绝；C1 控制符漏拦。均为新增路径本地实现问题，未声称线上发生。

根因是结构验证与内容/时间语义未对齐，以及详情和摘要校验漂移。已有 108 项覆盖主要形状和容量，没有覆盖这四类正反对照。00 负责公共 DTO，02 对齐内容入口，05/06 核消费路径，10 维护集成事实和 issue 索引。

主会话已向 owner 派发修复，属于既有已批行为，不新增协议形状或产品政策。[独立 R2](../../../specs/evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R2.md) 已完成，I02/I03/I04 在局部 DTO/消费边界 fixed，I01 仍 MAJOR unresolved：ASCII >= 中文连接、多字母线段、中间等式误拒，以及引号属性含比较符的标签漏识别。未发现富文本执行，不夸大为生产攻击。原反例已修不能证明共同分类前提正确，00须先按开发协议反证共享前提，再固定最终消费版本进入第三轮。生产组合错误信封、实际持久化、真实素材和全链尚未验证；issue 保持 open，不因自验、派发或旧测试通过关闭。

[第三轮](../../../specs/evidence/education-20261212/REVIEW-EDU-00-IMPLEMENTATION-R3.md) 已结束，原例修好但无空格英语and比较式仍在四边界拒绝，I01未解。默认三轮后主会话明确重审前提与额外一次≤120组×4边界预算。[限定补充核对](../../../specs/evidence/education-20261212/REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md)已执行，72项快照、13消费依赖前后稳定，119/120组符合，但1<x and x=2，y>0紧凑拒/空格过，原102全过仍不能证明新前提。额外预算耗尽，停止继续正则补丁和自动复评。00改为准备纯文本承载与执行解释分离的具名设计；若改变拒标签政策须具体批准。I02–04继续局部fixed，issue仍open，无生产执行证据。
