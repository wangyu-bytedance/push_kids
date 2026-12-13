# EXISTING-LEARNING-SPEC-01-R2 · 归档前首次冻结的边界

Status: DRAFT · 2026-12-12 · R3 · 待独立增核与用户确认

本稿叠加[原案](../archive-learning-01/EXISTING-LEARNING-SPEC-01.md)和其中的 ADR-EXISTING-LEARNING-01、PORT-EXISTING-LEARNING-01。只补 [ARC-R1-01](../../REVIEW-EDU-ARCHIVED-LEARNING-DESIGN-R1.md) 的必要前提、落点与测试。证明签名、锁序、用途、回退、原有归档政策、HTTP、ER 和其它 TP 均不变。批准人、日期及消息待填。

## 首次照片冻结与 §9 前置依赖

04 必须同步修正 `apps/api/src/push_kids/learning/education_intake.py` 的 `submit` 中首次照片 `finalizeLearning` 分支。仅有上传意图、票据、已认领媒体、`uploading` 占位或传输完成都不能证明已冻结。Child 无 archived_at，事后无法用日期重建先后关系。启用原案前应确认在途旧批次的首次冻结依据，若旧写端曾绕过此条件且无可靠依据，则不得签发归档例外。

1. 既有成员与删除冻结、原批次归属及发起人校验先行。保留同键同内容原收据重放，重放前仍核当前可读范围，不重新拍快照、冻结或入队。异内容键冲突。禁止把 active 检查上移到所有命令或重放之前。
2. 只在非重放的照片首次 finalize 分支，**在调用 snapshots 之前**，在同一原事务、已持有的家庭和孩子行锁内复用 `authorize(db, actor, write=True, existing_learning=False)` 的精确家庭/孩子、active 且非 deleting 条件。使用当前数据库值，禁止 ORM 缓存代替锁读。失败走原不可用或未找到分支，回滚本次幂等占位，不调用 snapshots、_freeze、enqueue 或签发证明。保持原意图、版本、素材和上传态检查。新键不能重新首次冻结已冻结批次。
3. 首次冻结、入队和收据同事务提交后才可视为既有工作。归档操作遵循同一孩子锁。原已冻结、未增加材料的普通学习重试、旧草稿编辑和确认仍走原案核验。删除冻结、撤权、失效输入、媒体变化或版本变化始终优先。未核实原活租约的 stage_content 仍关闭。原 §4 时序在 Locked 之前补此准入分支，不改变后续 Issued → Consumed。

## ARC-02 / ARC-04 增量

04 在 `tests/integration/test_education_confirmation.py`、10 在 `tests/integration/test_education_end_to_end.py` 用 SQLite 与隔离 MySQL 5.7 双连接按相同锁序复现下列顺序，沿用原案的归档回归。

- 归档先提交。先有上传占位及真实合成认领，再首次 finalize。断言快照回调、冻结、作业、证明、成功收据、正式发生与排期均为零新增。重试同键不得误重放成功。
- 首次冻结先提交。归档后同键回原收据，既有可重试片和旧草稿可收尾。不同键、换图和新增材料无二次冻结或重复作业。归档后新创建仍拒。
- 在快照后、入队后分别注入回滚，等待归档成功后重试不能继承失败事务。删除冻结、权限撤销与同户另一孩子均拒。无归档争用时现有正常首次冻结及无图 start 不受影响。

## 证据

HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。原清单 `b1088966…` 两项未修改。`shasum -a 256 -c` 核原件 2/2、新[基线](baseline-archive-r2.sha256) 21/21，exit 0。复读 `sed -n '155,219p;249,323p' apps/api/src/push_kids/learning/education_intake.py` 与 `sed -n '161,181p' apps/api/src/push_kids/learning/education_service.py`，exit 0。原 16 项为历史基线，并行变更以新基线为准，实施前重绑。未改生产代码，新增测试、并发实测、实现 Review 与交付均 NOT_RUN。
