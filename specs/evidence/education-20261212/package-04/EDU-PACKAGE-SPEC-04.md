# EDU-PACKAGE-SPEC-04 · 保持原小程序预算的两项候选

Status: DRAFT · 2026-12-13。批准人、日期、消息待填。A 与 B 分别批准。R3 深度核对发布预检。沿用 [Feature Spec 模板](../../../_templates/FEATURE-SPEC.md)、[FEC](../../../../docs/design/frontend/FRONTEND-ENGINEERING-CONSTRAINTS.md)和[发布工作流](../../../../docs/deploy/FRONTEND-RELEASE.md)。影响 FEAT-001、012、017、UI-001、019 的同包工程检查，原业务、API、数据、上传权限与实际包上限均不变。

## A · RETIRE-CALENDAR-ART-01

[导航 6B](../../../active/FEAT-001-NAVIGATION-SIMPLIFICATION.md)第 48 行与 [UI05](../../../active/UI-20261212-INTERACTION-SIMPLIFICATION.md)第 84 行确认旧日程只转发到今日。现行 calendar/index.wxml 仅有跳转、错误和重试。当前小程序与 tools、tests 全文检索，只剩主题表声明和九图合成样例引用 calendar-still-life.png。逐项核过主题对象与动态角色派生，真实页面没有读取该图。calendar 图标、日程路由、日期、活动、报表装饰和五套主题 hero 都保留。

**取舍。** 拟原样移存一张无生产消费者的 62,147 字节 PNG，连同注册行净减 62,206 字节。修改既有测试输入和内部资源角色须明确同意。保留原图路径会继续超限。仅优化其余图片压缩不足，批量转码增加真实渲染风险。停止推进提高源码上限的 FEC-SOURCE-SPEC-01。既有源码、官方预览和上传限制均为 1,500,000 字节，统一常量不拆，任何超限继续拒绝。

~~~
应用 → 主题注册表 → 现用图像角色 → 六主题宿主
旧日程路径 → 有界意图 → 今日日程面板
离线九图 → 独立测试数据 → 现存第六图 space.jpg
旧台历字节 → 仓库设计保留目录 → 历史回放
~~~

批准后主会话负责以下唯一资源切片，接续 10 的保全版本。时序为确认 UI05 移交和输入摘要 → 原件移存 → 主题表与合成输入同步 → 计量与回放 → 独立核对。任一不符即阻断，按原摘要恢复三处，不覆盖他人并行改动。

- apps/miniprogram/assets/illustrations/calendar-still-life.png 原字节移至 docs/design/frontend/retained-assets/legacy-illustrations/ 同名文件。SHA-256 eb92c7f006c01bb9d76f335f4337a11868382771fd731978a79ed8f9c3d8416a。历史快照、旧包、批准清单均不改。旧证据只有在原始字节符合该次摘要时才可重放。
- apps/miniprogram/presentation/theme/registry.js 仅移除 originalAssets.calendar，保留 report 及所有现用角色。不改适配器、图标和主题数。
- tools/interaction_record_fixtures.js 两组九图只替换第六张为现存 /assets/themes/space.jpg，其他八张的序号、首图、计数和全部断言不变。首次和后续原生复验应重新制备副本与摘要，旧九图截图不能作为新版通过证据。
- 生产没有可见变更，沿用 UI05 与 EDU 学习、错题 DREV。新 DREV 暂不适用。若发现真实页面消费该角色、有几何偏移或与已批视觉不符则停止并恢复。更新当前 UI-001 的日程兼容说明、工程记录与本 Spec 的实际证据，保留早期版本的设计历史。

## B · WEBP-PREFLIGHT-SPEC-02

独立于 A。继承[预检原案](../EDU-10/webp-scan-01/WEBP-PREFLIGHT-SPEC-01.md)的两张[精确原件及像素清单](../EDU-10/webp-scan-01/WEBP-READ-01.md)、W1–W6、回退和文件范围。以此节替换原案的路径分支和存在性规则。[独立首评](../REVIEW-EDU-PACKAGE-DESIGN-R1.md)两项 WebP 问题均为必修。选择精确绑定，放宽后缀会接纳第三图，改现有两图会改变已验视觉与字节。

~~~
当前候选 → scan_client → 文件、类型、精确资源与敏感检查 → 同一字节清单
  → 两条路径强制在场 → 冻结副本复核 → 原有构建门禁
  → generated 重检与工作树复检 → 保持原回执与授权流程
~~~

1. tools/release/frontend.py 仅改 scan_client 及其文件局部校验。沿用隐藏文件、符号链接和原生成例外。两条精确相对路径在目录跳过之前核为常规文件。既有例外仅供 DevTools 本地配置，不能接纳同名图片。任何其他路径拒绝 .webp 及变体，且对所有会进入清单的文件检查 RIFF 与偏移 8 的 WEBP 标识，不允许伪装成 PNG、JPG 或其他已准入后缀。
2. 精确路径按原案限制长度、原字节摘要、单一 VP8L 块、解码尺寸、帧数、RGBA 与 alpha。先校验长度及摘要再解码，依赖不可用即停。同一份字节做敏感扫描及 SHA-256，禁复读后生成不同清单。既有非 WebP 文件、原检查顺序的安全约束和发布门槛不削弱。
3. 原应用扫描、冻结和 generated 三阶段均必须在返回清单前确认两条精确键都存在且符合原件摘要。此要求固定给当前发布候选，工作树首次检查在 unchanged 早退前完成，复读不合即停止。独立历史清单校验与没有这些图片的单元样本不强制两图。用局部包装在真实候选的每个调用点强制执行，不能由 CLI、配置或候选文件取消。若未来合法移除任一图，须另审兼容策略。
4. tests/unit/test_release_automation.py 加 W2–W6 正反例，含两原件单独扫描及当前候选双图必有、漏图、两阶段均漏、同名目录、别名伪后缀、大小写、交换、第三图、真实原件命中合成敏感值、单独容器分支、超限和清单不一致，均用替身验证不触发上传。docs/deploy/FRONTEND-RELEASE.md 只改候选扫描事实，发布工具由主会话负责，独立评审后再核是否可用。既有历史账本异常大小的[独立风险](../REVIEW-EDU-PACKAGE-DESIGN-R1.md)仍须单列，B 不调整 recover、baseline 或回执。回退恢复拒绝 WebP，停止候选，不自动重传。

## 验证与阶段

基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [300 项输入](input.sha256)和[额外八项](checks.sha256)。2026-12-13 在项目外独立临时目录复制 234 个小程序文件、前端测试与三个工具。仅在副本模拟 A，保留仓库 Git HEAD 作为主题测量基线，指定独立输出。真实工作树保持未改。模拟状态为原 1,542,966 超限 → [隔离后清单](simulation.sha256) → 1,480,760 字节，余量 19,240。两份清单仅去掉台历、替换注册行和样例。注册表从 ae3865b1 变 fdddffa2，样例从 88f037c5 变 3a50063e。运行以下检查，九图另核学习和错题各 9 个不同文件摘要，.pimg 预期 9，第六项为 space.jpg。

~~~sh
python3 tools/validate_miniprogram.py
node tools/check_themes.js --baseline=25412ff2605562e52ea65b0aff6e299669c12f8b --output=isolated.json
node --test --test-concurrency=1 tests/frontend/{theme-adapters,theme-media,theme-state,navigation-6b,navigation-simplification,p2-records,schedule-panel,today-schedules,travel-calendar}.test.js
~~~

| 核对 | 已取得证据 | 批准后仍须执行 |
| --- | --- | --- |
| A1 资源与源码 | 副本 22 页通过，[六主题静态检查](simulation.json)通过，主题图 141,499 字节 | 当前宿主同版重算，执行原校验和设计检查，复核真实资源引用及保留件 |
| A2 交互 | [离线定向](simulation.tap) 71 过，无跳过，两个九图样例只读结构核对 | 两组九图、单图、预览、失败、日程兼容跳转、深链接、报表、六主题全量适用测试及 ESLint |
| A3 原生 | NOT_RUN | 六主题 390×844 和 430×932 节点与截图及现行设备门禁，失败即阻断 |
| B 预检 | W1 原版拒绝已核，W2–W6 NOT_RUN | 覆盖原案及增量测试、格式、静态、原发布门禁和独立实现评审 |

当前仅工程候选和隔离证据。不得据此修改批准清单、宣称当前包体通过、推断平台包大小、执行生产迁移或上传。
