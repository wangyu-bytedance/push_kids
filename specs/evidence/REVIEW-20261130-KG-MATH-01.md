# KG-MATH-01 独立评审

独立只读 Reviewer 按 `REVIEW-20261028-01` 核对 FEAT-001、FEAT-014 和批准的 [KG-MATH-01](../completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md)。工作区基线为 `185b2d9b5552fa7911feed93dff0950c0c036e49` 上的实施前快照。各轮只含本任务的增量文件，包含未跟踪源码。两份 Spec 索引的原工作区未单独快照，按新增链接核对。验证使用隔离数据。[验收证据](EVD-20261130-KG-MATH-01.md)

| 轮次 | SHA-256（增量清单） | 审查及处置 |
| --- | --- | --- |
| 1 | `3c0e24570257cbc32cd66f2d722533322a6f3ec9400849fdf5103a82736ad416`，30 个文件 | REQUEST_CHANGES。Reviewer 校验全部哈希，独立跑过 9 个定向用例，以内存 SQLite 的真实确认入口复现两项 MAJOR。检查新增及相关文档链接，无缺链。 |
| 2 | `5ff2653c765420793e6d86f87c44c4c7832c791d2441a79abaf8aaec8e6af39f`，36 个文件 | REQUEST_CHANGES，4 项 MAJOR。KG-R1-02 原案例通过，KG-R1-01 的规范标题单点摘要仍缺失。另有 KG-R2-03 旧并列标题未继承、KG-R2-04 已永久替代的规范知识遇唯一键异常、KG-R2-05 无材料 ID 的旧端确认可能重新绑定家长移除的卡。 |
| 3 | `21f7eaa3bdeabdd061e108ff038931b92dd8499baf16e82aea105770bfc8e5d5`，36 个文件 | APPROVE_WITH_MINOR。Reviewer 核对 36 个哈希并独立重放 11 组真实服务行为，5 个已报告的确认/来源问题均已修复。唯一非阻断项 KG-R3-06 已在 REG 标准命令补入材料编辑专项。 |

第 3 轮之后出现独立的生成验收失败：同一合成跨科输入的最终复核两次以不同结果结束。新的可测假设是开启题库时，merge 读取已打包识别 Skill 的“输出粒度”，review 仍只读通用复核标准，会对合法标题和证据范围产生分歧。限于同一既有 Skill 的命名段、两个复核调用、缓存版本和运输合同用例，安排一次增量独立评审和一个固定 40 的完整单轮。保持复核 DTO、证据核对和调用预算；单轮诊断不计入验收。

该增量独立评审结论为 APPROVE，0 个新确认问题。38 个冻结文件全部匹配清单 `69840ec7050574025307ce70c80d37d8a38ff9e416c05117d3fa900241c131fb`，较第 3 轮 7 个文件变化。Reviewer 直接核对了开关与三段运输、两次复核、最终证据拒绝、缺段失败和版本隔离；开启时每次复核增加 4424 个 UTF-8 字节。运输用例先 1 失败/2 通过，再定向 146 通过。代码评审与真实模型、原件及上线观察分别计证。

用户授权的实际原件又提供了此前无法观察的结构错误，两份中有一份在三个任务尝试的局部纠正均返回超长名称。新的可验证假设限定为“已有的结构重试知道出错字段，却仍要求重述整份有效对象，无法直接复用已核验短标题”。本次预算为一次局部回归、一次独立增量评审、一次冻结固定 40 和一次仅针对该失败原件的隔离回放。只对局部纠正中 `items.*.name:string_too_long` 使用受作用域保护的名称引用；完整证据、最终复核、外呼和时限预算保持原合同。

该增量评审为 APPROVE，0 个新确认问题。Reviewer 核对 38 个冻结文件的清单 `5bc80574a2701e687b503ea2ca92c330a9164eafe712107055219fda6a494b1a`。4 个新增参数用例、8 个额外边界以及引用后最终拒绝均独立通过，覆盖空选项及跨科目、成员或证据的非法引用、正常更名和缓存复用。已核对实现前 3 个红例和实现后定向 56 项通过的日志。此轮批准只覆盖已有结构重试的实现，原件与成功率验收结果另见验证记录。

staged-17 的独立合成确认产生了原预案的另一条可复现输入：“数的分与合：7的分解与组成”。不带副标题的回归均能复用，带上述副标题时创建了第二份进度。新假设为现有身份规则仅识别每一半，未识别当两侧同时表达同一个受控分合概念的写法。本次范围限于受控数学身份、同一作用域内的旧标题查找和阶段缓存版本；以实际标题重放确认、反例、MySQL 查询计划、一次独立评审及一个冻结固定语料轮次验收。复杂页内容问题另按已经批准的 KG-MATH-02 处理。

| 发现 | 触发与影响 | 对应验证 |
| --- | --- | --- |
| KG-R1-01 | 现有小程序手填两点只发标题。去重时第二个数字从确认快照和备题材料消失。单点采用规范标题时亦须保存家长原样确认的说明。 | `test_parent_added_math_titles_without_evidence_retain_each_confirmed_number`、`test_parent_confirmed_summary_supplies_scope_for_a_canonical_math_title`、题单 API 端到端。 |
| KG-R1-02 | 复用旧 6 的备题材料后跳过了新 7 的证据。单卡 12 条规则和单点 20 条证据限制亦可能丢失尾部范围。 | `test_math_decomposition_material_edits.py` 覆盖部分复用、空材料、家长删改、旧版无 ID、完整来源标记和容量冲突。 |
| 旧标题与永久替代 | 旧并列标题可造成第二份活动进度；已有规范知识被替代后，再次确认曾触发唯一键异常。 | `test_legacy_combined_title_is_reused_for_another_number`、`test_later_confirmation_keeps_permanent_supersession`、MySQL 中文及阿拉伯数字旧标题。 |

## 文件和责任核对

复杂页和限定标题由新的只读 Reviewer 一起审查。staged-19 冻结清单 `12b09d8094bc80ba94556c534d9c1189a420a9e5d8b9b89143b52fae5e3016bd` 的 47 个文件均匹配。Reviewer 独立执行 14 个分组/评分用例、10 个限定标题边界，确认 KG-C19-01（MAJOR），结论 REQUEST_CHANGES。若初稿已经将加法和减法的证据对调，分组会保留错误归属，连续两次拒绝正确纠正，最终整页复核无法执行。同一输入恢复旧联合纠正后能正确通过。其余文件、限定标题查询及评分失败分母未确认新增问题。

staged-20 将候选的提取证据及来源作为建立独立分组的前提。同页改述无法定位、旧证据已串组或归属不清时，在同一请求联合纠正；确可定位时仍拒绝新串用。两个“错误初稿→正确关联”的红例已转绿。参数包括原文直接证据和同页改述；确认两种均能进入整页终审。缓存版本已更新，日志新增分组数，落盘仅有计数和闭集问题枚举。

staged-20 复评 APPROVE，0 个新增确认问题，KG-C19-01 已关闭。47 个文件的冻结清单为 `83b1ce4beafaa2d162e275ac27240ea5be2e866df412ebaca7a2dd8afa2e8cc6`。Reviewer 独立跑过 73 项分组、评分与恢复测试，另验原编号归还、新编号重述、同页改述、恢复后最终拒绝均通过；正常与恢复调用上限仍为 18/33。核对最终 MySQL 28 项实跑日志。批准覆盖此修订代码，真实内容与生产成功率另计。

| 归属 | 文件 | 必要性与放置 |
| --- | --- | --- |
| 分析 | `correction.py`、`pipeline.py`、`stage_contracts.py`、`failures.py`、`telemetry.py` | 内部局部纠正、最终完整审查、缓存版本和闭集诊断。未新增公开 API。 |
| 匹配与确认 | `contracts.py`、`history_search.py`、`coverage_jobs.py`、`review_material_input.py`、`knowledge/{learning_context,math_concepts}.py`、`learning/service.py` | 按科目确认来源、沿用持久身份、并发当前读及题库绑定。家长确认拥有事务，规划保留排期职责。 |
| 主要回归 | `test_math_decomposition_identity.py`、`test_math_decomposition_material_edits.py`、`test_math_decomposition_mysql.py`、`test_review_materials.py`、`test_math_decomposition_pipeline.py`、`test_staged_analysis.py`、`test_staged_proposal_recovery.py`、`staged_analysis_fakes.py` | 覆盖正常和拒绝入口、旧草稿、当前读和重试，测试数据为合成材料。 |
| 评测 | `tools/evaluate_analysis_quality.py`、`test_analysis_quality_evaluator.py` | 用唯一用例数衡量是否达到 99%，区分首轮与最终结果。 |
| 文档 | Feature 001/014、Behavior Catalog、Architecture、测试策略、发布手册、Spec/索引、ISS/REG/证据 | 明确本地合同和当时的线上版本。前端实现与设计均无本次差异。 |

首轮逐文件审查为 necessary，索引原稿归属为 acceptable。首轮未确认多余、放错或可直接移除的代码。实际生成内容、历史生产写入与云交付均不在只读 Reviewer 的独立验收环境内。
