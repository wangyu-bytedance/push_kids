# NAV-SIMPLIFICATION-SPEC-01 6A 独立评审

2026-12-12，独立 reviewer（review_navigation_6a，gpt-6.1-sol / high），按 [REVIEW.md](../../../REVIEW.md) 只读审查。以下为主会话整理的原评审结论。基线 960bb9e2b0c1cc1ca9cf369910f4659749b8294d，未提交任务快照。审查 [Spec 及路由设计](../../active/FEAT-001-NAVIGATION-SIMPLIFICATION.md)、DREV-20261212-NAVIGATION-01、FEC-20261107-AGENT-DEVICE-MATRIX-03，对应 FEAT-001、FEAT-012、UI-001、UI-018 的 20261212-NAVIGATION-6A 本地状态，验证入口见 [EVD](../EVD-20261212-NAVIGATION-01.md)。

## 首轮 REQUEST_CHANGES

1 个确认问题，MAJOR 1，BLOCKER 0，MINOR 0。核查[快照 01](review-snapshot-01.json) 的 630 项内容或删除状态，SHA-256 为 `ea4cf2210b50032039ddf4d450662b69b11c2dc9372342d729c210db85688ce5`。独立复核定向测试 89 项、312 份设计导出和两档 132 组原生证据。该快照的应用状态由后续修正取代。

| 文件范围（逐文件清单见快照） | 必要性及归属 |
| --- | --- |
| app.js、records 控制器与模板样式、删除 record-types.js | 保留学习录入，去掉标题切换并消费旧意图。位置合适 |
| settings 控制器与模板样式、footprints 独立控制器与模板样式、navigation.js、删除四份 embedded 文件、主题样式 | 唯一入口、目标孩子校验、独立路由与清除旧宿主。位置合适，返回保护见下 |
| 前端测试、harness、theme_native、设计原件和导出、执行记录 | 检查导航、兼容性、六主题与视口，均关联 6A。首轮仅普通返回，缺少面板返回回放 |
| 当前功能、UI、行为、架构、设计、测试规范和任务索引 | 记录已实现与未交付范围。未发现额外冲突或无关改动 |

**NAV-6A-R1-01 / N04**。从设置打开独立日记后，页面关闭按钮有编辑与上传放弃确认，系统返回可以绕过该逻辑卸载页面。原入口离开保护在移除内嵌宿主时丢失。主会话在开发者工具离线复现，详见 [ISS](../../../docs/quality/issues/ISS-20261212-DIARY-SYSTEM-BACK.md) 与 [REG](../../../docs/quality/regressions/REG-20261212-DIARY-SYSTEM-BACK.md)。修正聚焦独立页和回归用例，恢复已有约束，无新增视觉设计或 API 契约。

首轮无其他已确认问题。评审范围限 6A，N01–N03 及 N05–N08 以 EVD 标注的对应子集为准。未审 6B、设备手势、读屏、真实相册、线上身份或上传发布。
