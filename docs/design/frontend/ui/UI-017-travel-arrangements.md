# UI-017 — 出行安排

2026-12-12 · `UI-STATE-20261212-NAVIGATION-6B` · [DREV-20261212-TODAY-SCHEDULES-01](../snapshots/UI-001/DREV-20261212-TODAY-SCHEDULES-01/APPROVAL.md) 已批准。今日日程标明“出行”，选择后回到设置，接送没有练习入口。[第 5 项 Spec](../../../../specs/active/FEAT-001-TODAY-SCHEDULES.md) · [本地验证，未上传](../../../../specs/evidence/EVD-20261212-TODAY-SCHEDULES-01.md)

视觉增量 `UI-STATE-20261107-THEMES-02`：出行卡片继承DREV09装饰边框角色；时间、冲突与保存状态保持。[本轮EVD](../../../../specs/evidence/design003-20261107/README.md)记录原实现和自动检查。该修订随 0.1.19 开发上传，真机与完整原生状态矩阵待验。

当前呈现revision `UI-STATE-20261106-THEMES-01`：[DESIGN-002 Spec08 / Architecture01](../../../../specs/completed/DESIGN-002-GLOBAL-UI-CONSISTENCY.md)与DREV08已获用户“好的 按照以上方案落地”批准并实施，DREV06视觉方向保持。设置出行卡、日程及出行编辑弹层消费六主题角色；原始保留书包/台历装饰，新主题用已批准页头场景，旅行时段、冲突与只读规则不变。 六主题随 0.1.19 开发上传。真机与独立 Review 待验。[版本证据](../../../../specs/evidence/client-release-20261108/README.md)

- 2026-10-13设置出行卡接入书包路线装饰与统一纸面背景；日程保留台历插画，行为不变。SPEC-20261013-CARD-BACKGROUNDS-01，本地验收证据docs/quality/evidence/CARD-BACKGROUNDS-20261013.md；未发布。

- 2026-10-13本地视觉增量：日程页顶部采用纸面渐变与台历/时钟/叶枝插画；孩子切换、七天选择和出行冲突保持原行为。Design `DREV-20261013-RECORD-CALENDAR-ILLUSTRATIONS-01` 已批准，原生验收待补，未发布。详见 `docs/quality/evidence/RECORD-CALENDAR-ILLUSTRATIONS-20261013.md`。

- Status: `CURRENT_LOCAL / AUTOMATION_PASSED / NATIVE_ACCEPTANCE_PENDING`
- Related Feature: `FEAT-007`
- Related Spec: `SPEC-20260906-TRAVEL-02`
- Baseline: `FDB-20260906-02`
- Engineering contract: `FEC-20260906-04`
- Proposed design revision: `DREV-20260906-TRAVEL-01`
- Candidate prototype: `docs/design/frontend/prototypes/DREV-20260906-TRAVEL-01/index.html`
- Editable design source: `docs/design/frontend/prototypes/DREV-20260906-TRAVEL-01/index.html`
- Snapshot manifest: `local candidate render SHA-256 ed3d1348245f1c08730626600f8b9533847fd83aaec47ca23d2c6fc0e9fdd6ac；repository approval manifest still pending`

> 本 UI 于 2026-09-06 获用户批准，并已在当前本地工作树实现；旧 Figma waiver 仅作为当时历史。
> 尚未完成原生三视口、字体放大、键盘态与 iOS/Android 真机验收。

## Current local information architecture

```text
设置（当前孩子）
└─ 出行安排
   ├─ 上学 · 周一至周五 · 07:30–08:10 ›
   ├─ 放学 · 周一至周五 · 16:30–17:10 ›
   └─ 添加出行安排

今日内的日程安排（当前孩子、所选日期，兼容旧日程链接）
└─ 当天时间线
   ├─ 正常出行：名称 + “出行” + 时间
   └─ 冲突出行/日程：红色边界 + “时间冲突” + 冲突对象及重叠分钟数
```

## Implemented screen contract

| Screen/state | Visible contract |
|---|---|
| `G7 settings/content` | 在课外活动后增加独立卡片；副文案明确“只显示在日程” |
| `G7 settings/empty` | “还没有出行安排” + 单一“添加出行安排”操作 |
| `G7 settings/viewer` | 列表可读，新增/编辑/删除不可用并有只读说明 |
| `G8 form/create-edit` | 常用名称 chips、可编辑名称、7 天多选、开始/结束时间、保存；编辑态另有删除 |
| `G8 form/validation` | 名称为空、星期为空、结束≤开始时字段旁报错；失败保留输入 |
| `C4 calendar/normal` | 时间线显示“出行”，不出现“记录练习”链接 |
| `C5 calendar/conflict` | 顶部摘要冲突数量；冲突双方红色轻底/左边界/圆点并显示文字原因 |
| `calendar/loading-empty-error` | 共享面板独立加载、空态和错误重试。覆盖未知时保留已知项，隐藏假空态 |

## Conflict presentation

- 红色使用既有 `--pk-danger / --pk-danger-bg / --pk-danger-line`，不新增状态色。
- 颜色不是唯一线索：每个冲突项必须展示“时间冲突”，并列出冲突对象和重叠分钟数。
- 多重冲突时显示“与 2 项安排冲突”，展开或逐行列出对象；不得因空间省略全部对象信息。
- 当前实现逐行展示每个对象的名称、起止时间和重叠分钟数，并保留总数摘要。
- 过去的冲突仍显示冲突语义，但整体按现有 past 规则弱化，不能弱化到读不清。

## Form and interaction

- 快捷名称为“上学 / 放学 / 接送 / 自定义”；选择后仍可编辑名称，后端只保存普通字符串。
- 星期允许多选且至少一项；MVP 每周重复，不在 Sheet 中引入单次/例外日期模式。
- 结束时间必须晚于开始时间；跨午夜暂不支持。
- 保存中的按钮显示 pending 并阻止重复；恢复性失败保留全部输入；删除需要确认。
- 设置中的新增/编辑是唯一写入口；日程点击出行项切回设置并定位对应安排。

## Responsive, accessibility and privacy

- 按[当前视口矩阵](../FRONTEND-DESIGN.md#9-视口与适配)检查，普通页面不横向滚动。
- 触控目标 ≥44px，正文 ≥14px；星期在每个检查视口均完整显示。
- 冲突摘要和行项目有可读名称；不能只用红色、图标或振动表达。
- 名称最大 30 个 Unicode code points，安全换行；不进 URL、日志或 analytics。
- 地点、路线、接送人不在本 revision 收集，降低儿童行踪隐私风险。

## Design and evidence status

- HTML review artifact: created and visually reviewable.
- Historical external-tool evidence: 2026-09-06 blocked by tool limits; no longer a current dependency.
- Approval history: `2026-09-06 用户明确批准 SPEC-20260906-TRAVEL-01 + DREV-20260906-TRAVEL-01 + 全部日程项冲突范围`；当时 waiver 只保留为审计事实。
- Production implementation: current local working tree.
- Automated evidence: backend full suite 200 passed / 2 skipped；frontend full suite 107 passed；full Ruff check、format check、Mypy、ESLint、Mini Program validator (`pages=14`, `source_bytes=576887`) and architecture validator passed.
- WeChat DevTools: registered-AppID preview compiled; package `530964 bytes`. This is compile evidence only, not upload/deployment or viewport acceptance.
- Native evidence: WeChat 320×568 / 390×844 / 430×932, font scaling, keyboard and iOS/Android remain `NOT_RUN`; no deployment or upload is claimed.
