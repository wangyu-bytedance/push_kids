# EDU-07 HOST-04 · R1 修正与复评移交

2026-12-13 · R2 · [EDU-07-SPEC-02](../../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md) · 原 SHARED-UI-01、DREV-20261212-EDU-LEARNING-01、EDU-CONTRACTS-02/03。沿用原批准，未改接口、资源、预算、设计、导出或 08 子文件。[独立评审 R1](../../REVIEW-EDU-07-IMPLEMENTATION-R1.md) 结论 BLOCK，复评待主会话安排。以下为开发侧定向自验，未自行关闭任何 finding。

## 给主会话与 10

- 仓库基线 25412ff2605562e52ea65b0aff6e299669c12f8b，工作区包含未跟踪代码。修正后的 [18 个归属文件](final.sha256) **756c49361d10f46fead7ca8b645675b6d2026218397d8826d827ece65d06a066**，含新增测试、适配、模板和共享组件。[234 个小程序文件](app.sha256) e6664089f1e7c945b85718124f353d268b1abe21f11e0d03971d33c1dc071316，[28 项输入](inputs.sha256) 446821a80a2a6d908c10ddb53b7051faff7f314e5ae0f9c5b02ca99646f1e793。10 api.js e0536826，现有 bootstrap/education.py bb80536e。
- 修正前先保全 [HOST-03 原件](host-03.tar.gz) 023318485bb16d7ea9eeca13697d2365a48fdc2b922a230a25a51cc7b45ebf44。262 个不同文件包含旧清单、Spec、EVD、总摘要。修正前工作树核对 18/18、234/234，依赖 24/25，唯一差异为 10 在途 bootstrap/education.py。仅在内存移去后来新增的 batch_read_snapshot 及装饰器依赖，还原旧 readBatch 装饰器，得到原 SHA 70752797d0679a2cd3763495862b24b3adee119dd1f8662a83a8554af959ced7，未写后端。归档后以 tarfile 逐项读出核对原 final、inputs、app，**18/18、25/25、234/234**。
- [实际字节差异](bytes.txt) 仅 6 个生产文件变更，07 比 HOST-03 增 6,787 B。记录页组件注册 -124、模板 +138、intake +390、确认页生命周期 -154、教育逻辑 +5,795、模板 +742。共 1,539,174 B，**超 39,174 B**。10 统筹包体。未压缩源码、删兼容入口或改门槛。
- 记录页 index.wxml 与递归引用的 photos、mistakes、mistake-detail、learn、mistakes/detail.facts 和 header-art 模板无两个组件实例。全树按标签复核仅 submission/intake.education.wxml 挂载，保留 confirm.json，移除 records/index.json 的两个无用注册。08 后续若在记录页用新实例，须经 07 恢复局部注册。

## R1 逐项

| R1 | 修正与实际验证 | 边界 |
|---|---|---|
| 01 | 退出编辑同时清 writing、goal、reason 与 detail。清理先撤销 host 与页面展示，再在 finally 清计时器和媒体。覆盖放弃、取消放弃、未改返回后开图、隐藏/卸载、文本及下载中换档。 | 合成验证，未做原生文件生命周期验收。 |
| 02 | 409/422 重新核对、内容续页或重载失败时，同主体内存保留原输入、提案、草稿、内容版本、目标与独立定义理由。版本一致才恢复编辑，定义同意清空。不同版显示原修改对照，失权、换主体及卸载清除。 | 不持久化，不向新版自动提交。 |
| 03 | 同页后台切回重核主体与能力，先 GET /receipts/{原键}。已完成即显示，404 或合法部分收据仅提供原键原体手动重试。私有内存保留选择、范围、日期、复习和原命令，凭据不放 data、Storage、URL 或日志。首 20 中断、100 后余 23、超时、过期重选、换主体及只读已测。 | 跨进程恢复端口未增加。 |
| 04 | 显式选择核明细 ID，全选及章排除核排除项与有效分片长度，不扫描全表。续存保持原根、顺序与已确定记录引用。显示逐项状态及取消原因，continuation.remaining_unknown 保持未知。确认与续存后重读批次头，操作余量和批次余量分列。 | 全选全集仍由服务端冻结范围证明。 |
| 05 | 按聚合 /points 分页，首屏最多 20，保留支持组及来源，页面只投影名称与规则。重复支持关系不折叠，明确剩余，未读完不确认。验证 20/21、首份内容考点空、游标快照变化、编辑保留绑定。 | 未新增目标归属字段。 |
| 06 | 正式发生与当前批次或版本不符时显示材料不可用，不提供无限重试，不取当前题图。正常来源沿原服务游标。 | **PARTIAL**。历史窄读由 00、01、04 核权限、取消余量后历史及旧图重号。现有入口只查活动版，未自行构造历史路径。 |
| 07 | 查看者在记录页可发现已授权学习结果，禁自动提交，确认页保持只读。 | **PARTIAL**。Capabilities03 只有 learning 和汇总 writable，不能区分仅确认、仅取消、仅错题。归档既有草稿的专门授权也未提供。00 与 10 需给具名动作及归档信号，旧门禁未绕开，无法宣称不同动作显示已正确。未请求启用任何真实 worker。 |
| 08 | 上海时间独立展示 occurred_at、created_at 和收据创建时间，跨年零点三时区实跑。 | 未跑真机。 |

## 命令及结果

Node v22.22.0，仓库根目录，单文件命令为 `TZ=Asia/Shanghai node --test --test-concurrency=1 tests/frontend/education-learning.test.js`。全部合成，无外发。

- [首轮输入](red.sha256) 对应 HOST-03 加新增回归。[Red](red.tap) exit 1，原 49 项通过，14 个新增失败。首次修正后 [62/63](initial.tap) exit 1，原断言假定续存命令是最后一次调用，现补核后续 GET。阶段 [63/63](green.tap) exit 0。同步校正旧合成收据的 pending 行、操作余量和续签版本，保留原提交语义断言。
- [第二轮输入](red2.sha256) [66/69](red2.tap) exit 1，恢复余量时未显式清除重试、过期及无效收据残留选择。[修正后 69/69](green2.tap) exit 0。中途 ESLint 因非严格空比较退出 1，改为整数检查。
- [第三轮输入](red3.sha256) [71/73](red3.tap) exit 1，续存明细身份和首份内容考点重复。[修正后 73/73](green3.tap) exit 0。
- 同版单文件命令分别指定 [UTC](utc.tap)、[America/Los_Angeles](la.tap)、[Asia/Shanghai](shanghai.tap)，各 73/73、exit 0。另 `TZ=Asia/Shanghai node --test --test-concurrency=1 tests/frontend/{education-api,education-learning,education-mistakes,automatic-intake,intake-detail,mistake-notebook,ai-mistake-check,draft-subjects,learning-history,learning-photo-crop,p2-records,record-types,submission-materials}.test.js` [232/232](host.tap) exit 0。含以上用例，不累加。
- [静态及退出记录](checks.log)。`shasum -a 256 -c` 核 app、final、inputs 前后一致。`uv run python tools/validate_miniprogram.py` [exit 1](static.log)。`node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-07/host-04/themes.json` [exit 1](themes.log)，同因预算，未生成六主题报告。沿 [HOST-03](../host-03/EVD.md) 的 ESLint 归属命令与已跟踪 diff 检查均 exit 0。
- 07-TP-01/02/03/04/06 PARTIAL，05 包体 FAIL，07 NOT_RUN。未占原生单槽，不跑重套、真实儿童材料、供应商、付费、数据库、云交付或发布。390×844 和 430×932、六主题表现、44px、键盘、读屏、真机与原生内存仍待验。主会话安排独立复评。未派子代理，实际 token 用量未提供，收益 NOT_MEASURED。

## 文档事实

Spec 保持 APPROVED、active、未交付。UI-001-EDU-LOCAL-04 的仅注册表述滞后，协调方应更新为记录页发现结果，确认页局部注册并挂载，核对、考点、题源与收据有本地合成证据。FEAT-001 和 BHV 当前需补上述范围、R1 BLOCK、权限与历史缺口。FEAT-014、016、017、架构默认关闭、原上传路径及发布流程无新增变化。共享正文由协调方统一合并，禁止将旧设计导出与旧静态通过计入本版。
