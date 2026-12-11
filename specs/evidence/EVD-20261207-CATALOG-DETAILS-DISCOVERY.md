# EVD — 逐项复习明细：只读调查与设计候选

- Date: 2026-12-07，上海时间。
- Task: [CATALOG-DETAILS-SPEC-01](../completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)，READY_FOR_REVIEW；没有实施批准。
- Source baseline: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`；调查前工作树已有上一改期任务的代码、测试和文档差异，保留不覆盖。
- Method: 主会话完成只读调查和候选文档/设计。尚无实施切片，不派实现者；独立R2评审在批准实现并固定快照后执行。成本收益NOT_MEASURED。

## 生产内容核对

使用原维护入口的受控连接，显式`SET TRANSACTION READ ONLY`；没有调用reset/reschedule apply、业务写入口或模型生成。限定原目录回执的family/child与126新ID，查询知识≤127、同域当前知识≤501、材料≤505、题目≤3025；这些上限为本次固定清单审计，不是新公共读取API。

私有脚本：`/Users/bytedance/.codex/visualizations/2026/12/07/01a25011-0c93-7a91-8bb5-24f87a56ac9d/inspect_catalog_details.py`。实际命令`uv run python <该路径>`最终exit0。

| 核对项 | 实际结果 |
| --- | --- |
| 原126 ID仍在 | 124；当前normal总量124；缺A01/B50，无新增ID；不自动恢复 |
| 材料 | 124；ready116、failed3、needs_confirmation5 |
| 考点 / 建议题 | 303 / 588；现存每项都有考点，但未做全量内容验收 |
| 无任何题 | 6项：A43、A61、B05、B08、B28、B54 |
| 缺示例 / 缺对应题 | 2个考点 / 9个考点 |
| 内容空泛反例 | 指定谚语未给正文、钟表“以库中原范围为准”、春晓“原范围保持”、发明“具体词原材料核定”，不能算可直接使用的知识卡 |

完整303考点/588题及按126编号逐项核对的Markdown仅私有0600保存；两条不存在项标为absent。审计JSON SHA-256 `22dbd75c520cf8317997a924fc7476915c78344c2c8460e4ace39254d6f3f265`。内容稿是现状核对稿，不是已补齐、家长批准或回填清单。

前两次脚本因旧清单126全部仍在的假设触发AssertionError，exit1；增加明确断言后定位knowledge_count为124，进一步只读确认缺两个ID。脚本随后允许显式标记不存在项，保留范围漂移，不写回恢复。最终成功不抹去前两次失败。

## 代码证据与设计

- `learning/catalog_import.py`保留短rules并创建knowledge-bound备题材料；record.summary仅是目录重建说明，KnowledgeItem.evidence为空，不代表已有完整知识卡。
- `planning/inventory.py`输出标题/次数/日期而无复习正文；`knowledge/review_queries.py:summaries`只聚合rules与point.label；`pages/submission/review-material.js:materialView`把rule/example舍弃。
- [DREV01](../../docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/FRONTEND-SPEC.md)为候选，六主题两档八态。导出结果与SHA在其APPROVAL.md；原生与真机NOT_RUN。
- 首次`uv run --with playwright python .../render.py`因Playwright自带浏览器未安装失败，未计通过；改用本机Chrome后结果在最终检查节登记。仅临时工具依赖，没有修改项目依赖清单。

## 未运行与收尾边界

生产实现、内容回填、pytest/npm实现回归、独立实现评审、原生/真机及两端发布均NOT_RUN：本修订待批准。仅允许现状读取、内容核对和候选方案，不改Feature/UI/Architecture当前正文为已实现。当前正文关于内容PARTIAL仍成立；124是本次实时存量，原126交付历史不改写。

Spec留active/READY_FOR_REVIEW；设计AWAITING_APPROVAL。本次文档链接/diff/设计哈希等检查结果在最终检查节登记，不把其他工作树既有证据记成本次通过。

## 最终检查

| 命令/检查 | 实际结果 |
| --- | --- |
| `uv run --with playwright python docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-01/render.py`，改用本机Chrome | exit0；96张设计导出，六主题×390/430×八态；横向边界和44px热区检查PASS_DESIGN_ONLY |
| `uv run python tools/validate_design_evidence.py --check-current-policy` | exit0，DESIGN_EVIDENCE_VALID |
| 逐份计算96导出的SHA-256并核对exports.json、主题/状态/视口组合唯一 | PASS；自包含index.html SHA-256 `6cdcd7ec0f25a4d9ce6a9475c92671534e803e0761152f6969a0a1baeca0cae4` |
| 新Spec/EVD/前端Spec相对链接目标存在；`git diff --check` | PASS |
| 私有逐项稿126个唯一编号、现存124、两项absent；私有JSON/Markdown/summary权限0600、审计SHA匹配 | PASS |
| 人工视觉检查原始390目录答案展开、夜色430记录态两张设计图 | 正文/例子/答案层级可读，无可见横向溢出；仅两张候选视觉检查，不代96张逐图或原生验收 |

本轮没有生产代码改动。Feature/Behavior/Architecture/UI当前事实核对：内容PARTIAL仍成立，本次新能力不提前写入；历史126交付与实时124区分记录在本任务，不篡改原交付回执。Spec索引新增待批准指针。尚未实施、回填和云端交付，因此不设DONE、不迁completed。
