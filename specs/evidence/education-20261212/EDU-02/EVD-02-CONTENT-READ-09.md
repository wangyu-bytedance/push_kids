# 02 · 内容分片读取授权诊断

- Evidence ID: EVD-02-CONTENT-READ-09，2026-12-13。依据[FEAT-002 第 5 行](../../../../docs/domain/features/FEAT-002-family-collaboration.md)与 [EDU-CONTRACTS-02 §2、§7](../../../education/EDU-CONTRACTS-01.md)。[EDU-02-SPEC-02](../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md) 当前仅作只读核查，新增协作方案未批准。
- subject_revision: base 25412ff2605562e52ea65b0aff6e299669c12f8b。先保全 [08 原清单](IMPLEMENTATION-08.sha256) 的 87 项，代码、测试与 Spec 另存为 reviewed-08 文本，[只更改路径的清单](REVIEW-08-ARCHIVE.sha256) 10fbce64de4fea23d6b426383de768c8f1ed3e42d23265dfbd3c861ac5807eb2，逐行哈希一致。
- result: failed。[最小回放、版本与输出](CONTENT-READ-RED-09.md)。降权后已知 ID、被覆盖旧副本、最新未确认副本、只确认新版后的旧副本，4 次均 200 且含该副本内容。0/4 受保护。尚无 Green。实际改动只有 02 EVD 与快照。未改生产、测试、权限、共享文档或未批 Spec。

## 读取主体与真实权威

[FEAT-002](../../../../docs/domain/features/FEAT-002-family-collaboration.md) 明确同户 manager 和 editor 共享最新编辑副本，viewer 不得取编辑副本或确认。不能把当前编辑者本人等同唯一读取者，也不能因曾经有权限而在降权后继续放行。

- platform.context.request_context 从家庭绑定和当前成员关系产生 RequestContext。knowledge.education_router.readContent 只将 family_id、child_id、content_id、part 交给 ordered_collections.read_content_part。后者检查孩子未删除、双表同 S、版本及分片一致性。ContentRevision 只有内容版本、类型、模板版本、摘要和总片数，无提交、编辑角色、当前审核状态或发布标记。同 S 只能证明资源属于家庭和孩子。
- 04 learning.edit_drafts.edited_member 每次修改经 store_content 创建新不可变 ID，learning.education_service._write_draft 将新的 AggregateDetail 写入 AggregateRow.summary，AggregateEdit 记录 aggregate_id、actor_id、版本、patch 和状态。覆盖一次后，旧内容仍存在，不能由“当前草稿中找不到它”推定它是公开原稿。04 的 preview、aggregate_view 与 readDraft 过滤仅覆盖 04 入口，不能替代逐次分片读取鉴权。
- 公开与内部用途分开。内部重组、草稿写前比较和确认前验签需要原授权事务读取，不能对全部内部调用套 viewer 公开规则。分页令牌、客户端角色、revision=1、ID 难猜、结果 no-store 都不是内容可见性证明。

| 所需语义 | 可用的既有依据 | 限制 |
|---|---|---|
| 原始学习目标 | 03 EducationTarget 的 S+content_id 索引 ix_edu_targets_content，关联真实输入、提案修订、科目、目标与可读的原始状态 | 03 负责实际目标关系，01/04 核材料和批次。单行 target 存在不代表当前可见，不能对取消、越域或已清理目标放权 |
| 已确认编辑及历史 | 04 OccurrenceSource 的 S+content_id 索引 ix_edu_occurrence_sources_content，联真实发生、学习事件、接收行、批次和既有历史保留策略 | 经已确认有效历史边放行实际内容 ID，不能凭同义目标、同一聚合已确认或最新版本号放行其他副本。02 ListOccurrence 只覆盖部分字词表，不能代替所有正式记录 |
| 当前未决编辑 | 已知聚合上下文时 04 可用 _authorized_role、_snapshot、_aggregate、AggregateEdit 和 _checked_detail 对照授权与编辑目标 | 当前 GET 只有 content_id 与 part。AggregateEdit 无 content_id，AggregateRow.summary 是 JSON，无可从 ID 受限反查的实体边。不得扫描所有家庭历史或依赖猜测。最新副本与孤儿对 02 表本身不可区分 |
| 其他来源 | 需逐域确认是否另有已批使用 02 内容的可见边 | 不把“缺少学习关联”当作其他域必然可见。不得错伤合法字词表、已确认历史、原始学习及既有归档只读 |

## 最小协作候选，供 00/10 判断

保留现有 GET。建议由 10 在 bootstrap.education 中装配必需的只读访问校验，02 路由只调用已注入的公开能力并读取获准分片，不能反向导入 04 表。候选输入为当前 Session、经身份层解析的 family_id、child_id、member_id 和实际 content_id，返回经核实的精确 ID 与版本或拒绝。身份层的既有本地模式仅沿原路径保留。不接客户端旗标，也不新增跨请求许可缓存。每一片都在同一读取快照内核当前成员、孩子清理状态、可见原稿或历史边，按真实角色分开对待编辑副本，再核精确 ID、版本与实际内容。缺证明不能降级为裸读。404 及 403 的适用边界沿既有错误合同核定。

仅针对禁止 viewer 读取未确认副本，可优先核原稿和正式可读关系的白名单，不需要扫描所有编辑。若要求仅凭 content_id 同时判断编辑者能否读取最新副本、拒绝被替换副本，必须补足有界反查关系或提供能逐项重验的既有聚合上下文。具体签名、04/03/01 角色、既有其他来源与错误语义由 00 形成具名候选。02 未擅自引入任何接口、查询、表、跨域写或默认放行分支。

## 验收与状态

04 更新至 56300f9c 后补做[同一内容被已确认与未决聚合同时引用](CONTENT-READ-SHARED-09.md)的正例。C 版 16/16 同摘要，合法已确认内容仍可见，退出 0。相同版本重跑旧副本泄露探针仍退出 1，4 次均未拦截。

除上述回放外，还需跨户/同户他孩、撤销与删除冻结、旧版孤儿、最新版本与已接受历史、viewer 降权与再授权、长诗续片、伪造及大小写 ID、时序竞争、授权快照和两库受限计划。正式修复、双库、独立评审、真实资料和发布均 NOT_RUN。问题与协作缺口已发主会话及 10，请其转 04/00。Spec 保持 APPROVED / active。
