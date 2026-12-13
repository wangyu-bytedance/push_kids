# UI06 与设置空态的本地实施

2026-12-13后续指令：用户明确要求「commit+push」，授权只提交和推送本任务固定清单。以下未提交/未推送表述保留验证完成时的历史时点；本次Git交付不代表小程序上传、后端部署或Spec云交付，两个Spec继续APPROVED/active，资源FAIL与未验项保持。

首次暂存完整清单后，默认`git diff --cached --check`退出2：设置空态已批准的index.html/source.html各有一处EOF空行。此前工作树diff未包含这些未跟踪文件，因此原tracked-diff PASS不覆盖该提示。保持批准源423cf41a…959995和对应导出不变；其余暂存路径执行默认检查，两份固定源只在检查时关闭blank-at-eof规则以确认无其他空白问题，不修改仓库/全局Git配置，不绕过提交hook。此格式提示不改记为默认完整检查PASS。

- 日期：2026-12-13（Asia/Shanghai）；基线 `8c2ff993`。
- 批准范围：[UI-INTERACTION-SPEC-06](../active/UI-20261212-FUTURE-REVIEW-NOTICE.md) / [设计06](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/FRONTEND-SPEC.md)；[SETTINGS-EMPTY-SPEC-01](../active/UI-20261213-SETTINGS-EMPTY.md) / [设置空态设计01](../../docs/design/frontend/prototypes/DREV-20261213-SETTINGS-EMPTY-01/FRONTEND-SPEC.md)。两组批准均在生产修改前登记，固定源/PNG不重建。
- 方式：主会话直接处理两个局部可回退R1呈现切片，无API、状态owner、数据、权限、模块边界变化，无额外委派。模型/成本比较为 `NOT_MEASURED`，不编造token统计或独立评审。

## 实际代码与验收

原schedule-panel标题保留原toggleExpanded，添加保留openCreate；箭头作为最右同级44×44按钮调用同一toggleExpanded。DOM与视觉顺序一致，不使用嵌套按钮或纯CSS调序。今日WXML此前已无未来复习日期条，JS的next_review主卡条件未改。

设置只改无活跃档案分支：紧凑建档卡、单一主按钮，家庭/提醒/风格为左对齐列表；建档仍由canWrite控制，归档仍用editChild，更多记录仍用openTravelDiary。加载、错误重试、主题保存失败及已有档案分支保留。未改页面JS、全局pk-empty、主题token、资源或业务接口。四个生产文件和验证工具的最终SHA见机器闭包。

| 检查 | 实际结果 |
| --- | --- |
| 诚实Red | 日程新增顺序断言在旧模板20PASS/1FAIL；[Red记录](ui-interaction-06-implementation-red.md)保留具体失败；之后21/21通过 |
| 设置Baseline | 修改前15/15通过；这是纯布局/入口分组调整，未伪造业务Red |
| 定向回归 | schedule-panel + settings-state 36/36 PASS |
| 全前端 | `npm test` 715/715 PASS，0SKIP；绑定本任务测试快照，不覆盖随后其他会话的records增量 |
| ESLint / Ruff | 变动JS及Python生成/准备工具PASS；Python格式检查2文件PASS |
| 架构检查 | `ARCHITECTURE_VALID policies=5 modules=299`；无新生产依赖 |
| UI06原生 | 六主题×390×844/430×932×收起/零项/非零/加载/失败/只读/长标题/未来日期，共96组生产组件节点及PNG PASS；另12组实际handler桥接验证独立折叠，零业务请求与平台外传 |
| 设置原生 | 六主题×390×844/430×932×管理员无档案/只读/已归档/错误与偏好失败及长文案/加载/已有档案，共72组节点/PNG PASS；60组非加载态另有滚动到底节点/PNG，旅行入口完整位于底栏上方；12组主题选择取消/应用/偏好恢复及草稿保持的实际handler桥接PASS，零业务请求 |
| 设计检查 | 设置36组/72图离线PASS、0脚本/外部请求错误；设计06既有72组/144图保持SHA；当前design validator PASS |
| 源码预算 | 基线1,542,966 B已超过1,500,000 B；日程+437 B、设置+1,370 B，本任务测试快照1,544,773 B，超44,773 B。记录页并行修改后最后一次共享树观测1,555,981 B，超55,981 B；该值只是观测点，非其他会话最终预算。`validate_miniprogram.py` exit1，预算FAIL，未提高上限或删除其他会话实现 |

原生证据来自微信开发者工具2.02.2609250的离线副本，生产WXML/WXSS逐字节复制，复制范围/哈希由准备manifest固定；业务读取与平台传输在副本拦截。390×844使用iPhone 12/13 (Pro)几何预置、430×932使用iPhone 14/15 Pro Max预置，DPR3、字体16；均为模拟器逻辑尺寸，不声称真机。日程副本9770、设置副本9771均经官方CLI关闭，设备预置恢复原390×844；只操作本任务副本。主题来自现有registry，未运行真实模型、数据库写入、孩子媒体上传或业务自动保存。

[最终机器闭包](ui06-settings-empty-closure.json)固定生产/工具哈希、原生matrix/动作/PNG与源码字节；[检查日志](ui06-settings-empty-checks/)保留15项Baseline、36项定向及715项全前端输出。日程[原生目录](ui-interaction-06-native/)和设置[原生目录](settings-empty-01-native/)只包含合成内容。人工视觉抽查原始风格390/430无档案首屏及深海夜色390长文案/偏好失败滚动底部：布局、层级与入口可达；不把其余自动几何结果写成人工逐图验收。

设置首轮390命令实际测得430×932，守卫拒绝后3次停止、0成功；[原失败](settings-empty-01-native/first-390-viewport-mismatch/)保留。随后按真实视口执行；430初轮36组通过后补加底栏滚动可达性审计，原结果保留在[审计前](settings-empty-01-native/430-before-scroll-audit/)，不与最终组数相加。

## 文档闭环、限制与交付

Feature001/005、Behavior、Architecture、UI001、设计与Spec索引按实际diff同步；Education记录宿主、learning、bootstrap及共享Git index未修改。旧UI05/Education结果只约束各自冻结版本，不冒充本次验证。R1已按diff、handler边界、六主题原生证据定向核对；不宣称额外独立review。

后端/数据库测试NOT_RUN：没有对应代码/API/事务/Schema变化；真实设备、读屏、实际系统键盘/触控、真实账号往返与业务E2E NOT_RUN，合成原生不能替代。包体仍阻塞发布，跟踪为[ISS-20261213-UI-SOURCE-BUDGET](../../docs/quality/issues/ISS-20261213-UI-SOURCE-BUDGET.md)。没有提交、推送、上传、体验版、提审或部署；两个Spec均APPROVED并留在active，等待覆盖该增量的云交付，不能从本地通过推导DONE。

最后对验证工具增加场景隔离：默认Spec05矩阵排除本次新增empty场景，settings-empty模式只取本次五个空态与原configured回归，不扩展旧批准范围。已捕获的显式六场景集合与期望不变；该选择器改动经ESLint和静态集合核对，不重复生产/原生渲染。

## R1定向核对

按REVIEW-20261028-01核对目标、必要性、位置、调用边界及文档。四个模板/样式文件为必要的原呈现owner修改；日程旧箭头删除、设置旧大空态/第二主按钮结构删除，无第二控制器、重复状态或全局主题覆盖。定向断言验证真实模板顺序与handler绑定，原生独立期望验证触区/排列/数量/权限呈现，Baseline不伪装行为Red。

验证工具为原生离线准备、明确版本绑定与状态/几何审计所必需；新生成器/设计/PNG为新增设置稿批准门禁所必需，均不进小程序包。Feature、Behavior、Architecture、UI、索引与Spec均已按实际diff修正文案，不保留“06仅草案/尚未实施”的当前描述；原设计EVD明确标作历史。发布文档N/A：无平台阶段或交付改动，不能生成发布回执。未发现这四个生产文件内新增的业务/权限缺陷；既有预算失败保持MAJOR/OPEN，不给整体资源或发布PASS。

[完整任务路径与SHA清单](ui06-settings-empty-task-paths.json)包含本任务相关未跟踪设计/原生产物，排除其他会话新增错题稿及生产接线。共享文档仅对本次受影响段落得出一致性结论。所有内容仍为未提交快照，不把他人并行修改混入本任务交付或验证声明。
