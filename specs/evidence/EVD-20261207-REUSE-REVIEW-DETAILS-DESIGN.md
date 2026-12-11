# 复用详情与题目 — 设计准备证据01

- 日期：2026-12-07；任务：[REUSE-DETAILS-SPEC-01 / ARCH-01](../rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)；状态AWAITING_APPROVAL。
- 用户需求：复用现有功能显示规则、例子，让报表每条可以查看明细和题目。需求已授权，具体新交互/Spec/DREV仍待确认。
- 基线HEAD `566d3d257f569aa715f6a985faddc3c9bfe43cc7`；保留之前数据维护/改期的未提交工作。
- 本次仅只读调查、Spec与设计准备，无生产代码/功能测试/数据库/平台发布修改。

## 调查与推荐

读取Feature001/014、现有Spec01、UI-001、FDB/FEC、开发协议/编码约束及实际review-material/knowledge-questions/inventory/todo-card、knowledge材料/题目路由、查询/序列化及pagination。

确认原卡片已显示要点/考点并有编辑表单，但只读materialView丢rule/example；原题目页已有取题/答案/翻页/重试/scope保护。重建材料knowledge-bound，没有submission_id，不能把报表一概导航到原提交详情。推荐原模板补字段，原题目页承载完整材料及原题目，报表只接原导航；同knowledge owner补知识维度分页与materialId单份读取，不重建题目接口或新增运行时页/组件/控制器。

新方案将原Spec01的报表原位展开改为既有题目页导航，属于可见交互变化；仓库AGENTS和开发协议要求具体Spec + DREV确认。已准备新候选供最后确认，未把本次“复用”需求自动追认为未见过的修订批准。前项数据库交付与六来源缺口不变。

## 实际设计检查

| 命令/检查 | 实际结果 |
| --- | --- |
| `uv run python docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/render.py` 首次 | FAIL：当前项目环境未装playwright；非产品/行为Red |
| `uv run --with playwright python docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/render.py` | PASS，六主题来自registry、两视口来自frontend_viewports；120精确视口PNG +36滚动辅助图/SHA |
| 首次指定manifest校验 | FAIL：沿用旧生成器格式缺Frontend spec path、Export manifest表头，且全页图不是精确视口。只修新候选生成器，不改旧批准清单/源/96导出 |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md --allow-pending --check-current-policy` | PASS：DESIGN_EVIDENCE_VALID；候选校验非批准 |
| 设计HTML几何 | 120场景全部横向溢出0、可见button/summary热区小于44px为0 |
| 人工图像核对 | 查看original/details390×844及midnight/inventory430×932，文字/入口/层级可见；不把两张采样冒称全部原生验收 |
| `uv run ruff check docs/design/frontend/prototypes/DREV-20261207-REVIEW-DETAILS-02/render.py` / 同路径`ruff format --check` | PASS；format首轮有3处排版差异，修正后1文件已格式化 |
| Chromium交互设计检查 | 报表、记录、今日三入口均可打开同一页构图并返回原入口；明细上一/下一页不改变展开的题目答案；pageerror=0，仅证明原型 |
| `git diff --check`、相对引用与旧哈希 | PASS；139相对链接无缺失；前项6份生产/测试文件哈希未变、旧批准index及96PNG SHA匹配；新36滚动辅助SHA匹配 |

自包含index.html源SHA `54cc26d63db087cacae4c52b5dd190e6e31257de5ff3471355836e0d3408b770`；[精确视口/SHA清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md)，滚动辅助SHA见同目录scroll-exports.json。设计使用合成内容，无儿童正文/凭据。旧DREV01批准index与96PNG未改。候选阶段曾修正返回入口和资料上一页的原型行为，重新导出后再次校验；未借旧导出声称新源通过。

生产实现、诚实行为Red/Green、两库集成/规模、完整前端回归、六主题原生/真机/读屏、独立R2实现评审、后端部署与客户端上传均NOT_RUN；尚未获得本具体修订确认，不能预先实现或宣称已交付。

Spec保持AWAITING_APPROVAL/active。当前Feature/Behavior/Architecture/UI生产事实仍为数据库补充已交付、展示增量未实施；本轮不改写成运行时已支持。索引和前项接续说明已同步，无当前事实冲突。
