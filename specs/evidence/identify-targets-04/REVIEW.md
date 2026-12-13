# IDENTIFY-TARGETS-04 独立评审与处置

2026-12-13 · R2 · REVIEW-20261028-01 · [批准的 Spec](../../active/FEAT-001-IDENTIFY-TARGETS.md) · [执行证据](EVD.md)

主会话汇总 reviewer（review_targets）独立只读评审。基线 a05852bb20a1642b7892652f30d4b6835e05efd7。采用 git tree 和按路径计算的哈希固定评审对象，工作区同时存在的其他改动未纳入。01、02、03 的前置改动沿用对应独立证据。本轮不授予云交付或真实材料准确性结论。

## 首轮 REQUEST_CHANGES

[快照一](snapshot-01.sha256) 63 项，tree 2b1f32846c2e8b3434a91da71985052850642032。0 BLOCKER / 1 MAJOR / 0 MINOR。Reviewer 在隔离版本复验 test_learning_groups、test_question_first、test_staged_analysis 共 104 passed，test_identify_id_first、test_learning_page 共 60 passed，另以合成模型复现以下问题。

- [TARGETS-R1-01](../../../docs/quality/issues/ISS-20261213-IDENTIFY-TARGETS.md) · MAJOR · introduced。首轮 learning_groups.py 第 199 行在局部纠正后强制使用旧候选名称。拼音认读初读被误归为汉字拼写后，正确补丁两次校验失败，触发回退和省略，未进入二审。Owner 为主会话。
- 修复时仅对服务端纠正范围内的标题允许重新判断，仍做成员、来源、冲突、科目和身份校验，原图二审。补充三种纠正及未点名项的保护回归。低置信度不同作品冲突也已单测并修正。

## 范围与必要性

|路径|核对内容|
|---|---|
|learning_page.py、learning_groups.py|修改逐题提示和归并、标题及冲突校验，保持现有证据结构|
|pipeline.py、stage_contracts.py|传入题目和限定的可纠正成员，隔离检查点|
|worker.py|仅保留前置学习照片身份绑定写入，未带入错题改动|
|test_learning_groups.py、test_question_first.py、test_staged_analysis.py|归并、隔离、跨页、重复、纠正和版本回归|
|Feature、Behavior、Architecture、TEST-STRATEGY、deploy|当前逻辑、回退、验证与未发布状态|
|ISS、REG 与索引，Spec、STATUS、README、EVD、快照|复现、回归与验收记录|

上述文件在对应职责内，首轮未发现无关新增、错误放置、重复实现或可安全删除项。前端、公开协议和持久化表结构无本轮增量。

## 增量复评

[快照二](snapshot-02.sha256) 66 项，tree a6d377623b990016604a8d058cf762030a38ada0。 第二轮 REQUEST_CHANGES，原问题部分修复。独立评审确认全部 66 项哈希与隔离测试文件一致，四组测试 130 passed。单项改名可复核，但纠正两个误读题目并合并时，服务端仍按原候选判断冲突，未进入二次复核。经合成回放复现。

主会话增加诗名与英语句型修正后归并的回归，以及修正后题名冲突的反例。纠正范围内改用修正证据核对诗名并执行二审。原题号、证据归属、未点名项、不同科目及已验证身份仍受保护。详见[复验记录](EVD.md)及[回归用例](../../../docs/quality/regressions/REG-20261213-IDENTIFY-TARGETS.md)。

[快照三](snapshot-03.sha256) 67 项，tree a24017a473b30c74e0ce476bb4d7a1ad67e0c703。第三轮 **APPROVE**，0 个新增已确认问题，无阻塞。TARGETS-R1-01 已修复。67 项哈希与隔离 Python 文件匹配。Reviewer 复验四组测试 133 passed，git diff --check 通过。两种 should_merge 修正均保留原题证据、二审和未点名笔顺，修正证据仍冲突时拒绝合并。8 个增量文件（学习归并、两份测试、架构、ISS、REG、EVD 和快照）均必要且位置正确。

真实模型与 MySQL 由主会话验证。全仓、生产发布、原生及家长内容验收未在本轮执行。用量与可比收益 NOT_MEASURED。
