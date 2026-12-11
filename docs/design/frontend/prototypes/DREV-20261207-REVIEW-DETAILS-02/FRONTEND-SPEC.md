# DREV-20261207-REVIEW-DETAILS-02 — 复用现有卡片与题目页

Superseded by: 2026-12-07用户改为保留旧前端/旧接口，[Spec01历史](../../../../../specs/rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)已取消，[Spec02 DONE](../../../../../specs/completed/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)记录撤回与兼容核验。以下原设计批准和旧Spec路径保留冻结历史；当前不实施本UI。

- Status: APPROVED
- Approval: 产品负责人于2026-12-07本聊天明确“批准复用 Spec01 + Architecture01 + DREV02，按这个方案实施。”；冻结index.html、120份精确视口及36份辅助导出SHA。
- Task: [REUSE-DETAILS-SPEC-01 / ARCH-01](../../../../../specs/active/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS.md)
- UI-001；已批准FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；无例外。
- [交互原型](index.html) · [十态六主题双视口/SHA](../../snapshots/UI-001/DREV-20261207-REVIEW-DETAILS-02/APPROVAL.md)

复用现有要点/考点卡片，在考点名称下显示具体规则和例子。报表每条增加“查看明细与题目”，沿现有导航进入knowledge-questions页；该页先展示同一材料模板，再显示原题目和答案开关。今日复习和记录原有题目入口同样进入这一页。无新的运行时详情页、平行controller或答题系统。

目录保持原标题/次数/日期/调整及分页，不新增大段摘要或原位练习；正文长时在原题目页自然滚动。一份材料/页，以显式资料上一页/下一页替换；题目的原加载更多和答案开关独立。来源缺口按实际材料保留，既有正文不因缺题或失败而消失。空材料、单独加载/错误重读和只读状态明确。

原型使用合成例子演示布局及导航，不复制儿童数据库正文，不声称代表全部知识范围。报表入口可点到现有题目页构图，答案仍可展开；返回保留当前主题。设计覆盖inventory/details/answer/record/today/loading/error/missing/readonly-long/empty十态，六主题从权威registry派生，390×844、430×932。主导出为120份精确视口截图，另有明细/答案/长文三态36份完整滚动辅助图及SHA，不能代替原生验收。

卡片/页头/控件沿现有语义token与视觉层级，无新插画、色系或框架；正文至少14px、触控44px，长中文自然换行，不隐藏横向溢出。viewer无写操作，错误不靠toast独占提示。原编辑表单、反馈、调整菜单和答案逻辑均继续复用。

此候选批准后，只接管旧DREV01尚未实施的明细区域与入口；旧批准源/96导出不改写，仅追加Superseded by指针。原生六主题/双视口节点、截图、真实动作、系统大字、读屏及真机均待实施后实际记录。
