# Test strategy — FEAT-001

2026-12-13 · [按知识目标归并](../../specs/active/FEAT-001-IDENTIFY-TARGETS.md)分别检查同科多页、重复原图、考点和题号保留、异作及独立练习隔离、歧义不强制归并、复核与检查点版本。实图内容验收与自动化独立。

2026-12-13 · [学习照片校准回放](regressions/REG-20261213-IDENTIFY-CALIBRATION.md)分开检查出站图与原件、跨学科证据和教材隔离。真实模型用已授权三科回归与另抽三张核对，不用自动通过替代家长内容验收。

2026-12-12 · [TEST-3456-01](../../specs/evidence/EVD-20261212-LEARNING-3456-01.md)。TK01–06 分开验证真实教材元数据、错版、故障回退、首次确认和等价复用。MR01–06 按原作答和本题已确认关联回放状态、计数与游标，SQLite 和 MySQL 5.7 至少五万题、十万作答并含真实学习关联。KD01–07 覆盖来源与草稿版本、幂等、冲突、权限、清理和回退。两个入口交叉重开、六主题原生截图和真机结果须单独记录。设计导出和模拟模型均不得代替相应验收。

2026-12-12 · `TEST-STRATEGY-20261212-MISTAKES-02` · 本地验证中，未上传。[错题验证](../../specs/evidence/EVD-20261212-MISTAKE-NOTEBOOK-01.md)区分来源转录与家长指定、独立学习、回放及共享图片删除。用隔离 MySQL 5.7 和 SQLite 覆盖 5 万题与 10 万次作答。原生合成页面证据不覆盖外部模型准确性和真实设备。[判题及 6B](../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)分开验证混合批次、无错、核验矛盾、模型异常、跨家庭、并发决定与按次纠正。合成答题结果只验证策略。

2026-12-12 · `TEST-20261212-INTAKE-01` · [学习与复习验证索引](../../specs/evidence/EVD-20261212-INTAKE-01.md)。本地验证须区分缺模式的旧客户端、明确授权的自动提交和无模型人工输入。分别断言发生数、规范身份数、复习进度和反馈数。文件 SQLite 及隔离 MySQL 5.7 用同步屏障在模型执行期提交人工接管或取消。原生节点和截图按主题、机型、宿主与状态记录，单测与离线设计导出不能替代真机或内容验收。 迁移从空的隔离库升至历史版本后放入测试数据，单独检验 0032 的升级和无新事实时的回退，再向前验证现行版本。复跑[混合客户端与同名异义](regressions/REG-20261212-INTAKE-IDENTITY.md)时保留家长授权、原进度和考点的逐片段来源。

2026-12-12 · `TEST-20261212-TODAY-SCHEDULES-01` · 日程回归使用 `today-schedules.test.js`、`schedule-panel.test.js` 与 `test_today_schedule_projection.py`。覆盖换日、切孩子、归档、后台回执、零点、跨来源冲突和报告隔离。`tools/prepare_schedule_native.py` 生成离线副本，`tools/schedule_native.js` 在两档六主题采集节点和截图。呈现夹具、控制器联动、平台确认框及真机键盘分别计证。[第 5 项 Spec](../../specs/active/FEAT-001-TODAY-SCHEDULES.md) · [本地验证，未上传](../../specs/evidence/EVD-20261212-TODAY-SCHEDULES-01.md)

2026-12-12 · `TEST-20261212-NAVIGATION-6B` · 本地实现，未上传。[导航 Spec](../../specs/active/FEAT-001-NAVIGATION-SIMPLIFICATION.md) · [执行记录](../../specs/evidence/EVD-20261212-AI-MISTAKE-AND-NAV-01.md)。6B 使用 `tools/prepare_mistake_native.py` 和 `tools/mistake_native.js <width> <port> --assisted --project=<copy> --output=<out>` 验证五项选中、题目详情与核对状态。6A 使用 `tools/prepare_theme_native.py` 在全新临时目录建立禁云合成副本。按视口分别运行 `node tools/theme_native.js <width> <port> --project=<copy> --output=<out> --navigation`。用同一项目分别执行 `--header-actions` 检查设置整行进入独立旅行、面板优先返回、连续忙时拦截、编辑和待上传的取消与放弃（模拟弹窗答案）及返回设置，`--actions` 检查主题和输入状态。下列旧记录菜单、内嵌组件及其专项脚本只适用于当时的冻结版本。

Spec02今日追加已生产交付、DONE/completed：最终默认全量1492PASS/146条件SKIP/254.51s，最终真实MySQL5.7.44的15PASS/43.48s，Ruff/format1312、mypy204、DAG204/5通过；独立R2首轮两MAJOR经真实日期及题单竞争Red/Green修复，第二轮APPROVE/0未解决。生产apply、新连接verify、幂等及READ ONLY原服务6项/30分钟、3pending、3卡/14题通过；HTTP/原生/真机NOT_RUN。旧测试首败及旧404根因PARTIAL保留，不用新PASS覆盖历史。[交付EVD](../../specs/evidence/EVD-20261208-ADD-THREE-TODAY.md) · [评审](../../specs/evidence/REVIEW-20261208-ADD-THREE-TODAY.md)。下方Spec01为旧版本历史。

今日追加三条维护Spec01本地验证：当前SQLite/CLI及相邻合同65PASS，5文件Ruff/format通过；默认全量1487PASS/144SKIP/2FAIL，孤立重测2PASS不改变整轮FAIL，根因仍待诊断。隔离MySQL13PASS未封存启动源码，不能代替最终哈希验证。生产prepare/完整dry-run回滚，零提交；跨日停止、独立评审待完成、HTTP/原生/真机NOT_RUN，非发布通过结论。[日志及范围](../../specs/evidence/EVD-20261207-ADD-THREE-TODAY.md)

2026-12-07 Spec02撤回复用增量：客户端209文件逐SHA匹配0.1.23上传清单；旧查询服务对生产库显式READ ONLY事务核验124份非空摘要、354考点、648题及完整题干/答案/解析，零写入。恢复后npm435PASS，原材料/回填集成44PASS；其他适用静态和评审结果见[本轮EVD](../../specs/evidence/EVD-20261207-OLD-REVIEW-PATHS.md)。无新增UI，六主题/双视口新设计验收N/A；HTTP/真机NOT_RUN。

历史Spec01（已取消，非当前源码）的结果：前端原27项Baseline及真实6FAIL/7PASS Red后，全量440PASS；默认全Python1474PASS/157条件SKIP，真实隔离MySQL5.7.44的材料API/规模专题26PASS另跑，SQLite新增/相邻56PASS。后续修正新MySQL测试夹具的外部开关依赖，外层false时26PASS/0skip/109.03s，生产默认值不变，snapshot05独立增量评审APPROVE。迁移完整的附加全量MySQL诊断8FAIL/1617PASS/6SKIP，8项均为诊断scheduler=false与通知配置前提冲突；默认通知合同1PASS和独立迁移库runtime模块9PASS覆盖8/8失败，原整轮保持FAIL，先前漏迁移诊断亦不改标。grade专用库4PASS另跑。覆盖家庭/角色/归档/替代与删除边界、SELECT-only、两锚游标失效、12规则/12考点/65,536字节、10,003历史索引与常数查询，以及前端独立分页、迟到响应、scope清理和两宿主入口。Ruff/format、mypy204、架构204/5政策、ESLint、设计policy、小程序与六主题预算通过。原生与发布状态以[本轮EVD](../../specs/evidence/EVD-20261207-REUSE-REVIEW-DETAILS-IMPLEMENTATION.md)为准；前项数据库文中的UI NOT_RUN是该历史切片的状态，不覆盖本轮。真机/读屏/系统大字及真实双账号尚未执行。

2026-12-07逐条明细数据库切片：SQLite服务/CLI34项、真实隔离MySQL5.7.44服务18项及相邻58项通过；覆盖前像/范围/版本/租约漂移拒绝、已选题保护、事务回滚、幂等、后改内容拒绝回退、RR锁等待后current-read及提交后pending。内容稿03被首审拦截，04固定snapshot03复评APPROVE；45句口诀逐句独立核对。生产完整事务干跑回滚、apply、新session verify、幂等already_applied及独立原始SQL只读复读均通过：124材料/354考点/648题、旧身份全保留，学习/日期/进度/反馈/计划等保护摘要一致。全Python1449PASS/131条件SKIP，真实MySQL18另跑；npm435PASS、Ruff/format、mypy203、architecture203/5政策、设计证据和小程序检查通过。6项指定原资料缺口令内容验收PARTIAL；API/UI、六主题原生及真机NOT_RUN，不能用数据库结果替代。[EVD](../../specs/evidence/EVD-20261207-CATALOG-DETAILS-DATABASE.md) · [独立评审](../../specs/evidence/REVIEW-20261207-CATALOG-DETAILS.md) · [ISS](issues/ISS-20261207-CATALOG-DETAIL-CONTENT.md)

2026-12-07限定首检改期：`tests/integration/test_catalog_reschedule.py`20项、`test_catalog_reschedule_cli.py`3项、真实隔离MySQL5.7.44的`test_catalog_reschedule_mysql.py`3项及现有政策/空日/目录/题单回归55项通过，无skip。测试统一固定时间源并覆盖2035宿主回放、重封非法输入、新入口跨scope逐字段保持、保护漂移回滚、提交后复验pending和RR锁等待后current-read。snapshot02独立复评APPROVE，生产dry-run/独立复验/幂等及真实微信数据3项/15分钟/3题通过；目标截图和真机NOT_RUN，完整内容PARTIAL。[Spec](../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md) · [EVD](../../specs/evidence/EVD-20261207-REVIEW-START-TODAY.md) · [ISS](issues/ISS-20261207-CATALOG-RESCHEDULE-TESTS.md)

2026-12-07清旧重建最终新增82项、相关回归85项及真实MySQL5.7七项均通过，无skip；覆盖跨租户引用拒绝、冻结/双基线、SQL与媒体失败、提交后恢复、材料hold、真实coverage discover及幂等不重置新进度。R3固定31文件快照复评APPROVE。生产0031严格结构/17触发器、savepoint完整演练、实际清理重建、独立连接保护摘要及日期逐项核对通过；真实微信报表100天52/55/19、库存三页126唯一项、superseded0、历史3及3份提交详情200。实际备份隔离恢复、完整题库/缺图内容和真机仍未完成。[本次证据](../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)。此前134条保留历史刷新验证仅为[历史阶段](../../specs/evidence/EVD-20261207-THREE-SUBJECT-CATALOG-APPLY.md)，不代表当前数据。

2026-11-30 学习照片裁剪检查新增和补传的确认、取消、重试与临时文件生命周期，并用合成 PNG、JPEG 和长截图核对实际导出像素。0.1.22 的 390×844 和 430×932 各通过六主题十态，保留 120 组原生节点及截图，覆盖缩略图、滑杆同步、导出及异常布局。系统选图、真机与可访问性待验。[FEAT-016 验证证据](../../specs/evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)

2026-11-15 知识考点和题库验证分开记录正式学习确认、建议题有效性、当日抽样以及历史改写与回退。使用 SQLite 功能和规模回归、隔离 MySQL 5.7 迁移及查询计划、前端交互测试与 390×844、430×932 两档六主题原生快照。真实模型内容回放、生产历史数据和实际设备验收独立。见[本地实施证据](../../specs/evidence/EVD-20261115-KNOWLEDGE-EXAM-QUESTIONS-01.md)。

0.1.21 最终候选通过上述两视口的实际本地 API 主路径和六主题 180 组原生节点及截图校验。生产 0030 的迁移与实际运行账号只读校验通过。042 接管后的真实 AppID 健康和既有七项读取通过。获批历史清单已回填 45 批，核验 264 个知识点身份、要点与复习进度，重跑第 1 批验证幂等。生产备题终态已记录。0.1.21 按用户指令直接上传开发版，真实双账号和图片所有者验收为 NOT_RUN_USER_WAIVED，题库开启后的主路径与真机验收待完成。[发布记录](../../specs/evidence/EVD-20261115-KNOWLEDGE-RELEASE-PREFLIGHT.md)

同服务备题候选以隔离 MySQL 5.7 测量两个实例同时领取、租约过期接管与迟到结果，以 0.25 vCPU／512 MiB 容器复现保存返回后继续备题及停机重启恢复。真实微信云托管启用、实际缩零后的恢复及生产资源观察仍单列。[同服务备题验证记录](../../specs/evidence/EVD-20261116-SAME-SERVICE-REVIEW-RUNNER.md)

本次回填后复跑历史改写、题库、题单、模型接口和发布门禁定向集，共 78 项通过。架构和批准设计证据校验通过。

执行多执行器的 readiness 合同用例时，在临时 SQLite 文件中使用独立连接事务，启动后等待各执行器完成首次轮询，再断言分析执行器故障和恢复的 HTTP 状态。Skill 包验收核对清单、改动拒绝和冻结镜像中的运行时加载。

[FEAT-014](../../specs/active/FEAT-014-DAILY-REVIEW-WORKSHEET.md) 增量的题单权威、租约、角色/删除隔离、迁移/索引和预算在 SQLite 与隔离 MySQL 5.7 验证；真实 Ark 只用公开合成案例验证出题、实际引用与降级。角色测试使用真实认证，两种 SQLite 写入顺序及 MySQL 锁前角色变化均需验证。原生按主题注册表和当前两视口，以保留生产页面控制器的合成传输副本取证，并独立检查题单页的原生标题与返回图标；前台跨日另用非上海设备时区和精确时钟的测试核对。模型结果、模拟器、家长语义验收、真机和云端实测分别记为实际状态。[本地证据](../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)

发布入口回归覆盖候选包、默认预检、确认边界、未知回执的只读核对、版本恢复和日志脱敏。测试用假平台命令，无生产写入。[CLOUD-002 验证记录](../../specs/evidence/EVD-20261108-CLOUD002-RELEASE.md)

孩子切换标题行按 [DESIGN-005 Spec01](../../specs/completed/DESIGN-005-CHILD-SWITCH-HEADER.md) 用 `node tools/theme_native.js <width> <port> --child-heading` 检查六主题，每档 90 组。常用两档之外，本 Spec 加验 320×568。用 `--child-sheet-actions` 检查今日、日程、报表及设置的切换弹层，旧版曾用 `--header-actions` 验证记录类型菜单，当前检查设置中的旅行入口。原生节点、截图、哈希、操作及未运行项分列。[本地验证](../../specs/evidence/design005-20261108/README.md)

获批的六主题统一页头运行 `node tools/theme_native.js <width> <port> --header-blend`，按当前两档各执行 108 组。单次用例保留原生节点、截图和哈希，覆盖 13 路由、缺图、长标题、子页分支与菜单；该历史版的 `--header-actions` 用于点击当时的记录菜单。0.1.19 候选的两档各 108 组通过，每档六组记录菜单和主题切换通过，430×932 另有 30 组照片入口与异常状态通过。370 项前端测试通过，真机与系统辅助功能待验。设计 HTML 的 216 张批准导出单独归档。[版本证据](../../specs/evidence/client-release-20261108/README.md)

按[GOV-004](../../specs/completed/GOV-004-AGENT-DEVICE-CHECK-MATRIX.md)，当前两档检查矩阵下，17路由与8共享态覆盖六主题共300组；DESIGN-003增加的7种媒体/菜单运行态共84组。`node tools/theme_native.js --list-viewports` 可列出当前档位，取证时按档位选择模拟器并启用 `--refinement` 枚举新增状态。默认输出到 `dist/theme-native/`；归档时用 `--output=` 指向本轮独立目录。原三档450组计划、批准设计导出和已有原生结果按各自版本保留。局部调优的媒体角色Red→Green及未验范围见[2026-11-07 EVD](../../specs/evidence/design003-20261107/README.md)。

2026-11-06 [前次全栈交付验证](../deploy/releases/20261106-fullstack-040-client-0.1.18.md)：同一冻结源沿用11/05两行测试维护后的Python988/56条件skip、SDK25、隔离MySQL48/0skip、前端359及静态PASS；获批v2唯一完整40/40、三科15/15和原37/40 FAIL分别保持。生产0025→0027/current/check/strict17触发器/双投影/实际040CRUD通过，真实微信七路GET全200。93组原生状态节点/PNG保持；320/390确认框CUA视觉和取消已补，430原证据保持。工作日两处实际HTTP保存/回填、摘要及来源跳转经原生AX观察PASS；合成SQLite及私有三文件配置例外独立记录，设备/可访问性仍NOT_RUN。040 normal100%与0.1.18官方上传/版本bump成功；家长内容PENDING、线上生成率未测、体验/提审/正式发布未推进。备份保留列表因站点安全策略NOT_RUN。

2026-11-05 System One辅助验收验证revision `TEST-EVD-20261105-SYSTEMONE06-01`：[本轮EVD](../../specs/evidence/EVD-20261105-BUG036-SYSTEMONE06.md)绑定candidate02生产源及唯一AST相同的格式修正、验收保留/阈值/降级/迟到写回/事务边界、64KiB响应流及共享槽测试，和同15份真实材料×3轮×启闭90次生成。原产物保持、生成成功率、验收意见和人工内容review分别统计；保留首败、脚本试跑错误和中止版本，不混入最终分母，不以no_finding代替内容PASS。Spec05分类/近期池/关系测试随路由清退，旧草稿确认/0027兼容及match缓存修复回归仍保留。新[辅助验收REG](regressions/REG-20261105-SYSTEM-ONE-ACCEPTANCE.md)取代退役路由，历史[Spec05 EVD](../../specs/evidence/EVD-20261105-BUG036-SYSTEMONE05.md)中的36/40、关系召回85%、37/45对43/45与内容FAIL不重标。无生产业务写/部署；原30+3材料已清理的历史NOT_RUN保持。其他任务及下文历史数字均绑定各自范围。

2026-11-05工作日验证revision `TEST-EVD-20261105-WORKDAY-02`：已批准Spec02/Architecture02/DREV02的本地增量由独立国务院日期期望、API、SQLite迁移/重启、真实planner队列与页面VM验证。Red后最终专项16PASS；最终全Python919PASS/52隔离MySQL条件skip，145.32s；新增旧fingerprint/停用活动例及增强window断言后重跑全量，此前917PASS日志保持独立。最终全前端359PASS，Ruff/format/mypy/DAG/设计policy/小程序/ESLint通过。三精确视口双宿主48组原生节点PASS；截图RPC失败、真机/读屏/大字/独立Review及本增量隔离MySQL未完成。全库Alembic check有四个既有learning_records索引漂移，隔离0025/0026对比一致、工作日表无新增漂移；整体检查仍FAIL，不豁免发布门禁。[EVD与版本清单](../../specs/evidence/EVD-20261105-WORKDAY-IMPLEMENTATION-01.md)保留范围、首败及恢复条件；没有云交付，不混用历史版本验证。

2026-11-05成功率Spec04验证revision `TEST-EVD-20261105-BUG036-SUCCESS04-01`：用户明确批准[Spec04 / Architecture04 / Prompt06](../../specs/completed/BUG-036-FIXED40-SUCCESS-REPAIR.md)，本地13/16实现单份未解来源核验、技能/对象边界和空结果终态。冻结12/15的预期Red为5FAIL/1PASS；最终代码测试、原固定40、前置探针及18条近期真实材料的分母/结果分别记录于[本轮EVD](../../specs/evidence/EVD-20261105-BUG036-SUCCESS04.md)。真实材料完整15条、3条取消原图404，缺失不计模型调用失败，也不从总样本隐藏；首attempt与最多3attempts分开报告，内容验收等用户review。
原40 fixture/评分/顺序/门槛和预算不改；自动科目PASS不等于内容PASS。历史12/15的33/40 FAIL、10/13的34/40 FAIL及真实30+3内容FAIL保持版本绑定；无前端、MySQL新隔离库或云发布验证的项目不冒称PASS。

本轮最终全量903PASS/52条件skip（首次902PASS/1就绪超时FAIL、隔离8PASS与同命令复跑均保留），Ruff/format/mypy/架构/diff通过；独立代码Review未执行。固定40自动39/40＝97.5%、三科93.33%达原门槛，但内容另有1FAIL；真实15条可执行首轮12/15、最终13/15，13输出至少2份需修改，3份原图404。全部真实材料与最终提案仅留本机私有报告供用户review，不入库、不正式确认；61业务表＋Schema前后62/62指纹一致。

缓存OPS发布Spec01批准后实际门禁：[EVD](../../specs/evidence/EVD-20261101-BUG036-CACHE02-RELEASE-GATE.md)。
冻结10/13固定40case34/40（85%）/三科66.7%–86.7%FAIL，0基础设施失败、empty/pending/formal0；所有6失败case保留分母。
停止实际GRAY创建，不能按批准或工具维护通过越过FAIL；当时活动12/15不进入10/13该次结果。
两工具等价/语法、全库Ruff/format865、当前mypy/DAG/head、前端349/ESLint/设计policy及管理员/应用Schema等实际PASS独立记录；没有新云交付。

缓存10/13[早期发布准备证据](../deploy/releases/20261101-knowledge-cache-release-preparation.md)绑定039基线＋批准10文件的冻结payload：
857PASS/52skip、MySQL5.7新库8PASS与150payload源静态通过，首轮夹具/缓存打包/DockerHub失败保留。
该阶段全库7E501/格式2文件与运行Schema未验，批准后工具维护及运行Schema已通过；
该冻结发布候选的fixed40为34/40FAIL，是该次实际发布停止原因，容器未完成/云部署NOT_RUN仍独立。内容03不进入此冻结候选/测试，不覆盖旧失败；其后独立12/15诊断33/40见本页顶部。

2026-11-01内容Spec03历史验证revision `TEST-EVD-20261101-BUG036-CONTENT03-03`：获批范围本地12/15，[12 EVD](../../specs/evidence/EVD-20261101-BUG036-CONTENT03-ACCEPTANCE.md)166专项/896全量PASS、52条件skip，全库Ruff/format、mypy151、架构4/151与diff检查PASS。独立两组Review发现素材纠正归属和运输字节错误，经真实2FAIL/1PASS修复，第二轮0新确认问题；直接调用/探针不冒称pytest全量。原30一次完整attempt为20产出/10内容PASS/9严格PASS＋1正确拒绝，原六PASS回退3；补充0/3严格PASS、边界7/10，内容FAIL。实际RSS/成功请求字节与token已留证，失败完整成本及最大9图SDK/云资源未验；51/61表指纹一致、10表变化归因未证，资源/审计PARTIAL。没有云交付/业务写入/前端变更；清理与链接闭合见12 EVD。历史11/14[机制EVD](../../specs/evidence/EVD-20261101-BUG036-CONTENT03-IMPLEMENTATION.md)163/893、范围外lint FAIL及合成9×10MiB构造保持原时点，不代验12实时SDK/模型峰值或语义结果。

2026-11-01缓存最终验收核验：[报告](evidence/BUG036-CACHE02-FINAL-ACCEPTANCE-20261101.md)沿用源SHA仍一致的116专项/857全量+52条件skip/真实MySQL5.7 8PASS，不重复声称新行为测试。此次实际执行version/service:list及全库Ruff/format：最新云039 normal不覆盖10/13，Ruff7项E501、format1文件FAIL仍范围外。部署NOT_VERIFIED，内容失败与本地机制PASS独立记录。

2026-11-01缓存验证revision `TEST-EVD-20261101-BUG036-CACHE02`：获批Spec02本地10/13，真实预期Red12FAIL/47PASS保留；最终116专项、857全量PASS/52默认环境skip，独占utf8mb4 MySQL5.7迁移/Schema/8PASS零skip、结束销毁。本任务9份代码/测试Ruff/format、mypy151、架构4/151通过；最后全库Ruff7项E501、format1文件FAIL来自范围外旅行/并行BUG-037证据脚本，先前832份formatPASS保留原时点，不能写当前全量静态通过。[版本绑定EVD](../../specs/evidence/EVD-20261101-BUG036-CACHE02.md)保持首次夹具/旧版本断言/网络失败、独立审查和文档核对；09/13内容失败与10/13机制通过分开。没有本次部署、生产重试或原生页面变更。

2026-11-01旅行交付验证revision `TEST-EVD-20261101-0.1.17-UPLOAD-01`：168份冻结源复用349/ESLint/依赖验证对象；本轮official login/preview/upload均PASS，包体1,191,019字节、成功后bump0.1.17。原三尺寸双宿主42组与局部方法/CUA、039微信健康保持自动证据。正向focus/前后分页与双真实家庭非owner门禁由用户本轮准确确认，记PASS_OPERATOR_CONFIRMED，代理先前一账号无正式照片的NOT_RUN日志不改。三Spec开发DONE归档；设备/读屏/键盘/完整内容与体验/审核/正式发布缺项独立。[上传报告](../deploy/releases/20261101-client-0.1.17-upload.md)、[用户确认](evidence/client-release-20261101/operator-acceptance.json)与原生/实库证据分别绑定，不以发布状态冒充测试。

2026-10-26生命周期调整：已云端交付范围的Spec按用户要求记为开发`DONE`并归档；本文件的验收矩阵、测试结果和发布门禁不变。下方按日期保留的“Spec留VERIFYING”等判断为原完成口径；未运行检查仍为NOT_RUN，实际失败仍为FAIL，验收待补独立列在[Spec状态清单](../../specs/STATUS.md)。该2026-10-26时点BUG-035/导入精简尚未交付；当前旅行三增量已随039/0.1.17开发DONE，原验收缺项独立。具体规则见[治理Spec](../../specs/completed/GOV-002-CLOUD-DELIVERY-DEVELOPMENT-COMPLETION.md)。

2026-10-25导入精简Spec01/Architecture01/DREV02：直入原图相册、同步防重、取消/失败零业务写入、两种hide/show返回顺序预览恢复、真实scope/卸载拒收、AI两值不被导入更改、失败批次跳过已收讫项均须有动作回归。349项前端通过；新设计15张仅HTML，最终源码5态×320×568/390×844/430×932共15组原生节点/PNG另验；430 CUA实际打开/取消、选3张合成图、中途1/3失败及重试到核对通过，设置两值保存/返回为方法级证据。[当前证据](evidence/travel-import-simplification-20261025/README.md)绑定源SHA并保留首次53/58失败/修复经过。后端/SQL未改，不重复实库/后端全套；iPhone/Android真机、真实软键盘、读屏/大字/家长验收NOT_RUN；iPhone相册原图经微信后EXIF保留率不能用桌面JPG无EXIF替代。

2026-10-25 BUG-035批准范围：相册success/cancel/fail与hide/show、实际切scope/卸载、草稿保选/新version、仅补缺日期、部分保存/确认重试、选点/预览恢复、迟到画廊响应必须有动作回归。CR-001设置保存中提前/完成后返回两时序必须恢复缩略图，先红后绿并原生方法复验。gallery新增focus_photo_id/previous_cursor需验证深于20条、前后首尾、旧cursor、跨家庭/孩子/到访、删除/归档/viewer。SQLite与真实MySQL5.7分别运行单到访/1000到访五万照片，focus40000前后窗≤6领域查询/20条/<64KiB/<500ms/<16MiB，实际gallery索引及无filesort；不得以possible_keys代验。真实MySQL首次选错计划后使用既有索引hint，最终5项无skip通过；worker并发夹具对秒级DATETIME舍入最多3秒轮询，生产策略未改。当前前端347/专项41、后端全量781/46条件skip（最终hint前），最终专项21/3skip及实库5通过。最终源14态×320/390/430共42组原生节点/PNG含210px测试键盘占位；430实际隔离选图→补日期→保选→确认→精确回看通过，地图修正测试marker后方法级通过。真实JPEG临时API与真实云/AI/真机分开，未知日期绝不代填真实确认。真实云3草稿/0正式、城市“大连”、同批重试/409恢复/展示已验，AI两失败/一空候选，质量未通过。日期/正式确认、新focus云端、设备/实际键盘/大字/读屏/家长验收尚缺；[本轮证据](evidence/travel-diary-e2e-20261025/README.md)不以HTML、合成transport或旧0.1.16上传替代。

2026-10-25客户端0.1.16发布复核：依赖离线核对、335项前端、ESLint、17页/1221792源字节、DAG150和current-policy设计验证通过；preview1178893字节，upload1178991字节。新增旅行私有媒体路径，双账号门禁由用户确认通过；设备/完整媒体生命周期仍未代验。037冻结150源/依赖匹配，真实live/ready200；未变化的后端套件不重复运行。[发布记录](../deploy/releases/20261025-latest-client-upload.md)。

2026-10-25 BUG-034: [current evidence](evidence/footprints-timeline-20261024/README.md) records frontend335/ESLint/source budget/DAG/design SHA PASS and 320/390/430 native18 states each (54 node/PNG pairs) plus actual390 interactions. The 430 capture completed after the user unlocked the Mac on 2026-10-25; device/accessibility/user acceptance remain separate. No backend/API/SQL change, so backend/MySQL suites were not repeated for this UI diff. Synthetic native screenshots never substitute for real media or user acceptance.

2026-10-24最小权限启动回归（已批准CRUD Readiness Spec01/Architecture01）：必须在本机任务独占MySQL5.7库创建仅SELECT/INSERT/UPDATE/DELETE账号，确认trigger元数据可见0、默认Schema/ready通过、CREATE/ALTER/TRIGGER实际被拒绝；错revision、缺表/列/索引继续失败。发布账号显式严格模式检查trigger，删除一个后失败并恢复；CRUD严格模式也须失败。发布工具固定输出不得含URL/凭据。此项补齐原root-only测试盲区，不能只用mock或admin代替。本轮6项权限、年级4/今日1/永久13/计划2共26项实库通过，后端780 passed/46条件skip、Ruff/format740/mypy150/DAG150通过。今日MySQL既有用例不得假定DATETIME带小数的available_at立即可领取：实库round至下一秒，测试按Worker重试合同有界轮询最多2秒，保留唯一提示/审批/零正式写入断言；attempt04失败与attempt05通过均保留。[证据](evidence/latest-backend-release-20261024/README.md)区分生产037读取smoke与用户写入/设备未验。

2026-10-24历史MySQL迁移隔离：永久替代0022保护用例必须使用独占历史库、固定0022和冻结列SQL种子，不能由最新API创建年级确认后跨历史Schema，也不能放宽0025保护或skip。断言拒绝后revision/正式事实/queue守恒，清理合成依赖后0021结构与head重升；finally只销毁本用例库。本轮MySQL13项/年级4项及SQLite迁移4项通过，[证据](evidence/latest-backend-release-20261024/README.md)保留先前失败。

2026-10-24标题约束增量：已批准Title Limit Spec01/Architecture01/DREV04。新生成/PATCH标题统一trim后1–20码点、无内部换行；覆盖0/1/20/21/120、非BMP与绕过验证的provider实例、版本/JSON/任务/正式事实零写入，及旧120字完整读取/审批/记录/删除/主动精简。前端覆盖计数、无效零PATCH、失败保留及不同操作幂等键、reset/hide后排队焦点失效。先红后绿：后端11失败/9通过，前端4失败；现专项后端52、前端18，全量后端780通过/40个MySQL环境相关跳过、前端332通过。三视口各13态原生共39态和独立复核通过，含20字标题两行、14px计数/错误、21/空/旧120/非BMP、错误/保存及旧标题实际滚动；[绑定证据](evidence/SUGGESTION-TITLE-IMPLEMENTATION-20261024.md)明确真机/键盘/大字体/读屏未验，Spec留VERIFYING。下方120字用例仅为旧数据兼容，不再代表新生成/编辑有效上限。

2026-10-24今日卡片显隐增量：已批准Card Visibility Spec01/DREV03。前端测试覆盖所有无资格/eligible空态、可写/只读、Task优先和开关关闭、生成/失败/失效/删除恢复、显示投影零写入、隐藏仍自动提示、请求失败保留及重置。原生要求21卡片态×320×568/390×844/430×932，节点与截图共同核对空区零节点/额外间距、邻接分区字体家族/字阶/字重/行高/字距一致、长标题完整、全宽胶囊及44px触控；另回归6个既有DREV02弹层态。当前327项前端和三视口81组原生通过（63卡片＋18弹层）；320初次取证脚本未计既有44px触控下限，改采实际bar/section矩形后全部重跑通过，首次失败留证；源码绑定、实际结果和设备/可访问性缺口见[本轮证据](evidence/TODAY-CARD-IMPLEMENTATION-20261024.md)。设计63张和旧弹层45组不能代验新卡片。

2026-10-24建议弹层精简增量：针对等待中的重复确认/关闭、失败保留和同幂等键重试运行前端专项；标题/元信息、全宽确认、等宽编辑/换项、独立暂缓、44px关闭和8px间隔须由320×568、390×844、430×932原生节点和截图共同验证。覆盖普通与历史长标题、旧120字兼容、实际滚动或全内容可见、等待、失败、编辑及邻接待学状态；新生成/编辑有效上限由上方DREV04改为20码点。合成副本只增加测试setter和标题滚动取证绑定，禁止业务写入；45组取证及源码/工具版本说明见[实现证据](evidence/SUGGESTION-SHEET-IMPLEMENTATION-20261024.md)。默认字体模拟器不代替系统大字体、读屏、实际键盘或真机。

2026-10-24今日学习增量专项：按两份批准Spec04执行`test_today_learning_policy`、`test_empty_day_early_review`、`test_learning_suggestions`、`test_today_learning_migrations`、`test_today_learning_reads`及`today-learning.test.js`。迁移固定0022→0024，避免独立0025改变旧库夹具；SQLite10k/50k验证有界上下文、槽索引和实际SQL数量，自动提示普通命令≤15条领域SQL（身份认证固定查询另计），/current≤8。MySQL5.7须实际引擎验证，MySQL8不可替代。78张设计PNG与合成原生矩形各有用途，均不能代替键盘、读屏、真实设备或内容/主体适用验收。精确本轮结果和未执行原因以[证据](evidence/TODAY-LEARNING-IMPLEMENTATION-20261024.md)为准，默认关闭且未部署。

2026-10-23 BUG-031门禁：`tests/performance/test_footprints_reads.py`显式参数化SQLite与真实MySQL5.7，各执行单到访/1000到访的50k分布；MySQL未配置仍skip，发布必须单独运行且无skip。每例创建独立临时库，从冻结迁移链升head；解释实际预览SQL及绑定参数，检查每分支实际key=ix_footprint_photo_visit、type=ref/range，外层PRIMARY/eq_ref和无DEPENDENT，而非possible_keys字符串。保留500ms/16MiB/查询数/响应预算，验证精确前四、deleted/跨家庭排除及下一页；Decimal按FastAPI真实编码测响应大小。最终冻结源码31项专项/规模结果与首次失败均见[证据](evidence/FOOTPRINT-PREVIEW-MYSQL57-20261023.md)，不替代云端owner/真机/全球底图验收。

2026-10-20 永久词条替代增量：测试单项完整覆盖的严格AI合同、跨科目人工标注合成语义样本、原分析流水线可选阶段失败降级，以及服务端覆盖快照与确认事务。验证编辑/篡改不生效、实际历史守恒、旧材料与Review重建不恢复、当前/未来自动行移出不补题、既有人工预约消费一次、仅所选词条删除、并发幂等、持久游标与租约重试/取消。SQLite和真实MySQL5.7分别执行迁移与行为门禁，10k/50k双状态目录检查真实ORM计划、查询数和响应预算；自引用SET NULL需显式反向索引覆盖批量清理，MySQL回退先移除自表外键再删除其索引。真实模型样本通过只代表该样本集。具体DREV已批准并实现，新筛选/分页/迟到响应/只读/共享内嵌和几何审计反例已测试；完整三视口原生截图与iOS/Android验收仍独立记录，自动化不抵扣。实际命令、结果和缺失项见[本轮证据](evidence/AUTO-SUPERSEDED-REVIEW-20261020.md)。

2026-10-18 FEAT-012增量：合成照片不得含儿童内容；测试覆盖独立EXIF字段与解码10s超时、未知时间、确认幂等/版本/候选、原件24h/草稿168h、权限/归档/冻结、真实清理编排、worker确认竞态、有界画廊/草稿与镜头跟随。50k照片含单大到访及1000到访两种分布，核对SQL计划、查询数和响应预算；真实MySQL5.7门禁单列，未配置只能skip。解锁后24态×3隔离原生节点/PNG/SHA通过，见[原生范围](evidence/child-footprints-20261018/native/README.md)；不抵扣27态缺失7态、完整插件包、真机相册/海外地图、真实AI分层和私有云owner验收。HTML或mock不替代这些门禁。命令/当前结果见[实现证据](evidence/CHILD-FOOTPRINTS-IMPLEMENTATION-20261018.md)。

## Required layers

### Behavior-first execution and evidence

开发/测试顺序以 [开发协议 Gate E](../ai/DEVELOPMENT-PROTOCOL.md#gate-e--implementation)
为准：新增行为/Bugfix 走 Red → Green → 必要 Refactor → 复验；纯重构走
Baseline → Refactor → 行为保持验证。环境/语法错误不是 Red，最终通过不能抹去
首败。例外必须说明替代可失败验证、Owner和风险，不能以流程勾选替代验收。

测试必须调用真实改动路径、断言有意义的可观察结果和禁止副作用；反转核心条件、
移除授权/租户过滤、部分提交或返回空结果时仍通过的测试不能证明对应行为。
期望值不得由生产同一个 helper 计算；质量分数也不能证明未覆盖路径有效。
重试/幂等除重复/并发外，还需在有意义的副作用检查点注入中断并验证恢复守恒。

### Project quality-tool policy

Owner 为项目维护者（产品负责人/获授权实现者）。范围、依赖和门槛改变需具体
Spec批准；本次只增加适用政策，不安装 Crapper/Dryer/Mutator 或等价工具。

| Signal | Tool/version and status | Scope / command / budget | Decision and failure action |
|---|---|---|---|
| Complexity + coverage / CRAP | not configured；已有 pytest-cov 不等于 CRAP 接入 | 定量命令/预算 N/A；依赖和门槛未批准 | 职责/复杂度由Review检查；需要工具时另定锁定版本、输入格式、范围和预算 |
| Duplication | 定量检测 not configured；语义重复由Review核对 | 改动及相关权威路径；新增工具命令/预算 N/A | 分数只筛候选；抽取仍需同语义、Owner、Contract、消费者和变化轴 |
| Mutation effectiveness | not configured；无变异工具依赖 | 命令/超时/门槛 N/A；尚未选定工具 | 先证明测试可对错误行为失败；以后报告区分 killed/survived/uncovered/equivalent/invalid/timeout，不以退出0冒充通过 |
| Historical regression | 既有 `tests/` 测试可用；新增REG索引只有模板 | 每任务从相关ISS/REG选精确命令，纳入Spec测试点 | 不搬测试；没有坏/好版本与实际Red/Green的案例不记active覆盖 |
| Reviewer positive/negative replay | not configured；尚无获确认的不可变标注夹具 | 本地/CI/定时命令和预算均N/A | 规则/模型/提示/工具改变时评估适用案例；未重放写not run，无案例写缺口 |

未配置工具不计通过，也不凭本政策变成强制安装。未来若批准阈值，核对操作符及
等于阈值时的实际判定；未覆盖不等于死代码，删除仍需调用/契约/运行证据。
CI/hook、合并队列、定时评测和自动收紧门禁均未由本次接入；不宣称已强制执行。

### Trial baseline and learning loop

根 [REVIEW](../../REVIEW.md)、[ISS](issues/README.md)、[REG](regressions/README.md)
和[新EVD模板](../../specs/evidence/EVIDENCE-TEMPLATE.md)构成记录入口；
历史 `docs/quality/evidence/` 继续作为原事实来源，不迁移/重写历史PASS。
EVD绑定Spec和被测对象版本，版本变化需重新验证，旧证据对新对象为stale。
隔离、未执行、stale不算通过；根因/漏检层、修复回归和适用上线观察决定ISS关闭。

本轮[GOV-003](../../specs/completed/GOV-003-TDD-CODING-REVIEW-INCREMENTAL-MERGE.md)
仅验证治理就绪，前端349项为开始时基线，不能据此断言TDD/Review改善。
后续已批准任务分别记录阶段证据、首轮有效发现/误报、修复轮数、人工投入、
发布后回归与样本/窗口；没有真实任务样本时效果保持NOT_RUN。
当前结果及剩余通用validator缺口见[EVD](../../specs/evidence/EVD-20261028-GOV-003-BASELINE.md)。

### Product-specific layers (existing contract)

- Unit: review intervals, feedback transitions, backfill, normalization and Todo grouping.
- Integration: SQLite transactions, family isolation, submission confirmation, activity records and reports.
- Contract: HTTP request/response shape, job lifecycle, upload validation and stable errors.
- Provider: deterministic adapter restricted to test/e2e plus Ark response-shape parser fixtures; live Ark smoke is secret-gated.
- Ark context transport: unit fixtures must cover default-on session reuse, explicit stateless rollback,
  ten-minute expiry, reverse best-effort cleanup, strict Schema in both modes, no explicit `caching`, safe
  cached-token telemetry and zero response-ID reuse/logging. A real latency comparison uses paired samples with
  alternating mode order and reports only duration, turn count and cached-token aggregate; compare samples with
  the same turn count and do not treat a single run as conclusive.
- Analysis Agent resilience/privacy: fixtures must prove that 20 unmatched candidates fit in one batch tool round
  plus a final round under the eight-turn cap; the last turn rejects tools and a deadline derived from the persisted
  five-minute lease minus the writeback reserve does not call the provider after expiry. SDK retries must be zero.
  Invalid tool JSON/shape/type/range/subject must execute no query and receive a safe same-loop correction. Log
  capture must assert generation/batch counters while excluding child text, subject, keywords, raw output and
  dynamic schema paths. Integration must drive retryable output/transport/budget failures
  to exactly three durable Job attempts, capability/input failures to one, and retain SQL uncertainty, cancellation,
  late-result and readiness behavior.
- Analysis proposal quality: deterministic tests must prove configured/analysis subject separation, unconfigured
  preset recognition, same-loop correction for empty proposals and model-authored runtime claims, three-attempt
  durable exhaustion, non-empty guarded writeback, and dry-run/idempotent/tenant-scoped legacy repair. Release also
  requires the fixed deidentified 40-case live Ark gate: 12 Chinese, 12 mathematics, 12 English and 4 multi-subject
  cases, at least 30 rendered images, scheduled in a deterministic Chinese/mathematics/English round-robin with one
  multi-subject case after every three rounds. Under [KG-MATH-01](../../specs/completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md)
  every failure remains in the end-to-end denominator and at least 99% must pass (40/40 on this fixture).
  The report also counts successes on the first attempt. Subject-semantic rates exclude only the exact infrastructure terminal code `analysis_failed`; output,
  schema, subject, evidence, empty-proposal and all other failures stay in each affected subject denominator. Every
  subject denominator must be non-zero and at least 90%, with zero empty/remaining pending and zero formal writes.
  Reports may contain only case IDs, static codes, attempt counts and aggregates. Missing `ARK_API_KEY` is NOT_RUN
  and must be reported separately. The production photo-submission rate is measured separately for the deployed version.
- [KG-MATH-02](../../specs/completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md) also uses eight frozen synthetic
  complex pages, four development and four held out. Score each required target with its local evidence,
  prohibited additions, independent target pairs, and expected rejection of non-learning material.
  Report complete drafts and correct rejections separately. Use `tools/evaluate_complex_photo_quality.py`
  with the same input and evaluator for both frozen application versions.
- Staged analysis (`BUG-028`): provider tests cover transport/HTTP/auth/incomplete/schema categories, absolute
  deadlines and process concurrency. Durable tests cover validated cache reuse, poison-cache rejection,
  full candidate/source coverage, manual confirmation/cancel/TTL/deletion, and late-result guards. MySQL 5.7
  specifically overlaps checkpoint save with manual confirmation and checks recovery/indexes. Live tools default
  to the staged factory; the original 40-case gate is supplemented by 24 reproducible multi-photo cases repeated
  three times. Source/subject checks are automated; neither these nor historical name overlap constitute independent
  human semantic truth. Historical replay reads one authorized family in a read-only transaction, excludes
  knowledge created after the submission, omits unversioned present-day Todo state, cleans temporary images and
  reports only case aliases/metrics. Interrupted/failed runs remain in evidence and cannot be silently replaced.
- [课标 MCP](../../specs/active/FEAT-001-MCP-CURRICULUM.md) 的离线用例覆盖配置、DNS 与实际连接、协议、调用预算、逐目标引用、异常降级、租约及确认快照。显式执行 `PUSH_KIDS_RUN_MCP_LIVE=1 uv run pytest -m live tests/live/test_mcp_curriculum.py -q` 可验证公开词召回及隔离 SQLite 的合成材料端到端路径。后者需要现有 Ark 凭据。模型与服务实时结果只证明对应样例，独立保留内容复核和发布质量门禁。[证据](../../specs/evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md)
- 教材校准 [Spec01](../../specs/active/FEAT-001-TEXTBOOK-GROUNDED-KNOWLEDGE.md) 的定向测试覆盖材料复核后出站、
  公开词和来源校验、错版降级、时间/字节限制、原名和教材名匹配、编辑与删除、SQLite/MySQL5.7 确认事务、
  旧端及六主题双宿主。通过共享确认入口实测 20 条目标的请求体，并在两种数据库统计历史详情的字节和查询次数。
  真实 Ark 固定40 v2 保持历史分母。启用后的真实搜索、同样本回归、家长内容评阅独立留证。
  模拟器节点、截图及故障重试与物理设备键盘、系统大字和读屏分别验收。[本轮证据](../../specs/evidence/EVD-20261114-TEXTBOOK-KNOWLEDGE-01.md)
- BUG-036 cache Spec02: [approved revision](../../specs/completed/BUG-036-CHECKPOINT-RETRY-STRATEGY.md)
  `BUG-SPEC-20261101-KNOWLEDGE-CACHE-02` requires review1 refusal/reuse uncertain cache read/write
  rejection, terminal Worker cleanup, review0 correction recovery and explicit parent retry's fixed
  semantic-unit purge. Test scope includes TTL/revision/input invalidation, extraction/group preservation,
  family/child/submission isolation, archived/deleting boundaries, stale lease/attempt/cancel,
  SQL commit rollback, original Job reset and missing-job concurrent repair. MySQL5.7 must use a
  newly created utf8mb4 task database, migration head/schema check and actual overlapping retries,
  family→child→job→submission lock observations and late checkpoint refusal. No production resets.
  [Cache02 EVD](../../specs/evidence/EVD-20261101-BUG036-CACHE02.md) records actual pre-fix12FAIL/47PASS,
  final116focused/857full PASS with52environment skips, isolatedMySQL8PASS and failures/retries.
  The six new MySQL cases explain the increased default skip count; separately configured suite has
  zero skips. No new coverage threshold is configured; pytest-cov availability does not establish one.
  Same-three09/13 content results and same30FAIL remain independent of this10/13 mechanism verification.
- BUG-036 source-grounded content Spec03: [approved scope](../../specs/completed/BUG-036-SOURCE-GROUNDED-CONTENT-REPAIR.md)
  requires identical original-source inputs for merge/correction/review, complete output review,
  audited evidence/confidence ownership, exact source ledger and final zero-based item aliases.
  Synthetic cases must allow legal source-backed subject correction and empty extraction, reject
  malformed or foreign references, and protect q/material/i/o correction boundaries even after
  candidate provenance changes. A real SDK with local MockTransport verifies actual request-body
  byte counts including Unicode/image inputs; the pre-SDK dictionary is not transport evidence.
  [12 EVD](../../specs/evidence/EVD-20261101-BUG036-CONTENT03-ACCEPTANCE.md) binds honest review-finding
  Red/Green and immutable11/12 snapshots. Original30/68 images and4 submissions containing text
  retain one final attempt each;29 sufficient sources must pass complete content/output contracts,
  while case11 correctly rejects missing scope and stays in30. Supplemental3/6 images and10
  synthetic holdouts have separate denominators. Current-session source inspection, old6PASS
  regression audit, READ ONLY61-table before/after and private cleanup are required.
  No test may hardcode source answers, replace failed final attempts with diagnostics, or infer
  content PASS from internal review. Source hash I/O/cancellation, exact64KiB storage edge,
  skipped MySQL/Worker/device/cloud checks remain separately stated limits.
- BUG-036 / Prompt04 content baseline: [Spec01](../../specs/completed/BUG-036-KNOWLEDGE-GENERATION-FINAL-PROPOSAL.md)
  requires full candidate/omission accounting, identical review/correction aliases, safe unchanged targets,
  one bounded material recovery, execution timing after queue acquisition, selected historical name/range/skill
  verification, same-name rejection retention,20-query/100-history/512KiB bounds,18/33 core calls and18 cache keys.
  [Active mechanism REG](regressions/REG-20261031-KNOWLEDGE-GENERATION-MECHANISMS.md) links actual Red/Baseline/Green
  and immutable safe source/test snapshots; old-snapshot replays performed after implementation are labeled honestly.
  The exact-expiry queue-versus-total label remains PARTIAL. Synthetic tests do not prove model semantics.
  Fixed same30 real sources and68 original images use Doubao with2case concurrency, one attempt per source,
  no DB/Worker/checkpoint/business POST, current-session C1–C6 judgments, all failed cases and original6PASS
  preservation. Correct insufficient-material rejection stays in the30 denominator.6 synthetic holdouts are
  separate. READ ONLY61-table before/after fingerprints and private image/identity cleanup are required.
  [Historical EVD](../../specs/evidence/EVD-20261031-BUG036-IMPLEMENTATION.md) preserves staged07/08 tests;
  [current09 EVD](../../specs/evidence/EVD-20261031-BUG036-PROMPT09.md) and the current-session report keep
  C1–C6 content judgments separate from existing summary/uncertainty output contracts, all rounds and
  boundaries.09 has26outputs/12content passes/10complete passes and5/6holdout boundaries; acceptance remainsFAIL.
  A61-table audit is not inferred from no-write code:09 has60matching tables and one notification-delivery
  change38→37, whose writer is unverified. Retain thatPARTIAL and0test writes without concealing the delta.
  Current reviews, token/time metrics and local-only delivery are version-bound. The release40-case/native/device/MySQL
  gates are not replaced;46 environment skips and unrelated full-Ruff failure remain explicit.
- Mini program: request client, formatters, state reducers and structural validator.
- Design evidence: repository-local editable SVG/self-contained HTML, required viewport/state PNGs,
  dimensions, SHA-256 values and approval identity are checked offline; historical external-tool records
  do not satisfy or block the current gate.
- Visual/runtime: WeChat DevTools compile plus captures for changed states at the [current portrait viewports](../design/frontend/FRONTEND-DESIGN.md#9-视口与适配). Record device preset, renderer, base library, DPR, font scale and source revision. Check physical iOS/Android capabilities separately when required by the release or task.
- Native geometry: ordinary page roots must not move horizontally; seven-day, three-range, four-budget and seven-weekday controls must all be visible. Circular controls have a width/height difference of at most 1px and regular touch targets are at least 44px. `overflow-x:hidden` and HTML screenshots do not satisfy this gate.
- Review-inventory native geometry regression: after changing selectors or row actions, collect `boundingClientRect` results from the WeChat Mini Program renderer at each current viewport. Check the time view's two equal 44px segments with an 8px gap, the subject/count views' single full-width trigger and opened option list, a long title, and an open ellipsis menu. Each option and group toggle is at least 44px high; every control remains inside its content row without overlap; the ellipsis is 44×44px (±1px) and has at least 8px clearance from adjacent text. A partial-row check applies only to multi-column selectors that contain one. Run the geometry audit on captured rectangles and inspect native screenshots for text wrapping. CSS inspection, self-contained HTML and screenshots alone are insufficient to mark this gate passed.
  In DevTools, start the local automation endpoint with the installed WeChat CLI (`/Applications/wechatwebdevtools.app/Contents/MacOS/cli auto --project /absolute/path/to/push_kids/apps/miniprogram --auto-port 9420 --trust-project` on macOS), select each simulator viewport, then run `node tools/review_inventory_geometry.js capture <time|subject|count> <390|430> <output.json> [--open-menu] [--open-filter]` for every view/viewport pair. The capture contains only numeric rectangles and excludes child text/IDs; store screenshots containing child content only in the approved local test location, never in the repository. `node tools/review_inventory_geometry.js audit <capture.json>...` rechecks retained numeric evidence, including historical captures.
- Interaction state: adding a subject/activity writes only after explicit confirmation; cancelling a catalog or reminder editor performs zero writes. Member self-removal is checked in both UI state and service integration tests.
- Notification channel: no test may reach a real WeChat endpoint. Unit covers notification policy,
  per-field-type clamping (`thing` 20, `short_thing` 5, timestamps never truncated), dedupe keys, retry
  backoff, template parsing and AES-GCM receiver encryption; integration
  drives the whole channel through the `recording` sender and a scripted sender, and must cover queueing
  conditions, in-place refresh, cancellation, member switches, grant quota, bounded retry, refusal, lease
  recovery, an undecryptable receiver, an unavailable channel, revocation on leaving the family,
  membership re-check at send time, a mapped template slot with no content (skipped as
  `template_field_missing` without calling the provider or spending a grant, then re-armable), the 30-day
  retention window and the dispatch trigger token. Integration template fixtures must keep the field
  shape of the templates actually selected in the WeChat console, so a mapping mistake fails a test
  instead of a real send. Business
  time is injected explicitly; a test that reads wall-clock 19:00 is invalid. Live WeChat send and real
  `wx.requestSubscribeMessage` acceptance remain manual, staged gates.
- Reminder settings screen: page tests must prove that the switch state and the WeChat grant state stay
  separate — a failed preference write rolls the switch back, only an `accept` decision is reported as
  authorized, an unavailable channel or an old WeChat client requests nothing, and unreadable delivery
  history degrades only that section. `wx.requestSubscribeMessage` is stubbed; the grant call must be
  asserted to happen before any awaited request so the real client keeps its user gesture.
- Deployment configuration: `tools/notification_config.py check` must agree with the runtime template
  parser and the 32-character key rule, and must never print the key itself. `from-wechat` converts a
  WeChat `gettemplate` response offline; its output must parse with the runtime parser and it must
  refuse unknown notification types, unknown template ids and error payloads. Its label-driven mapping
  must be asserted against the console template bodies, including that `开始时间` wins over a generic
  `时间` slot.
- MySQL: fresh Alembic migration, schema drift check, identity/family isolation, idempotency, Worker lease and confirmation transaction using `PUSH_KIDS_TEST_MYSQL_URL`.
- MySQL 5.7 read-path compatibility (`ARC-015`, `BUG-SPEC-20260912-MYSQL57-01`): the production engine is
  WeChat Cloud Hosting CynosDB MySQL `5.7.18`, which has no window functions. Any release that changes SQL
  MUST run the affected Today/Todo/Report/history/list paths against a **real MySQL 5.7 server** via
  `PUSH_KIDS_TEST_MYSQL_URL` and confirm they return the existing contracts with indexed plans. This gate is
  **blocking for backend cloud release**; SQLite compilation and MySQL 8 `EXPLAIN` evidence cannot substitute.
  Captured runtime SQL must contain no `OVER (` window projection or `WITH ... AS` dependency.
- Cloud storage/identity: local fakes cover contract branches, but real two-account owner rules, metaid decode and public-ingress rejection are mandatory staging tests.
  Staging status: **PASS (2026-09-06, operator-confirmed)** — two real accounts exercised owner isolation,
  metaid decoding, and public-ingress rejection. This closes this test-strategy gate but does not close the
  separate privacy/deletion, backup/restore, worker-topology, device, or production-release gates.
- Container: build, non-root UID, unprivileged internal port 8000, deployment-config consistency,
  live/ready and graceful termination.
- Bounded reads (`TEST-PERF-READ-001..005`): keep scale fixtures separate from the fast correctness
  suite; record runtime, hardware and dialect. Query-count tests prove O(1) list projection, while
  scale tests assert item/byte/memory bounds and aggregate conservation. SQLite `EXPLAIN QUERY PLAN`
  and isolated MySQL `EXPLAIN` cover dominant History/Todo/Report/list paths. Middleware tests assert
  route-template-only duration/size events and absence of concrete IDs, query/search/cursor values or
  child content. Timing comparisons use identical fixtures/environments; skipped MySQL or staged
  checks remain explicit release risks.

## Gates

```bash
uv run pytest --cov=push_kids --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
uv run mypy apps/api/src
npm test
npm run lint:miniapp
uv run python tools/check_architecture.py
uv run python tools/validate_design_evidence.py --check-current-policy
uv run python tools/validate_miniprogram.py
uv run python tools/audit_database.py data/push_kids.db --require-empty
uv run pytest tests/performance/test_read_paths.py -q
```

Isolated MySQL gate (blocking for backend cloud release — must be a real MySQL 5.7 server per `ARC-015`):

```bash
PUSH_KIDS_DATABASE_URL='mysql+pymysql://<migration-user>:<password>@<host>/<db>' uv run alembic upgrade head
PUSH_KIDS_DATABASE_URL='mysql+pymysql://<migration-user>:<password>@<host>/<db>' uv run alembic current
PUSH_KIDS_DATABASE_URL='mysql+pymysql://<migration-user>:<password>@<host>/<db>' uv run alembic check
PUSH_KIDS_TEST_MYSQL_URL='mysql+pymysql://<test-user>:<password>@<host>/<isolated-db>' \
  uv run pytest tests/integration/test_mysql_runtime.py -q
```

No live provider call is required for deterministic CI. If `ARK_API_KEY` is present, a separately marked smoke test may run and must not print requests, images, responses or the key.

FEAT-013 grade gate: `test_grade_policy.py`, `test_grade_confirmation.py`,
`test_grade_confirmation_migration.py`, `test_grade_confirmation_reads.py` and frontend
`grade-confirmation.test.js` cover school-year boundaries, first confirmation, shared retries/conflicts,
manual intent/version, archive/unknown/terminal/permission boundaries, rollback, App sessions,
restoration at a safe host, stale in-flight bootstrap synchronization, report-filter exclusion and
manual conflict recovery requiring a fresh choice without losing drafts. `test_grade_confirmation_mysql.py` requires disposable `grade_*` MySQL5.7
runtime/migration databases through the existing test URL variables; never point it at production.
Both engines exercise 50k archived rows plus five active children, a single limited query, actual index
plans and 8KiB response budget. Historical-schema migration fixtures seed their frozen column list,
not current ORM defaults. `tools/prepare_grade_confirmation_native.py` creates an offline synthetic
copy and `tools/grade_confirmation_geometry.js` collects native rectangles/screenshots. The 2026-10-24
run covers 17 presentation states at all three viewports, profile controls, native picker opening/cancel
and a CUA-scrolled short-screen error. Layout fixtures do not prove actual
foreground/picker semantics, accessibility focus or iOS/Android. Subsequent reviewed lifecycle/conflict
repairs have automated evidence but no native end-to-end acceptance. Independent read-only review passed.
Actual results and unexecuted gates:
[2026-10-24 evidence](evidence/ANNUAL-GRADE-IMPLEMENTATION-20261024.md).

FEAT-013 dialog simplification: approved `SPEC-20261024-GRADE-DIALOG-SIMPLIFICATION-01 / DREV02`
removes explanatory text and uses side-by-side later/confirm actions. Reuse the existing grade/profile/session
tests; update the old long-copy assertion without weakening the retained-choice/same-payload retry checks.
The native capture tool now writes to `evidence/grade-dialog-simplification-20261024/native/`, preserving
the original DREV01 evidence. Audit all three exact viewports for text/field clearance, 12px action gap,
approved flex allocation (including each button's padding), full-row containment, 44px targets and latest
fact without an editable picker. Long name, saving, error, conflict/latest and actual picker/retry/later
paths need fresh evidence; HTML and prior geometry are not substitutes. Final 327/53 automated checks,
51 fresh native states and actual picker/retry/later at each viewport passed. Computed button text contrast
is at least 4.5, including saving; the platform disabled-style override was fixed and all 51 states recaptured.
Unexecuted real-device/accessibility/full-business-native gates and distinct source stages are recorded in
[this change's evidence](evidence/GRADE-DIALOG-SIMPLIFICATION-IMPLEMENTATION-20261024.md).

FEAT-011 renewal gate: `test_notification_renewal_policy.py`, `test_notification_renewal.py`,
`test_notification_renewal_migration.py`, `test_notification_renewal_reads.py` and frontend
`notification-renewal.test.js` / `notifications.test.js` cover actor receipts, transaction rollback,
per-type cooldown, original-event registration, identity changes and synchronous native wiring.
`test_notification_renewal_mysql.py` additionally requires disposable MySQL5.7 runtime and migration
databases via `PUSH_KIDS_TEST_MYSQL_URL` / `PUSH_KIDS_TEST_MYSQL_MIGRATION_URL`; never target production.
Its migration, concurrent sessions and 50k receipt/attempt reads passed locally on2026-10-17.
The ordinary suite skips it without explicit configuration; the separate run is recorded independently.
Native geometry uses `tools/notification_renewal_geometry.js` in a verified useCloud=false copy with
synthetic states. It cannot prove real authorization, remembered choices, accessibility focus or delivery.
See `docs/quality/evidence/NOTIFICATION-AUTO-RENEWAL-IMPLEMENTATION-20261017.md` for actual coverage and
remaining device gates. The SQLite whole-schema Alembic check exposes four historical learning-record
index differences; the five new tables match metadata, and actual MySQL5.7 whole-schema check passes.

The BUG-027 release quality gate is stricter than ordinary CI and is run explicitly in a controlled secret-bearing
environment. It is blocking for release even though ordinary deterministic CI remains secret-free:

```bash
PYTHONPATH=apps/api/src uv run python tools/evaluate_analysis_quality.py \
  --cases tests/fixtures/analysis_quality/cases.json --report <private-temp-report>
```

For a controlled latency A/B, run at least two paired samples (three or more for a release decision):

```bash
PYTHONPATH=apps/api/src uv run python tools/benchmark_ark_context_reuse.py --runs 3
```

The benchmark alternates mode order and prints only mode, duration, generation count and cached-token aggregate.
It does not prove a speedup when the two modes take different generation counts.
