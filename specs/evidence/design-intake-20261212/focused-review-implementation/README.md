---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: partial
owner: primary-session
---

# FOCUSED-REVIEW-SPEC-01 前端切片

- spec_revision: FOCUSED-REVIEW-SPEC-01 / FOCUSED-REVIEW-ARCH-01
- subject_revision: 基线 HEAD `960bb9e2b0c1cc1ca9cf369910f4659749b8294d` 上的并行工作区。首轮实施七份生产文件哈希见 [source-sha256.json](source-sha256.json)；后续原生复核的当前七份源见 [source-sha256-final-native.json](source-sha256-final-native.json)。今日页同时包含外部日程切片，本任务仅修改复习绑定、状态、反馈和次入口。
- result: PASS。六主题 × 13 态 × 两档原生视口共 156 组。真机、读屏、键盘与真实业务媒体 NOT_RUN。
- 批准：用户于 2026-12-12 明确批准三份 DREV 并要求按稿实施。DREV-20261212-FOCUSED-REVIEW-01 的 source/PNG/hash 未改，仅审批字段更新，严格设计校验通过。

## 修改与替换

`components/todo-card` 按知识名称、本次考点、反馈、次入口排列。仅直接证据支持的 `observed_points_preview` 可展示为已学考点，最多三条，保留总数 null/0 差异。删除旧材料 rules/exam_points 呈现和无消费者投影、重复原图入口。旧 DTO 只降级“考点待补充”，反馈继续可用。

`pages/today/focused-review.js` 独立封装只读考点 API，通过现存 `utils/api` 传输。首批20条，单页20、全页一个最多100条展开窗口，超过后替换窗口并显示当前位置。失败保留已读行，409提供重新读取，失权只展示不可用。切知识、收起、家庭/角色/孩子/计划代次及上海跨日均使旧响应失效。

今日题单移至知识卡之后的轻入口，原抽样、题目、答案/解析和重试页面复用。原材料沿原 scoped submission-materials 组件，来源摘要字级升至14px。没有接入第3项，不新增虚构错题入口或计数。

反馈收到真实成功回执后才刷新。全页阻止并发写和刷新中重复写，幂等 key 在发送前留存、失败重试复用，旧家庭/孩子/日期回执不能回写当前页面。失败在页面留有错误，卡片和顺序保留。现有提醒同步点击链保留。复用日程切片的 watchMidnight，不新增第二个计时器。

## 实际命令及结果

| 阶段/范围 | 命令 | 结果 |
| --- | --- | --- |
| Baseline | `node --test tests/frontend/review-materials.test.js tests/frontend/review-worksheet.test.js tests/frontend/today-source-material.test.js tests/frontend/notification-renewal.test.js` | 58/58 PASS，[日志](baseline-58.log) |
| Red | `node --test tests/frontend/focused-review.test.js`，新增第一批5例 | 4 FAIL / 1 PASS，失败为缺少考点投影/分页行为及提交前移除卡片，[日志](red-4-fail-1-pass.log)；更早的夹具挂起已纠正，不算产品Red |
| Green及必要回归 | 同 Baseline 四文件加 `tests/frontend/focused-review.test.js` | 最终69/69 PASS，[日志](green-final-69.log)；其中新增11例覆盖真实总数、窗口替换、重复/冲突/失败、scope、只读、零点、反馈幂等与刷新竞态 |
| 全前端 | `npm test` | 最终完整输出见 [full-final.log](full-final.log)。中间并行导航/日程改动时曾455 PASS / 9 FAIL，[历史日志](full-intermediate-455-pass-9-fail.log)保留，不作为最终结论 |
| 目标静态 | `npx eslint apps/miniprogram/pages/today/focused-review.js apps/miniprogram/pages/today/index.js apps/miniprogram/components/todo-card/index.js tests/frontend/focused-review.test.js tests/frontend/today-source-material.test.js tests/frontend/review-materials.test.js tests/frontend/notification-renewal.test.js` | PASS |
| 包预算 | `python3 -B tools/validate_miniprogram.py` | PASS，20页，1,485,500 bytes，低于1,500,000 |
| 六主题 | `node tools/check_themes.js` | PASS，6主题，资产141,499 bytes；执行时源1,484,221 bytes，后续窄修正后的全包预算见上一行 |
| 架构 | `uv run python tools/check_architecture.py` | ARCHITECTURE_VALID，5 policies / 223 modules（执行时工作区版本，后续只加反馈guard/字段及字级） |
| 设计批准 | 三份 `python3 -B tools/validate_design_evidence.py --manifest <对应APPROVAL.md>` | 三份均 DESIGN_EVIDENCE_VALID，未带 allow-pending |

## 最终原生复核与剩余验收

隔离项目 `/private/tmp/push-kids-focused-review-native-20261212` 由 `python3 -B tools/prepare_theme_native.py <该目录>` 生成，使用官方 CLI auto / 9637。所有 API 为 synthetic fixtures，写请求被禁用，不访问真实儿童或业务数据。生产 WXML/WXSS 原样复制，页面加载生命周期由工具抑制，因此不构成完整业务E2E。

首轮执行 `node specs/evidence/design-intake-20261212/focused-native.js 430 9637 focused-native-r3` 的[78项结果](../focused-native-r3/430/summary.json)保留为历史。该轮之后主宿主及行为代码有修改，不能用此旧轮追认当前源码。

后续只读验证先逐SHA发现今日controller、样式、focused-review模块三处变化，重新运行prepare工具和官方CLI auto更新明确的9637合成副本。最终执行 `node specs/evidence/design-intake-20261212/focused-native.js 430 9637 focused-native-r4`，13状态×六主题的[78组节点/PNG](../focused-native-r4/430/summary.json)全部通过尺寸/44px触区/两列等宽/至少8px间距/横向边界及内容完整性断言。实际screen为430×932，DPR3，基础库3.17.4，复制时七份相关生产源与当前源逐一匹配。

人工复核发现空态和完成态夹具沿用ready的“1项”顶部摘要；这是验证夹具问题，未改生产代码。修正夹具hero/sectionMeta后，执行 `node specs/evidence/design-intake-20261212/focused-native.js 430 9637 focused-native-r4-corrected empty,completed`，[12组重采](../focused-native-r4-corrected/430/summary.json)全部PASS，替代基础r4中对应两状态。[最终审计索引](final-native-audit.json)明确选择66份基础状态和12份修正状态，共78个有效组合，全部PNG SHA重新计算一致。原始90次采集均保留，不把旧夹具截图冒充最终截图。人工查看原始完成态与深海长知识/长考点，正文换行、按钮和暗色材料层级可见；不是全套读屏或对比度验收。

首轮原生发现反馈两列161.5/181.5px不等宽，改为明确各半轨道后均171.5×55px、间距9px；展开按钮由平台默认184px恢复352×44px。随后对齐获批按钮r-md圆角，最终r3完整重采。首轮、r2部分截图和日志保留供追溯。动态 fields({rect,size}) 曾触发DevTools clone异常，改用boundingClientRect后恢复。另一次重建因并行intake.wxml表达式编译失败，全App不可用；该文件owner修复后重新prepare再全采。环境错误不算产品Red。

390×844 在 9637 交接时第一次尝试未能执行。CUA对明确的复习合成窗口getAXState/getApp/getScreenshot连续返回`timeoutReached`，重置CUA会话后按绝对app路径重新获取仍超时，无法安全选择实际390档。9637/9638原生桥仍响应并均报告430×932。实际执行 `node specs/evidence/design-intake-20261212/focused-native.js 390 9637 focused-native-r4-blocked`，脚本以`Unexpected viewport 430`拒绝采集，[失败日志](native390-blocked.log)保留；未改wx窗口信息、未缩放HTML、未修改开发工具私有配置来伪造390。CLI公开help未发现可直接选择设备的命令，本轮停止进一步同前提重试。

后续复用了真实尺寸为 390×844 的隔离项目 9639。先完成教材 54 项，再用仓库准备脚本重新生成该离线副本，运行 `node specs/evidence/design-intake-20261212/focused-native.js 390 9639 focused-native-r5`。该档 78 项[原生结果](../focused-native-r5/390/summary.json)全部通过，已复核逐图 SHA、节点、尺寸和七份业务源文件。[合并核验](../native-audit-03.json)覆盖两档复习、记录和教材。旧审计文件只描述 9637 和 9638 当时的状态。

## 恢复与临时资源

最初的复习（9637）和教材（9638）离线副本都返回 430×932。实际的 390×844 证据来自第三个合成项目（9639）。每次以 `wx.getWindowInfo()` 报告的尺寸为准，重采时保留原批次的审计记录。

完成核验后，已用微信开发者工具官方 CLI 的 `close --project` 分别关闭这三个离线项目。未执行全局退出，未关闭其他会话的项目。

## 关闭与交接

本轮未提交、推送、部署或上传。功能、行为、架构、UI、独立复评及集成验证见[联调记录](../../EVD-20261212-INTAKE-01.md)。Spec 保留 VERIFYING / active。原题目与媒体后台、排期及报表逻辑保持。共享今日页的日程和导航改动已保留。
