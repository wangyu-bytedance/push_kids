# 2026-12-07 — 126项复习从今天开始

用户“修改一下不要今天为空，从今天开始”明确批准[Spec01](../../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md)及Architecture01。R2固定完整快照独立复评APPROVE后，生产dry-run完整回滚，再于16:21上海时间提交改期并独立复验。

- 实际交付：一次性planning维护代码及生产数据调整；126份首次日期整体提前1天，12月7日至2027年1月23日，42个首检日各3项。30分钟预算及后续真实反馈政策不变。
- 事务与保护：Family→Child→Review持锁current-read，原学习事实摘要及71表保护摘要匹配，队列projection_drift=0；保留原清理回执，新增126独立改期审计。未删除学习事实、素材、媒体或反馈。私有0600前像可定位；已有真实家长操作时拒绝自动回退。
- 生产验证：prepare写0、dry-run写后完整rollback、apply及独立verify PASS。真实微信dashboard/题单/明日预览200；今日3项/15分钟、题单succeeded/3题，真实页面load后controller同为3项/15分钟，390×844节点几何已保存。明日预览6项包含今天尚未反馈的3项，未假定完成。
- 重复apply：already_applied，126新日期仍精确一致，独立verify零漂移，无重复移日或进度重置。
- 代码版本：基线`566d3d257f569aa715f6a985faddc3c9bfe43cc7`，本次服务/CLI字节绑定[snapshot02](../../../specs/evidence/review-start-today-20261207/snapshot02.json)，最终文档快照另见EVD。源码未打包成新runtime，048/100%和Schema`20261206_0031`保持；未上传小程序或改变体验/审核/正式发布阶段。
- 自动检查：SQLite20、CLI3、真实隔离MySQL5.7.44三项及相关回归55项PASS，无skip；定向Ruff/format、模块mypy、CLI限定入口mypy及架构201模块PASS。全局联合mypy发现的旧reset helper nullable缺陷单列EVD，未修复或冒称通过。
- 验收边界：App.screenshot未实现，CUA旧probe窗口不作本次目标证据且后续不可用，目标截图NOT_RUN；真机NOT_RUN，完整126项题库/缺图内容PARTIAL。今日三题返回成功不等于全部内容通过家长验收。

恢复不调用原清理重建CLI、不改旧历史回执。限定restore只允许无新反馈/预约/活动计划及版本匹配，保留正逆审计；真实页面已固定非空今日计划后自动恢复会拒绝，需另行精确调整，不能用旧快照覆盖新事实。

Spec开发DONE并归档completed。相关Feature/Behavior/Architecture/UI数据说明、测试策略和索引已同步；代码与当前正文核对无冲突。[EVD](../../../specs/evidence/EVD-20261207-REVIEW-START-TODAY.md) · [Review](../../../specs/evidence/REVIEW-20261207-REVIEW-START-TODAY.md) · [脱敏生产回执](../../../specs/evidence/review-start-today-20261207/production-verified.json)
