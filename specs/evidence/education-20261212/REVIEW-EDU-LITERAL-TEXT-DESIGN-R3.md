# LITERAL-TEXT-SPEC-01-R3 独立设计评审

**1 个 MINOR，0 BLOCKER，0 MAJOR。APPROVE_WITH_MINOR。** LT-R1-01、02 在设计层面已解决。候选仍为 DRAFT。未重启 I01 实现评审。

2026-12-13，独立只读评审人 `/root/education_literal_design_r2`，主会话记录。依据 REVIEW-20261028-01，[上一轮](REVIEW-EDU-LITERAL-TEXT-DESIGN-R2.md)后第 3/3 轮。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`。[清单](EDU-00/literal-text-01-r3/DRAFT-LITERAL-TEXT-01-R3.sha256) `58848f1f1a115a377be95eec3586ce6807edbddd43dc57fbd296ecf9828b368e`。评审人使用 git rev-parse HEAD、shasum -a 256 -c 和静态调用链核对，前后 R3 5/5、R2 3/3、R1 2/2、主基线 110/110、补充协议 1/1。设计判断信心高。

## 复核

- LT-R1-01 设计已修复。[发送点清单](EDU-00/literal-text-01-preflight/TRANSPORTS-01.md)和[设计 §1–2](EDU-00/literal-text-01-r3/LITERAL-TEXT-SPEC-01-R3.md)覆盖 agent_processing/contracts.py 529–569、worker.py 479–500、proposal_acceptance.py 97–162 和 199–215、system_one_provider.py 82–100。System One 独立 POST 的有图和无图业务值都须在等待前保全、发送前重核。守卫失败保留提案并提示人工，不得绕到通用发送路径。history_search.py 145、237、254–255 两种检索均需从未截断原值核验。还须覆盖建议、题单、备题、覆盖、教材与兼容发送路径。AI 参考另案，保持严格校验。
- LT-R1-02 设计已修复。保留 R2 §2 的鉴权、同键重放、新命令校验、匿名 422 与回滚顺序。重构完整目标，历史非法草稿允许阅读和修正，不能直接确认。
- LT-R3-01 MINOR。原 R3 第 43 行 LT-08 对真实提案提出了不可达的第二块测试要求。contracts.py 294–302、proposal_acceptance.py 21–47、97–150、199–208 和 test_proposal_acceptance.py 154–165 表明合法提案最多 112 问。system_one_provider.py 第 37 行直接拒绝单次超过 128 问。

## 主会话勘误核对

00 保全原件并补充[勘误](EDU-00/literal-text-01-r3/ERRATA-LT-R3-01.md)。主会话核对[最终清单](EDU-00/literal-text-01-r3/DRAFT-LITERAL-TEXT-01-R3-FINAL.sha256) `8285dfd5d39a157b49c1767d9ab7c243ed2800fa260e97e161d99543c13ae7d4` 2/2 及原 5/5。LT-08 已拆为真实最大单块、129 问拒绝及仅合成的跨块防御。LT-09 明确 review_material_input.py 32–53、216–234、328–350 的原件核验点，只针对实际选为业务证据的材料。无法核对原值时待确认。未增生产容量，未发起第四轮。

五份新增设计、清单和基线文件归属合理。decision_contracts.py 由既有消费者共用。FEAT-001/004/014/017 当前行为不变。确认页已静态挂载内容及来源组件。DTO 校验 ISS 和核心 REG 仍开放。LT-01..09 的运行时验证、真实网络和模型、双库、原生双视口六主题与交付均未运行。
