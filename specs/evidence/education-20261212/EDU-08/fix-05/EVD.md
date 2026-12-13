# EVD-EDU-08-FIX-05 · HOST-04 首轮独审修复

2026-12-13，研发中，合成回归 PARTIAL，包体由 FAIL 转为 PASS，未交付。主会话负责独立复评。不得据本记录关闭[问题](../../../../../docs/quality/issues/ISS-20261213-EDUCATION-MISTAKE-FRONTEND.md)或启用能力。

## 基线和复核入口

- [当前 Spec](../../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) EDU-08-SPEC-02，EDU-MP-ARCH-01，EDU-CONTRACTS-02 和已批 03，SHARED-UI-01、DREV-20261212-EDU-MISTAKES-01、FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03。审批不变，设计源 2e69ecba、批准清单 4e0a8421 保持原字节，未重绘。
- [R1](../../REVIEW-EDU-08-IMPLEMENTATION-R1.md) fe515601，BLOCK。主会话 2026-12-13 确认 actions.js 原日期函数属于同责任落点。[旧 actions.js](prior/actions.js.txt) SHA-256 5a3d68238851e4681b4d2d85e45fb5ced91b9f272f7f307553510bca5359b932。原 [HOST-04](../host-04/EVD.md) 的 [10 项](prior/final.sha256) 10565425 和 [91 项](prior/SHA256SUMS) 2177ad4a 编辑前均核对一致。原 Spec 9fe46ba8、测试和代码按 basename 加 .txt 留在 prior，其他未改的 80 项沿用原路径。[复算结果](verify.log) 10/10、91/91。
- subject_revision 为 UNCOMMITTED，codex/feat-001-kebiao-mcp，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。[11 项最终 SHA](final.sha256) 0bca3f427ca717a5ef98892f4b7cd775bd84d9d16d279cebe1bc123c584f8119，含 10 源码与 1 测试。[26 项依赖](dependencies.sha256) 45a2226c82c4cd0bfdddcb8babaed48a793f9a7d5c50b08a5a4d3fcb5f3d7c61，bootstrap/education.py 已从旧 828e6a9c 变为 70752797。05 查询与写服务仍为 2eb8eaa7 / 4bd420d7。全包清单见 [SHA256SUMS](../SHA256SUMS)。新增未跟踪的 index.groups.js、detail.observation.js、detail.facts.wxml、records/mistake-detail.wxml、测试、Spec 和 EVD 一并纳入，不能只看 Git diff。

## 发现与改动

1. EDU08-R1-01。等待启动前清空变化作用域。syncSelection 后重新对照家庭、操作者、角色与实际孩子，失效窗口、选中条件、知识点游标和恢复引用。测试覆盖甲归档后乙读失败、同摘要成功、空档案与迟到翻页、初始化等待和原档案恢复。读失败不显示甲的题。
2. EDU08-R1-02。作答视图绑定题、题版本、作答和作答版本，送出时核对，指定历史订正同步相同作答并在返回时重新读取。追加手填按返回的作答 ID 重建，早于最新记录时单独显示该次历史。刷新失败仅可重读，不能沿用旧答案或重复提交，撤回成功立即清除可写视图。覆盖非当前历史、清标、撤回重击、错配、回填日期及重读失败。真实服务是否接受错误动作未推断。
3. EDU08-R1-03。共用 actions.day / occurred，以 UTC 保存上海日选定的本地时分。列表、原题、历次、手填和另行学习默认日期与上限统一。沿用 schedule-date，记录页原发生时刻和学习日期中午 +08:00 约定不变。
4. EDU08-R1-04 部分。已恢复筛选弹层、暂存、遮罩关闭、显式应用、清除与 Tab 隔离，原复习两态和近 7 / 30 个上海自然日（含今日）只传现有 from、to 左闭右开、subject_id、concept_id 或 unmatched、review_state。旧版保留原整理状态选择。修正原夹具，时间行实际 group_id / group_name 为 null、group_count 为 1。尚无独立知识目录、组内分页和上海日全量去重计数，当前知识标题仍在题流内。00/05 需具名冻结有界目录、组内快照游标和全日聚合，08 再接。没有伪造后端日期组、扫描全部题卡或改设计。
5. EDU08-R1-05。两宿主及历史共用 attemptFacts，显示收录依据、答案与过程核对、原角色和来源。parent_decision 显示家长确认，保留未单独判题、未知与待核。readSaved 用同一确切作答的 /sources 和 /links（各默认 20，05 _slice 上限 20）及至多 8 个字段。来源按题、角色和 ID 对应到 SourceRef 后显示页号或文字定位，拒绝错题、错角色、分页不完整和重复来源。学习仍另验资格。无新传输层或全局注册。来源文字定位不等于 07 图片框选，旧照片 ID 未冒充 SourceRef。独立参考载体仍待具体合同，不生成答案。

## 可重放证据

仓库根，Node v22.22.0，Python 3.12.11。仅单进程合成桩，TAP 清掉工作区绝对前缀和行末空白。以下单域命令为 `TZ=UTC node tests/frontend/education-mistakes.test.js`。阶段快照在同名目录覆盖 prior 的同名 .txt，未动原 HOST-04，复算各 11/11。相同命令的测试文件按下表替换，不能在共享树回拷旧文件。

| 阶段与快照 | 结果 |
| --- | --- |
| 原 10 项及原日期函数 + [初次测试](red.test.js.txt) | [Red](red.tap) 30/36，退出 1。甲题残留、订正版本陈旧、a2 错带 a1 的 revision 4、UTC 跨日、模板和判定来源缺失。 |
| [核心修复](core.sha256) | [36/36](green-core.tap) 退出 0。 |
| 核心源码 + [边界测试](red-boundaries.test.js.txt)，再补[学习默认日](red-learning.test.js.txt) | [36/39](red-boundaries.tap)、[35/39](red-learning.tap)，均退出 1。UTC 写入与默认日、筛选显式应用、来源、记录页学习日期。 |
| [题源和时区](evidence.sha256) | [38/39](green-evidence.tap) 退出 1，筛选仍失败。 |
| [筛选接入](sheet.sha256) | [三文件 UTC 60/60](sheet.tap) 退出 0。 |
| 筛选源码 + [作答反例](red-ownership.test.js.txt) | [42/44](red-ownership.tap) 退出 1，历史操作完成时同一作答另一份版本尚未更新、撤回重复点击。覆盖 [detail.js](green-ownership.detail.js.txt) 后[该版本](green-ownership.sha256) [44/44](green-ownership.tap) 退出 0。 |
| 上行源码 + 最终测试 | [45/46](red-bootstrap.tap) 退出 1，启动等待时仍有旧内容。最终 [46/46](green-bootstrap.tap) 退出 0。 |

合并命令 `TZ=UTC node -e 'for(const f of ["mistake-notebook","ai-mistake-check","education-mistakes"]) require("./tests/frontend/"+f+".test.js")'`，依次换 TZ。[UTC](UTC.tap)、[Asia/Shanghai](Shanghai.tap)、[America/Los_Angeles](Los_Angeles.tap) 分别 67/67，全部退出 0，无跳过或取消。为同一套 67 项的三次运行。

- `./node_modules/.bin/eslint apps/miniprogram/pages/{mistakes/{actions,index,index.groups,detail,detail.observation},records/mistakes}.js tests/frontend/education-mistakes.test.js` 退出 0。按 final.sha256 文件及 Spec 执行 git diff --check 退出 0，仅覆盖已跟踪项。shasum -a 256 -c 逐份核 final 和 dependencies 退出 0。Python hashlib 复核原件与中间快照、WXML 简单标签配对，见 verify.log，不等同于原生编译。
- 首次 python3 tools/validate_miniprogram.py 输出 1,504,390 B 超额，管道未单取脚本退出码。10 的两图优化前，`.venv/bin/python tools/validate_miniprogram.py` [退出 1](size.log)，共享树 1,504,538 B，超 4,538 B。`node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-08/fix-05/themes.json` [退出 1](theme-check.log)，在 sourceBytes 上限失败，无成功 JSON。注册表 original、garden、space、midnight、ocean、tech 共用同一套样式和控制器，资源 141,499 B。各主题 390×844 和 430×932 原生、对比度、焦点、长字、读屏、切换及恢复均 NOT_RUN。
- 10 项源码从 63,471 至 69,235 B，净 +5,764 B，逐文件差值见 verify.log。已移除即时日期处理及两个日期选择器，两个宿主共享事实与读取，旧列表、详情、手填和编辑有实际消费者，独审未发现可删除整文件。未改资产、预算、脚本或压源码。10 统筹包体和原生排期。
- 10 完成 [两张 PNG 无损优化](assets-r0.sha256) 后，复核 11 项源码及测试、26 项依赖在复测前后未变。`.venv/bin/python tools/validate_miniprogram.py` [退出 0](size-r0.log)，22 页 1,497,209 B，余 2,791 B。`node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-08/fix-05/themes-r0.json` [退出 0](theme-r0.log)，[六主题静态](themes-r0.json) 通过。同一三文件命令 [UTC](UTC-r0.tap)、[Asia/Shanghai](Shanghai-r0.tap)、[America/Los_Angeles](Los_Angeles-r0.tap) 各 67/67，退出 0。10 的资产优化单独归因，08 未写资源。

## 文档与未决

[UI-019](../../../../../docs/design/frontend/ui/UI-019-mistake-notebook.md) 与 [FEAT-017](../../../../../docs/domain/features/FEAT-017-mistake-notebook.md) 已限定 HOST-04 题流和旧路径，UI05 的 708 组不覆盖本轮。设计索引已有批准入口。需协调方在上述正文及 BHV-048 补入 FIX-05 适用条件、上海日、合成范围和未完成的目录，保留 R1 阻断到独立复验。核对 FEAT-001/016、Architecture、部署手册，未增加 API、权限、迁移或交付事实。仅回填自有 Spec 与证据。

TP-01 至 05 仅局部合成覆盖。新批上传、逐题归科决定与取消宿主、07 题图、AI 参考载体、组端口未齐。全量回归、真实网络及 DB、真实图片与三轮评测、TP-06/07、独立 R2、云交付 NOT_RUN。主会话安排独立复评。没有提交、推送、上传、发布或外发真实资料。Spec 保持 active / APPROVED。未派子代理，成本收益 NOT_MEASURED。
