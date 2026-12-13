# EVD-EDU-08-LOGIC-02 · 已批设计与错题独立逻辑

2026-12-12 · [EDU-08-SPEC-02](../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) · R2 · 实施中，验证 PARTIAL，整包 FAIL，未交付。页面仍使用既有实现。本记录接续[首轮设计](EVD.md)与[原交接](HANDOFF.md)，两份历史文件中的待批、未实施状态仅指首轮。

## 批准与对象

- 产品负责人在主会话 `01a26a79-95b8-7072-b835-04c4c4af60c2` 答复“全部同意，你来协调 并完成整个工作。 但前还有一个session正在改UI。” [执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)绑定[集中审阅包](../EDU-10/REVIEW-PACKAGE-01.md) `b9f93dedaa4edfd54c4bfeb315a14b0c30b0728ee5abc834e51c776361c63f15`、EDU-CONTRACTS-02 / ADR-EDU-00-02、SHARED-UI-01、本 Spec 与 DREV-20261212-EDU-MISTAKES-01。没有额外外发、费用、发布授权。
- spec_revision 为 EDU-08-SPEC-02。审阅原文 [Spec](spec-reviewed-02.txt) `243d497e` 与 [DREV 清单](manifest-reviewed-01.txt) `9ba16af2` 对应[首轮摘要](review-package-01.sha256)。补录后 [Spec](../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) `29e48185d810402aa25bde7fcda72cea065a05a8cae1f305d89f63eba0b3d37d`，[批准清单](../../../../docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md) `4e0a8421022a0201f9781044924998b6dcb65f55db116bff7d0f7208c1592302`。129 场景、两档及 297 张导出、[HTML](../../../../docs/design/frontend/prototypes/DREV-20261212-EDU-MISTAKES-01/index.html) `2e69ecba` 不变，原稿保留当时状态。
- subject_revision 为 [green-03.sha256](green-03.sha256) 的三个新增未跟踪文件。HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，分支 `codex/feat-001-kebiao-mcp`。共享工作树含并行修改。批准与实际依赖见 [inputs-02.sha256](inputs-02.sha256)，本域完整路径和摘要见 [SHA256SUMS](SHA256SUMS)，PNG 逐张见批准清单。未操作 index 或提交。
- macOS、Node v22.22.0、uv Python 3.12.11。本会话按注册表 gpt-6.3-astra / high，速度未另指定，未派子代理，token、可比耗时与收益 NOT_MEASURED。

## 行为与范围

| 目标 | 本轮观察 | 后续 |
| --- | --- | --- |
| TP-01 | 多科同号按原对象和题键区分。四计数取服务端。科目存疑不把提示当决定。可排除与补选，缺图或已收录拦截错误操作。Decide 分开带输入版本与决定版本。 | PARTIAL。未调用 05 写接口，未校验实际收据、原图、DB 或幂等。 |
| TP-02 | 按角色和在途请求所属观察区分原答、过程、教师批注、图上订正、卷面答案、AI 参考。未知、未写和模糊分开。仅材料过程原文连续引文、同题同来源并且未沿用前错时展示首错。 | PARTIAL。未展示真实笔迹、图形或六模板，题源及权限需宿主验证。 |
| TP-03 | 只透传合同筛选。分页请求 20 行，最多保留 100 行，跨页同组不重出标题。组名、组计数和去重总数依赖服务器。同题跨知识点允许，组内重复、旧快照、计数变化或重复游标不覆盖已有行。 | PARTIAL。待 05 验证 SQL 聚合、日期组名、未匹配和稳定顺序，时间标题依赖服务端 group_name。 |
| TP-04 | 订正、复习、答案与过程分别投影。已订正仍可待复习，旧未知不改成已订正，未收录不显示正式状态。 | PARTIAL。无写入代码，未验证真实 3B、撤指定作答、学习与排期前后像。 |
| TP-05 | 重复加载、不同实例的票据、失败重试、晚到和角色错配均有独立反例。 | PARTIAL。真实切人、焦点、草稿保护、超时、取消、重试及冲突恢复待宿主。 |
| TP-06 / 07 | NOT_RUN。UI05 在途，原生工具未占用。 | 390×844、430×932 原生几何/截图、44px、键盘、读屏、真机、真实 M-01..06/H-01/B-08、66 图、独立金标与三轮模型评测未执行。其他五主题延期，六主题均未原生验收。 |

## 实测记录

以下命令从仓库根运行。全部夹具为合成，不读取儿童资料或真实服务。未重跑旧路径基线。

- `shasum -a 256 -c specs/evidence/education-20261212/EDU-08/SHA256SUMS` 在补录前退出 0，10/10。补录后用 Python hashlib 按原摘要将 Spec、清单指向两个审阅副本，10/10，导出表逐字相同。另以 `shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256` 核验 6/6，退出 0。
- `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md` 和 `uv run python tools/validate_design_evidence.py --check-current-policy` 各退出 0。
- `node --test tests/frontend/education-mistakes.test.js` 对应下表 TAP 与同名 .sha256。初始先写断言及最小可运行的直接字段、版本、列表映射。Red 为实际断言差异，无依赖、语法或网络失败。TAP 仅去除行尾空格和本地仓库绝对路径前缀。各版本 SHA 只标识当次内容，最终源码以 green-03 为准。

| 轮次 | Red，退出 1 | Green，退出 0 |
| --- | --- | --- |
| 1 | [0/7](red.tap)，角色/首错、四计数、科目和分页并发保护缺失 | [7/7](green.tap) |
| 2 | [8/12](red-02.tap)，模糊科目残留提示、历史未知、家长改写和过滤快照 | [12/12](green-02.tap) |
| 3 | [12/14](red-03.tap)，外部游标混入和无过程矛盾证据 | [14/14](green-03.tap) |

- `./node_modules/.bin/eslint apps/miniprogram/pages/mistakes/{detail.observation,index.groups}.js tests/frontend/education-mistakes.test.js` 退出 0。按路径 git diff --check 退出 0，新增文件另以 Python 检查行末空白，退出 0。git diff --no-index 比较审阅副本出现 1 代表有差异，批准清单只变状态和批准说明。
- `shasum -a 256 -c specs/evidence/education-20261212/EDU-07/green-components-01.sha256` 退出 1，07 在更新版本，3 项不同，未据此运行。改用 07 的 green-components-02.sha256 退出 0，7/7。[两套测试同跑结果](paired.tap) `node --test tests/frontend/education-learning.test.js tests/frontend/education-mistakes.test.js` 退出 0，26/26，两套独立用例同跑，未挂载或联调。
- `uv run python tools/validate_miniprogram.py` 改动前退出 0，1,494,412 B。并行迭代期间退出 1，依次 1,503,373、1,503,532、1,504,082、1,504,263、1,506,431 B。[本轮固定快照](package-02.sha256) 的 237 个文件复核时合计 1,507,198 B，退出 1，超过 FEC 7,198 B。08 两个新模块共 4,355 B，扣除后仍超 2,843 B。共享包体门禁仍失败，交 10 在 UI05 交接后协调替换被接管的旧实现、复测并保留旧读兼容。不调大预算，不清理其他 owner 文件。
- 夹具合同检查使用 00 的 Pydantic 生产模型校验 6 个正例，退出 0。环境探测 `uv run python -c 'import jsonschema'` 和系统 Python 同命令均退出 1，未安装该依赖。首次直接导入未设置项目路径报 push_kids 缺失，退出 1，修正命令如下。只输出合成校验结果，未使用真实数据库。

```bash
set -o pipefail
(cd tests/frontend && { cat education-mistakes.test.js; printf '\n%s\n' 'console.log(JSON.stringify([batch,attempt,work.field,decision(batch,pending,"correct"),decision(batch,pending,"wrong","cn"),page]));'; } | node) | PYTHONPATH=apps/api/src uv run python -c '
import json, sys
from push_kids.mistakes.education_contracts import Decide, MistakeCardPage, MistakeEntryPage, Observation
from push_kids.material_analysis.contracts import FieldValue
items=json.loads(sys.stdin.readline())
for schema,value in zip([MistakeEntryPage, Observation, FieldValue, Decide, Decide, MistakeCardPage],items,strict=True):
    schema.model_validate_json(json.dumps(value))
    print(schema.__name__,"OK")
assert "# pass 14" in sys.stdin.read()
'
```

## 交接与恢复

1. 08 仅新增 [detail.observation.js](../../../../apps/miniprogram/pages/mistakes/detail.observation.js)、[index.groups.js](../../../../apps/miniprogram/pages/mistakes/index.groups.js) 和[独立用例](../../../../tests/frontend/education-mistakes.test.js)。`observation(item, loads)` 的每个 `{owner,role,field}` 捕获发起时的 Observation 原对象、请求角色和已校验 FieldValue。每次切题、切人、切材料、切版本或失权更换原对象，旧请求不得以新对象重包。只向视图发所需片段。角色栏保留 author，不能把家长改写说成材料原文。前端不判题。
2. `receipt(page)` 仅投影服务端页。宿主保存当前私有的原始 MistakeEntryPage，在同批次同版本下用 item_id、question_id 查原行后调用 `decision(page,row,choice,subject)`，展示副本不可用作操作凭据。纯函数只返回 Decide 或 null，不授写权，不生成操作键。刷新收据先重取版本和计数。切人、换筛选、失权或离开重建 `mistakeBook(groupBy, filters)`，只向当前实例传回 `start()` 原票据和解包后的页或 null，`finish(ticket,page)` 为 false 时不得以旧结果提示成功。拒绝/过期需在宿主分别处理。
3. 10 负责全局 API。按 [合同 §8](../../../education/EDU-CONTRACTS-01.md) 在 `/api/v1/children/{child_id}/education` 协商 education-2 和 edu.2。需要 `GET /mistakes`、`GET /batches/{batch_id}/mistake-results`（revision 与 decision_revision）、其 `/{item_id}` 观察及 `/{item_id}/decisions` POST。未收录题通过 `/batches/{batch_id}/questions/{question_id}` 下 fields/{role}、sources 和 sources/{source_id}/preview 取对应版本。作答通过 `/mistakes/{mistake_id}/attempts` 及 `/{attempt_id}` 详情和其 fields/{role}、sources、links、eligibility、actions 获取或操作。订正/撤回使用 attempt_revision 和显式授权，已学沿用独立 learning-command。10 统一协商、角色与失败映射、幂等键及安全预览。请 05 联验时间组名、服务端统计、同题来源与四计数刷新。
4. 07 [组件接线说明](../EDU-07/COMPONENTS-01.md)与 [SHARED-UI-01](../EDU-07/SHARED-UI-01.md)已核对。记录宿主由 07 注册 knowledge-content 和 question-source，传 frame、接 intent，08 校验 stamp 及当次权限。按 UI05 普通录入当天冻结、同页查看、已保存项不算草稿、未提交保护与单次确认，沿用五 Tab 和相机。10 确认 UI05 交接版本后才接 records/mistakes.* 与独立页，不改主宿主、样式、导航、其他在途测试。[C01–C03](../REVIEW-CONTRACTS-02-R1.md) 所涉取消保护、超量排除、自动保存收据发现均未实现，需 00 具体修订及批准。错题四计数使用已批 mistake-results 的合成页验证，实际读取待接线。
5. 已查 FEAT-001/016/017、BHV-048、Architecture、UI-001/019、发布手册与实际变更。现有 UI05、独立列表与旧详情运行行为未被本轮挂载改变，未发现需由 08 改写现状正文的冲突。协调方在联验后替换单科、整理筛选和旧详情的对应正文。Spec 保持 active / APPROVED。完整 npm/pytest、架构全检、真实服务/DB/媒体、原生、交付和新上下文独立 Review 均 NOT_RUN。评审由主会话另行安排。
