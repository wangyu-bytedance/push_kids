# FEAT-014 — 今日复习题单

2026-12-12 · `FEAT-014-20261212-EDU-01` · [隔离联调](../../../specs/evidence/education-20261212/EDU-10/INTEGRATION-04.md)，仅本地。今日计划与待办读取同时识别合法 `cn:`、`cn2:` 规范身份，格式无效的标识不作规范身份展示。家长确认的合成学习发生可进入原复习计划，错题标订正和撤回不会新增复习、反馈或队列。题单仍按原知识与题目取题。字词表取材和请求重放尚未接入题单。

2026-12-12 · `FEAT-014-20261212-3456-01` · [本地后端证据](../../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)，未交付。

错题 3B 使用正常排期的有效性规则。确认已学时沿用原有复习进度。存在有效后续安排时，即使今天已完成或未进入今日题单仍为「待复习」。没有有效安排时显示「录入」。题单、预算、反馈和排期算法不变。

2026-12-12 · `FEAT-014-STATE-20261212-FOCUSED-REVIEW-01` · [本地修订](../../../specs/active/FEAT-001-FEAT-014-FOCUSED-REVIEW.md)调整今日复习卡。知识点下优先显示最多 3 个已涉及考点，展开读取稳定分页，缺失时不推断已学内容。材料准备失败不阻断反馈。题单入口、已选题、答案、原始材料权限及排期政策保持。没有新增报表逐题操作。关联错题仍依赖第 3 项。未上传。[复习验证](../../../specs/evidence/design-intake-20261212/focused-review-implementation/README.md)

今日安排数据修订 `FEAT014-DATA-20261208-ADD-THREE-02` 已生产交付：原3complete保持，追加三科各1pending，总6项/30分钟、待复习15分钟；原卡片/题目服务独立只读核验3张卡/14道完整题目，旧picks/反馈及其他家庭保护一致。无新增题单/前端/API/Schema或运行时发布；Spec02 DONE/completed，原题目页沿用，HTTP/原生/真机/家长review未验。[交付证据](../../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md)

此前交付目录修订 `FEAT-014-CURRENT-20261207-REUSE-DETAILS-02`：保留旧前端的要点/考点名称及查看题目入口，答案/解析、题目分页和原scope保护保持。Spec01 的完整正文区、报表新入口和两个新 GET 未发布，现已撤出；本轮不修改题单抽样、反馈、学习确认或排期。原数据切片已DONE：124材料/354考点/648题，118ready/6needs_confirmation，六项资料缺口令内容验收PARTIAL。原查询服务在生产只读事务中核验全部摘要、题干/答案/解析和考点关联，无数据写入；客户端209文件匹配0.1.23上传清单，未新增上传/部署。HTTP/真机未执行。[Spec02](../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md) · [证据](../../../specs/evidence/EVD-20261207-OLD-REVIEW-PATHS.md)

16:21改期的历史采样为126份首检、今日3项/15分钟和题单3题成功，材料118ready/5needs_confirmation/3failed；这些是当时状态，不能代替上方当前库存或本次界面验收。30分钟和确定性排期政策未改，旧清理事实保持。[今日启动历史](../../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md) · [原清理历史](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)

- 已知边界：staged-20 的“数的分与合：6、7分成两部分并合回原数”可在已有 6 时建第二份进度。题单按已确认进度出题，该输入仍可能出现两份复习。[对应回归与验证](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)

- Current revision: `FEAT-014-20261212-EDU-01`（本地），`FEAT-014-CURRENT-20261207-REUSE-DETAILS-02`（已交付）。048 正常承载100%流量是前次官方核验状态，本轮未部署或修改开关；题库内容与旧接口兼容性按上方证据核验。045曾交付普通分合进度复用，其真实云端题单及缩零恢复验收不由本次复读代替。[生成与数学复习 Spec](../../../specs/completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) · [048 发布记录](../../deploy/releases/20261207-core-and-catalog-backend.md)
- 产品负责人确认前端 0.1.21 已设为体验版，微信审核和正式发布状态待核验。043 零流量灰度交付同服务备题。[前端发布记录](../../deploy/releases/20261116-client-0.1.21-upload.md) · [同服务备题 Spec](../../../specs/completed/FEAT-001-FEAT-014-IN-SERVICE-REVIEW-RUNNER.md)
- Owners: `review_worksheets`（当日题单）、`planning`（当日计划）、`knowledge`（已确认题库）；UI 见 [UI-001](../../design/frontend/ui/UI-001-parent-miniapp.md)。
- Scope: 让家长拿到今天可以直接问孩子的复习题。正式学习保存、复习安排和家长反馈仍由 [FEAT-001](FEAT-001-push-kids-mvp.md) 负责。

## 家长流程

开启题库后，展开「复习安排」即可进入「今日复习题」。题单显示题干和对应知识点，按题展开答案与解析。各复习卡展示原要点、考点名称，可经原入口查看有效建议题；本轮不增加独立材料正文分页。同家庭viewer可查阅。家长继续使用原按钮记录知识点复习反馈，当日已完成的有效题仍可打开。

备题随草稿、手动录入确认或获批历史批次自动排队。失败时 editor 和 manager 可以通过知识点的题目入口在限额内重试。题单读取只抽样并保存当日选择。

## 范围、状态与外部处理

- 一个家庭的每个孩子每天（上海时区）共享一份题单。只从已固定、仍有效的所选学习型计划项分配题目，每个覆盖项一道，最多六道；科目优先各取一个，再按计划顺序补齐。完成、部分完成或巩固不换题；取消安排、另择日、停用科目、删除或知识替代会隐藏相关题目，归档和删除中的档案则暂停整份题单的访问。题单只在当天可读；页面保持前台跨过上海零点，也会清空原题和草稿。
- 今日通过 dashboard 的能力字段启用入口。新客户端用 `GET /api/v1/children/{child_id}/review-worksheets/today` 查摘要或带 `include_questions=true` 查详情；两者携带当前日和计划 ID，并校验家庭与档案范围。选题通过子档案事务和同日每知识点唯一键保存。
- 候选包含已生效的历史题和当天新增的题。有效已选题同日保留，有空位才继续挑题。后续复习先轮换考点，再减少重复出题。使用近 90 天内最近八次抽取记录。按知识点读取候选和浏览全部建议题均走题库索引。
- `PUSH_KIDS_REVIEW_MATERIALS_ENABLED` 开启新路径。原 `PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED` local-only 实现保留作切换验收期间的回退路径，owner 为 `review_worksheets`。完成新版云交付并验证回退窗口后清理旧现场拟题及专用 worker，另见原基线证据。

## 变更和证据

- [FEAT-014-SPEC-01](../../../specs/active/FEAT-014-DAILY-REVIEW-WORKSHEET.md) 与 [ARCH-20261114-REVIEW-WORKSHEET-01](../../architecture/decisions/ADR-DAILY-REVIEW-WORKSHEET.md)；[DREV-20261114-REVIEW-WORKSHEET-01](../../design/frontend/snapshots/UI-001/DREV-20261114-REVIEW-WORKSHEET-01/APPROVAL.md) 已批准。
- [本次题库与抽样 Spec](../../../specs/completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)。[本地现场生成基线证据](../../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md) 继续作为旧流程的验证记录。
