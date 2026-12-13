# DREV-20261212-UI-INTERACTION-06 — 提示删除与日程操作顺序

- Status: APPROVED
- Task Spec: [UI-INTERACTION-SPEC-06](../../../../../specs/active/UI-20261212-FUTURE-REVIEW-NOTICE.md)，APPROVED。
- Approval: 项目用户 / 2026-12-13；本会话在前两轮Spec06/设计06审阅后指令「基于现在的状态，按照spec 修改前端」，续接实施当前06组合；固定index SHA 0b44520e58dbdc915fdb4919349c205fcd7c519389e5630c7161758f25d9e3f5。设置空态新稿另行处理。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03，已批准。
- Visual direction: 沿用05六主题与Operate页面；删除日期提示，并将日程右侧改为「＋ 添加 → 最右侧折叠箭头」。
- Source: [可交互稿](index.html) · [可编辑模板](source.html) · [生成器](render.py)。默认打开S03-zero，直接展示本条批注效果。
- Matrix: registry六主题 × 390×844/430×932 × future/zero/nonzero/loading/error/viewer，共72组；首屏与滚动到底144张PNG。
- Source/export SHA: [固定manifest](../../snapshots/UI-001/DREV-20261212-UI-INTERACTION-06/APPROVAL.md)。
- Checks: [离线检查](checks.json)；只覆盖该场景设计，不代表原生/真机或云端验收。

本稿从05固定源生成，删除`${state.future?note(...)}`，日程标题行按「标题/数量 → ＋ 添加 → 折叠箭头」排列。标题区与箭头分别为同级button，共用原scheduleToggle；添加为独立同级button，不触发折叠。44px箭头触区位于最右侧，DOM/键盘顺序同视觉；viewer无添加但保留最右箭头。其他两折叠、日程正文、每日任务及底部导航保持，无替代日期卡或补偿间距，不改复习计划。

其他今日场景凡展示日程标题均使用同一新顺序，其余区域与记录/设置/错题沿用[05组合包](../DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)原范围；本次不重新批准独立3B设计。04/05固定证据不改写。2026-12-13已按批准在原日程组件实现新顺序；日期提示此前已无，无重复生产修改。96组原生呈现和12组handler桥接通过见[实施证据](../../../../../specs/evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)，真实设备未验，未云交付。
