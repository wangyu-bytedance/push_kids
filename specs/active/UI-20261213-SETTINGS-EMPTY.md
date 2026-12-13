# 设置空态的布局和入口层级（Spec Lite）

- Status: APPROVED
- Implementation state: LOCAL_IMPLEMENTED / VERIFICATION_PARTIAL / DELIVERY_PENDING；设置分支局部修改，定向/原生通过；包体预算FAIL，未交付云端。
- Risk: R1；仅设置页无活跃孩子分支的WXML/WXSS，可局部回退。
- Spec revision: SETTINGS-EMPTY-SPEC-01
- Date / Owner / Implementer: 2026-12-13 / 项目用户 / 主会话。
- User confirmation: 项目用户 / 2026-12-13 / 本会话明确回复「批准，按此实施设置页」，对应SETTINGS-EMPTY-SPEC-01与DREV-20261213-SETTINGS-EMPTY-01，源SHA-256 423cf41aa4d01fcd195b29a8043d0478d1d0e3fea899047b6272131743959995。
- Features: [FEAT-005](../../docs/domain/features/FEAT-005-multi-child-profiles.md)，关联FEAT-001；基线FEAT-005-STATE-20261212-UI-INTERACTION-05。UI owner为[UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)，主会话同步正文。
- Frontend impact / engineering impact: yes / yes；空态主次、列表对齐、间距、触区、响应式/辅助技术、已归档与只读恢复；无模块/API/数据/依赖变化。
- Approved baseline/FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03，零例外；继续44px触区、14px正文、原六主题与1500000B预算。
- Approved Design Revision: [DREV-20261213-SETTINGS-EMPTY-01](../../docs/design/frontend/prototypes/DREV-20261213-SETTINGS-EMPTY-01/FRONTEND-SPEC.md)，APPROVED。
- Source/SHA/matrix: [可编辑HTML](../../docs/design/frontend/prototypes/DREV-20261213-SETTINGS-EMPTY-01/index.html)与[manifest](../../docs/design/frontend/snapshots/UI-001/DREV-20261213-SETTINGS-EMPTY-01/APPROVAL.md)，六主题×双视口×管理员/只读/已归档，36组72图。其他主题/状态不复制业务页面。

## 1. 问题与结果

截图的无档案区沿用居中大空态，两个大型按钮主次接近，设置列表继承居中对齐，下方更多记录被推向底栏。目标是紧凑的建档主卡、唯一主按钮、左对齐通用设置列表和自然接续的更多记录。当前权威路径为settings/index.wxml的!children.length分支，不另建页面或组件。

## 2. 范围

缩短说明「先为孩子建立档案，开始记录学习」，减小空态图标与留白；保留建立学习档案主按钮，将家庭与成员移入提醒/风格同组列表。保留原handler与服务端权限，viewer不显示建档。保留归档档案、加载、错误/重试、主题保存失败和旅行日记入口，长文案换行，底栏/安全区不遮挡。已有孩子的科目、教材、活动和每日任务、家庭/创建表单及数据合同不改。

## 3. 必要视图与取舍

调用图：settings.load → children/role → 原空态分支 → 主建档动作addChild；通用行openFamily/openNotifications/openThemePicker；归档沿原editChild；更多记录openTravelDiary。不新增请求或状态。

时序：无活跃档案读取成功 → 渲染紧凑引导与列表 → 用户选择原入口 → 原页面/弹层；返回后原草稿与权限保持。

状态机：加载→有活跃档案/无活跃档案/错误，沿原状态owner；无活跃档案按canWrite显示建档，按archivedChildren显示历史路径。布局调整不新增状态迁移。

架构图：N/A，无边界变化；原设置页面消费原API和主题token。取舍：推荐原分支结构与局部几何；不改全局pk-empty，避免影响其他空态；不删除家庭/提醒/风格/归档路径，不用隐藏内容换首屏。

## 4. 文件与删除计划

实际仅改pages/settings/index.wxml、index.wxss；新增空态局部类，移除该分支的居中大空态/第二大按钮结构，复用原handler。旧全局pk-empty仍有其他消费者，不删共享样式。tools/interaction_settings_fixtures.js补合成状态，tools/theme_native.js增加可选本Spec绑定、左对齐与滚动可达性检查，tools/prepare_schedule_native.py增加可选本Spec绑定；默认原证据版本保持。现有控制器测试作为Baseline，不新增镜像实现的业务测试。Feature005、UI001、设计/Spec索引、Architecture与Behavior已同步；发布文档核对为N/A，无上传/部署或阶段变化。

## 5. 验收及测试点

| ID | 可失败验收 | 检查 |
| --- | --- | --- |
| TP-01 | 只有一个建档主按钮；家庭/提醒/风格左对齐列表；无大空白补偿 | 六主题双视口离线与原生节点/截图 |
| TP-02 | writer/viewer/archived及长文本、错误/偏好失败；入口保留、权限不扩展、已建档分支无回归 | settings定向控制器/模板和实际宿主检查 |
| TP-03 | 全部44px触区、14px正文、无横向溢出，底栏及安全区不遮挡关键入口 | 六主题×390×844/430×932原生矩形和截图；键盘/读屏/真机缺项单列 |
| TP-04 | 取消/返回无新写、主题偏好原恢复合同保持；无新增请求 | 原handler定向与原生桥接动作 |
| TP-05 | 原预算不抬高，记录前后字节、源码/导出SHA；无运行框架/新增图片 | miniapp/design validator、lint、diff/链接 |

## 6. 实施与验证计划

2026-12-13本地验证后，用户另行明确「commit+push」；获准仅提交并推送本任务固定版本。该授权不改变云交付与发布阶段，以下“未提交/未推送”指验证证据生成时点。

可审阅稿36组/72图完成后用户明确批准本Spec/Design，再实施原设置分支。15项诚实Baseline、设置/日程36项定向和715项全前端PASS；72组六主题双视口原生PASS（含加载/恢复/只读/已归档/已有档案），60组非加载态滚动到底入口可达，12组原生主题handler桥接PASS。详见[实施证据](../evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)。无后端/API变化，后端套件未重复；真实触控、读屏、系统键盘、真实账号业务与云交付NOT_RUN。源码设置净增1370B（日程另增437B），本任务测试快照1544773B超过1500000B，后续共享树记录页增量不属于本次715项验证，预算FAIL，未抬上限。未提交、推送、上传或部署。Spec保持APPROVED/active，等待覆盖本增量的云交付再评估DONE；未完成验收单列，不冒称设计PNG为原生验收。
