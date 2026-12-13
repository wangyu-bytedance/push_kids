# 今日页提示删除与日程操作顺序（Spec Lite）

- Status: APPROVED
- Implementation state: LOCAL_IMPLEMENTED / VERIFICATION_PARTIAL / DELIVERY_PENDING；8c2ff993基线上定向/原生通过，源码预算FAIL、真机与云交付NOT_RUN。
- Risk: R1；同一日程组件的局部可回退呈现调整；无API、数据、权限或状态机变更。由主会话直接实施与定向验证，无委派开销。
- Spec revision: UI-INTERACTION-SPEC-06
- Date / Owner / Implementer: 2026-12-12 / 项目用户 / 本主会话
- User confirmation: 项目用户 / 2026-12-13 / 本会话「基于现在的状态，按照spec 修改前端」。上下文直接续接前两轮具名Spec06/设计06审阅，作为当前06组合的实施批准；不扩展为本条新设置空态设计的批准。设计源SHA为0b44520e58dbdc915fdb4919349c205fcd7c519389e5630c7161758f25d9e3f5。
- Affected Feature / baseline: FEAT-001，`FEAT-001-STATE-20261212-UI-INTERACTION-05-LOCAL`，[Feature](../../docs/domain/features/FEAT-001-push-kids-mvp.md)。
- Affected UI: [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md)；本主会话负责最终文档合并。
- Baseline / FEC: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03，已批准，零例外。
- Frontend impact: yes，移除S02-future日期提示和间距；日程标题右侧改为「＋ 添加 → 折叠箭头」。
- Frontend engineering impact: 原schedule-panel调整WXML/WXSS及定向/原生验证，不改API、数据、规划、模块边界或依赖。
- Approved Design Revision: [DREV-20261212-UI-INTERACTION-06](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/FRONTEND-SPEC.md)，APPROVED，依据上述续接指令。
- Editable source: [HTML](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/index.html)，SHA及144张导出见[manifest](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-06/APPROVAL.md)。
- Required matrix: registry六主题 × 390×844、430×932 × future/zero/nonzero/loading/error/viewer；每组首屏与滚动到底各一张，共72组/144图。
- Affected quality: 可读性、无多余占位、44px触区、操作/键盘顺序、独立折叠与添加、只读、无横向溢出、资源/隐私；无新网络请求。此日程增量437B，继续原1500000B预算；当前共享基线已超限，验收不写成通过。
- Approved Task/Design revision: UI-INTERACTION-SPEC-06 / DREV-20261212-UI-INTERACTION-06。原Spec05与设计05批准及历史证据保持。

## 1. 问题与结果

用户在旧设计04要求删除今日页「下次复习：12月15日。」提示，并交换日程右侧折叠和添加的位置。当前小程序今日页已无日期提示，index.js仅使用next_review保持既有主卡条件；日程组件则仍是箭头在添加左边。06合并两个目标：无日期提示/占位，日程标题右侧先「＋ 添加」、最右侧折叠箭头。

## 2. 范围和边界

删除未来复习提示条，交换日程右侧操作顺序；标题/数量仍在左侧，标题区和最右侧箭头都控制原同一个展开状态。添加是独立按钮，点击不切换折叠，不采用嵌套按钮；DOM/键盘顺序与视觉一致。只读隐藏添加，箭头仍在最右侧。复习/每日任务折叠、日程内容、底部导航及主卡条件保持。保留服务端next_review事实、规划和日期计算。记录、教材、错题及Education业务接线不在本增量范围；04/05固定证据不改写。

## 3. 影响图与必要视图

调用图：preview.show(scene) → today() → fold(schedule) → 标题、添加、箭头三个独立控件；生产审批后仍用原schedule-panel的toggleExpanded/openCreate，不复制控制器。

时序：渲染日程标题 → 点最右箭头或标题 → 只改变该区展开态；点添加 → 打开原编辑层，标题折叠态保持；取消 → 返回原状态。未来复习样例始终无日期提示。

状态机：future输入保留，三个折叠状态仍独立；日程收起/展开由原toggle处理。添加/关闭编辑不新增展开态迁移；viewer仅允许读取和折叠。

架构图：N/A，无模块/依赖/接口变化。现有架构与Spec05 Architecture02继续适用。

取舍：推荐标题区、添加、箭头作为同级控件，避免交互嵌套且保证操作顺序；标题和箭头共用原折叠状态，多一个键盘停靠点但语义明确。旧顺序不满足批注，纯CSS视觉调序会让键盘次序不一致，均不采用。提示条生产已无，不增加重复生产修正。

## 4. 文件与删除计划

| 文件 | 动作 | 用途 |
| --- | --- | --- |
| 本Spec、设计06 FRONTEND-SPEC.md | add | 具体可确认的增量范围 |
| 设计06 render.py、source.html、index.html | add/update待批准稿 | 从固定05生成两条批注的可编辑稿 |
| UI-001/06 PNG、APPROVAL.md、checks.json | add | 六主题双视口导出与真实结果 |
| specs索引、前端设计索引 | modify | 记录待批准修订，保持05状态 |
| Feature/UI当前正文 | 审批后按实际事实更新 | 登记设计与实现一致性，不虚构运行时变化 |
| components/schedule-panel/index.wxml、index.wxss | modify | 原组件内调整控件顺序/44px触区，保留现有handler；当前实际宿主为今日，旧日程路由为兼容跳转 |
| tests/frontend/schedule-panel.test.js | modify | 验证顺序、原handler、添加不触发折叠、只读与两个折叠入口一致 |
| tools/prepare_schedule_native.py、tools/schedule_native.js | modify | 可选06版本绑定与44px/顺序原生节点检查，默认旧证据版本保持 |

最终呈现路径仍为原schedule-panel，不新增组件、状态owner、API或后台路径。2026-12-13在已提交8c2ff993基线上仅改组件模板/样式，不写Education记录宿主、接线或后端文件。

## 5. 验收与测试点

| ID | 条件与预期 | 方法 |
| --- | --- | --- |
| TP-01 | 同环境05有1条提示，06为0；移除wrapper/间距后stack高度减少 | Chrome六主题双视口实测 |
| TP-02 | 标题/数量→添加→最右箭头的DOM及几何顺序；只读无添加；箭头/标题均只折叠本区，添加保持折叠态；44px与无横向越界/错误/外部请求 | 72组离线动作/DOM检查 |
| TP-03 | 144张PNG和源/生成器SHA与manifest匹配；05源SHA未变 | manifest validator及hash |
| TP-04 | 当前生产今日页无日期提示绑定；index.js原next_review条件保持 | 只读源核对，记录SHA |
| TP-05 | 文档/索引链接及diff检查通过，审批阶段真实 | 相对链接检查、git diff --check |
| TP-06 | 审批后的原组件顺序/绑定及只读定向检查；六主题双视口在实际宿主验证零项/展开/只读/加载/错误，保留原生节点和截图 | 21项定向PASS；96组原生节点/截图PASS，12组独立折叠handler桥接PASS；真机NOT_RUN |

实际原生结果为合成数据、生产WXML/WXSS、离线传输拦截的微信开发者工具呈现；不替代真实触控、读屏、系统键盘、业务E2E与真机验收。

## 6. 验证与生命周期

2026-12-13本地验证后，用户另行明确「commit+push」；获准仅提交并推送本任务固定版本。该授权不改变云交付与发布阶段，以下“未提交/未推送”指验证证据生成时点。

设计阶段见[原设计证据](../evidence/EVD-20261212-UI-INTERACTION-06-DESIGN.md)，2026-12-13实施见[当前证据](../evidence/EVD-20261213-UI06-SETTINGS-EMPTY.md)。未提交、推送、上传或部署；Status APPROVED，active，等待匹配云交付后按规则评估DONE，不将本地验证当交付。
