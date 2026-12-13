# EDU-07 → 10 · 宿主旧路径退出与净字节

2026-12-12 · 轻量接线收尾 · [六个修改路径的前后字节和最终 SHA](sizes-after.json) · [233 项整包 SHA](static.sha256) · [官方仓库静态检查结果](static.log)

**07 本轮净减少 566 B**。三个旧实现文件减少 2,399 B，局部注册和 03 只读接线增加 1,833 B。相对 07 同会话前轮的 [03 快照](../contract-03/bytes.json) 单独计算。相对纯 UI05，07 还拥有两个此前新增组件 5,522 B 和前轮适配 4,415 B，累计增量 9,371 B。未用压缩、重命名或改阈值节省字节。未改资源、app.json、api.js、错题子文件和共享样式。

| apps/miniprogram/pages 下路径 | 接线前 B | 本轮 B | 净 B | 退出或保留依据 |
| --- | ---: | ---: | ---: | --- |
| records/index.js | 23,481 | 22,806 | −675 | 四处重置合用 freshEntry，保留每次新数组、新幂等键和各自作用域清理。四处切换弹窗复用确认回调，保留原文案、取消、迟到和忙碌检查。三个历史入口复用同一跳转。 |
| submission/draft.js | 21,280 | 19,870 | −1,410 | 删除无消费者 clearAssociations、removeTodoMatch、classified。实际 WXML 绑定的是 unlinkPoint、unlinkReviewMatch，取消关联仍转新知识。合并单点/整组换科目、解除旧关联后的投影、知识/复习标签与空知识默认值。保留旧两入口、编辑材料和分组提交。 |
| submission/detail.js | 10,953 | 10,639 | −314 | 删除未读取的 subjectMark、mediaCount、learnedText、submittedText 及仅供其使用的局部变量。两个宿主仍以 time_label、submitted_label 分列发生时间和提交时间。补传照片仍校验 pending.mediaCount。 |
| records/index.json | 244 | 368 | +124 | 仅本地注册两组件，原导航、年级确认不变。 |
| submission/confirm.json | 134 | 268 | +134 | 保留 submission-materials，新增两组件。 |
| submission/intake.education.js | 4,415 | 5,990 | +1,575 | 10 的只读能力、批次、根收据和逐项读取。无新上传或写入。 |

## 保留清单与证据边界

- `rg` 查 apps、tests、tools 和动态引用，clearAssociations 与 removeTodoMatch 在修改前仅有定义，旧 handoff 补丁为历史原文。核对了 draft.wxml、detail.wxml、confirm.wxml 和 record-detail/index.wxml。没有移除 UI05 的提交日期、素材、分组、判定标准、原键重放或错误码。
- 没有已经完全退出的旧文件。record-detail/index.js 和 submission/confirm.js 仍分别 require 原 detail、draft、intake 三模块并导入对应模板/样式。records/history.js 的 openSubmitted、openHistoryItem 仍指向 record-detail；records/intake.js、record-detail/index.js 与 today/index.js 仍有确认页入口。旧提交按 input_revision 分流，补充、订正、手填、继续上传及未识别旧草稿仍需要既有控制器。不能把不同契约或同名按钮视为可删重复项。未移除仍有工具探针的 m-pages。
- [旧实现快照](prior/)中 records.txt、draft.txt、detail.txt 按交接时真实文件保留。两份旧页面配置从 HEAD 取回并与 before.sha256 校验。records/index.js 的 Git diff 同时有 UI05 改动，以交接时 8733246a 到 52b072f9 为本轮实际范围。当前工作树共享，不是提交快照。
- 本轮检查由 Node 单并发和仓库只读脚本完成。无真实外部素材、重构建、全量测试或原生工具。

## 定向回归与版本

纯行为保持改造走 Baseline。命令均从仓库根目录执行，同名 .sha256 与 .tap 对应，结果不重复计数。

- `node --test --test-concurrency=1 tests/frontend/{draft-subjects,p2-records,manual-analysis,curriculum-notes,review-materials,learning-history}.test.js`，[修改前](legacy-before.tap)和[修改后](legacy-after.tap)都是 50/50，exit 0。
- `node --test --test-concurrency=1 tests/frontend/{automatic-intake,ai-mistake-check,record-types,learning-photo-crop,voice-input,navigation-6b}.test.js`，[修改前](records-before.tap)和[修改后](records-after.tap)均 75/75，exit 0。其后 10 的 api.js 更新，records-after.sha256 复核因 api.js 一项不同 exit 1。未用旧结果代替新版本。
- 在 api.js e0536826 下执行 `node --test --test-concurrency=1 tests/frontend/{automatic-intake,ai-mistake-check,record-types,learning-photo-crop,voice-input,navigation-6b,learning-history}.test.js`，[96/96](records-final.tap)，exit 0。[新能力定向复验](green-current.tap)同一 api.js，34/34，exit 0。证据分别见 [96 项快照](records-final.sha256)和[34 项快照](green-current.sha256)。不将多次通过的相同用例相加。
- `./node_modules/.bin/eslint apps/miniprogram/pages/{records/index,submission/{draft,detail,intake.education}}.js tests/frontend/education-learning.test.js` 和 `git diff --check -- apps/miniprogram/pages/{records/index.js,records/index.json,submission/{detail.js,draft.js,confirm.json}}` 均 exit 0。
- 合并前轻量读数 1,526,663 B。合并后首次轻量读数 [1,499,336 B](sizes-after.json)。其他 owner 同时修改资源与接口，未将其变化记入 07。最后 `uv run python tools/validate_miniprogram.py` 只读检查 exit 0，22 页、1,499,053 B，余 947 B，绑定[整包清单](static.sha256) c9f43028。只代表该版本，不替代 10 后续合并、主题、原生或实际上传校验。
