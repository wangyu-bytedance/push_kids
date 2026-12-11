# 126项目录今日启动 — Independent Review

- Reviewer: 新上下文`reviewer`，只读，Sol6.1/high角色。
- Spec: `SPEC-20261207-REVIEW-START-TODAY-01`，用户已批准。
- Base: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`。
- Policy: `REVIEW-20261028-01`；R2，默认三轮上限。

## Round 1 — REQUEST_CHANGES

固定目标：[snapshot01](review-start-today-20261207/snapshot01.json)，7/7哈希匹配。Reviewer读取全部新增源码/测试、Spec/EVD、必要Feature及日期/队列/物化/审计调用链；执行diff检查及无数据库跨日探针，没有触生产或重跑写入型测试。

| Finding | 级别/来源 | 证据与影响 | 处置 |
| --- | --- | --- | --- |
| RCST-001 | MAJOR，introduced | 新fixture沿真实utcnow/local_date，2026-12-08后固定维护日guard导致标准集成测试失败；只patch单模块不足以固定整链 | 待统一时间源固定和未来宿主时间回放 |
| RCST-002 | MAJOR，introduced | 缺新apply兄弟/他家庭逐字段保护、重封有效摘要后非法scope/ID/数量/蓝图日期拒绝，以及CLI check_protected实际回滚测试；旧reset测试不能抵扣 | 待本次真实入口补齐并复验 |

0 BLOCKER/2 MAJOR；生产dry-run/apply暂不放行。没有证据表明生产存在跨家庭写入缺陷，问题为必需验证缺口。

逐文件：planning服务、CLI、SQLite/MySQL测试、Spec、EVD和Spec索引均necessary/correct；无额外可安全删除项。服务日期/预算、caller-owned事务、Family→Child→Review锁序及current-read、幂等/安全恢复和隐私设计合理。现有当前事实文档仍写12月8日，与尚未apply事实一致；原生微信和生产验收PENDING。

## Round 2

APPROVE，0个新增确认问题；RCST-001/002均fixed。固定目标[snapshot02](review-start-today-20261207/snapshot02.json)，11/11哈希匹配，服务/CLI与首轮同字节。Reviewer只读核对增量、必要调用链、哈希和diff检查，未触生产或重跑写入型测试。

统一platform.time时间源覆盖导入函数/ORM默认，2035宿主模拟后完整确认→改期→真实今日计划成立。新apply测试逐字段保护兄弟与他家庭，5类重封非法输入确实进入领域guard；CLI三例使用真实apply，写前/写后保护漂移回滚，提交后失败保留126审计并报verification_pending。证据为SQLite20 PASS/24.05s、CLI3 PASS/4.34s、真实隔离MySQL5.7.44三PASS/36.37s/no skip。增量文件全部necessary/correct，无冗余误改或可安全删除项。

允许按获批顺序进行生产dry-run，通过及实时漂移校验后限定apply。本轮仅实现评审放行，不把生产、原生微信或内容验收PENDING写成已通过；后续操作结果另见EVD与维护交付记录。
