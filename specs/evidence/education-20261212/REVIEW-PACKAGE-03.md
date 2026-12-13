# Education 第三次集中审阅包

2026-12-13 · AWAITING_USER_APPROVAL · 原批准的 02/03 不变。本包三项可独立决定，与[上次四项](REVIEW-PACKAGE-02.md)互不代批。每项含所列原案、增量、ADR、数据或端口约定、指定文件、反例和验收。只有收到用户对具体修订的明确确认后才进入相应实施。

## 1. 中断后只续未完成的题片

建议批准 [TARGET-RECOVERY-SPEC-01-R3](EDU-00/target-recovery-01-r3/TARGET-RECOVERY-SPEC-01-R3.md) 连同[原案](EDU-00/target-recovery-01/TARGET-RECOVERY-SPEC-01.md)、[R2](EDU-00/target-recovery-01-r2/TARGET-RECOVERY-SPEC-01-R2.md)、ADR、ER、PORT 与 01/02/03/04/10 对应接线。[R3 清单](EDU-00/target-recovery-01-r3/DRAFT-TARGET-RECOVERY-01-R3.sha256) `0882b5bf267a2f35b07777b91edc144e69b06e27c4f6ed557bf9fcbe1b799925`。[独立设计 R3](REVIEW-EDU-TARGET-RECOVERY-DESIGN-R3.md)通过。

当前只能在原执行进程仍持有完整计划时证明同题多个目标都已产生。重启后仅凭已保存的一部分，无法知道末尾是否还有目标。用两张表 edu_generation_shards 和 edu_expected_targets 保存有界的分片和预期目标，采用后继迁移，不改旧迁移。新执行者按原作业、代际、已成功结果、待发内容和累计预算核验。成功片不重复发送，失去租约也不冲销已预留费用。完整性无法证明时不自动保存。批量读取历史诗文，保留逐键上限与全文核验。代价是额外存储、清理和双库迁移验证。若延期，跨重启恢复及其依赖的自动流程保持关闭。

## 2. 保留数学式中的尖括号

建议批准 [LITERAL-TEXT-SPEC-01-R3](EDU-00/literal-text-01-r3/LITERAL-TEXT-SPEC-01-R3.md)、[最终勘误](EDU-00/literal-text-01-r3/ERRATA-LT-R3-01.md)、[原案](EDU-00/literal-text-01/LITERAL-TEXT-SPEC-01.md)、[R2](EDU-00/literal-text-01-r2/LITERAL-TEXT-SPEC-01-R2.md)、ADR、POLICY 和具名路径。[最终清单](EDU-00/literal-text-01-r3/DRAFT-LITERAL-TEXT-01-R3-FINAL.sha256) `8285dfd5d39a157b49c1767d9ab7c243ed2800fa260e97e161d99543c13ae7d4`。[独立设计 R3](REVIEW-EDU-LITERAL-TEXT-DESIGN-R3.md)的一处测试口径已勘误。

现有判定让同一比较式仅因有无空格而一条通过、一条失败。限定本地正文按普通字符保存和显示，即使形似标签也不解释、不执行、不加载。机器字段、资源、协议、控制字符和外发保留严格限制。核对历史值时在截断和重排前检查，发送前再次校验。无法确认时转人工，禁止删历史后当成新知识。变更涉及原正文负例，需按新语义重测，不降低真实效果阈值。若延期，文字问题仍开放。

## 3. 错题按知识点或上海日期分组

建议批准 [MISTAKE-GROUPS-SPEC-01-R2](EDU-00/mistake-groups-01-r2/MISTAKE-GROUPS-SPEC-01-R2.md)、[原案](EDU-00/mistake-groups-01/MISTAKE-GROUPS-SPEC-01.md)、ADR、CONTRACT 和 00/05/08/10 对应接线。[增量清单](EDU-00/mistake-groups-01-r2/DRAFT-MISTAKE-GROUPS-01-R2.sha256) `73cafdce02d18502c9af389fd89a507b47b4c01496928591b8618296194d5304`。[独立设计评审](REVIEW-EDU-MISTAKE-GROUPS-DESIGN-R1.md)后的组失效与秒精度勘误已核。

增加只读 GET /mistake-groups，返回筛选后的真实组数与进入组内时要核的快照。现有列表只有显式请求 time_bucket=shanghai_day 才给上海日及筛选后全日去重题数，保持时间倒序与旧调用。单页不能推算整组题数。代价是增加有界聚合查询和游标验证，须在双库核对。若延期，仅保留已有逐题流，不能报分组完成。

## 实施边界

批准仅用于本地研发和隔离验证。仍需独立实施评审、真实效果与原生验收。不含生产迁库、真实调用或费用、儿童材料外发、发布、放宽包体、修改题级写权限、卡片新字段、历史图片扩权或新增判题政策。第 2 项的实施按新政策重新固定证据，不能把旧 I01 的不通过改成历史通过。
