# EDU-02 · 独立 R2 后局部语义修复

- Evidence ID: EVD-02-REVIEW-FIX-08，2026-12-12 晚至 2026-12-13 00:17（上海）。
- spec_revision: [EDU-02-SPEC-02](../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md)，02-TP-01..06。恢复依据为主会话 12 月 12 日晚对[正向判据](EVD-02-R2-PROPOSAL-06.md)的确认及 12 月 13 日 00:12 对[逐题完整指令](SEMANTIC-PREMISES-08.md)的确认。未新增公共合同、来源、表、权限或模型能力。
- subject_revision: base 25412ff2605562e52ea65b0aff6e299669c12f8b，最终本域模板 76aff4da、单测 cbd48f2c、集成 e8a1a8e0。完整摘要见 [IMPLEMENTATION-08](IMPLEMENTATION-08.sha256)，仅本地工作快照。先前的 [04 原件](REVIEW-04-ARCHIVE.sha256) 已固定并校验 47/47。
- result: partial。02 轻量 133 passed，跨域 54 passed / 1 failed。共享 I01 仍可复现，审批中的归档草稿未放行。[独立 R2](../REVIEW-EDU-02-IMPLEMENTATION-R2.md) 仍为 REQUEST_CHANGES，禁止从本证据推导独立通过或云端完成。

## 实施边界

- content_templates.py 内部目标比较重建完整 TargetProposal，复用 00 现行 DTO、类型、嵌套字段和文本限制。model_copy 修改的 URL、C1、超长、类型、来源或题号重复不能进入身份及来源匹配。未修改已有历史只读回退。
- 从直接引文独立拆出指令、词界和肯否关系，词义附带语法题、整句朗读或否定义项不作词条。明确词组、中文词条、有据的“不快乐”保留。没有独立词界的多词短语可能待核，词组正例保留明确的“词组”提示，不声称 W7 未标词边界的所有自然说法都已支持。
- 单字区分对象和动作，兼容同字认读与书写两种肯定动作。通用类型保留有据的谚语和句段操作，不收整章或专用诗任务。诗题无正文保留空行。正文逐题、逐指向来源独立核同一材料内的完整顺序或连续节选。既有篇名、作者、分篇、版本键不变。
- 核运动对象、方向、条件和关系。图形仅对可直接复核的文字图示核具体边与关系。题内附加指令须相容，每道题要有自己的图或正文。只有图片角色、框、题号或候选边不能独自证明几何关系。01/03/04 核真实角色、题源、完整集和可读性，03 目录前、prepare、confirm 与 04 保存均传完整 source_id → (question_id, quote) 映射。02 未引入 material_analysis 的反向依赖。已有单题单引文的纯对照不支持诗行、图示或跨题授权。
- 只在本域单测、模板、原有集成测试和本域证据内实施。未自行改 00、03、04 或真实判据。算法只证明已有输入中可直接验证的有限关系。K-01 拼音词格、K-09 可见节选与规范文本分离、实际图示、任务召回和 ≤5% 不必要待核等见[实材矩阵](SEMANTIC-PREMISES-08.md)，无模型或外发实测。独立可核图结构暂缺，已反馈 00/10，由生成执行器方案另核。无权新增真值凭据或人工覆盖。

## Red 与验证

[精确命令](REPLAY-08.md)按执行阶段列出。每次 pytest 有 1 条既有 Starlette TestClient 弃用提示，未吞掉失败或用其他版本替换。

| 阶段及快照 | 实际退出和结论 |
|---|---|
| 原版 a795e082 + [新增 27 项](TEST-RED-08.py.txt) | 1，27 failed / 73 passed。既有错准入复现，正例也暴露旧文字数组不能处理完整映射。第一版修正 1，97 passed / 3 failed。两处题名伪证正文、通用“目标”占位。改为实际有据任务，同时补独立的原输入拒绝对照。数学正例改为有据相向关系，另保留无据“匀速”拒绝。随后 103 passed。 |
| [仅提及与图边错引](TEMPLATE-EDGE-RED-08.py.txt) | 1，3 failed / 103 deselected。动作与任务分离后 106 passed。曾有 SIM102，按 Ruff 提示合并条件，后续再核。 |
| [a0ae7c1d 全选反例](TEMPLATE-CONTEXT-RED-08.py.txt) + [原输入](TEST-CONTEXT-RED-08.py.txt) | 1，5 failed / 106 deselected。其中“图一”可证几何是本方错误假设，已据 01/03 的实体核查撤销，保留错误假设和反证，不作为有效产品 Red 计数。 |
| [6c7a7732 图示试写](TEMPLATE-FIGURE-RED-08.py.txt) | 图一负例及同字多动作 1，3 failed / 110 deselected。跨域 B 仍有 4 failed，见下。撤去宽松题号推断。文字直证和多动作修正后 113 passed。 |
| [45d13300 完整 DTO](TEMPLATE-COPY-RED-08.py.txt) + [复制测试](TEST-COPY-RED-08.py.txt) | 1，6 failed / 113 deselected。合法原始对象被复制后错误沿用身份键，完整重建后本域含普通集成 131 passed / 7 deselected。真实 edit → save_draft 非法网址回滚与合法比较式保存探针退出 0。 |
| [8d9ced55 双题](TEMPLATE-MULTIQ-RED-08.py.txt) | 1，2 failed / 119 deselected。第二题能借第一题的图或正文。76aff4da 按每个真实题键重验后，最终本域 0，133 passed / 7 deselected，1.67s。未重复 7 个规模用例，查询服务未变。 |
| 最终静态 | 7 文件 Ruff 及格式、5 文件 mypy、架构 policies=5 modules=299、git diff --check 各退出 0。 |

## 跨域版本与未决项

- 早期 03 文字筛选 22 passed / 42 deselected，退出 0。随后 [A](PRE-CROSS-A-08.sha256) 39 passed / 154 deselected，退出 0，新全选反例当时尚未覆盖。[B](PRE-CROSS-B-08.sha256) 4 failed / 6 passed / 192 deselected，退出 1，裸指令或 AB 无共线仍错误进入目录或首确。[C](PRE-CROSS-C-08.sha256) 51 passed / 153 deselected，退出 0。仅保留历史。
- [D](PRE-CROSS-D-08.sha256) 前后 9/9 同摘要。最终命令退出 1，54 passed / 1 failed / 149 deselected，8.74s。原始全选与漏选、错图、无关系、分源有效图、词义、诗行、首确与正常档案编辑确认通过。唯一失败 test_parent_content_overlay_survives_exclusion_and_confirm[True] 在 save_draft → edited_member → store_content → _child(lock=True) 抛 NotFoundError。既有归档普通草稿需要统一授权证明方案，主会话明确仍待批准，未增加布尔旁路或新端口。已告知主会话与 10。
- [TP-05-07](EVD-02-TP-05-07.md) 含 SQLite/MySQL 汇总规模、原取材边和 MySQL 临时排序风险。属于 12 月 12 日版查询服务的实测，未在语义更新后重复实库或其他重套。没有正式跨请求选项持久化或新批读端口。
- 共享 [EDU00-I01](../REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md) 三条旧紧凑英文比较式通过，但 1&lt;x and x=2，y&gt;0 仍被 00 拒绝，加空格可通过。未写第二套文本判据。新 literal 政策未批准，本轮未实施。
- 已更新自身 Spec §16 的本地状态，基线、旧版、评审报告和阈值保留。Feature 001/014/017、Behavior 与 Architecture 共享正文由主会话合并，本域需注明完整指令与已核映射的区别、未知图与原文不足的限制。未改变 UI 或发布事实。TP-07 实材金标和三次评测、全仓/原生/云交付均 NOT_RUN。仅主会话在相关依赖固定后安排剩余独立评审。Spec 留 active，未提交或发布。
