# UI-INTERACTION-SPEC-04 执行证据

后续版本：用户两条浏览器批注已形成[Spec05修订证据](EVD-20261212-UI-INTERACTION-05.md)。本文以下为04实施/设计准备的历史事实；原批准文本留存于[纯文本快照](../references/UI-INTERACTION-SPEC-04-20261212.txt)，不把旧设计验证或后端review充作05前端验收。

- Date: 2026-12-12；Spec: [UI-INTERACTION-SPEC-04](../active/UI-20261212-INTERACTION-SIMPLIFICATION.md)；Architecture: UI-INTERACTION-ARCH-02。
- Baseline: `25412ff2605562e52ea65b0aff6e299669c12f8b`。任务开始时已有本Spec及两份索引的文档改动。
- Approval: 用户本会话“落地”批准当前Spec/Architecture。DREV04已生成但未批准，用户选择“设计需要调整”，随后说明注释在后续turn中给出，并要求查看错题录入、结果及错题集效果。当前提供集中预览，等待后续注释合并；前端生产实施待具体设计批准。
- State: IMPLEMENTING；本地，未上传、未部署，未进行正式发布或业务验收。
- Work allocation: 主会话负责前端/集成/文档；boundary_implementer分别处理独立的后端目录/学期切片及本地设计源/导出。并行责任不交叉，不撤销他人改动。模型用量对照与净节省 `NOT_MEASURED`，未做同等验收的成本对照。

## Baseline / Red

| 范围 | 命令 | 实际结果 | 证据与结论 |
|---|---|---|---|
| 前端基线 | `npm test` | PASS，512 passed / 0 failed | `/tmp/push-kids-ui04-front-baseline.log`；修改回归测试前实际运行 |
| 时间与日程折叠新增回归 | `node --test tests/frontend/automatic-intake.test.js tests/frontend/schedule-panel.test.js` | RED，17 passed / 6 failed | `/tmp/push-kids-ui04-front-red01.log`；跨日提交仍取页面旧时间；折叠、数量未知和编辑保护状态尚未实现 |
| 错题当前页结果新增回归 | `node --test tests/frontend/ai-mistake-check.test.js` | RED，6 passed / 1 failed | `/tmp/push-kids-ui04-inline-red01.log`；已保存题目仍导航至错题详情，未在记录页读取指定attempt。晚到结果隔离用例目前通过，只作为回归保护，不算已实现新内联读取 |
| 错题时间新增回归 | `node --test tests/frontend/ai-mistake-check.test.js` | RED，6 passed / 2 failed | `/tmp/push-kids-ui04-inline-red02.log`；追加点击时刻/跨午夜重试用例，现有实现只保留页面日期与分钟 |
| 教材目录选择新增回归 | `node --test tests/frontend/curriculum-catalog.test.js` | RED，1 passed / 3 failed | `/tmp/push-kids-ui04-catalog-red01.log`；现有表单尚未读取公开目录、使用目录选项凭据保存或处理目录不可用。原scope隔离用例通过仅为保护 |

临时日志为现场命令输出；最终验证将记录仓库内结果及固定内容快照，不把临时路径当作可移植归档证据。

## 删除前原生对照

2026-12-12实际运行 `uv run python tools/prepare_schedule_native.py /private/tmp/push-kids-ui04-baseline-20261212`，使用现有工具建立网络禁用的合成副本；官方CLI `auto`连接9756。没有调用业务网络、上传或修改生产配置。

- `node tools/schedule_native.js 390 9756 --project=/private/tmp/push-kids-ui04-baseline-20261212 --output=dist/ui04-baseline --only=original --case=today`：1组原始风格390原生几何/截图通过，只证明工具及既有日程呈现可用。[报告](ui-interaction-04-native-baseline/390/matrix-original-today.json)。旧Spec字段来自旧工具，不冒称新DREV验收；实际生产文件哈希见同目录[source manifest](ui-interaction-04-native-baseline/390/source-manifest.json)。
- 在同一副本通过DevTools `App.callFunction`注入 `dashboard.show_guide=true`、`daily_summary.record_count=1`、`sections.learning=true` 后，用原生SelectorQuery查`.guide`与`.sec`：1个引导、3个旧折叠区。[节点](ui-interaction-04-native-baseline/390/before-delete.json)、[截图](ui-interaction-04-native-baseline/390/before-delete.png)。第一次读取额外properties不能克隆，命令失败；改用原生boundingClientRect后成功，失败不计通过。
- 切记录Tab，注入合成孩子、`autoEnabled=true`、空照片/文字及合成日期；原生`.time-card`=1、`.submit-row .btn`=2、`.add-photo-tile`=1、`.pk-picker`=1。[节点](ui-interaction-04-native-baseline/390/before-learning.json)、[截图](ui-interaction-04-native-baseline/390/before-learning.png)。这是目标删除/合并前的Baseline，后续必须用新源码重建副本复验。
- 切设置Tab，注入合成「数学/已加入」科目管理层；原生关闭按钮实际184×44px，移出按钮184×44px，[节点](ui-interaction-04-native-baseline/390/before-subject-manager.json)、[截图](ui-interaction-04-native-baseline/390/before-subject-manager.png)。确认关闭椭圆来自真实布局，不以HTML模拟作为缺陷复现。

以上仅原始风格390的改动前对照；未覆盖六主题/双视口的新界面，不代表真机、隐私媒体、键盘、读屏或业务端到端验收。

## 本地后端与工具验证

- [后端切片EVD](EVD-20261212-UI-INTERACTION-04-BACKEND.md)：公开kebiao目录、确定性学期、逐科凭据保存、I/O后身份重验与新学习快照已实现。最终定向117PASS，目录/API包含于其中44PASS。全量后端命令正常退出0：1949PASS/194SKIP/208warnings，加载早于最后传输硬化；最终增量由117定向覆盖。真实MySQL5.7配置缺失，NOT_RUN，不将SQLite代替。
- 独立reviewer对snapshot01：后端代码无确认缺陷；117+139项定向独立复跑通过，mypy255/architecture/13Python lint/diff-check通过。[首轮](REVIEW-20261212-UI-INTERACTION-04-BACKEND-R1.md)APPROVE_WITH_MINOR；唯一`UI04-BE-R1-01`为Spec正文批准状态残留，修正后[snapshot02第二轮](REVIEW-20261212-UI-INTERACTION-04-BACKEND-R2.md)APPROVE，0未解决问题，ISS关闭。31路径、13代码/测试未变及1431图hash独立核验通过。此结论不覆盖前端或发布。
- 主会话实际全库检查：`uv run ruff check .` PASS；`uv run ruff format --check .` PASS（1555文件）；`npm run lint:miniapp` PASS；`uv run python tools/validate_miniprogram.py` PASS（22页，1497188源码字节）；`node tools/check_themes.js` PASS（6主题、资产141499字节、源码1497188字节、netGrowth0）。前端生产未改，这些是当前源码及测试准备的静态检查，不是新版UI通过。
- [设计EVD](EVD-20261212-UI-INTERACTION-04-DESIGN.md)：92场景×6主题×2尺寸1104基础组+327续图=1431PNG，122461943图片字节。Chrome1104组/交互检查、零外部请求/运行时错误，两个manifest allow-pending与current-policy通过。设计未批准，HTML不代原生。

## 当前文档收尾

| 文档范围 | 实际同步/核对 |
|---|---|
| FEAT-001、FEAT-005 | 已合并本地新批有效上下文/目录/学期、旧快照与PUT兼容、客户端仍旧版事实；不把目标下拉写成已实现 |
| Behavior Catalog、Architecture | 已合并政策owner、固定公开目录/预算、事务外I/O及权限复核；原“未启用外部目录”正文改为区分模型查证开关与显式目录读取 |
| UI-001 | 标明DREV需调整、前端生产未改，原时间卡/双CTA/教材手填仍有效。UI-019/FEAT-010/FEAT-017未改生产行为，保留原当前态，不冒写新UI完成 |
| 主Spec、两索引、后端/设计EVD | 同步Spec/架构已批、具体DREV未批、后端本地结果与前端诚实Red；正文旧批准状态残留已修正，独立增量复核APPROVE，未解决冲突0 |
| Architecture constraints、Test strategy、deploy README | 规则未变，无需改文；MySQL、设计/原生/六主题及发布门禁继续适用。无新发布事实，不新增虚构发布记录 |

Spec最终阶段为`IMPLEMENTING`，仍在`specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md`；前端未实施及无匹配云交付，不能设DONE/迁移completed。未进行提交、推送、上传或部署。

## 待完成验证

- 后端：真实MySQL5.7的受影响查询/计划与并发验证，发布前补足。
- 设计：源/导出/清单已齐备，用户后续turn注释待合并，具体DREV未批准。
- 前端：批准后实现目标流程，定向/全量测试，包体及主题检查，原生节点与截图矩阵。
- 后端R2评审已通过；前端实现后仍需对应新快照的独立评审与文档联合核对。
- 原生/真机、读屏、键盘、大字及真实内容验收仍为NOT_RUN；未进行云端交付。
