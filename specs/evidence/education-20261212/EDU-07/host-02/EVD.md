# EDU-07 · 与 08 HOST-04 同版的前端验证

2026-12-12 · EDU-07-SPEC-02 · EDU-CONTRACTS-03 · SHARED-UI-01 · R2 · 本地 PARTIAL

## 交给 10 的精确快照

- 仓库基线 25412ff2605562e52ea65b0aff6e299669c12f8b，包含共享树未跟踪文件。07 独占主体 [final.sha256](final.sha256) **35af96ee9ff4709c7d86d641d6867489c7ad23c4932bb913c157b87753ce79bb**，12 个生产文件及 1 个定向测试。另见[上轮替换明细](../host-01/BYTES-01.md)和[接线分工](../host-01/HANDOFF.md)。
- 08 [HOST-04 final.sha256](../../EDU-08/host-04/final.sha256) **105654259d49275f731f21c2ccdcc97ba7a9679dc406c6aaaeb008a9566445a7**，10 项。10 的 api.js 共 7,900 B，SHA e0536826fcd89af0093026b123bc8d63870beeb7ef322e31dedf9722f0d0c1cb。运行输入 [inputs.sha256](inputs.sha256) 43b002fc，绑定两个主体、整包、传输、六份测试、测试运行辅助与 00 夹具。
- [233 个小程序文件](app.sha256) **e1ba0beae5539047d75682992c09e1039596366d4a0c7b170f427741c236f0c2**。与 07 上轮 host-01/static.sha256 比较，首次旧清单复查 exit 1，仅 settings-daily.png 不同。10 负责该项优化，净省 279 B。新快照总量 **1,498,774 B**，余 **1,226 B**。本次 07 未动产品文件、资源、原批准设计或全局接线。
- [前轮清单](prior.sha256) 9477cd47，132 项采集前一致。Spec 的前轮内容见 [prior-spec.txt](prior-spec.txt)。[本轮总摘要](../SHA256SUMS)另列新增证据。后续合并须重核快照，不把历史数字套用到其他增量。

## 验证

以下命令从仓库根目录运行，h 为 specs/evidence/education-20261212/EDU-07/host-02。Node v22.22.0。未启动原生工具、全量测试或重构建。

| 执行 | 结果 |
| --- | --- |
| 对 h 下 app、inputs、final 三个 .sha256 和 08/host-04/final.sha256 分别执行 `shasum -a 256 -c` | 测试前后均 exit 0，233、13、13、10 项一致。 |
| `node --test --test-concurrency=1 tests/frontend/{education-api,education-learning,education-mistakes,automatic-intake,mistake-notebook,ai-mistake-check}.test.js` | [103/103](paired.tap)，exit 0，无跳过。单进程串行调度各文件，使用合成数据和测试替身。 |
| `uv run python tools/validate_miniprogram.py` | [exit 0](static.log)，22 页，1,498,774 B。 |
| `node tools/check_themes.js --output="$h/themes.json"` | [exit 0](themes.log)，[六主题静态检查](themes.json)覆盖原始、花园、星际、深海、海洋、科技，主题资源 141,499 B。 |
| `./node_modules/.bin/eslint apps/miniprogram/pages/{records/index,submission/{draft,detail,intake.education}}.js apps/miniprogram/components/{knowledge-content,question-source} tests/frontend/education-learning.test.js` | exit 0。 |
| `git diff --check -- apps/miniprogram/pages/{records/index.js,records/index.json,submission/{detail.js,draft.js,confirm.json}}` | exit 0。新增未跟踪文件另见 final.sha256。 |

本次是上轮逻辑和静态资源同版复核，无新增行为，无新 Red。仅验证已实现模块及既有入口，未触发真实服务、图片或写入。新学习页呈现、提交与服务器实链接入尚缺，两个组件只有页面局部注册。07-TP-01..06 均局部覆盖，07-TP-07、真实内容、两档原生节点与截图、设备、键盘、读屏、独立实现 Review 和云交付均未完成。未据静态检查宣布六主题或功能整体通过。

核对前轮 Feature / Behavior Catalog / Architecture / UI / 测试与发布现状，本次 07 没有新产品差异，正文无新增冲突。更新[本域 Spec](../../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md)及证据，保持 APPROVED / active。10 负责集成与原生排期，主会话负责独立 Review 和后续决策。未操作 Git index。
