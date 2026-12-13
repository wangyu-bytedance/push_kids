---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: candidate
owner: EDU-08
---

# EVD-EDU-08-DESIGN-01 · 设计导出与旧行为基线

- Evidence ID: EVD-EDU-08-DESIGN-01
- Requirement / acceptance: [EDU-08](../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) §3、§9、§11–12；本轮限设计准备及旧行为发现。
- spec_revision: EDU-08-SPEC-02 / EDU-MP-ARCH-01 / EDU-CORE-TEST-01。设计索引回填后 Spec SHA-256 `243d497e5efb87330e6018e0e86a2975f0de29d4fdd2e8b952d86ba7ebcc5d78`。
- subject_revision: DREV-20261212-EDU-MISTAKES-01 / UI-019 / FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。源 SHA-256 `2e69ecbaa7424ad2df4b52c1d5567db85de9ee70ee1b3087d81b2bcd96d04221`。
- result: passed（仅最终候选的浏览器几何抽查、路径演示、导出完整性与静态校验）。批准 PENDING。产品 TP 全部 not_run。
- 2026-12-12，分支 `codex/feat-001-kebiao-mcp`，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。见 [baseline.json](baseline.json) 的 26 个 HEAD 路径 SHA、初始工作树覆盖和输入修订，[SHA256SUMS](SHA256SUMS) 绑定本轮文件，[清单](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md) 逐 PNG 登记。未提交、未发布。
- 环境为 macOS、Node v22.22.0、Python 3.9.6 系统 Playwright 1.59.0、原稿 Chrome 158.0.8127.108、最终稿 Chromium 147.0.7727.15、Pillow 11.3.0，仓库检查按 uv 环境运行。独立 session 由注册表指定 gpt-6.3-astra / high，速度未显式指定，无子代理，token 与可比耗时未提供，收益 NOT_MEASURED。

## 既有行为与差异

| 版本与命令 | exit / result | 观察 |
|---|---|---|
| 首轮工作树 `node --test tests/frontend/mistake-notebook.test.js` | 0 / passed 7/7 | 手填不判题、无标记指定、换档选区、满 100 行分页、冲突、取消及切换保护。 |
| 首轮工作树 `node --test tests/frontend/ai-mistake-check.test.js` | 1 / failed 6/8 | 并行 UI05 测试 SHA eb106ce6… 与初始 HEAD 产品文件。第 65 行已收录仍跳独立详情，第 110 行提交秒数 27 被截为 00。属于已有并行差异，不计 EDU Red。后续 UI05 改动不沿用此结论。 |
| `git show HEAD:tests/frontend/ai-mistake-check.test.js \| (cd tests/frontend && node)` | 1 / failed 0/5 | 首次误在子目录运行，harness 按 cwd 查找应用致 ENOENT。只属环境失败。 |
| 下方命令从仓库根载入同份 HEAD 测试 | 0 / passed 5/5 | 老版辅助、幂等、冲突、历史标签与按次撤回。未覆盖 UI05 新断言。 |

```bash
set -o pipefail
git show HEAD:tests/frontend/ai-mistake-check.test.js | node -e "require('module').createRequire(process.cwd()+'/tests/frontend/ai-mistake-check.test.js');const M=require('module'),m=new M('head-baseline');m.filename=process.cwd()+'/tests/frontend/ai-mistake-check.test.js';m.paths=module.paths;m._compile(require('fs').readFileSync(0,'utf8'),m.filename)" | tail -16
```

当前已见 UI05 改动同页 inspectMistake 和 mTime 等，未修改、未代验该会话成果。旧行为基线只绑定初始工作树。新行为 Red / Green / Refactor 全部 not_run，原因是本轮明确禁止生产 UI 和行为测试改动。

## 设计验证

```bash
python3 specs/evidence/education-20261212/EDU-08/export_design.py
uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md --allow-pending
uv run python tools/validate_design_evidence.py --check-current-policy
uv run ruff check specs/evidence/education-20261212/EDU-08/export_design.py
uv run ruff format --check specs/evidence/education-20261212/EDU-08/export_design.py
```

最终以上各命令 exit 0。导出器只用于待批稿，若批准即停止生成。首轮 116 场景导出后文件集合断言失败（exit 1，错误读取表格第二列）。改用文件列并校验唯一性。下一次渲染尚未结束时提前校验出现 manifest not found，后续等完整输出再验。中间 127 场景版生成成功，首轮 Ruff check 有 9 处 E501（exit 1），拆行并执行 `uv run ruff format specs/evidence/education-20261212/EDU-08/export_design.py` 后重验通过。补充详情确认后以本次 129 场景为准，以上旧版结果均不追认。10 在重渲染中间读取的哈希不一致须按最终清单重验。

[浏览器记录](browser.json) 包含原始风格 390×844、430×932 各 129 组，258 个首屏及 39 张滚动续图共 297 张。离线、无页面异常或外部请求。检查控件宽高、水平边界、等宽组和间距、链接目标，每档 9 条定向点击路径。人工抽看过入口、回执、题源、笔迹、订正、键盘、弹层和筛选等样张，调整了底栏对控件的遮挡风险。未逐张人工验收。PNG、HTML 与模拟键盘不能证明小程序原生布局、无障碍、真实访问权限、图像识别、持久化或交易正确性。

## 2026-12-12 审前共享宿主对齐

EDU-10 交叉检查发现两个录入模式的分段形状、底栏图标有差异。未批准候选源 `4a22f2eaefb95f6a073b8c1a6c5e361d84bc2c870662cfe3bf99b18005a8aa5a` 和清单 `32e6f77f98bde9bd5a7a9c1698f380e245cc83ebb246817b8b7f2897a8debcad` 已作废。仅同步共享头部、分段和 Tab 视觉，未改业务内容、生产文件、他人设计或行为测试。沿用原基线，未重跑。比对依据为 07 源 af0288ef… 与 [SHARED-UI-01](../EDU-07/SHARED-UI-01.md) 快照 `138e5133fce3956bce59852056632e0e44a40c4ecad0f563a6843214764fd269`，与 baseline.json 中的早期提案分开。

- 首次 `python3 specs/evidence/education-20261212/EDU-08/verify_host.py` exit 1。系统 Chrome 158 不能逐像素复现 07 的 Chromium 147 截图。切到双方同版本的 Playwright Chromium 后发现头像字色有差异，改为继承孩子控件前景色。新增脚本初次 Ruff E501，格式化后复验。
- 加入两侧完整落盘截图断言后，首次 08 比对 exit 1。点击路径残留了 main 焦点，孩子按钮顶边与冷启动渲染有微小差异。以无点击、点击、点击后刷新三组对比定位，在导出器完成路径检查后重新加载，再导出全部状态。
- `python3 specs/evidence/education-20261212/EDU-08/export_design.py && python3 specs/evidence/education-20261212/EDU-08/verify_host.py` exit 0。重新生成 297 张，清单 SHA-256 `9ba16af2e2e765e738a6910b28cf8c131c6a3f0c2d4cb994de61516b1a3cbd2b`。每档 9 条演示路径，浏览器报告无异常或外部请求。两侧各自入口冷启动和已导出的截图整图一致。两档头部及底部 106px 的像素差为 0，分段原始选中分别为学习内容和错题，只有比对时在内存统一选中项后才比较 y=132..181，像素差为 0。7 处几何一致，依次为标志区、标题行、孩子按钮、分段、底栏、左项、右项。见 [host.json](host.json)。
- `uv run ruff check specs/evidence/education-20261212/EDU-08/{verify_host,export_design}.py` 与 `uv run ruff format --check specs/evidence/education-20261212/EDU-08/{verify_host,export_design}.py` 均 exit 0。最终版本重跑前述两条设计校验及 `shasum -a 256 -c specs/evidence/education-20261212/EDU-08/SHA256SUMS`。仅离线审稿，不替代原生验收。07、08 与共享展示提案仍待批准。

## 逐项恢复计划

| TP | 设计或后续合成夹具 | 产品验收状态与责任 |
|---|---|---|
| 08-TP-01 | batch / unclear / evidence / geometry / correct。不同图同号、按指定作答收录与排除、原批补图返回。 | not_run，00/05 待冻结，08 后续联调。 |
| 08-TP-02 | overwritten / verified / word / poem / sentence / formula / firstPage / secondPage。规范内容与原答区分，缺过程不显示首错。 | not_run，等待 07 共享组件、08 真实宿主。 |
| 08-TP-03 | groups / drill / time / filter / unmatched / pageError / stale。下一页失败保留列表和同快照计数。 | not_run，05 服务聚合、08 有界渲染。 |
| 08-TP-04 | before / mark / markedDone / learn / detailLearn / partialStudy / withdrawn。默认不勾选，订正不完成正常复习。 | not_run，04/05 与 3B 实际收据、10 隔离数据库前后像。 |
| 08-TP-05 | switch / removed / conflict / timeout / failed / retry / lost。迟到图、重复操作和失权拒绝须断言无写。 | not_run，07 宿主及 08 决策联验。 |
| 08-TP-06 | 两档全表含只读、空、错误、键盘、长题、放大及弹层。 | not_run，08 原生节点与 PNG、触达、焦点、读屏、包体、真机待验。 |
| 08-TP-07 | EDU-CORE-CASESET-01 的 M-01..06、H-01、B-08 仅作场景参考，合成数据不得当真实金标。 | not_run，独立金标、66 图、三次完整评测、真实模型与 DB 和原生 E2E 由 10 统筹。 |

`node --test tests/frontend/education-mistakes.test.js` 未创建、未运行。全量 npm、lint:miniapp、validate_miniprogram、主题/图标生成、包体与性能、架构全图、后端测试、供应商、独立 Review、部署和上传未运行。本轮没有产品实现，前置及恢复条件见[交接](HANDOFF.md)，不改门槛。
