# 6A · 旅行入口迁移与学习记录收敛

2026-12-12 · R2 · 本地实施。第 6 项仍为 VERIFYING / active。[任务](../active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) NAV-SIMPLIFICATION-SPEC-01 / NAV-SIMPLIFICATION-ARCH-01 已获用户“先执行6”批准。随后用户回复“批准该设计和菜单条款，先实施 6A”。[设计批准与 312 张导出](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-NAVIGATION-01/APPROVAL.md) · [可操作稿](../../docs/design/frontend/prototypes/DREV-20261212-NAVIGATION-01/index.html)。FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03。菜单第二项的条款待 6B 生效。

## 边界及基线

- 旧版基线 b5f8ef8e。其他会话随后独立提交 MCP 960bb9e2，两个版本的小程序源一致。当前以 960bb9e2b0c1cc1ca9cf369910f4659749b8294d 为评审基线，按任务清单限定未提交文件。独立接口与数据库无变更。无部署、上传、体验、提审或生产发布。
- 6A 删除记录页的标题菜单、旅行嵌入组件与宿主适配。学习表单照常保留孩子选择、输入保护、照片裁剪、语音、提交确认及待处理。设置底部「更多记录」唯一行跳到原独立页。现有出行设置、今日和日程、报表、旅行数据库及所有后台任务保持。记录页只依赖轻量的旅行链接适配，未加载旅行控制器、相册或地图。
- 初查只找到运行时的类型字段，没有看到现行代码写入旅行偏好或发送旅行意图。兼容测试覆盖旧值及定向链接。通知仍在 apps/api/src/push_kids/notifications/domain.py 使用 /pages/calendar/index。6B 需保留地址与兼容返回，核对 openCalendarCreate、两处导航表和 tools/validate_miniprogram.py。6A 不改变这几处。
- N01 旧五 Tab 保持，6B 的新第二项、按路径选中及新图标 NOT_RUN。N02 旅行迁移和独立访问已本地验证，错题切换待第 2、3 项。N03 旅行迁移由 VM 及开发者工具的独立离线副本验证，日程重定向待第 5 项。N04 的切换、取消、晚响应、只读及往返有前端和原生证据，真实相册、读屏、系统返回手势与冷启动尚待设备。N05 无业务写入的合成路径通过，报表和后台无实现改动。N06、N07 见下，N08 独立评审另记。

## 实际验证

| 检查 | 结果及适用范围 |
| --- | --- |
| 旧版 npm test | PASS 435。6 个相关测试文件定向运行也通过 |
| 首轮 node --test tests/frontend/navigation-simplification.test.js | RED，旧实现 1 通过、9 失败。检测到嵌入仍注册、设置入口缺失、意图和旧值未迁移、明确指定的档案失效时误选另一孩子。归档及只读保护原有用例通过 |
| 迁移后 | 10 项定向通过。首轮全量 437 通过、1 失败，旧品牌测试仍要求下拉菜单，改为验证固定标题。全量 438 通过，再补根链接和迟到响应，定向 12 通过。首轮评审前 npm test 440 通过，0 跳过 |
| npm run lint:miniapp、node --check tools/theme_native.js | PASS |
| uv run --no-sync python tools/validate_miniprogram.py | PASS，20 页，1,441,400 bytes，低于 1,500,000 |
| node tools/check_themes.js --baseline=960bb9e2 --output=specs/evidence/navigation-20261212/contracts-r2.json | PASS，六主题资源 141,499 bytes，源码比基线减少 3,897 bytes。[资源记录](navigation-20261212/contracts-r2.json) 中旧三档计划字段不作为本次原生证据 |
| uv run --no-sync python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-NAVIGATION-01/APPROVAL.md --check-current-policy | PASS，正式批准模式。设计交互在 Chrome 158 两档回放，312 组几何、样式资源和导航检查通过。最初修正了误点遮罩后的底层元素、焦点恢复和孩子选择事件冲突，再执行全矩阵 |
| uv run --no-sync python tools/check_architecture.py、git diff --check | PASS，5 项策略、207 个模块。增量 Python 设计导出脚本 Ruff check / format --check 通过 |
| 服务端、MCP、数据库和真机 | NOT_RUN。本次只改小程序客户端和验证资料，无服务端或数据库增量。设备、可访问性、真实照片、线上身份及发布均不由合成验证替代 |
| 首轮评审修正 | [NAV-6A-R1-01](navigation-20261212/REVIEW.md) 指出独立页返回可能丢失未保存状态。离线副本打开核对面板后，原生 navigateBack 直接退到设置，栈深 2 → 1。新增回归初跑 12 通过、2 失败，旧控制器缺少 onSheetBack。修正后导航和足迹合跑 57 通过，npm test 442 通过，0 跳过。详见[问题](../../docs/quality/issues/ISS-20261212-DIARY-SYSTEM-BACK.md)及[回归](../../docs/quality/regressions/REG-20261212-DIARY-SYSTEM-BACK.md) |

## 微信开发者工具

使用 tools/prepare_theme_native.py 在独立临时目录禁用云端、插件及业务写入，保留生产 WXML、WXSS、点击处理器和主题。合成副本用固定示例数据替代页面加载，控制器另用 VM 与保留生命周期的离线副本验证。官方 CLI auto 端口 9756，tools/theme_native.js 分别运行 --navigation、--header-actions、--actions，传本次 --project 与 --output。第一次读取复合样式时自动化桥超时，改用原生 boundingClientRect 与单独 Element.getStyles，重建隔离副本后再抓取。初始失败和单主题诊断均[单列](navigation-20261212/diagnostics)，不计为通过。

| 逻辑尺寸 | 11 状态 × 6 主题 | 旅行行点击与返回 | 主题及本机偏好 |
| --- | --- | --- | --- |
| 390×844 | [66 组](navigation-20261212/native-r2/390/matrix-navigation.json) | [6 组](navigation-20261212/native-r2/390/diary-actions.json) | [6 组](navigation-20261212/native-r2/390/actions.json) |
| 430×932 | [66 组](navigation-20261212/native-r2/430/matrix-navigation.json) | [6 组](navigation-20261212/native-r2/430/diary-actions.json) | [6 组](navigation-20261212/native-r2/430/actions.json) |

[逐图和源清单复算](navigation-20261212/verification-r2.json)。原始、花园、星际、夜色、海洋、科技均含学习、长名与保存中、设置末段、只读设置、仅归档、错误提示、独立足迹、只读足迹、归档、待核对和预览。检查点击区域、横向边界、页头、旅行唯一入口、三视图、权限与弹层节点。模拟器以实际 screenWidth / screenHeight 验证，390 档在开发者工具中的名称为 iPhone 12/13 (Pro)，430 档为 iPhone 14/15 Pro Max。12 次原生 Element.tap 进入足迹并原生 navigateBack，栈深 1 → 2 → 1。12 次主题选择、取消和应用验证页、组件、底栏、偏好、未提交输入保持，未触发额外业务请求。无真实儿童媒体。

以上为修正后重新采集的两档结果。两份源清单各 204 个文件，逐项匹配当前小程序源码。每次从设置点进日记，额外使用原生 navigateBack 回放 7 次面板返回，含核对面板关闭、连续两次忙时拦截、编辑取消与放弃、未完成上传的取消与放弃。合计 84 次均保留正确栈层及状态，再无面板返回设置。使用开发者工具模拟 showModal 答案，面板关闭后的列表加载在动作副本中置空，未模拟返回事件或业务确认逻辑。首轮[原生矩阵](navigation-20261212/verification.json)及[源码预算](navigation-20261212/contracts.json)只对应修正前版本。

### 保留页面生命周期的独立回放

另在 390×844 以端口 9757 的隔离项目加载实际 onLoad、onShow、onHide 和路由，接口使用合成家庭和照片空列表，拒绝业务写入。首次启动的合成登录状态需要刷新，旧链接连续重启时短等待未拿到目标栈，改为等页面稳定并放宽轮询窗口。此项验证到达结果，未验证真实冷启动时延。[九处页面状态](navigation-20261212/native-lifecycle.json)中，记录和设置首次进入无足迹读取，两次点击并返回设置各读三次，切回记录保留未提交状态。旧足迹链接进设置后打开指定档案，无权访问的旧旅行链接停在设置并提示，读取不再增加。全程业务写入为零。

## 当前事实与交付

[独立评审记录](navigation-20261212/REVIEW.md)按快照记录结论，未计入设备或发行验收。主会话自行实现，采用仓库要求的独立 R2 评审。独立 reviewer 为 gpt-6.1-sol / high，主会话实际模型档位、速度、缓存及 token 计量不可见。无同条件对照，成本差异 NOT_MEASURED。

已同步 FEAT-001、FEAT-012、BHV-041、UI-001、UI-018、Architecture、设计索引、Test Strategy 和 Spec 索引。旧交付记录保留版本语境，不改变已批准快照。历史专项脚本仅适用于原版本。FEAT-017 和 UI-019 尚无运行时，6B 需等 2、3、5，未做空菜单。当前发布手册和版本状态不变。回退仅恢复之前客户端导航与宿主，无数据回退。
