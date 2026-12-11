# 逐项复习明细 — 数据库切片证据01

2026-12-07接续状态：用户已明确批准REUSE-DETAILS-SPEC-01/ARCH-01+DREV02，接管下文当时尚未实施的API/UI。原数据库Spec已按GOV-002移至completed、状态DONE；六项资料缺口验收PARTIAL保持。下文active/未实施描述保留数据库交付时点含义，新两端开发与验收见[接续证据](EVD-20261207-REUSE-REVIEW-DETAILS-IMPLEMENTATION.md)。

- 日期：2026-12-07；批准：本聊天“好的 把内容补充到数据库”。
- Spec：[`CATALOG-DETAILS-SPEC-01 / ARCH-01`](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)。仅先交付获批数据库内容切片；运行时读取API与三个前端宿主尚未实现，全Spec继续active。
- 基线：`566d3d257f569aa715f6a985faddc3c9bfe43cc7`；先前改期任务未提交的文件保留，非本切片生产实现。
- 风险R2。知识owner负责内容事务；题单owner通过注入callback保护已选题；CLI负责私有前像、全库有界保护摘要、commit/rollback和独立session复验。无Schema、普通排期或运行时接口变更。

## 内容与来源

写入前快照124项、303考点、588题，缺失2项不恢复。审批后只读快照SHA为`9a5e9bf2f3fc701838b48f3c7c68c407c51600a4f98cec6fa24dd104d367d4c6`。写入后当前124项、354考点、648题，见下方独立复读。

实际交付私有补充稿04为124项、354考点、648题：保留原303考点与588题ID，新增51考点、60题；261个显式题patch包括同步被修改考点的metadata及题面/答案纠错，不是新增题数。原rules、学习事实、日期、进度、反馈与计划均不在允许修改字段内。prepare将源审计的版本、规则、正文和完整题目集合与当前DB前像比较，拒绝默默覆盖家长新编辑。

核对依据是已有私有12/06汇总和旧学习证据备份。语文展开具体会写/认读/113字组词/四字词/句框/诗文，数学补分合、线段计数、三位数笔算和45句口诀，英语核对54项135考点262题并恢复原词表。已修正排序等号、错误差值、堆叠重复计数、花的韵母分类、y复数和glass等具体错误。保留良好内容，未盲目重生成全部题。

六项指定资料仍有缺口：钟表精确范围、火柴原图、《墨梅》原版异文、数字诗原版末句、《老师，我爱您》正文、《I am a pupil》逐字原篇。逐项正文明确缺什么，并提供基础参考、自足变式或已核实要点；其状态必须是needs_confirmation，不能算原资料完整恢复。预期ready118、needs_confirmation6、failed0；这是编辑核对结果，不是家长完成/掌握判断。

英语volcano合法复数变体已由审计者核对[Cambridge](https://dictionary.cambridge.org/dictionary/english/volcano)与[Oxford](https://www.oxfordlearnersdictionaries.com/us/definition/english/volcano)；help两种合法结构参考[Cambridge](https://dictionary.cambridge.org/grammar/british-grammar/help-somebody-to-do)。诗文版本不确定按实际缺项保存，不猜造原教材。

实际交付私有内容与准备文件在本聊天visualizations目录的`content04/`，权限0600，未进入仓库。内容来源摘要`992d79ec5365afa3d7f2ede68c7700ee797b062c3474360f119f8ad0087f885b`，封套摘要`cfef264e30c115e96932f9829d395c419f0adeefb15863ed31e2ae6d29ab58c8`，内部content/receipt摘要`a42f65b5f003c1a14ab511ff8b05ab4a96c5f3f8bc1371efc7fece4282962e19`。历史03的来源摘要`fe70d0051aed62f0a4249d169580e2a82eb466d563fa0a7f897786bf2d86b981`与封套摘要`591650f76b277ef94089eea0514656f049dce405796ac26fbd206a7161b3194d`仅供追溯，未写生产，禁止执行旧稿。

## 实际验证

服务切片完整Red、失败与Green见[实现者证据](catalog-details-20261207/DATABASE-SERVICE-EVIDENCE.md)。诚实Red是no-op stub的行为断言失败；fixture首败和MySQL首轮setup错误不冒充行为Red。

| 实际命令/检查 | 结果 |
| --- | --- |
| `uv run pytest tests/integration/test_catalog_detail_backfill.py tests/integration/test_catalog_detail_backfill_cli.py -q --tb=short` | PASS34；含CLI干跑、全库保护漂移、提交后pending、旧编辑源拒绝及真实题单owner guard |
| 真实隔离MySQL5.7.44服务集成 | PASS18，包括RR旧快照锁等待后的漂移拒绝；原始命令/过程见实现者证据 |
| 相邻材料/历史/重建回归 | PASS58，见实现者证据 |
| `uv run mypy apps/api/src` | PASS203文件；既有未注解函数note非error |
| `uv run python tools/check_architecture.py` | PASS203模块，DAG与5政策 |
| 定向Ruff、format | PASS；CLI首次Ruff8项长行失败后由formatter修正，非一次通过 |
| 私有内容builder04 | PASS124唯一目标；每点有非空具体rule/example和至少1题，字段长度、12点/24题上限、原点ID不删与全部题的字段校验；结构校验不等同语义自动证明 |
| prepare生产只读 | PASS，writes0，源前像一致；之后仅对04执行正式写入 |

本次无客户端源码差异，npm回归不证明数据库内容已显示；完整API/UI、原生六主题/真机验收仍NOT_RUN。适用全库静态、独立评审与生产结果如下。

## 当前状态

首轮独立审查拦截内容稿03的算术结果、观察视点、口诀用字及英语每空词数问题，03未写生产。[ISS](../../docs/quality/issues/ISS-20261207-CATALOG-DETAIL-CONTENT.md)逐项记录。原准备文件保留，被后续稿取代，不能执行03的apply。

私有补充稿04修正上述问题，仍124项/354考点/648题，261个显式题patch；旧题真正变化与metadata同步由manifest逐字段核对，不用patch数冒充新增题数。六个缺来源项保持。主服务、CLI和三个测试文件未因内容稿修正改动。固定snapshot03第二轮独立复评APPROVE，0未解决问题；45句口诀全部匹配，原rules/身份与语义键均复核。[评审报告](REVIEW-20261207-CATALOG-DETAILS.md)

数据库切片已生产交付，2026-12-07 19:08上海时间完成独立复验及幂等。Spec仍APPROVED/active，因为读取API/UI真实开发未完成；数据库交付不冒称完整两端交付或家长内容验收通过。Feature001/014、Behavior、Architecture、UI、测试策略、部署与索引已同步实际正文，旧126和状态采样明确为历史；无代码与当前文档事实冲突。[交付记录](../../docs/deploy/releases/20261207-catalog-review-details.md)

## 生产执行与独立复读

均使用同一04封套，私有回执在`content04/`，不记录儿童正文或凭据：

| 实际步骤 | 回执/结果 |
| --- | --- |
| `dry-run` | `dry-run-result.json`：dry_run_rolled_back，writes_committed=0 |
| `apply` | `apply-result.json`：applied，database_committed=true；提交后独立session verification=verified |
| 新连接`verify` | `verify-result.json`：verified；完整全库保护摘要相同 |
| 同封套重复`apply` | `idempotent-result.json`：already_applied、verification=verified，未重复插入 |
| 独立原始SQL脚本 | `independent-readback.json`：independent_sql_verified，read_only=true、exact_after_state=true，124材料/354考点/648题，118ready/6needs_confirmation；原303考点和588题ID全部保留 |

独立复读脚本使用新连接显式只读事务、直接读材料/题目表逐字段比较整个manifest后像，不调用回填服务的verify函数。六个缺来源项保持needs_confirmation，0failed。CLI在写入前后及新session比较完整保护摘要；原rules、全部学习记录/关联、复习日期/进度/反馈/计划、批次外材料/题目/回执及其他家庭均保持。未恢复A01/B50，无新正式学习或学习确认。生产回退未执行；隔离回退和后编辑拒绝已测，原始前像保留仓库外。

摘要边界沿用既有audit：全局单调coverage游标为runtime-owned；目标Child的deleting、review_inventory_revision、review_queue_resumed_on在通用保护摘要中排除。内容服务只读核对Child且不写这些字段；上文保护结论指合同内业务字段，不将排除字段冒称独立逐字段复读。材料/题目全后像独立SQL比较没有字段排除。

## 补充自动检查

- 全库Ruff与format最终PASS（1280文件格式通过）。设计导出脚本机械排版与长行修正，批准index.html及96份PNG的SHA逐份核对不变；脚本不会覆盖APPROVED设计。
- `npm test` PASS435，0skip。`validate_design_evidence --check-current-policy` PASS；`validate_miniprogram.py` PASS20页/1,445,937源码字节。没有客户端生产差异，这些回归不代表原位正文已经实现或原生验收通过。
- 全Python命令`uv run pytest tests/unit tests/integration tests/contract -q --tb=short`报告1449PASS、131条件skip、128warning，252.31s；MySQL相关条件skip不能冒充该命令执行，维护服务18项真实MySQL已另行实际通过。

## 最终收尾

第三轮仅对生产安全回执与当前文档进行独立只读复核，固定snapshot04的23仓库/10私有文件哈希全部匹配，结论APPROVE/0已确认问题；代码和content04与获准执行的snapshot03未变。主会话和reviewer各自检查577个相对链接无缺失；私有十文件哈希匹配、权限0600，五步回执状态逐项断言通过；最终`git diff --check`通过。收尾后仅追加本段及reviewer原结论，不扩展实现。完整Spec保持APPROVED/active，实际未交付的API/UI及六项原资料缺口继续待办。
