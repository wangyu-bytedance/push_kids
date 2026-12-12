# FEAT-001 / FEAT-012 / FEAT-017 — 主导航收敛与旅游入口隐藏

- Status: VERIFYING
- 2026-12-12 项目用户明确「两项都做，批准判题 Spec01 及 ARCH-01，并执行 6B」。本次基于 2、3、5 的本地集成执行 6B，错题独立判题另行验证。云端依赖和匹配版本在发布前独立核对，本次未授权发布。竞赛入口保持暂缓。
- Risk: R2（主Tab、深链接和跨模块入口契约；不删旅游或日程数据）。
- Spec revision: NAV-SIMPLIFICATION-SPEC-01
- Architecture revision: NAV-SIMPLIFICATION-ARCH-01
- Created / Last updated: 2026-12-12；Owner / Implementer / merge owner: 主会话；Reviewer: 独立reviewer；Verifier: 工程验证者/家长。
- User confirmation / Additional R2 approval: APPROVED。批准人：项目用户。日期：2026-12-12。消息引用：本会话在[六项清单](../PRODUCT-REFACTOR-20261212.md)后指示“先执行6”，唯一对应 NAV-SIMPLIFICATION-SPEC-01 及其内含路由方案 NAV-SIMPLIFICATION-ARCH-01。仅第 6 项，具体视觉版本另批。
- Features / baselines: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md) FEAT-ENG-20261211-UNUSED-CODE-01及FEAT-STATE-20261108-CHILD-SWITCH-01；[FEAT-012](../../docs/domain/features/FEAT-012-child-photo-footprints.md) FEAT-STATE-20261101-TRAVEL-ENTRY-CLEANUP-08-CLIENT-UPLOADED及FEAT-STATE-20261108-CHILD-SWITCH-01；FEAT-017/UI-019 以 Spec3 本地接入为开发前置，交付另核。
- Dependencies: 优先推进第 6 项。6A 将旅行入口移到设置，保留原五 Tab 和原学习录入合同。6B 切换主导航须等 [Spec3 错题集](FEAT-017-MISTAKE-NOTEBOOK.md)、[Spec5 今日承接日程](FEAT-001-TODAY-SCHEDULES.md)可用、[Spec2 记录模式](FEAT-001-AUTOMATIC-INTAKE-SAVE.md)稳定。两步同属本范围，均先过视觉批准，6A 不代表整项完成。

## Frontend Design Impact and Repository-native Approval

- Frontend impact/engineering: yes/yes；UI-001五Tab/记录/设置，UI-018旅行独立宿主及UI-019错题Tab。
- FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03；六主题registry为权威；原五Tab字阶/触区和中心记录入口的批准基线保持，除本revision所列变化。
- Design Revision: DREV-20261212-NAVIGATION-01 · APPROVED。2026-12-12 用户对本 DREV 及 6B 的菜单调整明确回复“批准该设计和菜单条款，先实施 6A”。[交互稿](../../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/index.html) · [设计与菜单条款](../../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/FRONTEND-SPEC.md) · [导出与 SHA-256](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-NAVIGATION-01/APPROVAL.md)。
- 26 个场景 × 六主题 × 390×844 / 430×932，共 312 张设计导出。6A 采用「更多记录」分组下唯一旅行行，整行直达。6B 采用「记录」标题及学习内容、错题双选项。现行 FEC 的第二 Tab 条款只在 6B 切换时同步，6A 维持原五项。
- Quality: navigation/state/a11y/icon语义/深色对比/safe-area/媒体隐私、冷启动/请求竞态/资源预算；FEC-PERF-READ-001～004、1,500,000-byte包上限、主题同步/恢复、payload和256-byte偏好预算；无例外。
- Approved Spec / DREV: APPROVED / APPROVED。merge owner 主会话。6A 与 6B 已在本地实现，交付与设备验收单列。无外部设计依赖。

## 0. 目标、事实和范围

主导航目标为“今日 / 错题集 / 记录 / 报表 / 设置”。等 Spec5 承接日程后，第二个 Tab 改为错题集。最终记录主流程只留“学习内容 / 错题”，旅游不占上传类型切换。

改动前 app.json 和 custom-tab-bar 各自维护五 Tab，记录页通过 record-types.js 切换旅行内嵌宿主。6A 保留原五 Tab，已移除嵌入并保留独立 pages/footprints。两处Tab顺序必须一致，不能只改文字导致wx.switchTab仍去日程。

旅行日记放“设置 → 更多记录 → 旅行日记”，保留导入、草稿、历史、地图、回放和归档孩子访问。保留后台任务、照片和 API，不新增隐藏开关。

非目标：弱化接送安排（travel）、改报表统计/历史区、删旅游存量、旅行重识别、重画六套页面、新导航框架。

## 1. 交互与导航图

~~~text
今日 | 错题集 | 记录 | 报表 | 设置
             记录 → 学习内容 / 错题
今日 → 日程安排/日期/添加/编辑
设置 → 更多记录 → 旅行日记 → 原三视图/导入/草稿
报表 → 原知识点统计/历史记录/编辑计划（保持）
~~~

1. 第二Tab展示错题集，空态给“添加错题”，点击进入记录Tab并携带一次性mistake_intent和child_id；记录页先执行原未保存输入保护，再切模式，不把材料无提示挪给别的孩子。
2. 记录默认学习内容，允许显式选择错题；移除原标题菜单中的旅行项和内嵌旅行控制器/组件引用，记录页不再初始化footprints请求或媒体。标题是否简写“记录”由DREV冻结，不借菜单调整增加宣传文案。
3. 设置“更多记录”为一行次级入口，可展开或进原生action sheet仅“旅行日记”；只有一个可用项可直接打开独立旅行页，具体形式随DREV选定，不能同时放多个旅行入口。打开不写业务数据。
4. 旅行独立页沿原孩子切换/归档/草稿/私有媒体合同，后退回设置；不跳回记录Tab内嵌模式。viewer保留只读历史入口，已归档孩子保留原查看/旧草稿处理，不因无在用孩子失联。
5. 旅行既有草稿的可达性由该次级入口承担，主学习待处理徽标只统计learning/mistake各自规定的未处理输入，不混入旅行，也不默认清除旅游待处理。
6. 旧recordIntent(type=travel)或旅行深链接统一在入口适配为独立footprints路由；先核对当前family/child/权限，缺失用明确提示，不沿用陈旧身份。调用一次后清intent，避免来回跳转。
7. 旧calendar路由带日期/事件意图跳今日日程区；若原链接参数非法，回今日并给就近错误，不能创建事件。app.json仍登记兼容普通页面，但移出tabBar list；所有内部calendar switchTab更新为today+intent。
8. 五Tab选中由pagePath匹配，不硬编码selected=旧数字；冷启动、身份绑定后、从子页返回、tab重选均一致。业务徽标按语义key映射，不因第二Tab替换把日程数显示成错题数。
9. 全屏预览/弹层按既有合同隐藏底部Tab并恢复焦点，离开旅行/记录清理临时预览订阅；六主题图标取registry统一语义glyph，主题切换不重置当前孩子或未提交表单。
10. 原报表入口、知识点卡、统计范围、历史与编辑计划顺序保持；新错题菜单不在报表追加错题指标。

## 2. 状态、链路和架构

~~~mermaid
stateDiagram-v2
  [*] --> TodayTab
  TodayTab --> MistakesTab: 点击错题集
  MistakesTab --> RecordsMistake: 添加错题且输入保护通过
  RecordsMistake --> MistakesTab: 保存后查看错题
  TodayTab --> SettingsTab: 点击设置
  SettingsTab --> FootprintsPage: 更多记录
  FootprintsPage --> SettingsTab: 后退
  LegacyCalendar --> TodayTab: 消费日程意图
  LegacyTravel --> FootprintsPage: 消费旅行意图
~~~

~~~mermaid
sequenceDiagram
  participant U as 家长
  participant Nav as 导航
  participant Page as 记录或独立旅行
  participant Scope as 当前孩子上下文
  U->>Nav: 次级旅行入口或添加错题
  Nav->>Scope: 取当前有效scope
  Nav->>Page: 路由与一次性意图
  Page->>Page: 未保存输入保护/校验意图
  Page-->>U: 对应页面与真实状态
~~~

~~~mermaid
flowchart LR
  App[app.json声明] --> Routes[原生页面注册]
  Bar[custom-tab-bar] --> Routes
  Intent[显式一次性路由意图] --> Today[今日/Spec5日程宿主]
  Intent --> Records[记录/Spec2与3]
  Settings[设置次级入口] --> Footprints[独立足迹页面]
  Routes --> Context[现有child-context]
  Bar --> Theme[theme registry/adapters]
~~~

新增抽象只在确有多个入口的路由意图合同中，owner为前端导航呈现；不建全局业务事件总线，不覆盖Page/Component。app.json平台静态声明和custom-tab-bar投影用契约测试证明同顺序/路径/语义，不能要求运行时生成平台清单而破坏构建。

## 3. 数据、API与兼容

无Schema/业务API变化；沿Spec2/3/5能力字段判断依赖是否就绪，不能先删除日程再发现错题不可用。已有后台任务/通知、旅游资料/授权/清理合同保持。误进入失效路由只能读或重定向，不默认发写请求。

本地偏好若含旧recordType=travel只迁移为记录默认learning，另保留独立旅行入口；不得用重置全部本地存储处理。深链接/意图只保存最小ID/日期，不保存图片/文字，消费后清理；跨家庭/退出登录清空。未知主题ID按registry回退，不能新增每页theme判断。

## 4. 文件、删除计划与取舍

| 路径 | 动作与原因 |
|---|---|
| apps/miniprogram/app.json、custom-tab-bar/index.js及其模板/样式 | 修改第二Tab的真实pagePath/文案/图标与选中、badge；校验两清单一致 |
| apps/miniprogram/pages/records/record-types.js、index.js/index.wxml/index.json/index.wxss | 修改为学习/错题；删除旅行内嵌状态、订阅、菜单/组件引用；保留独立footprints owner代码 |
| apps/miniprogram/pages/settings/、pages/footprints/ | 修改次级入口/返回与独立宿主上下文，保留全部既有旅行能力 |
| apps/miniprogram/pages/calendar/、pages/today/、app.js和实际route/intent调用点 | Spec5兼容壳接管；rg全量排查switchTab/recordIntent，逐条验收 |
| apps/miniprogram/presentation/theme/registry.js、theme glyph源及生成资产 | 新错题语义图标由权威源管理，六主题派生检查；不打包新大插画 |
| tests/frontend/navigation-simplification.test.js、record-types.test.js、theme-adapters.test.js、theme-state.test.js | 拟新增/修改导航、旧偏好、实例宿主/主题回归 |

6A 另涉及 apps/miniprogram/styles/theme.wxss、pages/footprints/navigation.js、controller.js、index.wxml、index.wxss、移除 embedded 四个文件及 record-types.js，测试同步 tests/frontend/harness.js、brand-header-and-copy.test.js、tools/theme_native.js。详细路径见执行记录。6B 切换前另核对 tools/validate_miniprogram.py 与 notifications/domain.py 的原日程链接。不用“删除旅行相关代码”泛化到后端footprints/travel。只移除无消费者内嵌适配和资源；资产引用清点后才删，独立宿主共享资产不能误删。

推荐隐藏于次级入口，兼顾简洁与历史可达；完全移除入口会让草稿/历史失联；留在记录主切换不达弱化目标。无新域或远程扩展，独立ADR N/A（本节已给路由DAG）；open只限现有主题注册，closed主业务路由数与意图白名单；deferred额外可配置Tab/旅游开关/自动清理。

## 5. 验收与required test points

| TP / AC | 验收结果 | 验证 |
|---|---|---|
| N01 | 两处五Tab顺序路径一致，第二项真实错题集，选中/badge正确 | npm test；静态合同 |
| N02 | 记录只有学习/错题，无footprints初始化；旅行独立入口/草稿/归档/只读可达 | 原record-types/footprints回归 |
| N03 | 旧旅行intent/recordType迁移一次；旧calendar转今日日程，不循环不写 | frontend route回放/真机冷启动 |
| N04 | 孩子/家庭切换、未保存输入、相册返回/全屏预览/弹层Tab恢复 | 六主题实际宿主原生动作 |
| N05 | 报表逻辑、旅游/接送数据/通知与后台任务无变；无业务写 | API调用审计/既有回归 |
| N06 | 六主题两档五Tab与次级宿主、长文案/深色对比、原生节点/截图/读屏 | DREV/DevTools/真机单列 |
| N07 | 资产字节/源码总量、主题切换同步/偏好恢复；无新增框架/大图 | miniprogram/design validators + 资源清单 |
| N08 | 全量旧路由调用清理、无悬空引用、独立R2review与文档一致 | rg/diff/架构检查/固定快照review |

2026-12-12 旧版 npm test 基线 435 项通过。6A 的行为 Red 为 9 失败、1 通过，随后实施。首轮评审发现独立页面板退出保护缺失，按 N04 修正。修正后两档六主题原生 132 组、设置到足迹的往返动作 12 组和面板返回 84 次通过。分项状态、实现边界、未验项及评审见[执行记录](../evidence/EVD-20261212-NAVIGATION-01.md)。[6B 本地实现及验证](../evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)涵盖第二项替换、旧日程链接以及记录双模式。

## 6. 发布、回退和文档闭合

具体设计批准后先做 6A。6B 按 12 月 12 日明确指示使用 Spec2、3、5 本地实现联调，云端交付前仍需核对匹配 API 和客户端版本。实施批次均验证旧入口、主题矩阵与包预算，固定快照后进行 R2 独立评审。开发版上传、体验、提审和正式发布分别记录，人工门禁按 docs/deploy/README.md 标准块。

回退恢复上个Tab配置与记录导航，保留错题/学习数据；不退到无法识别当前Schema的后端。已迁移本地recordType不影响旧版默认learning，独立旅游仍可达。没有数据删除或Schema回退。

交付后更新FEAT-001/012/017、UI-001/UI-018/UI-019、FRONTEND-DESIGN路由索引、Architecture前端子图、Behavior Catalog历史/旅行/日程入口及发布/测试文档。分步核对“记录标题仍有旅行选项”“日程独立主Tab”等当前事实，不改冻结批准快照。VERIFYING / active，6A 与 6B 已在本地实现，匹配开发包待交付。对应范围完整上传后按规则归档，真机与内容验收分别记录。

## 7. 修订记录

2026-12-12：NAV-SIMPLIFICATION-SPEC-01初稿；仅编写授权，实施PENDING。

2026-12-12：用户指定先执行第 6 项，记录原修订批准与实施顺序。原 §1、N01–N08 及最终菜单范围保持，6A 不开放尚不可用的错题输入或移除日程。
