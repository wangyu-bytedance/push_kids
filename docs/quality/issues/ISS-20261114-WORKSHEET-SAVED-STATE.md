---
id: ISS-20261114-WORKSHEET-SAVED-STATE
type: issue
created: "2026-11-14"
updated: "2026-11-14"
status: resolved
source: ai-review
owner: review_worksheets maintainer
severity: MAJOR
disposition: confirmed
observed_revision: "FEAT-014-SPEC-01 / round 1 and 2 manifests and byte-budget boundary fixture"
source_evidence: "specs/evidence/review-worksheet-20261114/REVIEW-ROUND-1.md"
regression_case: "docs/quality/regressions/REG-20261114-DAILY-REVIEW-WORKSHEET.md"
closure_evidence: "specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md"
observation_evidence: "N/A: reproduced on isolated SQLite/MySQL before delivery"
prevention_control: "tests/integration/test_review_worksheets.py"
closure_reason: "Locally resolved; repeat migration and operational monitoring before release"
---

# 题单持久化、并发和响应边界

R1-02、07：停用科目后部分成功，重新启用不能让空占位行伪装成有效题，也不能在没有当前可用出处时继续声称已引用。成功持久化时移除未生成的无效占位，摘要由当前题目重算来源状态；继续暴露真实持久化不变量异常。

R1-05、09：550 ms 外部写锁卡住 ASGI 心跳；MySQL 在取家庭锁之前由认证建立历史快照。移动任务数据库阶段到线程，结束时等待已开始的事务；写阶段在取家庭和档案锁后使用计划/项目当前读。用真实 MySQL 间隔两个事务、实际 actor 和 SQLite 心跳回归。R1-10 补安全结果、预算、计数和失败码日志，不打印任何身份、正文、原始载荷或引用 URL。

[第二轮](../../../specs/evidence/review-worksheet-20261114/REVIEW-ROUND-2.md)补充三类可重复的失败：R2-01 一般数据库连接健康时，单独题单读取持续异常，就绪信号却不撤回。等待实际查询结果更新 worker 健康状态；写回数据库故障也上报到循环。R2-02 关闭功能的内存 SQLite 仍运行题单循环，共用物理连接时影响另一个请求的未提交档案事务；仅跳过关闭功能的内存库循环。R2-03 角色降为 viewer 或移除发生在认证之后、家庭锁之前时，旧 editor 请求可首次预约或重试；两条写接口在同一家庭锁下确认有效绑定和当前写角色。回归分别保留临时文件运行、共享连接重放及真实 MySQL 5.7 认证竞态。

[第三轮](../../../specs/evidence/review-worksheet-20261114/REVIEW-ROUND-3.md)在确认 MySQL 修复后重新打开 R2-03：文件 SQLite 的 `FOR UPDATE` 无锁效力，能在身份检查与题单提交之间落下成员变更。题单侧将认证读结束，并在真实 SQLite 写事务中重查绑定和角色。SQLite 八个真实 HTTP 路径分别确认撤权先提交无需补偿，已获写锁的授权写入先完成，后续动作被拒；此前 MySQL 实测继续保留。

补充 `BUDGET-01`：近 19 KiB 的六道题样例，加上需逐字符六字节转义的历史学科与知识点名称，HTTP 曾达 25,474 B。只在题单读取显示中去除 C0/C1 控制符并守 40/120 字符上限，保留六题、源和正式资料。对照四字节正常标签、实际响应字节和精确 Red/Green，见[综合证据](../../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。
