# LITERAL-TEXT-SPEC-01-R3 · LT-R3-01 勘误

2026-12-13，DRAFT。与[原 R3](LITERAL-TEXT-SPEC-01-R3.md)合读，原 [58848f1f 清单](DRAFT-LITERAL-TEXT-01-R3.sha256) 5/5 不变。主协调转回独立设计 APPROVE_WITH_MINOR，LT01/02 仅在设计层解决。本页替代原 LT-08 中真实跨块措辞并列明 LT-09 证据打包前落点。无新增发送、数据结构、权限、视觉或实现批准。不启动第四轮。

- LT-08。contracts.py 294–302 的 AnalysisProposal 最多 20 个知识项，各 5 个判据，另有 1 个摘要、最多 9 张图加家长文字共 10 个材料覆盖、1 个拆分问题。复习命中加入 final_items，不再逐项生成判据。合计上界 20×5+1+10+1=112 问，当前合法提案只需一块。真实校验链用不同合法知识项、9 张合成图与文字构造最大单块，在原字节与时限内只到隔离 transport 一次。对 evaluate 直接传 129 问沿现有容量守卫拒绝，零请求。仅在测试中合成分块输入验证分块循环的逐次防御，无真实第二块或增加提案上限的结论。保留无图、有图、受限业务槽、传输前变造、关闭和 advisory 降级对照。
- LT-09 与 §9。10 具名增列 apps/api/src/push_kids/agent_processing/review_material_input.py。在 _material_evidence → _complete_rules（32–53）及 bind_review_materials.append_source（216–234）对**本次实际选为自动备题依据的原始条目**在 strip、去重、按行合并或派生短规则前逐项严格准入。包括数分合与剩余原件补入。328–350 无原提案、仅一个确认项、非数分合且选择 submission.input_text 为依据时，核所选的这一完整原件，在 new_material 切片前执行。未被选为证据的输入、系统提示和图片不进入此检查。无法验证或受限时沿原 needs_confirmation，保留本地知识、提案与原证据，不排队外发，不以删项或缩短后重新通过，不将准入失败混作原容量错误，也不放宽原容量与确认政策。按原 test_review_materials 验证非法尾部、合并前后、单项手填与未选文本对照、重入不自动发；原两份 SystemOne 测试及隔离捕获要求不变。

实际 sed 复查上述路径与 tests/unit/test_proposal_acceptance.py 154–165，exit 0。该旧 test 是 20 项和九图单调用的阅读依据，未在本轮执行。原 R3 基线已包含落点。运行时、真实出站、双库、原生和交付 NOT_RUN。
