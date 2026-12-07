# 学习照片裁剪按钮文字垂直对齐（Spec Lite）

- Status: DONE
- Risk: R1
- Owner / Implementer / Verifier: Codex
- Reviewer: 主会话定向复核
- Date: 2026-11-30
- Spec revision: CROP-BUTTON-ALIGNMENT-01
- User confirmation: 产品负责人于 2026-11-30 回复「批准，按此修正」。对应 CROP-BUTTON-ALIGNMENT-01、复用 DREV-20261130-LEARNING-PHOTO-CROP-01、单机型单场景复测。同日回复「批准本次单机型上传」，批准仅 0.1.23 开发版沿用本次原生证据。[上传批准记录](../evidence/client-0.1.23-upload/operator-authorization.json)
- Affected Feature IDs: FEAT-016，FEAT-001 使用其既有照片入口
- Feature baseline revision: FEAT-STATE-20261130-LEARNING-PHOTO-CROP-02
- Feature current state: [FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)
- Feature merge owner: Codex，复验后更新 FEAT-016、UI-001 和验证证据

## 前端设计与工程

- Frontend impact / engineering impact: yes。修正原生按钮中的文字位置，涉及裁剪页一处样式。
- UI / Frontend baseline / FEC: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) / FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- Design Revision: 复用已批准的 DREV-20261130-LEARNING-PHOTO-CROP-01。按既有原型还原按钮内部的文字居中。可编辑源、截图和 SHA-256 见[审批清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261130-LEARNING-PHOTO-CROP-01/APPROVAL.md)。
- Frontend evidence: 按本次用户指示，只取 iPhone 12/13 (Pro) 390×844、原始主题、进入裁剪后展开精确调整这一场景。其余设备、主题和场景记为 NOT_RUN。
- Quality dimensions: 原生节点布局、文字定位、触控尺寸与包体。现有同主题 token 复用。不新增资源和依赖。

## 问题与结果

原生裁剪页用 `min-height` 保证触控区域，并为按钮设置短行高。工具栏及页底按钮仍按原生块级文本行定位，文字在有效高度内偏上。对应位置包括「重置选区」「收起调整」「取消裁剪」「使用裁剪图」。期望文字在各自按钮高度内垂直居中，按钮继续保有工具栏 44px 和页底 48px 的最小触控高度。

已用 0.1.22 源码、390×844、原始风格和一张合成图复现。截图中工具栏两项文字的中心比按钮中心高 12.02px，页底两项高 6.24px。按钮高度测得 44px 和 48px。

## 调用、状态与架构

- 界面路径为「记录」→ 添加照片 → 本批预览 → 「裁剪」→ 「精确调整」。视图由裁剪页 WXML 生成，按钮由同页 WXSS 排版。
- 顺序图和状态机沿用 [FEAT-016 Spec01](../completed/FEAT-016-LEARNING-PHOTO-CROP.md) 的选图、编辑和确认流程。视觉修正没有新的状态或交互。
- 架构图 N/A。作用域限于同一原生页面的 CSS 选择器，没有跨模块依赖、事件或数据变化。

## 实施与取舍

在裁剪页 WXSS 的工具栏与页底按钮上使用 Flex 双轴居中，沿用现有字号、内边距和最小高度。固定行高或手动补上边距会依赖字高和固定尺寸，随系统字号变化容易再次偏移。计划只修改 `apps/miniprogram/pages/learning-photo-crop/index.wxss`。验证完成后同步 UI、Feature、版本化证据与交付状态。回退只需撤回这处选择器样式。

## 验收

1. 以同机型、同主题、同一展开精确调整状态，记录修正前按钮与文字位置的差异。
2. 修正后验证两组按钮文字与对应按钮的纵向中心偏差不超过 2 个逻辑像素，按钮 ≥44px/48px，原有操作可见。保存该场景原生截图及测量结果。
3. 执行小程序静态校验和差异核对。按实际版本记录本地验证、微信开发上传及体验状态。

## 验证结果

批准的单机型、单场景复测通过。工具栏两项文字中心偏差为 1.02px，页底两项为 0px，按钮高度分别为 44px 和 48px。静态校验通过。最终前端源码相对 0.1.22 只变更裁剪页 WXSS。[复测截图、测量方法与源码摘要](../evidence/crop-button-alignment-20261130/README.md)

2026-11-30 11:02:23（北京时间），同一源码摘要取得微信 0.1.23 开发版上传回执，开发 DONE。验收 PARTIAL，其他设备、主题、场景及真机和可访问性为 NOT_RUN。体验版待设置，审核和正式发布未执行。[开发版发布记录](../../docs/deploy/releases/20261130-client-0.1.23-upload.md)
