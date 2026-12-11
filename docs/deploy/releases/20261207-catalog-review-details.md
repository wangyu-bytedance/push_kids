# 2026-12-07 逐条复习明细数据库交付

用户在本聊天明确“好的 把内容补充到数据库”，批准[CATALOG-DETAILS-SPEC-01 / ARCH-01](../../../specs/completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)与DREV01，并要求数据库先行。风险R2，采用knowledge内容owner服务、题单owner保护callback和维护CLI，无Schema、运行时API或客户端改动。源码基线HEAD为`566d3d257f569aa715f6a985faddc3c9bfe43cc7`；未打包其他工作区增量。

首轮独立评审拦截稿03的内容问题，未写生产；修复稿04固定snapshot03第二轮APPROVE，0未解决问题。仅对该封套执行完整事务干跑回滚、正式apply、新session verify、幂等复跑及独立原始SQL只读复读。2026-12-07 19:08上海时间已全部复验通过。[实施与测试证据](../../../specs/evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md) · [独立评审](../../../specs/evidence/REVIEW-20261207-CATALOG-DETAILS.md)

| 范围 | 实际交付/验证 |
| --- | --- |
| 现存材料 | 124（语文52、数学18、英语54）；不存在的A01/B50未恢复 |
| 正文与练习 | 354考点/648题；每点非空规则、例子和对应练习；旧303考点/588题ID全保留，新增51考点/60题 |
| 材料状态 | 118ready、6needs_confirmation、0failed；六项指定原资料缺口正文明确标注 |
| 干跑 | dry_run_rolled_back、writes_committed=0 |
| 正式提交 | applied、database_committed=true，提交后verification=verified |
| 独立验证/幂等 | 新session verified；重复apply=already_applied；独立SQL显式只读事务exact_after_state=true |
| 保护 | 原rules、学习事实/关联、复习日期/进度、计划/反馈、批次外材料/题目/回执和其他家庭业务保护摘要一致；不创建正式学习或反馈 |

保护复用既有有界audit合同：全局单调coverage扫描游标属于运行时元数据，不比较其值；目标Child的deleting、review_inventory_revision、review_queue_resumed_on不在该既有通用摘要内。内容服务持锁核对档案未删除、精确身份/版本/租约；不写上述Child字段或coverage游标。此处不把摘要排除字段宣称为逐字段复读通过。独立材料/题目全后像复读不做字段排除。

实际04内容来源摘要`992d79ec5365afa3d7f2ede68c7700ee797b062c3474360f119f8ad0087f885b`；封套摘要`cfef264e30c115e96932f9829d395c419f0adeefb15863ed31e2ae6d29ab58c8`；内部content/receipt摘要`a42f65b5f003c1a14ab511ff8b05ab4a96c5f3f8bc1371efc7fece4282962e19`。私有完整前/后像、内容、回执和只读复读脚本留本聊天visualizations目录，文件0600；仓库不复制儿童正文或凭据。原清旧回执`2d2e99653af21a872a1dd1e806dae73d4a5cd6e03adbddb97284baa55e1ba75f`保持。

六项资料缺口为钟表精确范围、火柴原图、《墨梅》原版异文、数字诗原版末句、《老师，我爱您》正文、《I am a pupil》原篇；正文提供已核实要点、基础参考或自足变式，不能视为原资料完整恢复或孩子掌握。家长内容验收PARTIAL/待核。

数据库维护切片已交付并归档DONE。后续Spec01的两新GET/UI曾本地实施，用户随后批准保留旧前端/旧接口，未发布增量已撤出、Spec01取消；见[Spec02](../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)。数据库内容不改，本次没有部署/上传。旧微信采样和各版本原生证据仍按历史范围记录，不能代替当前真机验收。

回退未在生产执行。仓库外前像与owner有条件rollback保留，仅在本批后像、身份、版本及已选题保护仍匹配时允许还原；家长后续编辑须拒绝覆盖，不回退学习日期或进度。

Feature001/014、Behavior、Architecture、UI、测试策略、Spec、ISS、部署手册和索引已同步；旧126及材料状态明确为历史，原批准设计和96份PNG保持不变。本地代码与当前文档事实核对无冲突，完整UI/API工作和指定资料缺口继续真实保留。
