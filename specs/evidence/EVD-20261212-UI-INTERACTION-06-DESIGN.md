# UI-INTERACTION-SPEC-06 — 今日提示与日程操作顺序的设计证据

> 本文保留2026-12-12待批准设计阶段的历史事实。2026-12-13用户已批准06并实施；当前批准、原生验证及交付限制见[实施证据](EVD-20261213-UI06-SETTINGS-EMPTY.md)。以下「当前/待批准/未改生产」均指原设计阶段，不能作为最新状态。

- Date / Owner: 2026-12-12 / 主会话直接处理R1局部设计修正，未派发子代理。
- Spec: [Spec06](../active/UI-20261212-FUTURE-REVIEW-NOTICE.md)，DRAFT，active。
- Design: [DREV06](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/FRONTEND-SPEC.md)，AWAITING_APPROVAL；两条浏览器批注确定目标，06具体修订尚待批准。
- Source SHA-256: `0b44520e58dbdc915fdb4919349c205fcd7c519389e5630c7161758f25d9e3f5`。
- 目标：删除未来复习提示及占位，日程标题行改为「标题/数量 → ＋ 添加 → 最右折叠箭头」。标题与箭头操作同一展开态，添加独立；viewer隐藏添加。计划、日期数据、其他折叠和业务能力保持。

## 实际结果

| 命令 / 检查 | 真实结果 |
| --- | --- |
| `python3 docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/render.py` | 当前合并稿exit0；六主题×两视口×future/zero/nonzero/loading/error/viewer共72组，144张PNG，脚本/外部请求错误0 |
| 未来复习提示 | 12个future组：同环境05有1条提示，06为0，stack高度减少；保留上一条批注 |
| 日程顺序、触区及动作 | 72/72组PASS：DOM与几何均为标题/数量、添加、箭头；viewer无添加；全部按钮至少44px；箭头/标题只切换日程，添加打开编辑但不切换展开态，取消恢复；无横向越界 |
| 源和PNG SHA | 144/144匹配；05源仍为bdb26665…72056；当前06源0b44520e…9e3f5；无批准源或manifest被覆盖 |
| `uv run ruff check docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/render.py` | 合并稿首轮B905（zip缺显式strict），改为相邻索引比较；最终全部通过exit0 |
| `uv run ruff format --check docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/render.py` | 1 file already formatted，exit0 |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-06/APPROVAL.md --allow-pending` | DESIGN_EVIDENCE_VALID，exit0；allow-pending不表示批准 |
| `git diff --check` / 当前增量链接 | exit0；Spec06、设计说明及本EVD的19个相对链接全部存在，源SHA与当前proof一致 |
| 当前生产只读核对 | 今日WXML无日期条/next_review显示绑定，原JS条件保持；schedule-panel仍为旧顺序，未修改生产文件，SHA见机器proof |
| 人工视觉抽查 | original / 390×844 / S03-zero / scroll-end：添加在箭头左侧、箭头最右，其他区保持；其余组为DOM/PNG检查，不冒称逐图人工或原生验收 |

当前[机器proof](ui-interaction-06-design-proof.json)与[72组检查](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/checks.json)保留具体主题、视口、几何、Chrome版本、源及截图SHA。合并稿首次生成因取消/关闭共用data-act而产生严格选择器失败，收窄为明确关闭图标first()后重跑成功；[首次诊断](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/history/action-order-first-run.txt)保留，未把该次失败算通过。

上一轮仅删提示的06未批准稿源c47bf07d…56201及12组/24图属于历史草案，不是当前合并稿；当时Python长行E501及机械换行均按原记录保留在[历史检查](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-06/history/future-notice-only-01.json)。其旧PNG路径已由当前稿重新生成，历史SHA不用于当前验收。

## 文档、所有权与未运行项

Spec06、设计说明、Spec/设计索引与UI05交接文档已合并两条批注。Feature/UI/Behavior/Architecture当前正文只读核对：现有生产无日期条但日程仍旧序；本次仅待确认设计，尚未将拟议顺序写成生产已实现。待批准后在原组件接线，补实际宿主定向/原生检查并更新当前正文。

没有生产代码、API、数据、模块边界、依赖或发布改动。06无原生端口或生产文件占用，Education原交接继续有效；若06获批需先核对宿主交接再修改。当前截图批次已正常exit0；收到主机负载协调后不再新增浏览器/原生批任务，保留现有产物，仅做轻量文档/哈希检查。

生产定向测试、全量、原生/真机、系统拍照/云媒体/真实模型及云交付均NOT_RUN：当前尚在待批准设计阶段，HTML不代验。UI05既有结论只绑定原版本；Spec06保持DRAFT/active，未提交、推送、上传或部署。
