# DREV-20261212-UI-INTERACTION-06 — 提示删除与日程操作顺序

- Status: AWAITING_APPROVAL
- Task Spec: [UI-INTERACTION-SPEC-06](../../../../../specs/active/UI-20261212-FUTURE-REVIEW-NOTICE.md)，DRAFT。
- Approval: PENDING；浏览器批注确定删除目标，06尚待具名确认。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03，已批准。
- Visual direction: 沿用05六主题与Operate页面；删除日期提示，并将日程右侧改为「＋ 添加 → 最右侧折叠箭头」。
- Source: [可交互稿](index.html) · [可编辑模板](source.html) · [生成器](render.py)。默认打开S03-zero，直接展示本条批注效果。
- Matrix: registry六主题 × 390×844/430×932 × future/zero/nonzero/loading/error/viewer，共72组；首屏与滚动到底144张PNG。
- Source/export SHA: [固定manifest](../../snapshots/UI-001/DREV-20261212-UI-INTERACTION-06/APPROVAL.md)。
- Checks: [离线检查](checks.json)；只覆盖该场景设计，不代表原生/真机或云端验收。

本稿从05固定源生成，删除`${state.future?note(...)}`，日程标题行按「标题/数量 → ＋ 添加 → 折叠箭头」排列。标题区与箭头分别为同级button，共用原scheduleToggle；添加为独立同级button，不触发折叠。44px箭头触区位于最右侧，DOM/键盘顺序同视觉；viewer无添加但保留最右箭头。其他两折叠、日程正文、每日任务及底部导航保持，无替代日期卡或补偿间距，不改复习计划。

其他今日场景凡展示日程标题均使用同一新顺序，其余区域与记录/设置/错题沿用[05组合包](../DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)原范围；本次不重新批准独立3B设计。04/05固定证据不改写。当前生产已无日期提示，但日程按钮仍为旧顺序；本次尚未改生产，顺序调整须06批准后接入原组件。
