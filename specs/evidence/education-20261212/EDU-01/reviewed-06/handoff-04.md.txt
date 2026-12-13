# EDU-01 独立审查 R1 后的增量交接

本页接续 [03 交接](handoff-03.md)，以下更正适用于本次实现。公共 DTO、路由、表及注册归属不变。此版只在本地合成材料上验证。尚需独立复评和 10 的宿主联调。不要用旧 03 快照替代此版。

## 题键、来源、批注

- 题键 source_ids 由自有证据加直接父题的 stem / diagram 构成，两者合计最多 20 项。题键不改变来源归属。遇超限显式拆分，不能裁掉父题页。家长指定范围仍由 05 结合全版单元和授权选择消歧。未观察的角色保持未知。仅可信宿主确认的 confirmed_blank_roles 生成 not_present，允许无框，若有框则同角色所有来源必须是本题无引文图框。不能把模型省略字段当作确认。
- 03、05 通过 service.get_context(db, scope, batch_id, revision, question_ids, lock=True) 受限读取最多 20 题，返回 input_id、decision_revision、loaded、shared。loaded 仅含所求逻辑题及物理行。shared 按子题逻辑键返回父干和图示，保留原 question_id、source_id、media_id、page_ordinal、region、transform_version。父题不可读、材料缺损或父科目已知且不符时保留声明键，受影响子题的 shared 为空，调用方核不一致后阻断此题。父作答与批注不继承。
- 05 先核有效作答关系再调用 service.historical_context(db, scope, batch_id, revision, input_id=…, question_id=…, question_row_id=…) 取得本题、同规则的父来源。无任意历史入口。service.independent_units(db, scope, batch_id, revision, lock=True) 只对完成定位的版本返回 input_id、decision_revision 和全版独立单元，键是逻辑题，值为题面编号及本题 stem / diagram / instruction 图框列表。排除纯父题和非学习目标，不授予写权限。

## 定位封口与终结

10 用同一 job、输入、发起人和有效租约，在所有定位分片成功后、依赖整版选择或发布前，调用 service.seal_location(db, binding, job_id=…, attempt=…, lease=…, fingerprints=…) 。必须传入宿主实际计划的有序完整 1..N 摘要，不可从成功子集反推计划。只有宿主掌握尚未预留的末片，材料层复验清单长度、顺序、所有登记行、摘要、无续点和有效租约。已有同封口重放返回 False，不计额外模型调用。封口位于原 edu_runs，stage 为 locate_complete。后续仅允许同成功片重放，不追加定位。输入改版不会沿用旧封口。10 需在新输入上重新证实整版范围，未证实不对 05 开放整版单元。

预算或容量中止必须调用 finish_analysis，传真实 issue 并保留成功范围。硬限未传续点时按末题末来源构造 remaining_unknown，不能伪报完成。未扫描超时由失败定位行和真实 provider_timeout / service_failure 表示。冻结合同无超时续点枚举，不另造 reason。04 自动入口须在每个写入事务核验原授权、提案版本、有效批次和进度。材料 get_authorization 同锁检查错误、续点、全阶段成功与完整定位。已处理的部分结果不能替代完整授权。

## 重试

04、05 沿用原 queue_retry 签名。未定位片没有题号，走 Retry(question_ids=[])，不编造题键。先同锁检查终态、剩余次数、媒体、预算和失败定位行，job owner 在同一事务重新排队。领取后按原输入、当前 proposal_revision、原失败片序号和指纹 reserve_shard，不走复用既有题目的 resume_analysis。历史计量保留，入队估算沿用各失败片累计预留的逐次向上取整平均值，实际发起前另按当次完整上界预留。重放成功片不付费。硬限不可用重试换键清零。宿主需独立核对真实单价清单、整批预算、选择授权、完整计划和执行顺序，真实出站仍关闭。
