# EDU-07 · HOST-03 已有学习批次与教材确认宿主

2026-12-13 · EDU-07-SPEC-02 · DREV-20261212-EDU-LEARNING-01 · SHARED-UI-01 · EDU-CONTRACTS-02/03 · R2 · 本地 PARTIAL，包体 FAIL。实施仍在 active，未云交付。

## 给 10 和主协调

- 仓库基线 25412ff2605562e52ea65b0aff6e299669c12f8b。原 [HOST-02](../host-02/EVD.md) 归属 13 项先核实后保全，连同接线入口和旧总清单共 [22 个原件哈希](before.sha256)。实际副本在 prior/ 原相对路径加 .txt，22/22 核验。原其他 owner 路径只保留当时摘要，未回写。前版 103 项和旧 1,498,774 B 仅适用于历史版本。
- 本轮本域含未跟踪文件 [18 项](final.sha256) a60419606db891ca92829a2b74fb44648659c337c2c464d6028242c17497d134。[小程序 234 项](app.sha256) f19bec631854f393e9faa5cd40369653a079b14b704a7e921b4c1544acf55725。[依赖与测试 25 项](inputs.sha256) 6fa8b43f3c2ec3d31253546da319664f2d411a15b697fc9e56b845913109e137，含 10 的 api.js e0536826、五个服务端路由装配文件、00 夹具、测试和 harness。08 相关文件以 app.sha256 当版为准。
- 已在既有记录页和确认页接入，未动公共导航、页面注册、资源、主题、其他域、设计源或导出。07 净增 **34,418 B**，共享树 **1,532,387 B**，超 32,387 B。已暂停扩写，见[最小替代方案与逐项大小](BUDGET.md)、[实施前后交接](HANDOFF.md)。若 10 采用其评估的 11,428 B 同像素节省仍缺 20,959 B。不得删除仍在用的兼容入口或压源码。
- 10 无新全局注册或 API 诉求。沿用 api.education(child,path,{method,data,idempotencyKey}) 以及 api.downloadPreview 和 removePreview。默认继续关闭。bootstrap/education.py 中 readable、allow_confirmation 和 allow_cancel 分别允许旧有学习批次读取、提案操作和取消。汇总 writable 可能仅因 08 的 allow_attempt_actions 为真，无法独立判断每个动作。服务端仍做最终检查，拒绝后不向旧通道重放。
- POST /learning-batches、finalize、retry、editQuestion 仍被 gate 拦，且 learning.build_router 没有传入 enqueue 和 snapshots。progress=false，未传入 books 和 factory。现有学习上传、裁剪、普通录入日期、手动输入和 automatic_intake_disabled 的精确恢复保持旧路径。新版启动、识别、材料重试与改题未接，不能用试写探测。补录仅合成能力验证，待 10 联同 04 和 06 准备运行时信号、端口和合成集成环境。无新增合同或未批准 proof、计数、AI、sample、归档写入。

## 实际操作与缺口

| TP | 状态 | 核对 |
|---|---|---|
| 01 | PARTIAL | 原 records/intake 使用 latest_submission_id 或当前提交 ID，匹配同孩子同 ID 学习批次才打开原 submission/confirm。按科折叠、按题和知识切换、目标编辑与排除恢复、已有等价项复用、新定义和确认已学分开。现按单卡逐项确认。补录按项、章、全部排除，日期必填，复习默认关，124 排除 1 需按 100 和 23 分别确认。无真实后端全链。 |
| 02 | PARTIAL | 同批四版取消、根收据发现、续存、超时同键同请求重试、拒绝非本操作收据、换档迟到数据、同档同版隐藏后恢复目标、只读拒写。跨页草稿/多字段完整恢复、跨会话未知结果、跨设备并发、识别部分重试仍待补。 |
| 03 | PARTIAL | 模板真实挂载 knowledge-content 与 question-source，合成引用测试覆盖已核正文、图片页序、媒体版本、临时文件回收和失效。按 [04 核证](../../EDU-04/EVD-06-OCCURRENCE-SOURCES.md)，提案 members 保留 target_id，正式来源只在当前页按七字段折叠相同投影，保留 point_id 和 support_group。下一页仅用服务器游标，不拿边数替代 source_count。不同题源页不做跨页全量去重。未跑原生。 |
| 04 | PARTIAL | 可读状态和禁用、延迟、错误及重试合成验证，识别步骤无真实执行。多选整科提交、拆合与完整内容编辑、原题更改、跨页来回导航及全部设计状态未齐。 |
| 05 | FAIL | 静态及六主题检查均在 1,500,000 B 失败，无适配通过声明。没有改颜色或主题注册表。44 px、原生节点峰值、setData、长公式、深色、键盘及读屏 NOT_RUN。 |
| 06 | PARTIAL | 同版自动录入、人工录入、原草稿、裁剪、错题同页及相关测试通过，未做真机或生产回放。 |
| 07 | NOT_RUN | 未使用儿童材料、真实模型、供应商、付费或外发，66 图与三跑金标由 10 另排。 |

## 可重放验证

仓库根目录，Node v22.22.0。测试全用 node --test --test-concurrency=1，合成数据。首轮 [baseline.tap](baseline.tap) 的 education-learning、automatic-intake 和 intake-detail 为 57/57，exit 0。单独运行 tests/frontend/education-learning.test.js 的过程如下。

| 固定输入 | 失败与修正 |
|---|---|
| [red.sha256](red.sha256) 和 before | [34 通过、4 失败](red.tap)，exit 1，旧页面未提供批次或教材入口。首挂后 [38/38](initial.tap)，exit 0。最初测试源从 red2 同一前缀重取并与 red.sha256 一致。 |
| [red2.sha256](red2.sha256) | [40 通过、6 失败](red2.tap)，exit 1，续存、错收据、切档、编辑、来源边及图片错误。补齐正例操作键、成员/焦点及媒体上下文后 [46/46](green2.tap)，exit 0。 |
| [red3.sha256](red3.sha256) | 依据 04 的语义将重复投影用例从 Member 转至 LearnedEvidence，保留实际成员。[46 通过、3 失败](red3.tap)，exit 1，正式来源、题目正文和旧控件。补真题详情形状并修复后 [49/49](green3.tap)，exit 0。两轮中间输入的 .red2.txt、.red3.txt 与对应清单各 3/3 一致。 |
| [最终输入](inputs.sha256) | `node --test --test-concurrency=1 tests/frontend/{education-api,education-learning,education-mistakes,automatic-intake,intake-detail,mistake-notebook,ai-mistake-check,draft-subjects,learning-history,learning-photo-crop,p2-records,record-types,submission-materials}.test.js` [208/208](host.tap)，exit 0，其中含 49 项，不重复累加。 |

[退出记录](checks.log)。测试前检查同版哈希无差异，静态检查前后以 `shasum -a 256 -c` 复核 app、final、inputs 均 exit 0。

- `uv run python tools/validate_miniprogram.py` [exit 1](static.log)，1,532,387 B。
- `node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-07/host-03/themes.json` [exit 1](themes.log)，第 66 行 sourceBytes 断言，未产出六主题报告。
- `./node_modules/.bin/eslint apps/miniprogram/pages/{records/{index,intake},submission/{confirm,draft,detail,intake.education}}.js apps/miniprogram/components/{knowledge-content,question-source} tests/frontend/education-learning.test.js` exit 0。归属已跟踪文件 `git diff --check` exit 0，新增文件由哈希覆盖。
- CLI、390×844/430×932 原生几何与截图、真机、完整重套、后端与数据库、发布全部 NOT_RUN。10 独占限载和原生排期。主会话待完整范围后安排独立只读 Review。未派子代理。模型与 token 实际明细未提供，收益 NOT_MEASURED。

## 当前事实移交

同步本域 [Spec](../../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md) 与本 EVD，保持 APPROVED、IN_PROGRESS、NOT_DELIVERED。当前 UI-001-EDU-LOCAL-04 的仅注册描述已落后，主协调应替换为“已挂到确认页模板，开启条件下的合成操作有证据，默认未启用，源码超限，未验证原生”。FEAT-001 和 BHV-EDU-20261213-02 应在后端本地事实之外增加以上客户端范围与缺口。FEAT-014 的复习规则、016 的裁剪、017 错题规则、Architecture 的默认关闭及云交付阶段均无变更。共享正文由协调方统一更新。本轮未修改旧设计或历史验收结论。
