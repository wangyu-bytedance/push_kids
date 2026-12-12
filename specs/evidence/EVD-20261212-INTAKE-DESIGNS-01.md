# 第 1、2、4 项离线设计候选验证

- spec_revision: CANONICAL-KNOWLEDGE-SPEC-01 / AUTO-INTAKE-SPEC-01 / FOCUSED-REVIEW-SPEC-01
- subject_revision: DREV-20261212-CANONICAL-KNOWLEDGE-01 / DREV-20261212-AUTO-INTAKE-01 / DREV-20261212-FOCUSED-REVIEW-01
- 基线提交：`960bb9e2b0c1cc1ca9cf369910f4659749b8294d`。同一工作区另有其他会话未提交变更，本记录仅覆盖下列候选源。
- 时间：2026-12-12，Asia/Shanghai
- 状态：APPROVED。2026-12-12 用户明确回复“批准这三份设计，按稿实施”，批准上列三个 Design Revision。浏览器结构与操作验证 PASS，视觉复核 PARTIAL。星际主题底栏示意差异保持记录，生产沿现存底栏材质。原生、真机、正式实现和发布均 NOT_RUN。
- 本切片仅新增设计目录和本证据，不修改生产代码、Spec、共享索引或已批准的导航快照。

## 候选与版本

| 任务 | 可编辑、可交互离线源 | 源 SHA-256 | 状态/主题/视口组合 |
| --- | --- | --- | --- |
| 1 | [知识身份与教材](../../docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/index.html) | `4c83866eb8a640f0415a790c761311ba505199f52fb00d62d4477b59df289056` | 11 × 6 × 2 = 132 |
| 2 | [上传与保存](../../docs/design/frontend/prototypes/DREV-20261212-AUTO-INTAKE-01/index.html) | `9d658c3919de75ceb0909ff58570ebb8f46183e0f1cadc5aff20ff63d7a88b4b` | 19 × 6 × 2 = 228 |
| 4 | [知识与考点复习](../../docs/design/frontend/prototypes/DREV-20261212-FOCUSED-REVIEW-01/index.html) | `9f11017fbd1c444fbfc9e3677bb96ef419810f049884c6a5b05aa489aace3275` | 13 × 6 × 2 = 156 |

对应 [知识 manifest](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-CANONICAL-KNOWLEDGE-01/APPROVAL.md)、[上传 manifest](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-AUTO-INTAKE-01/APPROVAL.md)、[复习 manifest](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-FOCUSED-REVIEW-01/APPROVAL.md)逐张绑定 PNG 文件、状态、主题、390×844 或 430×932、1× 和 SHA-256。共 516 张，使用现有六主题权威注册表。三份 manifest 已仅更新批准字段，源及导出 SHA-256 保持原值。

[原始风格总览](design-intake-20261212/overview-original.png)与[深海夜色总览](design-intake-20261212/overview-midnight.png)供确认页面层级，[六主题联系表](design-intake-20261212/theme-contact.png)用于跨主题目视复核。图片为浏览器截图与组合示意，不能替代原生截图。

## 执行及结果

| 检查 | 实际命令或方法 | 结果 |
| --- | --- | --- |
| 构建、交互、全状态尺寸与导出 | `python3 -B docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/render.py` | PASS。Chrome 158.0.8127.108，516 个组合，[结构结果](design-intake-20261212/verification.json)无错误 |
| 主路径和键盘 | 导出脚本在两视口分别执行候选选择、私有补充、教材保存、空输入、取消相册、裁剪、保存重试、切孩子草稿隔离、展开考点、原图、答案展开、反馈和只读。检查弹层背景隔离、Tab 留在模态、Escape 关闭与焦点返回 | PASS |
| 触区、字级和横向边界 | 每个组合检查实际按钮、输入、选择器的宽高 ≥44px，正文与关键说明 ≥14px，容器和文档无横向溢出 | PASS。仅浏览器逻辑像素，原生待验 |
| 离线边界 | 捕获 pageerror 和请求，允许 file/data，拒绝任何网络请求 | PASS，无运行错误或外部请求 |
| 三份证据校验 | 分别执行 `python3 -B tools/validate_design_evidence.py --manifest <对应 APPROVAL.md> --allow-pending` | 三份均 DESIGN_EVIDENCE_VALID |
| 批准后的严格证据校验 | 2026-12-12 仅更新审批字段后，分别执行 `python3 -B tools/validate_design_evidence.py --manifest <对应 APPROVAL.md>`，不带 allow-pending | 三份均 DESIGN_EVIDENCE_VALID，源与导出未改 |
| 生成脚本静态检查 | `uv run ruff check docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/render.py docs/design/frontend/prototypes/DREV-20261212-CANONICAL-KNOWLEDGE-01/overview.py` | PASS |
| 生成脚本格式 | 同两文件 `uv run ruff format --check` | PASS，2 files already formatted |
| 六主题视觉复核 | 原始和夜色完整总览、六主题三主界面的 18 张联系表 | PARTIAL，发现下述星际底栏问题 |
| 文本颜色配对 | [96 个状态组合](design-intake-20261212/contrast-review.json)，前景与透明祖先背景合成，普通文本4.5:1、大字3:1 | 正文、表单、卡片与错误提示未发现低于目标的纯色配对。星际底栏两种文字失败 |
| 原生、真机、读屏、照片权限、真实键盘、包体和运行性能 | 尚未修改生产页面，未进行这些验收 | NOT_RUN |

候选工作中先补出模态焦点返回和孩子草稿隔离的失败用例，再修正离线演示并重跑。生成脚本的未排序/未用导入和长行格式已修正。上表结果绑定最终列出的三份源。业务后端和原生客户端测试不在本切片范围内。

## 已确认的候选问题

离线模板底栏误消费 `pk-nav-bg`。星际该值为 `#192953`，未选文字 `#52658c` 为 **2.43:1**，选中文字 `#3047a1` 为 **1.71:1**。生产既有 `custom-tab-bar/index.wxss` 使用 `pk-white-wash`，星际为 `#f7faff`，同两文字分别 **5.58:1** 和 **7.90:1**。

此差异限于设计稿底栏示意。卡片、表单、页头和业务正文不使用该深色背景，生产底栏文件未被本切片修改。父会话已获知并要求当前锁定稿暂不改源或哈希，由其向用户说明并取得局部更正安排后再处理。未自行生成新 Design Revision。

配对计算未涵盖页头插画中每个像素、非文字边框、禁用态和原生渲染，不能据此宣称全面可访问性验收通过。浅色表单边界和未选单选圆环仍须结合最终原生操作验证。

## 接续要求

父会话已取得三稿视觉批准，当前源和导出保持原字节，生产沿现存底栏材质。第 3 项错题集尚未接入，当前主界面保留原日程 Tab，不显示无真实来源的错题数量或入口。实际考点分页、后端收据、教材覆盖、服务失败、真实权限、家庭切换和进程恢复必须以正式实现及其测试另验。

本切片无云端交付或运行时行为变更，Feature、Behavior Catalog、Architecture 和 UI current-state 无需提前改写。相关 Task Spec 保留 active，由主代理记录设计确认、实际实施、测试与后续交付状态。

