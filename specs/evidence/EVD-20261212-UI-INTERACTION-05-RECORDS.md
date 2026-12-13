---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: local-verified
owner: interaction_design slice / integration owner root
---

# EVD-20261212-UI-INTERACTION-05-RECORDS

- Requirement: [UI-INTERACTION-SPEC-05](../active/UI-20261212-INTERACTION-SIMPLIFICATION.md), AC-007～012 / TP-009～013，照片/语音/6B回归。
- spec_revision: UI-INTERACTION-SPEC-05 + UI-INTERACTION-ARCH-02，用户2026-12-12明确「批准 Spec05 和设计05，继续落地」。
- Design: [DREV05批准组合包](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)，记录区域显式继承04固定稿，不追认04历史批准。[设计检查](EVD-20261212-UI-INTERACTION-05-DESIGN.md)中的430精确像素PARTIAL保持。
- subject_revision: [source-manifest.json](ui-interaction05-records/source-manifest.json)只绑定worker详情修正后的87项切片交接时点，不是后续集成版本；HEAD为比较基线。root精确拒收修正后的最终源码以[59路径清单](ui-interaction-05-code-paths.json)和[主EVD](EVD-20261212-UI-INTERACTION-05.md)为准。
- result: 历史切片 local-targeted-passed；本报告逐阶段Red/Green和未验状态绑定各自交接时点。最终集成560前端、1954后端/194SKIP及六主题双视口708组原生呈现PASS，见主EVD；不把合成原生扩大为真机/真实HTTP/模型/私有云媒体/系统viewer或交付通过。独立评审结果以主EVD及版本化报告为准。

## Scope and output

学习和错题的新批删除日期/时刻、本批教材前端表单及其无消费者状态。材料/权限通过后，第一次明确录入冻结真实ISO时刻。接受结果未知时，重试保留原材料、键、时间及授权，不由能力刷新改变原请求；须恢复准确submission ID后进入同submission人工接管，不要求模型成功、不用cap.latest猜原批。未发请求的本地材料校验失败可standalone；后续root增加的精确409+automatic_intake_disabled是服务端保证零接受的另一例外，可清授权换键并保留原时间，进入standalone人工或待确认重试；generic409、同文案和网络失败不解锁。学习初始只有“录入”，文字/语音/照片仍走原save/authorization，失败保留材料并出现“直接填写学习”。原状态未知时保留可编辑输入及具体恢复错误，允许重试恢复，禁止另建正式事实。沿途scope变化拒绝旧作用域请求和导航，人工意图只允许一次、准确ID及同scope消费；不将文字直接视为已学习。例外的真实Red/Green见[AUTO-DISABLED证据](EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md)。

错题初始使用与学习相同的本地photos.wxml照片tile/grid与底部录入区，科目紧凑保留；添加仍调用原selection裁剪流程。移除前置介绍/复杂手填/日期/查看错题集。结果阶段保留按需手填、题号/区域、补图、原批未决重试。本批待核、待补图及已保存题详情统一在records的pk-sheet/mask内，44px关闭、可滚动正文及返回回执，底层aria-hidden且Tab隐藏。已保存题按实际question/attempt仅发一条有界详情GET，本批回执不丢；显示可空作答/家长错因，参考答案和AI依据独立。复用原mistakes/actions的evidence/preview/decide合同，不复制独立详情controller或全历史列表。误收纠正只作用于实际选定作答；学习是另一次默认不选的明确确认，打开学习sheet时下层详情不渲染，取消或成功恢复原题详情，无强制跳转。

生产改动：records/index.js、index.wxml、index.wxss、intake.js、mistakes.js、mistakes.wxml；新增records/photos.wxml、learn.wxml与mistake-detail.wxml；必要接入submission/intake.js、intake.wxml。回归只追加automatic-intake.test.js、ai-mistake-check.test.js，不改其他业务语义。新增[18态离线夹具](../../tools/interaction_record_fixtures.js)仅供既有theme_native runner，不复制controller或开启真实请求。

已删除时间/教材字段、handler及CSS；错题不再展示教材后删去该页无消费者的preferences读取；reports仍消费的records/history.*保留。本前端切片未改原服务/API、历史时间、旧客户端覆盖、错题列表/独立详情、模型判题或后端数据合同；后续精确错误码由learning owner窄修正，另见AUTO-DISABLED证据。root负责当前正文整合；worker随后同步Feature001/010/017、UI001/019及ISS，不用本阶段的文件所有权描述否认后续文档修改。

## Coding slice and actual checks

以下“最终”均指对应阶段运行，不是全任务最终版本。87项后root仍追加精确拒收恢复；最终版本560项前端/1954项后端与源码清单独立见主EVD，以下历史日志不改写。

| Phase / command | Actual result |
| --- | --- |
| Red：`node --test tests/frontend/automatic-intake.test.js tests/frontend/intake-detail.test.js tests/frontend/mistake-notebook.test.js tests/frontend/ai-mistake-check.test.js tests/frontend/p2-records.test.js` | 29项，25PASS / 4FAIL；久置新批时间、跨日原批时间、错题秒级时间、已存题导航差异。见[原Red](ui-interaction05-records/red.log)。 |
| Green同五文件 | 首轮29/29 PASS，见[green1](ui-interaction05-records/green1.log)；随后增加失败人工、授权冻结、材料失效、按次纠正、默认不选学习、可空人工及原批重试。 |
| 补测首败 | 80项中78PASS/2FAIL：partial失败重试错误要求本地照片（实际0请求，期望1原input请求）；另一项将“未冻结”误限定为undefined，而生命周期用null，改为语义断言，不当作产品Red。前者已修原submitMistake校验，凭原receipt重试无需本地重传。 |
| 最终：`node --test tests/frontend/automatic-intake.test.js tests/frontend/intake-detail.test.js tests/frontend/mistake-notebook.test.js tests/frontend/ai-mistake-check.test.js tests/frontend/p2-records.test.js tests/frontend/learning-photo-crop.test.js tests/frontend/voice-input.test.js tests/frontend/navigation-6b.test.js tests/frontend/record-types.test.js` | **80/80 PASS**，0 skipped，见[final-tests](ui-interaction05-records/final-tests.log)。覆盖照片/裁剪、语音与6B既有输入保护。 |
| 模糊提交Red：`node --test tests/frontend/automatic-intake.test.js` | 13项9PASS / 4FAIL：文本原键恢复、照片原键恢复、未知状态禁止另建及恢复中scope变动。原先“任何失败直接standalone”的断言改为仅未发请求的本地失败；见[ambiguous-red](ui-interaction05-records/ambiguous-red.log)。 |
| 弹层Tab Red：`node --test tests/frontend/ai-mistake-check.test.js` | 13项12PASS / 1FAIL：学习sheet开启后recordOverlayVisible未同步；见[overlay-red](ui-interaction05-records/overlay-red.log)。 |
| 模糊提交+Tab Green，两文件 | 27/27 PASS，增加准确原ID/版本的人工API接入、cap.latest无关及权限变化断言；见[ambiguous-green](ui-interaction05-records/ambiguous-green.log)。 |
| 最终重跑上述九文件 | **86/86 PASS**，0 skipped，覆盖新增6项增量及原80项邻域合同；[final-tests](ui-interaction05-records/final-tests.log)现在对应这一最终运行。 |
| Reviewer设计对照Red：`node --test tests/frontend/ai-mistake-check.test.js` | 14项12PASS / 2FAIL：原focus以卡片而非批准的dialog呈现、Tab尚未覆盖detail。见[detail-sheet-red](ui-interaction05-records/detail-sheet-red.log)。 |
| detail-sheet修正后九文件重跑 | **87/87 PASS**，0 skipped，见[detail-sheet-green](ui-interaction05-records/detail-sheet-green.log)。既有attempt/GET/decision测试保持；新增模板隔离检查、详情关闭保留回执、学习取消/成功还原同attempt及Tab状态。eslint、nodecheck、diff-check再次PASS。 |
| detail-sheet后`uv run python tools/validate_miniprogram.py` | shared工作树实际FAIL：**1,509,699B**；本次详情生产净增1,028B，独立task-only包校验仍由root执行，未删除必要功能或压缩源码绕过预算。 |
| `npx eslint tools/interaction_record_fixtures.js apps/miniprogram/pages/records apps/miniprogram/pages/submission/intake.js tests/frontend/automatic-intake.test.js tests/frontend/ai-mistake-check.test.js` | PASS。 |
| `uv run python tools/check_architecture.py` | ARCHITECTURE_VALID policies=5 modules=255。 |
| `uv run python tools/validate_miniprogram.py` | 上一冻结PASS：22 pages / **1,494,412B**。本次JS及并发工作树合并后实际FAIL：**1,507,334B**。root已确认shared工作树包含其他Education增量，最终按55项任务清单在独立worktree重新统计；不能把上一PASS扩大为最终包PASS。不通过压缩源码或删除必要语义绕预算。 |
| `git diff --check -- <本切片路径>` | PASS。 |
| 18态夹具结构及全部本地图片路径检查 | PASS，默认learnConfirmed=false；只有既有公共插画/主题样张，无儿童图片。 |

设计对照时发现最初学习确认写成详情卡内区域，和批准稿弹层不符，冻结前改为已有pk-sheet/mask、44×44关闭、背景aria-hidden；此为实现修正，固定设计源未改。之后完整80项重跑PASS。

44px静态核对发现原共享atoms照片移除钮为44rpx，在390宽不足44px；本切片仅在records样式覆盖44px×44px。照片格宽在双尺寸均大于44px，移除钮定位在单格内，图像/移除为兄弟节点；分段、照片tile/添加格/原图、语音触区及确认label沿用或明确满足最小尺寸，最终真实几何仍由原生runner逐节点验证，不将静态核对当原生PASS。该修正后定向80项及validator再次通过。

辅助原生runner仅扩展现有tools/theme_native.js的`--interaction`：34态×六主题，验证prepared SHA、无transport/额外业务请求、真实selector数量/44px/越界。`node --check`、eslint和diff-check实际PASS；本切片未连接原生端口。

root原生首轮18组检查实际发现：错题empty/one/nine的.up-tile/.pimg均为0，学习照片正常，原因是include的mistakes.wxml未独立import本地photos模板。root补上该import，不改断言。另发现学习确认sheet底部Tab仍可见；本切片新增窄syncMistakeOverlay，复用既有recordOverlayVisible，在开启/关闭/成功/inspect/重置/显示/离页同步，离页清除本页确认状态，不污染其他Tab；背景aria-hidden仍与m.learnOpen绑定。VM检查通过，原生须重跑后另行登记。root同时将本页授权说明.help.center和照片tile的.us设为14px；不改全局token或其他页面。以上失败截图及matrix由root保留于整合原生证据，本报告不提前声称修正已获原生通过。

独立Reviewer随后对照DREV04具名继承的source52/60/64，发现所有m.focus详情仍是背景pk-card，和批准的同页dialog不符。主会话解除相应冻结后，本切片只移动原focus块到mistake-detail.wxml，底层aria-hidden新增focus，Tab隔离同时覆盖详情和学习；未变更DREV、领域语义、原详情GET或复制controller。正文移动而非复制，五个生产文件合计净增1,028B（新模板3,725B，旧模板删除2,969B，其余272B）。新弹层原生几何/六主题截图由root重新生成，本切片87项VM/静态通过不能代替。上一轮原生数据为中途结果，不作为本次最终通过证据。

## 切片交接时点与最终整合

worker交接时未打开原生端口，因此当次为NOT_RUN；随后root完成六主题×390/430的今日300组、记录设置408组，共708组原生节点/PNG PASS，见[最终汇总](ui-interaction-05-native-final/summary.json)。原图系统viewer没有page.data替身，photo夹具只证明CTA，不曾实际执行系统viewer。真实相机/相册/裁剪、云端私有媒体、跨应用后台、真机、读屏/焦点、真实HTTP与权限并发、真实模型质量仍NOT_RUN，不能由VM/合成原生或HTML推定。

未发布、未上传、未提交或推送；Spec保留active、APPROVED，具体实施状态及独立R2结论以主EVD/Spec为准，本报告不代评审批准。新建日期可改/前置人工/批教材/已存题跳详情的旧当前正文已由root与worker替换，历史独立详情及服务兼容继续保留；证据历史时点不再当作当前实施状态。

历史详情切片manifest SHA-256：`b35d2305cfa9fe0e9b4f5b7f87b5653e4ca7486714d095abcb18558d8672cdfb`；[前一冻结](ui-interaction05-records/source-manifest-before-detail-sheet.json)为`c8adac24f0637d76165ddfac2178ef7ddd9b0aa6687ceb18c6a7020cccd3409a`；[原冻结保留](ui-interaction05-records/source-manifest-before-ambiguous.json)为`d6ac56affdb05c08664b432cfff808b7ca601e94c2808d0384a0c77b1e39e7c4`。这些manifest保留切片实际版本，不覆盖root后续精确错误码增量；最终59路径hash见上方清单。

上一冻结后只读核对发现：原POST响应丢失但后台可能已接受自动批次时，直接standalone的material_key因manual_subject与auto批次不同，不能推断不会重复创建正式发生。主会话明确授权修正后，上述Red→Green已解决前端另建路径：原save快照重放原key，准确原ID再调用既有`/submissions/{id}/manual-learning`版本化接管，已保存原批只打开原结果。人工编辑值经准确targetSubmissionId及scope传递，沿用原发生时间，不创建第二个批次。无法恢复（断网、材料失效或缺失编号）时保留错误及输入，不能standalone。VM证明这些前端命令/导航约束；真实HTTP响应丢失、云媒体恢复和后台事务并发仍NOT_RUN，既有后端锁/版本合同没有在本切片改动。
