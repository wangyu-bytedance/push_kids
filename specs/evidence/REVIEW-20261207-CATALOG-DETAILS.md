# CATALOG-DETAILS — Independent Review Report

- Reviewer：`details_independent_review`，Sol6.1/high，fresh-context只读；主会话持久化其返回报告，未代替reviewer作结论。
- 日期：2026-12-07；Policy：`REVIEW-20261028-01`；Risk：R2。
- 基线：`566d3d257f569aa715f6a985faddc3c9bfe43cc7`。
- Spec：[`CATALOG-DETAILS-SPEC-01 / ARCH-01`](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)，用户批准数据库先行。
- Feature001/014；历史基线`FEAT-STATE-20261207-REVIEW-TODAY-01`与`FEAT-014-CURRENT-20261207-REVIEW-TODAY-01`；本次ISS：[内容质量](../../docs/quality/issues/ISS-20261207-CATALOG-DETAIL-CONTENT.md)。

## 1. 首轮结论

**REQUEST_CHANGES：5个已确认问题，2个MAJOR、3个MINOR。CD-04已核对修复，其余须以新私有内容快照复评。content03不得apply。**

审查目标为[snapshot01](catalog-details-20261207/snapshot01.json)，追加文档[snapshot02](catalog-details-20261207/snapshot02.json)；snapshot02 SHA`0c1da49cb2de1f5ee3af88ef41aebde6adf77413a1a2ee358b89c9daf50c5860`。全部9仓库/4私有及追加11仓库哈希核对。数据库服务及CLI未发现已确认阻断缺陷；不批准完整API/UI，不证明生产已经补充。

信心：事务与固定稿结构高，内容语义中。未接生产、未重跑MySQL、未逐条查询全部外部词典或核验全部异文。数学全量题答及数值等式扫描；语言规则和题答已审阅，但未逐条核验每份解析全部细节。

## 2. 范围与逐文件审计

| 文件 | 类型 | 必要性与理由 | 位置 | 冗余/误改 |
| --- | --- | --- | --- | --- |
| `knowledge/catalog_detail_backfill.py` | add | necessary，限定内容事务、前像、幂等与回退 | correct，knowledge owner | 无已确认问题 |
| `review_worksheets/catalog_details.py` | add | necessary，保护已选题，避免反向访问题单表 | correct，题单owner callback | 无 |
| `tools/backfill_catalog_review_details.py` | add | necessary，私有输入、保护摘要、事务与独立复验 | correct，维护CLI | 无 |
| `test_catalog_detail_backfill.py` | add | necessary，事务/漂移/身份/回退契约 | correct | 无 |
| `test_catalog_detail_backfill_mysql.py` | add | necessary，MySQL5.7/RR边界 | correct | 无 |
| `test_catalog_detail_backfill_cli.py` | add | necessary，真实CLI失败分支与owner guard | correct | 无 |
| Task Spec | add/update | necessary，批准/切片/验收 | correct | CD-04已修 |
| 数据库EVD | add | necessary，版本/实际验证索引 | correct | 随修复更新内容结论 |
| `DATABASE-SERVICE-EVIDENCE.md` | add | necessary，Red/失败/Green | correct | 无 |
| `specs/README.md` | modify | necessary，批准/实施状态 | correct | CD-04已修 |
| 设计`render.py` | add/format | necessary，设计导出及静态检查 | acceptable，设计目录 | 非runtime；本轮未重导出 |
| 私有builder/source/prepared/quality | private | necessary，编辑与完整前后像 | correct，仓库外 | CD-01/02/03/05 |

无已确认不必要、放置错误或可安全删除文件；未要求整理相邻改期任务。六个实现/测试文件、实际调用者、模型/语义键/审计、批准Spec、两份EVD与私有稿均在范围内。生产事务、API/UI及原生验收不在本轮已验证范围。

## 3. Spec与文档对齐

| 要求 | 证据 | 结论 |
| --- | --- | --- |
| AC01唯一124目标、原身份与rules不变 | 124材料/354考点/648题，原题ID全保留、规则全保持 | 结构PASS；内容FAIL，见发现 |
| AC01资料不足不假完成 | 六缺来源项明确缺项，118ready/6needs_confirmation | PASS，原资料仍不完整 |
| AC04prepare零写/回滚/幂等/漂移/题单/条件回退 | 服务、CLI、Child锁、owner callback、34项本地测试 | PASS本地 |
| AC04MySQL/RR | 实现者EVD的18项真实5.7及旧读视图竞争 | 已核对EVD，未独立重跑 |
| AC07固定快照独立审查 | snapshot01/02核对 | 首轮完成，需复评 |
| API、有界摘要、三宿主/六主题原生 | 尚无运行时实现 | 不在本切片 |

Spec批准/架构/维护合同aligned；Spec8/9及索引在01时stale，02已修。Feature/Behavior/Architecture/UI/测试与发布正文须在真实交付后由主会话闭环，核对旧126与题库统计，不提前宣称写入或UI发布。完整Spec保持APPROVED/active正确。无需要重新裁决的语义歧义，修复均属现有AC01。

## 4. 发现及处置

| ID | 严重度/来源 | 触发、影响与证据 | 修复/验证方向 | 首轮状态 |
| --- | --- | --- | --- | --- |
| CD-01 | MAJOR，继承内容未纠正 | A05最终答案/解析与独立计算不符，给家长错误依据 | 同时修答案/解析，保留ID；独立重算与同类等式扫描 | 待复评 |
| CD-02 | MINOR，本次生成 | B10口诀特定乘积文字缺标准用字 | 修口诀分支，逐句核对45句及无重复遗漏 | 待复评 |
| CD-03 | MAJOR，继承题面 | A09两题正前方描述与顶面/侧面答案冲突或缺观察高度 | 明确斜上方/可见面/底面遮挡，保留ID | 待复评 |
| CD-04 | MINOR，本次文档 | Spec/索引残留待批准或仅调查，与批准块和实现冲突 | 区分批准、本地实施、prepare零写、未交付UI/API | fixed，snapshot02 |
| CD-05 | MINOR，继承题面 | A69每空一词限制与两词选项/答案不一致 | 去除限制或调整空格，逐空核对 | 待复评 |

原具体question标识保留在私有稿和reviewer原始回传中；本报告不复制儿童素材。问题根因是字段结构通过不能代替解题与语义检查。未解决MAJOR挡住apply。

## 5. 正确性与架构核对

PASS：tenant/child限定、固定现存集合、缺失项不恢复、原rules保持、完整材料/题目前像、版本/lease拒绝、失败回滚、幂等、单调版本回退；owner callback保护选题且knowledge不写planning/题单；私有manifest留完整审计而receipt只存kind/digest/state；错误输出类别约束；全部题目语义键和考点匹配。

FAIL：content03的已确认内容错误。NOT_VERIFIED：生产写入及独立实际复读、生产并发窗口、最终当前文档闭环、客户端显示。Red证据诚实区分fixture与no-op行为失败；reviewer未重放历史Red。

## 6. Reviewer实际验证

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/integration/test_catalog_detail_backfill.py tests/integration/test_catalog_detail_backfill_cli.py -q --tb=short -p no:cacheprovider`：34PASS，1条既有Starlette警告。

独立执行snapshot01/02哈希、最终稿结构/身份/语义键、数学全量题答及数值等式扫描；链式等式误报已人工排除。MySQL18、相邻58、mypy203与DAG为已读实现者EVD，未冒称独立重跑。

## 7. 剩余风险与复评计划

六项来源缺口不变，不等于完整原文恢复、家长验收或掌握结论。下一轮限定builder04/content04、新准备摘要、CD01/02/03/05及受影响题点/身份，服务代码哈希保持可沿用首轮结论。复评后仍需生产干跑/限定apply/独立复读及当前文档闭环，完整API/UI另验。

Reviewer sign-off：首轮REQUEST_CHANGES，等待新固定快照。

## 8. 第二轮增量复评

Reviewer于同日对[snapshot03](catalog-details-20261207/snapshot03.json)返回：**APPROVE，0个未解决问题。**13仓库文件、5私有文件SHA全部匹配，服务、CLI及三个测试与首轮保持一致。

CD01—05均核对fixed；45句口诀与独立标准表逐句一致。03→04按题目槽位比较，只有预期正文/答案/解析和相应语义键变化；前像、scope、保护摘要一致。原588题ID全保留，rules不变，语义键不匹配0。124材料/354考点/648题、118ready/6needs_confirmation及六缺项保持。新增独立SQL复读脚本经只读审阅，reviewer未执行或连接生产。

已核对封套SHA`cfef264e30c115e96932f9829d395c419f0adeefb15863ed31e2ae6d29ab58c8`和内部content/receipt摘要`a42f65b5f003c1a14ab511ff8b05ab4a96c5f3f8bc1371efc7fece4282962e19`。首轮本人34PASS继续适用，未重复未变更服务测试。生产干跑/apply/独立复读和最终文档闭环仍由主会话执行；API/UI与原生验收不在本结论范围。

## 9. 第三轮生产文档收尾复核

固定[snapshot04](catalog-details-20261207/snapshot04.json)的23仓库文件、10私有文件SHA全匹配；代码/content04相对snapshot03未变。Reviewer结论：**APPROVE，0个已确认问题。**五份0600安全回执绑定同一内部content摘要，支持干跑零提交、正式提交后verified、重复apply幂等及独立SQL完整后像一致。

Feature001/014、Behavior、Architecture、UI、测试策略、Spec/索引、ISS和部署记录的124/354/648、118ready/6needs_confirmation一致；数据库交付与API/UI尚未实施、完整Spec APPROVED/active、来源缺口PARTIAL及原生/真机未验明确区分，历史126和旧采样已标时间。audit排除coverage游标及Child三个字段边界明确。577个相对链接全部存在。

本轮reviewer未连接生产、未修改文件、未重跑未变更代码测试；生产结论依据固定安全回执，API/UI及指定原资料缺口继续保留。至此数据库切片内容、实现与文档关闭项无未解决问题；本节仅持久化其实际回传，不变更被审查实现或批准范围。
