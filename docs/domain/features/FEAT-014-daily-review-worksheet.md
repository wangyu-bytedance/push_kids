# FEAT-014 — 今日复习题单

当前目录修订 `FEAT-014-CURRENT-20261207-CATALOG-02` 已生产执行：删除旧80份学习复习计划、748项及旧449反馈、历史链接、题单/选题和备题，重建126份零进度Review与队列投影。首检按固定蓝图从2026-12-08分批释放至2027-01-24；每日30分钟和既有公平选择/返场政策保持。冻结时新材料不可领取，verified/解冻同事务激活；写后采样queued125/running1，完整题库与缺图内容验收仍PARTIAL。报表读取可按现有流程重新产生当前空计划头，不代表旧计划保留。[已交付Spec](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md) · [执行证据](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)

- 已知边界：staged-20 的“数的分与合：6、7分成两部分并合回原数”可在已有 6 时建第二份进度。题单按已确认进度出题，该输入仍可能出现两份复习。[对应回归与验证](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)

- Current revision: `FEAT-014-CURRENT-20261207-CATALOG-02`。048 正常承载 100% 流量，题库开启；本次目录写入未变更开关。045 曾零流量交付普通分合进度复用，其隔离测试中，家长确认 6 和 7 的分解后，今日安排一份分合复习，备选题可来自两次确认的考点。该项真实云端题单及缩零恢复验收不由本次目录读取代替。[生成与数学复习 Spec](../../../specs/completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) · [045 历史发布记录](../../deploy/releases/20261130-knowledge-generation-backend.md) · [048 当前发布记录](../../deploy/releases/20261207-core-and-catalog-backend.md)
- 产品负责人确认前端 0.1.21 已设为体验版，微信审核和正式发布状态待核验。043 零流量灰度交付同服务备题。[前端发布记录](../../deploy/releases/20261116-client-0.1.21-upload.md) · [同服务备题 Spec](../../../specs/completed/FEAT-001-FEAT-014-IN-SERVICE-REVIEW-RUNNER.md)
- Owners: `review_worksheets`（当日题单）、`planning`（当日计划）、`knowledge`（已确认题库）；UI 见 [UI-001](../../design/frontend/ui/UI-001-parent-miniapp.md)。
- Scope: 让家长拿到今天可以直接问孩子的复习题。正式学习保存、复习安排和家长反馈仍由 [FEAT-001](FEAT-001-push-kids-mvp.md) 负责。

## 家长流程

开启新题库后，展开「复习安排」即可进入「今日复习题」。题单显示题干和对应知识点，按题展开答案与解析。各复习卡直接展示已确认的要点、考点，可单独查看全部有效建议题。同家庭 viewer 可查阅。家长继续使用原按钮记录知识点复习反馈，当日已完成的有效题仍可打开。

备题随草稿、手动录入确认或获批历史批次自动排队。失败时 editor 和 manager 可以通过知识点的题目入口在限额内重试。题单读取只抽样并保存当日选择。

## 范围、状态与外部处理

- 一个家庭的每个孩子每天（上海时区）共享一份题单。只从已固定、仍有效的所选学习型计划项分配题目，每个覆盖项一道，最多六道；科目优先各取一个，再按计划顺序补齐。完成、部分完成或巩固不换题；取消安排、另择日、停用科目、删除或知识替代会隐藏相关题目，归档和删除中的档案则暂停整份题单的访问。题单只在当天可读；页面保持前台跨过上海零点，也会清空原题和草稿。
- 今日通过 dashboard 的能力字段启用入口。新客户端用 `GET /api/v1/children/{child_id}/review-worksheets/today` 查摘要或带 `include_questions=true` 查详情；两者携带当前日和计划 ID，并校验家庭与档案范围。选题通过子档案事务和同日每知识点唯一键保存。
- 候选包含已生效的历史题和当天新增的题。有效已选题同日保留，有空位才继续挑题。后续复习先轮换考点，再减少重复出题。使用近 90 天内最近八次抽取记录。按知识点读取候选和浏览全部建议题均走题库索引。
- `PUSH_KIDS_REVIEW_MATERIALS_ENABLED` 开启新路径。原 `PUSH_KIDS_REVIEW_WORKSHEETS_ENABLED` local-only 实现保留作切换验收期间的回退路径，owner 为 `review_worksheets`。完成新版云交付并验证回退窗口后清理旧现场拟题及专用 worker，另见原基线证据。

## 变更和证据

- [FEAT-014-SPEC-01](../../../specs/active/FEAT-014-DAILY-REVIEW-WORKSHEET.md) 与 [ARCH-20261114-REVIEW-WORKSHEET-01](../../architecture/decisions/ADR-DAILY-REVIEW-WORKSHEET.md)；[DREV-20261114-REVIEW-WORKSHEET-01](../../design/frontend/snapshots/UI-001/DREV-20261114-REVIEW-WORKSHEET-01/APPROVAL.md) 已批准。
- [本次题库与抽样 Spec](../../../specs/completed/FEAT-001-FEAT-014-KNOWLEDGE-EXAM-QUESTIONS.md)。[本地现场生成基线证据](../../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md) 继续作为旧流程的验证记录。
