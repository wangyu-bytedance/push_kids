# EDU-08 多科错题设计审稿与接线

2026-12-12 · EDU-08-SPEC-02 / EDU-MP-ARCH-01 · R2 · DREV-20261212-EDU-MISTAKES-01 · **AWAITING_APPROVAL**

[打开离线可编辑稿](../../../../docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html) · [导出与逐张 SHA](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md) · [任务 Spec](../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) · [本轮证据](EVD.md)

**审稿对象**为上面的 EDU-08-SPEC-02 与 DREV-20261212-EDU-MISTAKES-01，源 SHA-256 `2e69ecbaa7424ad2df4b52c1d5567db85de9ee70ee1b3087d81b2bcd96d04221`。由 10 汇总给主会话。请单列 [SHARED-UI-01](../EDU-07/SHARED-UI-01.md) 和 07 的设计身份，三者均待设计批准。设计仅针对原始风格、390×844 和 430×932 竖屏，其他五主题延后。不得静默切主题或开放新页。

## 建议审阅顺序

| 任务 | 标准档 | 大屏档 | 核对内容 |
|---|---|---|---|
| 录入 | [入口](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/input-390.png) | [授权](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/assisted-430.png) | 科目降为提示。默认只看老师错标。辅助核对需服务可用、家长选择并提交。手填按需打开，无模型。 |
| 同批重号 | [本批结果](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/batch-390.png) | [本批结果](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/batch-430.png) | 四类计数同快照。先看图号、学科和小问，已录可留在记录页，补图另开批次。 |
| 作答证据 | [原答和订正](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/evidence-390.png) | [独立核对](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/verified-430.png) | 8−6=2 与 8+8=16 分列。教师错标、卷面答案和独立参考各有来源。只见结果时不画首错。 |
| 不确定项 | [笔迹覆盖](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/unclear-390.png) | [图形缺线](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/geometry-430.png) | 原笔迹和规范字分别显示。原答遮挡、明确空白、旧资料缺失各有表述。 |
| 回看和纠正 | [定位原题](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/source-390.png) | [正确题未收录](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/correct-430.png) | 同号不同图、两页共题干、按次撤回、补选、源过期或失权。 |
| 分组与恢复 | [知识点](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/groups-390.png) | [分页失败](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/pageError-430.png) | 按已核知识点或时间分组，保留未匹配和已载行，筛选变化或快照过期后刷新。 |
| 独立确认 | [默认不勾选](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/learn-390.png) | [订正后仍待复习](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/detail-430.png) | 录入、家长订正、独立确认学习和正常复习分别呈现。只对选中且可核对的作答确认学习。 |

原型可从菜单切换 129 个独立合成场景，也可点击主路径。示例覆盖一题无过程、数字划改、批注冲突、跨页、未匹配、历史作答和部分失败等。各场景可以代表不同批次，同题号不表示同一对象。合成线稿和引文示意定位，未复制试卷或儿童笔迹。原型按固定场景跳转，非任务 Tab、部分筛选组合、裁剪、键盘、孩子选择、自由输入的回写、焦点恢复及完整导航栈只作示意，不承诺浏览器模拟所有操作或跨场景持久化。完整错题操作沿用既有合同，未改变的原生删除等确认不在本次重绘范围。

## 共享宿主对照

按 SHARED-UI-01 审前对齐，旧候选 4a22f2ea 已替换。08 仅在设计内复现 07 主宿主视觉，不接管导航、控件或生产文件。两档入口的标志区高 64px，标题和孩子行在 y=72、高 44px，模式分段在 y=132、高 50px。两项触区各高 44px，宽分别为标准档 170px、大屏档 190px。Tab 使用同一组 20px 图标、52px 中置相机。只改变学习内容和错题的选中项及分段下方内容。[对照证据](host.json)记录两端源、实际导出和比较结果。

## 与 UI05、07 和服务端的边界

- 继承 [UI-INTERACTION-SPEC-05 / ARCH-02](../../../active/UI-20261212-INTERACTION-SIMPLIFICATION.md) 和 [DREV05 的 UI-019 范围](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-05/INHERITANCE.md)。对应批准不覆盖 3B 独立设计或本 DREV。主 Tab 以现有 custom-tab-bar 为准，沿用今日、错题集、记录、报表、设置及居中悬浮相机，不独立改导航。普通录入以首次明确提交的今天为准，跨夜重试复用，教材只在设置逐科配置。学习日期仅出现在另行确认中。入口一个录入主按钮，不铺开整套手填表单。**本稿相对 UI05 的待批决定**包括按需打开手填、科目非必填、错标和主动辅助选择、逐题核对与分组详情。手填保留独立直接入口避免相机不可用时阻断。
- 08 已核对 SHARED-UI-01，赞同其展示与授权边界，未冻结组件或数据契约。07 独占 records/index.*、knowledge-content、question-source。请保留 switchRecord、hasRecordDraft / hasMistakeDraft、resetMistake、newMistake、pollMistake 入口，注册内容与题源组件、必要样式和事件，宿主统一检查忙碌、取消和未交草稿，仅确认一次，已收据项不触发放弃。切孩子、换家庭、切材料和离页使旧请求及预览失效。失权清私有内容，冲突保留同作用域家长修改。
- 08 后续仅在 records/mistakes.js、mistakes.wxml、pages/mistakes/index.*、detail.* 和具名测试内消费，题源上一处、下一处、关闭、重试和内容展开由 07 组件输出意图。08 绑定题、小问、作答、来源版本，隔离角色和决定，返回恢复列表位置与选择。原图按需短时访问，过期重取，拒绝任意 URL、跨题及失效引用，不落盘到持久存储、日志或截图证据。若需变动 actions.js 或共享 WXSS，先交 10 核定归属，不自行扩大。
- 00/05 需冻结逐题和四类回执、未决项重试、按次决定与撤回、订正、来源变换与分页、同快照分组统计、知识点和正常 review_state 投影、冲突和幂等重放。分组筛选不下载全库，计数不可得时明确降级。题号仅展示。区分可见订正与家长标记，不把旧整理标记迁为已订正。04/05 请保留已学确认作用域、延迟读取范围及逐项回执。以上为消费需求，不定义路由或字段。
- 10 负责 API、注册、接线与合并顺序。并行 UI05 已开始修改 records/index.* 和 records/mistakes.js，先核对其完成快照，再与 07 锁定宿主及子文件交接。08 后续应替换批次必选单科、跨页跳详情和整理筛选，仅保留必要旧读兼容。禁止以当前 HTML 建立第二套主宿主。未批准具体合同、设计或 07 版本未就绪时继续暂停生产改动。

## 恢复条件与事实更新

待 00 具体修订获批、05 版本明确、07 共享展示合同和两份设计各获批准，10 协调后再由 08 先做真实 Red，按 TP 验证，通过固定快照交独立 reviewer。10 依据实际结果替换 FEAT-017、FEAT-001、FEAT-016、UI-019 与 UI-001 的录入/回执/筛选/题源描述，核对 Behavior Catalog、Architecture、设计索引、接口、测试与发布文档。FEAT-014 正常排期只回归。此次未产生产品事实，无新增实现与正文冲突，不把设计写入现状。已观察 UI05 的并行差异留其 owner 更新。无交付，Spec 保持 APPROVED / active。
