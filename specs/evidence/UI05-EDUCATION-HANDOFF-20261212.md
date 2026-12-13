# UI05 与 Education 本地交接

- **后续UI06（2026-12-13批准并实施）**：原schedule-panel WXML/WXSS已改为「添加→最右折叠箭头」，无日期提示。另获批设置空态只改pages/settings/index.wxml、index.wxss，保留原handler。未写Education记录宿主、bootstrap、learning或共享Git index。UI05冻结证据保持原版本；这四个前端文件的新SHA与独立原生离线副本事实见[UI06/设置空态实施证据](EVD-20261213-UI06-SETTINGS-EMPTY.md)。原生9770/9771仅本任务临时离线验证，释放状态见新证据；无发布授权。

- UI owner: 本会话；目标 UI-INTERACTION-SPEC-05 / ARCH-02 / DREV-20261212-UI-INTERACTION-05 已具名批准。
- 阶段：LOCAL_VERIFIED / DELIVERY_PENDING，独立第三轮APPROVE；无commit/push/上传授权，不使用共享Git index。
- 生产已冻结为59路径清单 `ui-interaction-05-code-paths.json`：新增同owner mistake-detail.wxml，详情sheet/学习sheet互斥及Tab隔离；index.js只对409 automatic_intake_disabled零接受证据解除sent，未知结果仍冻结原请求；utils/api.js上传保留error.code/status。生产已停止写入，当前仅R0结果回执；接线前核对此清单，UI05不会用隔离版本覆盖Education后续接线。
- 后端原13路径中的learning/intake.py新加窄AutomaticIntakeDisabledError，零接受返回专属code，已接受原key优先重放；新测试4例，其他12路径保留旧reviewSHA。bootstrap/learning现已释放给Education已批范围接线，不覆盖此拒绝恢复。
- **EDU04最小文件交接（2026-12-12）**：UI05已停止修改 `learning/intake.py` 的 start/finalize_media，完整文件冻结 SHA-256 `c28ec3194596e1398ce59a4aae94b5308ce46970b0a15b827a0a82f10bd3fe94`。UI05后续全量/复评使用隔离worktree中这一精确版本，不再覆盖共享树的后续Education增量。EDU04可在其独立已批合同内衔接可选deferred兼容参数/原子分支；这是文件所有权交接，不代其Spec/事务测试/评审批准。默认旧UI行为、原key优先重放、精确零接受错误码与payload冲突合同必须保持；其变更另归Education验证，不计UI05通过。
- 原生工具：9756～9761为历史baseline/probe/中间版本；最终copy `/private/tmp/push-kids-ui05-reviewed-20261212` 使用9762，708组已完成。恢复390×844及original合成偏好，七个本会话副本均官方CLI close成功，lsof核对9756～9762全部无监听；不再占用DevTools。Education可接续自己的工具/设备矩阵。
- 纯UI验证worktree：`/Users/bytedance/.codex/worktrees/ui-interaction-05/push_kids`，分支`codex/ui-interaction-05`，基线25412ff2605562e52ea65b0aff6e299669c12f8b；59路径hash已刷新，排除Education并行生产文件，不使用共享index。
- 当前已有实际结果：最终前端560PASS/0FAIL，后端1954PASS/194SKIP/208warnings、exit0（648.18s），新拒绝定向44PASS；今日300+表单408=708组六主题双视口原生PASS，双视口独立折叠/主题同步动作各6主题PASS。原生230生产文件SHA匹配，截图SHA708匹配；系统viewer/真实媒体/真机/读屏/实际键盘及云交付未验。全部仅UI05事实，不计Education验收。
- 源码包口径：`tools/validate_miniprogram.py`逐文件统计全部apps/miniprogram文件，含资源，≤1,500,000B。59路径最终纯UI05 **1,498,959B，余1041B**；themes check六主题PASS。共享树含Education后的总包须另测，不用此数覆盖其新增量；本次仅无损重压3张旧PNG共省13313B，不删别人的功能。
- 已替换/可复用：删除记录新建日期/时间/本批教材及无消费者handler；records/photos.wxml共用两模式照片，learn.wxml单独确认，mistake-detail.wxml装配原详情数据与动作；删除今日引导/学习摘要及旧学习折叠状态；日程仍唯一组件owner；settings逐科picker复用后端目录与学期policy。不得恢复自由教材/上下册手选、默认页面进入时间或重复controller。
- 最终文件交接：UI05生产已冻结；共享树bootstrap/learning、records/submission/today/settings/导航与共享样式、相关测试，以及ARCHITECTURE、Behavior Catalog、FEAT001/004/005/010/017与UI当前正文均可交给Education对应owner按自身已批Spec继续接线。以59路径清单为UI05基线；UI05不再整文件回拷覆盖Education增量。records宿主detail与learn sheet同owner、互斥呈现，背景aria-hidden及Tab隔离，取消/成功恢复原题与attempt/回执。EDU10负责合并版本、包体与验收；此交接不替其批准、事务测试或独立评审。独立3B notebook设计仍按自身Spec，不被本次批准追认。

最终生产清单已固定，详见59路径SHA；snapshot02 SHA `90f3671d2dbf2c2ae5207d21ebe2bbecd29ffff176eca55ba4567568378624b0`、独立FRONTEND-02报告APPROVE_WITH_MINOR，首轮三项fixed，0未解决MAJOR/BLOCKER。第三轮仅文档，snapshot03 SHA `ac550bda981bdf11d1e0e56ef9b6020ea95da77847af5e462a9d2876eb6d6422`，[FRONTEND-03](REVIEW-20261212-UI-INTERACTION-05-FRONTEND-03.md)APPROVE，四个稳定发现均fixed、0未解决问题；无生产增量。所有UI05共享路径与工具现可交接。记录/设置/今日/导航宿主可在Education自身已批范围接线，保留上述UI05合同，后续完整包预算/验证由10统筹，不能用UI05证据替代。此文档是本地事实交接，不授予跨会话提交或发布权限。
