# UI-INTERACTION-SPEC-05 — 实施与验证

- Date: 2026-12-12；[合并Spec05](../active/UI-20261212-INTERACTION-SIMPLIFICATION.md)，Architecture02沿用；R2。
- Approval: 用户明确「批准 Spec05 和设计05，继续落地」，绑定DREV05源SHA-256 `bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056`及04未变记录/设置/UI-019组合区域。04自身未获设计批准，独立3B设计不在本次批准内。
- Baseline: `25412ff2605562e52ea65b0aff6e299669c12f8b`；工作树未提交，评审前固定任务完整快照。无上传、部署、体验、审核、正式发布。
- Implementation: 十项目标及首轮三项review修正均本地实现；560前端、1954后端/194SKIP、六主题双视口708组原生呈现通过，独立第三轮APPROVE、四个稳定发现均fixed；LOCAL_VERIFIED / DELIVERY_PENDING。无云交付。

## 行为与边界

今日删除整块空态引导和已确认学习摘要及其专属状态/样式；日程与复习/每日任务分别折叠，已知非空默认展开、空默认收起，未知/失败不伪报0项。本次手动选择保持，刷新/重进/切scope/跨日重算，添加独立不冒泡。每日任务原生产已有折叠，本次补设计及触区/字号，保留完成/撤销。未确认建议常驻卡/查看入口删除，组件、已批准Task、进度/失败/删除恢复、原弹层及自动提示保留。

学习与错题删除新建时间卡，在合法提交时冻结真实ISO瞬间；接受结果未知时原批重试冻结时间、payload、授权和幂等键，人工须先恢复准确原ID。仅409+automatic_intake_disabled零接受证据允许清授权换键，原时刻保持；generic409/同文案/网络失败不解锁，已接受原键优先重放。学习保留照片/文字/语音，主按钮统一「录入」。错题共用同owner照片模板，初始以照片为主；结果保留补图/人工恢复。已存题按question/attempt有界读取，在本页详情sheet展示，44px关闭、独立滚动和返回回执，背景及Tab隔离；作答/错因未知可空。另行确认学习由独立、默认不选的弹层承载，开时下层详情不渲染，取消/成功恢复原题，不把收错题当学习确认。

教材仅在设置逐科配置，版本来自kebiao同源公开目录，不虚构MCP版本工具。后端单一policy派生学期/当前册；无选项、源失败、旧值不造默认版本。单科保存、冲突/权限/scope和旧端覆盖兼容。科目管理/教材弹层统一44px关闭和主/次/危险按钮。细节与局部版本见[后端04](EVD-20261212-UI-INTERACTION-04-BACKEND.md)、[设置05](EVD-20261212-UI-INTERACTION-05-SETTINGS.md)、[记录05](EVD-20261212-UI-INTERACTION-05-RECORDS.md)。

## Red / Baseline / 自动检查

| 检查 | 实际结果与限制 |
|---|---|
| 原前端Baseline | 512PASS；日期/折叠/同页结果先观察新行为Red，见[04执行](EVD-20261212-UI-INTERACTION-04.md) |
| 今日05 | 首轮35项29PASS/6FAIL；新行为Green后补scope/缓存/编辑守卫，38/38PASS。旧文案regex失配不算行为Red |
| 记录切片 | 初始29项25PASS/4FAIL→80PASS；模糊响应接管4个真实Red→86PASS；详情shell两项真实Red→九文件87PASS。具体时序及日志见RECORDS EVD |
| 设置切片 | 最终43/43PASS；旧自由输入镜像断言按已批picker合同迁移，不算产品Red |
| 精确零接受修正 | 后端2FAIL/4PASS→相邻44PASS；前端17PASS/3FAIL→20PASS，generic409不解锁。见[AUTO-DISABLED EVD](EVD-20261212-UI-INTERACTION-05-AUTO-DISABLED.md) |
| `npm test` | **560PASS / 0FAIL / 0SKIP，exit0，4559.924459ms**；隔离UI05最终59路径版本，`ui-interaction-05-checks/frontend-final.log` |
| ESLint | apps/miniprogram、tests/frontend及四个受影响原生工具PASS exit0；最终tools增量再验PASS |
| `uv run pytest tests/unit tests/integration tests/contract -q` | 最终隔离UI05 **1954PASS / 194SKIP / 208warnings，exit0，648.18s**；`ui-interaction-05-checks/backend-final.log`。100%后GC/解释器清理另耗时，已实际等待成功退出；MySQL等环境skip不改记PASS。上一1950项仅历史 |
| ruff / format / mypy | 隔离UI05各退出0；1571 files already formatted，255 source files无mypy问题，既有untyped提示保留 |
| `tools/check_architecture.py` | PASS：5policies / 255modules，runtime/lazy DAG |
| `tools/check_themes.js` / `validate_miniprogram.py` | PASS；六主题同一注册表，source1498959B、余1041B，theme assets141499B。统计副作用另存UI05 artifact，历史themes-20261106/contracts.json已恢复 |
| `validate_design_evidence.py --check-current-policy` | PASS，DESIGN_EVIDENCE_VALID；05批准、682今日导出及继承详见[设计EVD](EVD-20261212-UI-INTERACTION-05-DESIGN.md)。精确像素继承对照PARTIAL保持 |

## 资源与源码预算

记录新增`photos.wxml`/`learn.wxml`/`mistake-detail.wxml`仅属records owner，详情是原块移动而非复制controller；删除被替代时间/教材状态及CSS。无新框架、运行时依赖、存储或网络资源。设置六文件净增7522B，全部最终路径见59文件code-paths清单。

中途源码包超过1,500,000B。`tools/recompress_png.py`只重压三张既有PNG的IDAT：解压扫描行逐字节相同，非IDAT chunk原样保留（含颜色元数据），CRC校验；尺寸、像素、配色、路径不变。settings-activity省3087B、settings-travel省3679B、report-growth省6547B，共13313B。[收据1](ui-interaction-05-resource-compression.json)、[收据2](ui-interaction-05-resource-compression-r2.json)含前后SHA及scanlineSHA；再次执行均0B变化。报告插画仅容器改变，无视觉差异。

最终隔离UI05源码包 **1,498,959B，余1041B**，相对基线1497188B净增1771B。230个生产文件与最终原生copy的production SHA逐一一致；旧今日copy的33个相关宿主/共享文件亦相同，见原生source-binding.json。主题payload≤32KB、偏好≤256B保持，无折叠持久化。共享树另有Education增量、其合并包曾超限；不以UI05独立PASS代替合并包门禁，交Education10收敛。

## 原生矩阵（最终本地呈现）

- repo外离线copy保留生产WXML/WXSS精确字节，暂停页面加载生命周期、禁止平台transport，manifest绑定production及prepared SHA。合成数据不含真实儿童材料，不作为业务E2E。
- 今日：25态×六主题×双视口=300组节点/PNG通过；records/settings：18+16态×六主题×双视口=408组通过。**共708/708组，截图SHA708/708匹配，0几何/触区/状态/截图失败**，见[汇总](ui-interaction-05-native-final/summary.json)。430表单223597ms，390表单214918ms；不是实际触摸或产品稳定时延。
- 双视口独立折叠真实handler桥各六主题PASS，零业务请求；双视口主题staging/取消/应用、page/picker/Tab同步、偏好和草稿保留各六主题PASS，platform transport仍0。测试后恢复390及original合成项目偏好。
- 单主题恢复工具首轮把previous也设为original，触发同主题无变更的apply不关闭，工具断言FAIL；不是本次业务Red。过滤场景改从完整主题注册表选不同previous，恢复重验1/1PASS。完整六主题动作原有previous各不相同，不受此夹具修正影响；日志保留。最终官方CLI关闭copy并释放9762。
- 原生先发现WXML局部模板import缺失和Tab隔离缺陷，真实首败/修正均保留native-diagnostic；其后私有hidden标记被暂停onShow夹具残留导致6组误败，修fixture前台状态，不改产品绕验。class查询替代原生桥不支持的tag查询，仍检查按钮数量。最终copy9762只暂停生命周期/transport，不替换生产WXML/WXSS。
- 旧runner calendar宿主case失败：6B已把calendar变为兼容redirect，无#schedule。删除过期fixture、保留原路由VM回归，不把该失败改记产品PASS。
- 原图系统viewer、系统移出确认、实际键盘/焦点/读屏/大字、物理设备、真实拍照/相册/私有云媒体与模型质量独立验；合成page.data和handler桥调用不替代这些范围。

## TP与未验证项

TP-001～004/009～010/016：定向行为、560项全量VM及原生对应呈现PASS。TP-005：静态检查及最终1954项后端PASS，194项环境skip单列。TP-006/007/020：六主题双视口节点/截图与主题同步动作PASS；真实设备/系统键盘/读屏NOT_RUN。TP-008：设计验证PASS，UI-019为具名继承而非另造批准，精确像素继承PARTIAL保留。TP-011/017～019：117项目录/学期定向及不变切片原后端review保持，新增错误码另验44项；真实MySQL环境NOT_RUN。TP-012：本页详情弹层、实际attempt、无强制跳转和默认不选VM/原生呈现PASS。TP-013：模糊超时只恢复原批、精确零接受才解锁，真实Red/Green与邻域PASS；真实HTTP故障/云媒体并发NOT_RUN。TP-014：架构PASS，二轮独立review确认首轮三项fixed、无MAJOR/BLOCKER，R2-01文档已修，[第三轮限定复评](REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03.md)APPROVE、0未解决问题。TP-015：真实设备/云媒体E2E NOT_RUN，恢复条件为另行授权的设备/环境及匹配后端，不调用真实模型或外发儿童材料。

## 文档与生命周期

已按实际diff同步FEAT-001/004/005/010/017、Behavior、Architecture、UI-001/019、设计索引及Spec索引，替换常驻日程/学习摘要/日期可改/并列人工/自由教材/强制跳题的旧当前正文。FEAT-007/013/016仅回归关联，原领域规则保持；FEC/测试策略/发布手册无政策变更。历史批准快照不改。

Spec05 APPROVED，Implementation LOCAL_VERIFIED / DELIVERY_PENDING，留`specs/active/`；无匹配云交付，不设DONE。原生/恢复增量已本地验证，[首轮报告](REVIEW-20261212-UI-INTERACTION-05-FRONTEND-01.md)绑定snapshot01、REQUEST_CHANGES；[二轮报告](REVIEW-20261212-UI-INTERACTION-05-FRONTEND-02.md)绑定snapshot02、APPROVE_WITH_MINOR：R1-01/02/03均fixed，0未解决MAJOR/BLOCKER，独立91前端/44后端及708截图/230生产SHA通过。仅R2-01切片EVD恢复例外及历史阶段标注缺口，已替换正文、保留旧日志和SHA；[第三轮报告](REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03.md)绑定snapshot03（SHA-256 ac550bda981bdf11d1e0e56ef9b6020ea95da77847af5e462a9d2876eb6d6422），限定文档复评APPROVE、四个稳定发现均fixed、0未解决问题。最终R0仅回填真实结论、生命周期/交接状态和closure哈希，无生产增量。未运行项保留真实结果/恢复条件，本轮无提交、合并或发布权限。采用主会话集成、边界切片实施及新上下文R2评审；模型用量/同等验收成本对照NOT_MEASURED，不推断委派效率。

正文链接核对：共享repo15份受影响文档537个相对链接均存在。隔离worktree仅缺原FEAT001历史ignored dist评测报告（HEAD同样链接，共享repo实际存在29019B）；不复制无关历史素材入任务快照、不改历史证据。第三轮10份文档621个相对链接由主会话核对共享repo全部存在；Reviewer在隔离树核对608个存在，另13个为排除的Education上下文，不将主会话结果冒称独立验证。最终现场仅复核合成原生，不把系统picker、viewer/移出确认、真实媒体/设备等未运行项计为通过。
