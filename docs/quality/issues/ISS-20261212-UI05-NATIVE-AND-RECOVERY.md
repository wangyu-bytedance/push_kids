---
id: ISS-20261212-UI05-NATIVE-AND-RECOVERY
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: closed
source: implementation-verification
owner: UI05主会话
severity: MAJOR
disposition: fixed
review_status: round3-approved-all-findings-fixed
observed_revision: UI-INTERACTION-SPEC-05 local intermediate
source_evidence: specs/evidence/EVD-20261212-UI-INTERACTION-05-RECORDS.md
closure_evidence: "REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03 + native-final/summary.json; snapshot03 APPROVE, all four findings fixed"
---

# UI05 本地验收发现与修正

本地未交付版本，无生产事故。二轮独立review已确认R1-01/02/03均fixed，APPROVE_WITH_MINOR、0未解决MAJOR/BLOCKER；仅新增R2-01切片EVD标注问题，已修正文，第三轮snapshot03限定复评APPROVE，四个稳定发现均fixed、0未解决问题。下表保留各切片首败/交接时点，因此“待最终”描述均属该次历史状态；当前最终结果统一见末段，不把历史pending当成当前事实。

| ID | 触发/实际影响 | 根因与修正 | 验证 |
|---|---|---|---|
| UI05-V01 | 错题empty/one/nine六主题共18组照片tile/grid原生节点为0，无法添加/查看照片 | WXML include内调用模板未独立import；mistakes.wxml补同owner本地import，不复制模板 | 原204组首败保留于native-diagnostic；original三态复验通过，最终完整矩阵待收尾 |
| UI05-V02 | 学习确认sheet下底部Tab仍显示，可离开模态背景 | 新sheet未同步既有recordOverlayVisible；窄syncMistakeOverlay覆盖开/关/成功/inspect/reset/show/hide，背景aria-hidden保持 | VM先1FAIL后PASS，最终原生probe通过，六主题双尺寸待收尾 |
| UI05-V03 | 原POST后台已接受但响应丢失后，人工standalone可能另建一次学习 | manual_subject参与材料键，不能用原判重推断零重复；接受状态未知的sent批使用冻结payload/原key重放恢复准确ID，进入原批版本化人工接管；未知状态禁止另建。未发请求的本地失败及下述精确零接受拒收可standalone | FIXED，本地文本/照片/未知/scope 4个真实Red后Green；该阶段邻域86PASS，真实HTTP故障注入/云媒体并发NOT_RUN，待最终独立复评 |
| UI05-R1-01 | Reviewer对照DREV05具名继承04的source52/60/64，发现m.focus题目详情实际为背景pk-card，与批准dialog shell不符 | 原focus块移动到同owner mistake-detail.wxml，pk-sheet/mask、44px关闭、scroll正文和返回回执；移出背景aria-hidden容器。Tab隔离覆盖detail及learn；学习sheet打开时下层detail不渲染，取消/成功恢复原question/attempt。保留同页、原GET和controller | FIXED，14项12PASS/2FAIL的[目标Red](../../../specs/evidence/ui-interaction05-records/detail-sheet-red.log)后[九文件87PASS](../../../specs/evidence/ui-interaction05-records/detail-sheet-green.log)；生产净增1,028B。最终六主题双尺寸原生及独立复评待整合，不沿用中途矩阵为最终通过 |
| UI05-R1-02 | 能力读取true后服务端关闭自动录入，创建明确未接受却一直按未知sent批重放；人工入口与无自动授权重试均被锁住 | learning owner在原键回放后、新submission/intent/request写入前返回HTTP409精确code=automatic_intake_disabled。前端只认status+code组合，清除该批自动授权、换新键并保留原时间，允许原standalone人工或待确认草稿。已接受原键优先回放ID；generic conflict、同文案和网络失败不解锁 | FIXED，后端文字/photo-draft零接受两例真实Red：2FAIL/4PASS→相邻44PASS；[错误合同与完整限制](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md)。最终前后端固定快照联调、全局及独立复评待主会话，不把后端44项当作客户端或云恢复通过 |
| UI05-R1-03 | Feature/UI仍有本批详情卡片或模糊“失败即可另建”的旧正文，FEAT001 Local daily tasks亦残留已移除学习分区/常驻描述 | FEAT001 Local daily tasks由主会话替换，本切片保留；同步Feature001/010/017及UI001/019当前正文，明确详情sheet、精确零接受例外、未知接受原批恢复及3B独立范围。历史证据继续绑定旧版本，不用追加新条目掩盖冲突 | FIXED，本地正文/251条链接/diff核对。额外发现的BHV-035旧learning分区已由其owner主会话替换为review/schedule/daily，末次只读核对一致。最终独立复评待完成；不是全库文档已验收声明 |

### UI05-R2-01 — 切片EVD当前合同与历史阶段标注

MINOR，root负责，已修正文。RECORDS现明确“未发请求本地失败或精确409 automatic_intake_disabled零接受”才可standalone，未知sent仍原key恢复；87项与旧source-manifest只绑定worker切片，最终59路径/560前端/1954后端/708原生指向主EVD。SETTINGS明确43项及当时IMPLEMENTING/NOT_RUN为历史交接，不覆盖最终整合。旧日志和manifest保持不改。二轮报告将其列为open，修后仅文档纳snapshot03复评，第三轮确认fixed并APPROVE，无生产改动或全量重跑。

当前实际验证：最终560前端、1954后端/194SKIP/208warnings，708组六主题双视口原生节点/PNG全部通过；二轮Reviewer独立91项前端、44项后端、708截图SHA、230生产SHA及相关模态节点通过。见[二轮报告](../../../specs/evidence/REVIEW-20261212-UI-INTERACTION-05-FRONTEND-02.md)及[主EVD](../../../specs/evidence/EVD-20261212-UI-INTERACTION-05.md)。系统viewer/确认、真实媒体/HTTP并发、辅助技术/键盘/真机与云交付仍NOT_RUN。[第三轮报告](../../../specs/evidence/REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03.md)确认文档闭环APPROVE；本ISS本地评审关闭，不倒改二轮结论。

另在真实44px核对前发现照片移除按钮44rpx不足44px，局部改44px；必要授权说明/照片入口副文本改14px，未改全局主题或历史设计源。

预防：VM不能检验WXML import作用域或代替批准设计shell逐态对照；原生需断言关键节点数量、同一时刻仅一个dialog及完整宿主Tab隔离。传输异常表示结果未知，恢复须关联原幂等请求，不根据cap.latest或不同材料键创建第二条事实。只有owner保证新提交零写的专属code可解除未知状态，不以状态码类别、文案或模型失败泛化。文档闭环须替换当前正文并区分历史事实。当前closed/fixed表示本地代码、文档及第三轮独立评审闭环，不等于云端交付或真实设备/HTTP验收；未运行项继续单列。
