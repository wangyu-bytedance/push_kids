# EDU-07 · 原始风格学习核对首轮设计与基线

2026-12-12 · EVD-07-DESIGN-01 · R2 · 交接对象为 EDU-10、主协调会话及 08。当前轮只交设计，不含生产或测试行为变更。

## 集中审阅入口

- spec_revision 为 [EDU-07-SPEC-02](../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md)，主范围已批，EDU-MP-ARCH-01。设计为 UI-001 / DREV-20261212-EDU-LEARNING-01，**AWAITING_APPROVAL**。审批人、日期和批准证据均 PENDING。FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- [离线可编辑稿](../../../../docs/design/frontend/prototypes/DREV-20261212-EDU-LEARNING-01/index.html) SHA-256 `af0288efecc56dee8d31a08a18995fef3022ed25d03be19a2993166eb1dcaecc`。审阅说明内嵌，桌面从侧栏选择场景，点击模拟步骤可查看整理与确认，重选场景会重置合成输入。
- [批准清单与逐张 SHA](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md) SHA-256 `a20e177f085fff27bf4b20fe9bd2dfe216816e567f0fabe84eae472344a4fd11`。原始风格 89 场景 × 390×844 / 430×932，各 1x。178 组主视口加 21 张续屏，共 199 个唯一 PNG，7,879,066 字节。无遗漏、重复或未登记 PNG。只提交此版供审，早期 188 / 192 / 191 张候选均已失效。
- [SHARED-UI-01](SHARED-UI-01.md) 与 [08 交接](../EDU-08/HANDOFF.md)单列。共享展示意图已对照，未冻结组件接口。两个 DREV 分别批准，07 不替 08 批准或重绘。记录主宿主以现有原生组件为依据。07 已修正原平面铅笔，保留实际胶囊分段。08 随后也已将记录入口改为胶囊。用 python3 + Playwright 只读对照两份离线稿的 entry / input，exit 0。[双档宿主坐标](host-comparison.json)显示标题行、分段和中央相机的 x、y、宽、高逐项相同。此结论只绑定文件内两版源摘要，08 的导出、审批与原生适配仍由其 owner 取证。
- subject_revision 为 `codex/feat-001-kebiao-mcp` / `25412ff2605562e52ea65b0aff6e299669c12f8b` 外加 [46 项发现时点的 SHA](baseline.sha256)、[UI05 在途宿主复查](host-ui05.sha256)和[本轮文件清单](SHA256SUMS)。含未跟踪文件。并行宿主与公共合同先后变化，基线不是发布版本，也不能拿收尾时的新文件去宣称旧测试通过。注册表配置 gpt-6.3-astra / high，未显式指定速度，未派子代理，用量未提供，收益 NOT_MEASURED。

| 核对顺序 | 390 × 844 | 430 × 932 | 观察点 |
| --- | --- | --- | --- |
| 录入 | [已有材料](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-entry-390x844.png) | [空材料](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-blank-430x932.png) | 单一录入、手写文字、照片、本机裁剪、9 张、授权说明与默认今天。 |
| 分科与逐题 | [按知识](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-review-390x844.png) | [按题目](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-questions-430x932.png) | 按科折叠，来源数、目标、考点、核对状态与出处区分。 |
| 原题定位 | [题干](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-source-390x844.png) | [续页](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-continued-430x932.png) | 同题 4+8 小问，文字、父题、图框和缺图分别处理。 |
| 首次 AI 定义 | [确认前](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-definition-390x844.png) | [已核未保存](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-defined-430x932.png) | 编辑、已有候选、排除、显式确认已学。勾选不写库。 |
| 内容展示 | [规范字与笔迹](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-hanzi-390x844.png) | [分行诗词](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-poem-430x932.png) | 另见 words、word、sentence、chinese、math、formula、general、unknown。题图和笔迹均合成，仅表达角色。 |
| 确认与恢复 | [部分回执](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-remaining-390x844.png) | [冲突](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-conflict-430x932.png) | 不把任务结束当正式保存，失权清空、保留家长修改、归档前草稿收尾、已保存与待核分开。 |
| 历史补录 | [默认未选](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-backfill-390x844.png) | [选择日期](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/original-date-430x932.png) | 进度与已学分开，按项/章/全部，独立复习默认关，超量分次确认。目录不全、历史待核、快照冲突、批内中断有独立状态。 |

## 基线与复现

以下命令在仓库根执行。浏览器只操作本地自包含 HTML，使用系统 Python 的 Playwright，项目 uv 环境探测 import playwright 失败，未安装依赖或改锁文件。无模型、网络、私有照片或生产库。原始风格上传插画是仓库既有公开资源，仅设计内嵌。

```bash
E=specs/evidence/education-20261212/EDU-07
M=docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md
node --test tests/frontend/{automatic-intake,draft-subjects,intake-detail,learning-photo-crop,p2-records,submission-materials}.test.js
python3 "$E/render.py" --help
python3 "$E/render.py"
uv run ruff check "$E/render.py"
uv run ruff format --check "$E/render.py"
python3 "$E/render.py" --export
uv run python tools/validate_design_evidence.py --check-current-policy --allow-pending --manifest "$M"
```

- Node v22.22.0 旧行为基线 exit 1，45 项中 43 通过、2 失败，无跳过。[原始 TAP](baseline.tap) 第 5、6 项来自并行 UI04/05 的 automatic-intake.test.js 第 80、94 行。首次跨上海午夜实际取 15:58:00Z，预期 16:01:23Z。结果未明的重试实际取 15:59:00Z，预期 15:59:12Z。工作树此前取页面时间和分钟粒度。UI05 随后在途修改 records/index.js、intake.js 和 submission/intake.*，本轮按 10 要求不重复跑基线，不对新版是否修复作判断。合并前需 UI05 与 10 用最终版本复验。该失败不充当 07 新行为 Red。
- 帮助与最终离线检查 exit 0。中间设计工具检查曾因长行/格式及新增断言位置失败，已将断言归入 exercise 并执行局部 Ruff 格式化。日期控件的图标盒宽多出 4px，初检 exit 1，修正内边距和盒模型后复测。主宿主对照发现铅笔与实际相机不一致，改用正式 glyph 与凸起圆键，收紧缩略图行以保证首屏按钮净空。最终 Ruff 检查和格式检查分别 exit 0。
- Chromium 147.0.7727.15 最终导出 exit 0。[浏览器记录](browser.json)绑定源、渲染器和清单 SHA。逐屏检查正文和控件横向边界、控件最小宽高均 44px、组内间距与等宽，原题来回、定义确认和已学选择、表单无效、取消、改题失效、只读、失权、补录无日期锁定、复习默认关。全选 124 项后去掉 1 项的合成示例分次确认 100 和 23 项。两档各 5 个记录入口状态检查相机图标、居中 52px 圆键、正文避让和胶囊半径，entry 额外检查主按钮与相机至少 8px。分段 y=132，高 50，宽 354 / 394。抽看双档入口、核对、字词、数学、补录与长内容。仓库待批校验 exit 0，DESIGN_EVIDENCE_VALID。另用 Python 核对集合、PNG 唯一摘要、视口矩阵及目标下限，exit 0。
- 原型并非服务模拟器。独立场景可代表不同批次，截图用静态合成事实，翻页与跨场景不是完整业务状态机。未实现真实拍摄、裁剪变换、任务等待、版本校验、写入、回执查询、原生键盘、完整主 Tab 导航与无障碍反馈。原型内分批计数是设计样本，不建立任何客户端全量读或全选协议。

## 依赖、接线和退出条件

1. EDU-CONTRACTS-01 发现稿已由 00 存档。收尾出现同路径 EDU-CONTRACTS-02 DRAFT，已读 §3–7 的展示影响，未改 Spec 主范围或升级到未批协议。00 与 06 需确认全选后排除单项的合法表达、剩余范围的重签、20 项原子片回执与选择过期恢复。无已批准的同版完整目录时停用实际补录。归档前学习草稿依 BHV-025 仍可收尾，冻结和失权优先。跨题不借用来源，旧响应只按当前家、孩子、批次、材料及草稿版本消费。松散 ID、私有图片、原始响应均不进入日志、URL 或持久存储。
2. 07 在 UI05 结束且主宿主移交后才接 records/index.* 和 intake.js、submission 的 confirm/detail/intake/draft 既有入口。07 适配共享 knowledge-content 与 question-source，08 仅消费并保留同页预览和草稿保护。10 负责全局 api.js / app.json、装配、角色授权和跨域联验。01/02/03/04/06 分别提供题源、内容、出处、草稿确认与补录。方案选择分科卡片和按需读原题，代价是多一次查看，避免桌面宽表和整批下发；不新建第二套宿主。其余五主题延期，生产开放方案 Q-LEGACY 未定。
3. 07-TP-01..07 全部正式验收 NOT_RUN，TP-06 仅有上述有限旧基线。合同、DREV 与依赖未就绪，因此未创建 education-learning.test.js、未做 Red / Green、新接口、真实回执、SQLite/MySQL、MCP、66 图和三次评测。后续 K-01..10 对照字词顺序、规范字与原答分离、中文扩句、诗篇与义项；P-01..04 关注跨页与缺上下文；H-02..04 关注长表、词义和句式；B-08 核对切孩子、编辑、重开和重放。由 10 组织独立金标和真实链。生产全套自动化、原生两档节点及 PNG、设备大字/读屏/键盘、包体与 setData、主题切换恢复和新上下文 R2 Review 均未执行，不能用 HTML 替代。
4. 此轮只同步本 Spec 证据、设计与交接。对照 FEAT-001/014/016、UI-001/019、行为、现有宿主与批准约束，未把目标当运行事实。并行 UI05 的入口、日期和草稿实现仍在改变，当前文档时点不等于最终代码。后续 10 按已验 diff 替换录入/确认与历史详情描述、共享题源和补录边界，复核 Behavior Catalog、Architecture、FEC、UI、测试与发布文档。未提交、上传、迁库或发布。Spec 保持 APPROVED / active，未交付。
