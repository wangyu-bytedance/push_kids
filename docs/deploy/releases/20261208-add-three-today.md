# 当前日另加三条复习 — 数据交付

- Spec: ADD-THREE-TODAY-SPEC-02 / ARCH02，用户明确批准；DONE/completed。
- Base: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`，本地未提交代码按snapshot02完整哈希固定，不声称Git提交/推送。
- 类型：限定家庭/孩子/三条的生产维护；Schema0031保持，无DDL/迁移、API、前端、运行配置、后端部署/切流或小程序上传。原平台阶段不推进。
- 备份：沿用聊天已有“不用备份了 已经备份过了”指令；真实备份详情/隔离恢复NOT_RUN，私有0600精确前像保留。
- 审查：独立R2首轮2MAJOR，真实日期和MySQL竞争Red后修复，第二轮APPROVE/0未解决。
- 检查：最终全量1492PASS/146条件SKIP，隔离MySQL5.7.44的15PASS；全库Ruff/format1312、mypy204、DAG204/5通过；未修改前端，本次npm/原生新增验收N/A，旧435不作当前新检查。
- 生产：Schema/触发器、重新prepare、完整dry-run回滚；apply返回applied/verified/database_committed=true，projection_drift0。相同封套重跑already_applied，无重复新增；新连接verify及跨owner保护一致。
- 独立READ ONLY：原daily_review_selection返回6项/30分钟、3complete/3pending、待复习15分钟；目标集合精确相同；原summaries及knowledge_questions读到3张非空卡/14道完整题目，writes0。HTTP/原生/真机及家长reviewNOT_RUN，不当成通过。
- 回退：同planning owner及私有封套/必需保护回调，保留原项并用单调版本恢复目标日期；有后续家长反馈/预约/题目选择则拒绝自动回退，不能直接删除真实数据。生产未实际rollback，隔离验证通过。
- 旧Spec01限定12月7日，过期零提交，CANCELLED/rejected；不是本次补交旧日期。
- 余项：旧全量两个404根因诊断PARTIAL、原FAIL保留；当前整轮通过不称历史定根因。实际客户端查看和内容review由家长进行。

[Spec](../../../specs/completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md) · [EVD](../../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md) · [独立评审](../../../specs/evidence/REVIEW-20261208-ADD-THREE-TODAY.md)
