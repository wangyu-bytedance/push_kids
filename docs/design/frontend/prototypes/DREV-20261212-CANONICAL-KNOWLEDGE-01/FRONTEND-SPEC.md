# 知识归属与教材配置

- Design Revision: DREV-20261212-CANONICAL-KNOWLEDGE-01
- Status: APPROVED
- Task Spec: [CANONICAL-KNOWLEDGE-SPEC-01](../../../../../specs/active/FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md)，用户已批准实施。用户于 2026-12-12 明确回复“批准这三份设计，按稿实施”，本 Design Revision 已获批准，原源文件及导出哈希保持不变。
- Baseline: [FDB-20261107-05](../../FRONTEND-DESIGN.md) / [FEC-20261107-AGENT-DEVICE-MATRIX-03](../../FRONTEND-ENGINEERING-CONSTRAINTS.md)。UI-001。
- [可交互离线设计](index.html) · [场景导出与 SHA-256](../../snapshots/UI-001/DREV-20261212-CANONICAL-KNOWLEDGE-01/APPROVAL.md)

## 视觉方向

沿用知芽已有的温暖纸感、主题插画页头、宋体标题与清晰正文，以当前六主题语义 token、适度留白和低层级卡片组织学习操作。原生日程和旅行入口沿已批准 6A，不提前切换 6B。主要动作至少 44 逻辑像素，正文及关键说明至少 14px，状态同时有文字。

## 交互与内容

在设置的当前孩子和科目下配置教材，显示版本、修订、年级与册次。没有对应版本时不自动选近似版本。换版前明确只影响新记录。配置冲突保留输入并指向最新版本。

匹配页把原材料片段、具体目标和实际考点放在同一阅读顺序中。唯一匹配显示归入已有知识。歧义候选没有默认值，家长选择后才能确认。来源失败保留材料并提供重试，查无对应项允许补教材或明确创建私有定义。私有补充表单以对象类型、确切对象和任务组成，按钮为“添加并使用”。

操作路径可从“多个候选”选择“数的分与合”后确认，也可进入手动补充或先保留材料。教材和匹配结果分属两个场景，演示不伪造服务器状态。

## 证据与边界

候选源为本目录可编辑、自包含的 index.html。生成模板和导出器位于 [canonical source](../DREV-20261212-CANONICAL-KNOWLEDGE-01/source.html) 与 [render.py](../DREV-20261212-CANONICAL-KNOWLEDGE-01/render.py)，从现有主题注册表获取六主题配色、字号角色、圆角、插画及 glyph。生成物为设计证据，不进入小程序包。

全部场景覆盖原始风格、成长花园、星际探索、深海夜色、海洋风格、科技风格，各 390×844 和 430×932，1× PNG。场景选择会重置示例，主题与尺寸切换保留本次界面状态。材料和孩子均为虚构，无远端请求或持久化。离线键盘只表达遮挡状态，实际原生键盘与安全区待实施后验证。

浏览器核对交互、状态、文字和触区几何，不能替代微信原生节点、截图、真机、读屏、性能或真实业务验收。原生与真机 NOT_RUN。批准时应明确 Task Spec revision 和本 Design Revision。未取得明确批准不把 manifest 改成 APPROVED。

