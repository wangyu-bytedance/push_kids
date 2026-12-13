# EVD-20261212-UI-INTERACTION-04-DESIGN

- Date: 2026-12-12
- Stage: repository-native design preparation only
- Status: AWAITING_APPROVAL
- User decision update: 2026-12-12 用户选择「设计需要调整」，说明注释在后续turn中给出，并要求查看错题录入/展示和错题集效果；后续注释待合并，当前设计不视为批准。新增[mistake-review.html](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/mistake-review.html)只嵌入/链接既有源和PNG，未改固定index/source或导出。
- Task Spec / Architecture: UI-INTERACTION-SPEC-04 / UI-INTERACTION-ARCH-02，项目用户“落地”已批；本DREV仍待明确批准。
- Baseline commit: `25412ff2605562e52ea65b0aff6e299669c12f8b`
- Editable/review source: [index.html](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/index.html)
- Detailed behavior, named states, limitations: [FRONTEND-SPEC.md](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/FRONTEND-SPEC.md)
- UI-001 / UI-019 SHA manifests: [UI-001](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-04/APPROVAL.md)、[UI-019](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-04/APPROVAL.md)

## Scope and baseline

本切片只创建DREV04离线源、模板/窄导出器、FRONTEND-SPEC、实际PNG及此证据。未编辑生产前端、后端、主Spec、索引、Feature/UI当前态或发布文档；这些由主会话/其他切片负责。保留工作区其他改动。

Baseline branch: 新DREV在任务开始不存在，未从当前生产界面声称红灯复现。现有source/theme/WXML静态核对定位旧样式与交互。设计准备无生产缺陷修复Red；生产行为的Red/Baseline由主会话记录。首次模板检查92×6×2通过后，主会话指出原型壳的副标题/插画/seg/折叠头偏离，已在未批准阶段修正并重导；不保留旧PNG作为最终证据。生成器最初项目uv环境无playwright，改用本机Python3已有Playwright，不改依赖。`uv run --with playwright`下载尝试被主动中断，没有项目配置变更。

## Actual commands and results

| Command/check | Actual result |
| --- | --- |
| `uv run python .../render.py --check-only`（初次） | FAIL_TOOL_ENV：import阶段失败，ModuleNotFoundError: playwright；浏览器阶段NOT_RUN。 |
| `python3 .../render.py --check-only` | PASS；实际Chrome 158.0.8127.108，92场景×6主题×2视口，1104个HTML组；两尺寸交互路径均通过，运行时错误和外部请求均0。 |
| `uv run ruff check .../render.py` | PASS，初次13处E501已修正后实跑。 |
| `uv run ruff format --check .../render.py` | PASS。 |
| `python3 docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/render.py` | PASS，完整导出1431张PNG，92×6×2=1104基础组，另327张同尺寸正文scroll-end continuation。两档交互通过，runtime errors=0，external requests=0。 |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-04/APPROVAL.md --allow-pending` | PASS / DESIGN_EVIDENCE_VALID，1119张PNG及两份HTML源尺寸/SHA一致。首跑因把Python构建工具误列为editable source而FAIL，已改为单独Build tool哈希后重跑通过。 |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-04/APPROVAL.md --allow-pending` | PASS / DESIGN_EVIDENCE_VALID，312张PNG及同源尺寸/SHA一致。 |
| `uv run python tools/validate_design_evidence.py --check-current-policy` | PASS / DESIGN_EVIDENCE_VALID。 |
| 原生/真机、生产测试/构建/资源预算、云端交付 | NOT_RUN；本切片只准备设计，不声明生产验收或发布。 |

## Interpretation and pending gates

最终固定可见源：index SHA-256 `dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8`；source.html SHA-256 `f4eb780f4df8ee88aba893ae33e040042ec9419f2977a98af1cd0da1e9b7592c`。最终构建工具SHA-256 `3ef7fc0986dac9a5d222ada4be09a5f256ccfecef94517851890907e3d5fff1c`；与生成PNG时的工具区别只在manifest将Python工具从HTML editable list改为独立Build tool元数据，未改模板/index/图片。最后再次check-only重建产生同一index hash，不能把元数据修正算成新视觉设计。

资源：1431 PNG共122,461,943 bytes（UI-001 95,133,541；UI-019 27,328,402），实际目录PNG数与manifest行数一致，stale/missing均0。index.html 478,206 bytes，source.html 52,649 bytes，render.py 12,213 bytes；均在评审目录，生产小程序源码/资源增量0。两档HTML/全部主题目标和状态检查通过，不是生产包体预算PASS。

实际目视抽查了原始S03折叠/学习空态/教材错误/题目详情，花园学习混合，星际日程冲突continuation，夜色管理与3B默认未勾选，海洋430九图底部，科技430长标题管理。未声称1431张逐张人工审美验收。控件自动尺寸/文本/水平越界检查覆盖全部1104基础组，关闭44×44，正文至少14px；浏览器viewport原点检查避免场景切换root滚动裁切。

已知原型限制：S13-partial展示部分成功与逐题收录/排除，批级重试操作在S13-failed/S10-retry可交互；partial画面没有另放批级重试按钮。生产实现仍按Spec保留原「重试未决题目」能力，本稿不授权删除。下拉弹出选项用系统原生select/picker设计，不以网页内部选项高度抵扣微信picker原生验收。此限制已向主会话说明。

所有素材与题目为合成夹具。数学下拉只用主会话公开读取的一年级样例两版本；英语起点/修订只是label边界夹具，不冒称实际目录覆盖。原型没有源请求和正式业务写入。文本/目标/关闭/overflow测试均针对实际Chrome中的HTML，不能抵扣微信原生节点/截图/真机/读屏。动态日期/跨scope/真实并发和授权必须在生产实现验证。

待批源及exports只表达Spec04列出的修改。维持现有六主题身份与生产宿主壳；正常复习、建议、每日任务、历史/外链仍为现行流程，原型上下文示意不另设产品目标。两个manifest明确AWAITING_APPROVAL，Approved by/at/evidence均PENDING；不批准设计、不派发/发布/提交。

2026-12-12集中预览补充：`mistake-review.html`只提供5个既有iframe目的地和4张既有图入口（设计04的S11-one/S13-saved/S13-detail，以及3B待批准稿的list/detail），另有历史已批来源链接。实际用本机Python3 Playwright/Chrome点击5项并等待各自目标scene：5/5正确，4张缩略图均解码、桌面无根横向越界、runtime errors=0、external requests=0。首次验证在iframe新导航提交前读取旧window.preview导致脚本断言失败，修正为等待目标scene后实跑通过，页面本身未因该脚本时序重写。两manifest在新增用户「设计需要调整」记录后再次执行`--allow-pending`均DESIGN_EVIDENCE_VALID。固定index/source哈希未变，1431张PNG未改；不将这次辅助导航验证抵扣产品原生或真机验收。

主Spec保持active，前端实施在具体DREV批准前受门禁；未发生对应云端交付，不能改DONE。主会话需在最终矩阵完整、哈希通过后将本设计源/manifest/实际验证结果写入主Spec和索引，真实批准另行补到批准块，不把本EVD当批准。
