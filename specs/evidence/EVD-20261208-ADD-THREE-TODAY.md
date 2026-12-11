# ADD-THREE-TODAY-SPEC-02 — 当前日追加三条

- Approval: 用户在本聊天明确“批准 Spec02 / Architecture02，另加这三条”，先记录批准再改生产代码。闭合日期2026-12-08，语数英各1条，原3complete/15分钟保持，总计30/30分钟。
- Scope: 沿用前一维护owner，仅改固定修订/日期及3complete/15分钟初始合同；前端/API/Schema/运行配置不变，不部署新后端或上传小程序。
- 当前：最终测试及独立R2第二轮APPROVE后已生产apply，独立新连接verified、同封套already_applied及READ ONLY原服务复读均通过。原3complete保持，新增3pending，总6项/30分钟；3张要点卡/14道完整题目可读。Spec02开发DONE/completed，HTTP/原生/真机/家长内容review仍NOT_RUN。

## 封套与生产干跑

已重新核验当前生产计划，原三条均complete；新候选ready、未曾提供/复习、无预约或计划占用。私有候选哈希及日期绑定见获批Spec02，不复用过期Spec01封套。CLI生产Schema/触发器检查后prepare成功、writes0；新封套digest `1d7646947c647629fed62cbe4ea144e3633758de3445042359e2bd3911fcdbac`。完整dry-run输出dry_run_rolled_back、added_count3、total_minutes30、projection_drift0、writes_committed0。私有回执在聊天仓库外0600目录；凭据、孩子身份与完整内容不入库。

## 当前版本验证

| 项目 | 实际状态 |
| --- | --- |
| Red | red.log：更新为12月8日/原三条完成的新场景后，旧合同catalog_today_source拒绝，1FAIL；之后才改生产合同 |
| 定向SQLite/CLI/相邻/材料 | targeted.log75PASS；targeted-current.log74PASS/1FAIL（固定日期故障注入可能同值），修成原值+1天后targeted-final.log75PASS/43.34s。首轮评审修复后review-green.log76PASS/35.09s，最后日期顺序加强和缺guard断言由最终全量覆盖；reviewer最终SQLite/CLI43PASS/7.04s |
| 隔离MySQL5.7 | mysql-checks.log12PASS/1FAIL为测试无序scalar误认ordinal0；改原三条全字段比较后mysql-current13PASS。新增竞争Red/Green后，最终冻结代码mysql-reviewed.log15PASS/43.48s、exit0，独立新库迁移/current/check通过并清理 |
| 默认全量Python | 审前python-default1491PASS/144SKIP；最终python-final.log1492PASS/146条件SKIP/254.51s、exit0。此前Spec01全量2FAIL及孤立2PASS保持历史，旧404诊断PARTIAL/根因未确证，见historical-404-diagnosis.md；不以重跑覆盖旧失败 |
| 静态 | 最终全库Ruff/format1312文件、mypy204、DAG204/5 PASS，见各final日志 |
| 独立评审 | 首轮REQUEST_CHANGES两MAJOR，经真实Red/Green修复，第二轮APPROVE、0未解决，snapshot02代码逐SHA保持至生产执行 |
| 原生/真机 | 本操作NOT_RUN；无客户端diff，新DREV/六主题/视口导出N/A |

## 恢复与文档

首轮审查后证据：review-date-red.log真实FAIL/DID NOT RAISE；mysql-race-red.log在真实MySQL题单owner持锁创建picks、CLI等锁的apply/rollback两场景均FAIL，已发生隔离库提交并破坏原状态，CLI报verification_pending，不只是静态猜测。修复为CLI移除锁前审计、apply/rollback必需锁后protect，写后保护保持；持锁保护结束后、任何写前再次查DAY。mysql-final.log15PASS后最后两行日期顺序加强，mysql-reviewed.log最终冻结代码15PASS/43.48s。上述故障回归只在本地隔离新库运行并销毁，真实生产在全部检查/独立复评通过后才按下节提交。详见REVIEW-20261208-ADD-THREE-TODAY和ISS-20261208-TODAY-APPEND-LOCK-GUARDS。

按本聊天既有用户“不用备份了 已经备份过了”继续沿用已有备份，不新增Schema/迁移或再索取备份确认；原备份详情/实际隔离恢复NOT_RUN，私有精确前像及受限回退保留。来源见此前EVD-20261207-THREE-SUBJECT-CATALOG-APPLY及清旧重建批准记录，不把该指令当作恢复已验证。

若家长新增反馈/预约/题目选择或计划变化，零写拒绝，不能自动重置或撤销。提交后独立新连接verify失败只能报verification_pending，不能声称已回滚；同封套幂等与全库保护复验必须独立记录。保持原反馈/picks及其他家庭，回退须同owner及保护合同。

Feature001/014、Behavior、Architecture、UI、测试/发布索引已合并真实数据交付，不改此前124材料/354考点/648题事实。Spec02按对应云端数据交付DONE/completed；旧Spec01过期零提交、由获批Spec02替代，CANCELLED/rejected。质量缺项独立保留，未追认真机、历史404根因或备份恢复通过。

## 生产交付及独立复读

私有apply-result.json：applied、added_count3、total_minutes30、projection_drift0，database_committed=true；同一命令提交后新连接verification=verified。idempotency-result.json：already_applied、再次verified，三审计/三新增项不重复。

独立verify_delivery.py使用新连接显式SET TRANSACTION READ ONLY，先owner verify及全库保护，再调用原PlanningService.daily_review_selection、review_queries.summaries、knowledge_questions。结果PASS/writes0/read_only=true；planned6/completed3/pending3，planned_minutes30/pending_minutes15，目标集合精确一致，summary_cards3/readable_questions14，题干/答案/解析完整、分页无重复且有界。原complete及反馈、旧picks、其他家庭/非目标保护摘要一致；代码/Schema/API/运行设置/客户端没有新发布。HTTP/原生/真机NOT_RUN，该SQL服务核验不冒充传输或屏幕验收。

回执及验证脚本留本聊天仓库外0600目录；仓库仅存安全统计及哈希，Schema0031保持。生产没有实际rollback，受限逆操作仅隔离验证；有家长新操作则拒绝自动回退。[已完成Spec](../completed/OPS-20261208-ADD-THREE-REVIEWS-TODAY.md) · [发布记录](../../docs/deploy/releases/20261208-add-three-today.md)。

文档收尾第三轮APPROVE/0未解决，TDAY003文档范围精确化已修复；6个代码哈希与第二轮一致，45路径和安全回执核对通过。主会话74个任务新增/修改链接无缺失，reviewer所核874个本地Markdown链接存在、旧active引用0；确认代码/当前正文无本次范围冲突。只转录签核/ISS与最终哈希清单，不新增事实或运行变化。
