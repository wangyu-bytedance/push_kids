---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: baseline
owner: EDU-03
---

# 教材查证首轮基线与交接

- Evidence ID: EVD-20261212-EDU-03-BASELINE-01
- Requirement / acceptance: [EDU-03](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) §2、§11–12、§14、§16，03-TP-01..07 的既有行为基线及风险盘点。Spec §16 的 NOT_RUN 是编写时状态，当前新增行为仍 NOT_RUN。
- spec_revision: EDU-03-SPEC-02（APPROVED，R3） / EDU-MP-PLAN-02 / EDU-MP-ARCH-01 / EDU-CORE-TEST-01 / EDU-CORE-CASESET-01 / EDU-SESSION-EXEC-01。EDU-CONTRACTS-01 DRAFT，BLOCKED_CONTRACT。DREV 不适用。
- subject_revision: `codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b` + [初次快照](baseline-01.sha256) / [复测快照](baseline-02.sha256)。复测所列 42 份代码、测试及依赖文件的校验清单 SHA-256 为 `5555170ac28847bd87a909cbaafde1a93ef76caeee360164706ee32c6359fd3b`。包含 UI04 未跟踪文件，不等同于 HEAD、全仓快照或部署包。
- 方法/命令见下。result: passed（仅旧路径定向 Baseline）。新行为及真实链 result: not_run。
- 交付物为本 EVD、两份 SHA 清单及[阶段与用例设计](STAGES-AND-CASES-01.md)（SHA-256 `ed1cd676e3f69eb3aa7ecd3f8debb0f91e36e15384a3279754be2daf27d09692`）。本轮没有生产或测试代码改动、删除、全局接线、迁移和发布。Spec 保持 active，未云交付。

## 运行记录

本地 Asia/Shanghai，uv 0.9.18、Python 3.12.11、pytest 8.4.2。测试配置见 tests/conftest.py，SQLite 内存/临时库、临时媒体、测试 provider、受控 HTTP transport。未启用 live 或真实 MySQL。首轮命令和复测命令从项目根目录用 Bash 执行。

```bash
uv run --frozen pytest tests/unit/test_{term_policy,kebiao_catalog_options,curriculum_research,curriculum_kebiao,textbook_chapter}.py tests/contract/test_{mcp_client,textbook_chapter_mcp}.py tests/integration/test_{curriculum_options,curriculum_preferences,curriculum_learning,mcp_curriculum,textbook_intake,textbook_chapter_worker,textbook_definitions}.py -k 'not mysql' -q --tb=short
uv run --frozen pytest tests/unit/test_{term_policy,kebiao_catalog_options,curriculum_research,curriculum_kebiao,textbook_chapter}.py tests/contract/test_{mcp_client,textbook_chapter_mcp}.py tests/integration/test_{curriculum_options,curriculum_preferences,curriculum_learning,mcp_curriculum,textbook_intake,textbook_chapter_worker,textbook_definitions}.py -k 'not test_mysql_edited_snapshot' -q --tb=short
```

| 开始时间 | 退出和结果 | 范围 |
|---|---|---|
| 22:12:25 | 0，326 passed，2 deselected，1 warning，25.25 s | 排除 mysql 的条件也排除了只核对列容量的单元测试 |
| 22:13:16 | 0，327 passed，1 deselected，1 warning，23.32 s | 仅排除 `TestMySQL::test_mysql_edited_snapshot`，恢复容量检查。两轮重叠，不相加。均为 Starlette TestClient 使用 httpx 的弃用提示 |

首次探查模板时 `cat specs/_templates/EVIDENCE*.md` 退出 1，随后定位并读取 specs/evidence/EVIDENCE-TEMPLATE.md。初次构建清单误指 providers/__init__.py，shasum 报路径不存在，修正为 providers.py 后在测试前重新生成完整清单。均非 Red。没有产品测试失败。

- `shasum -a 256` 生成的 baseline-01.sha256（57 项）摘要 `f1193df0056da802344280cefcf138ecb26d557e2b9381ee203480a9a438acb6`。首次 `shasum -a 256 -c` 报一处不符，EDU-03 §1 的并行说明被协调方修正为主范围已批准。仅在内存还原原句后 SHA 与首份清单一致，未回退文件。
- baseline-02.sha256（65 项）摘要 `9552a7284c1cace36da878eb90b63054f7d15a4cc807deb9e68caab512753170`。首次全清单复核 64 OK、总方案 1 处不符，稍后复核 63 OK、总方案及并行 UI Spec 两处不符。保留原清单作为历史记录。重读后 PLAN-02 仍以核心测试 01 为已冻结门槛，UI04 后端授权仍保留，UI05 新前端范围另审。共享文档不充当本次运行结果，复查代码与测试对象如下，退出 0，42 OK。

```bash
set -o pipefail
awk '$2 ~ /^(apps|tests)\// || $2=="uv.lock" || $2=="pyproject.toml"' specs/evidence/education-20261212/EDU-03/baseline-02.sha256 | shasum -a 256 -c - | awk '/: OK$/{n++;next}{print}END{print n,"OK"}'
```

## 旧路径合成观察

在同一代码版本运行以下探针，退出 0。只打印合成标签、业务调用次数和原因。测试助手强制 MockTransport，课标解析直接传入合成对象。输出是现状记录，不能当成新阶段通过、供应商实测或真实出版社收录情况。

```bash
PYTHONPATH=apps/api/src uv run --frozen python - <<'PY'
import asyncio
from tests.unit.test_textbook_chapter import data, merged, research, TeachingScope
from tests.unit.test_curriculum_kebiao import PublicQuery, reply, row
from push_kids.agent_processing.curriculum_kebiao import _arguments, _result

async def probe():
    for name, subject, publisher, volume, evidence, goal, boundary in [
        ("连词成句", "语文", "统编版", "下册", "把词语排列成一句话", "按语序组成通顺的句子", "不要求扩句"),
        ("数线段", "数学", "人教版", "下册", "数同一直线标点间的线段", "按端点组合数出线段", "只计两端均有标记的线段"),
        ("全一册", "数学", "人教版", "全一册", "分子分母同乘非零数", "说明分数大小不变的条件", "排除乘零"),
        ("对照", "数学", "人教版", "下册", "分子分母同乘非零数", "说明分数大小不变的条件", "排除乘零"),
    ]:
        context = data(text=evidence, existing_subjects=[subject])
        context.frozen_curriculum["items"][0].update(
            subject_name=subject, publisher=publisher, edition=None, volume=volume, status="ready"
        )
        point = merged(name if subject == "语文" or name == "数线段" else "分数的基本性质", evidence)
        point.items[0].subject = subject
        point.items[0].teaching_scope = TeachingScope(goal=goal, boundary=boundary, focus_evidence_key="e0")
        server, out = await research(input_data=context, material=point)
        print(name, sum(m["method"] == "tools/call" for m in server.messages), out[0].textbook_hint["reason"])
    query = PublicQuery("math-fraction", "五年级")
    for tag, rows in [("空", []), ("科目不符", [row(subject="语文")]), ("有效", [row()])]:
        print(tag, _result(reply(rows), query, _arguments(query)).status)

asyncio.run(probe())
PY
```

```text
连词成句 0 textbook_unsafe_query
数线段 0 textbook_unsafe_query
全一册 0 textbook_conflict
对照 1 textbook_match
空 no_match
科目不符 no_match
有效 ok
```

## 调用链核对及交接

- UI04 本地新代码由 `bootstrap/app.py` 注入 `agent_processing/curriculum_options.py`。固定同源 GET /api/v1/textbooks，只允许小学语数英、年级 1–6、学生教材与固定分页。100 行上限，校验 total/范围/重复身份，缓存 600 秒。children 按家庭、孩子和在学科目授权读取，偏好 GET 仅 peek。上海日期 9 月至次年 1 月为上学期，2–8 月下学期，学年确认独立。仅完整上下册或明确全一册确定当前册。learning/intake.py 按发生日冻结有效项，跨学年不套现配置，旧显式覆盖独立保留。上述书目没有课程树，也不改变已批准的模型工具范围。
- `stage_provider.py` 选定既有来源，教材模式替换通用参考。`curriculum_search.py` 属网页搜索。`curriculum_kebiao.py` 限四组课标映射，过滤无效行后也可能返回 no_match。`textbook_chapter.py` 以受控公开词选取查询，旧册次判定只认上下册，以索引核实目标和教材原话，快照超过 16 KiB 时跳出。旧路径不能作为新流程无漏项、逐题 ID、连续引文与目录完整性的证明。现有 `mcp_client.py` 绑定固定目的地和受限参数，最多 6 次调用，JSON/SSE 及响应体有界。继续禁止出站任何题干、原答、图像、家庭/孩子信息、私有定义、自由版本备注或任意 URL。
- `knowledge/textbook_definitions.py` 中 prepare 核对 scope、片段和历史，只产生候选；confirm 须明确确认、重查冲突及等价，事务由调用者持有。既有测试覆盖历史故障、截断、租户、首次确认、回滚、复用和取消，不能据此认定 04 新收据或多科链成立。
- §9 归属为 agent_processing 下的 curriculum_search.py、curriculum_kebiao.py、textbook_chapter.py，knowledge/textbook_definitions.py，拟建 tests/contract/test_education_curriculum_resolution.py 与 tests/integration/test_education_textbook_resolution.py。未动 UI04、MCP 通信文件、公共 port、注册表或其他 owner 文件。无依赖提交可接线。待 00 具体合同、批准及安全发现方案，10 协调工具权限、预算与路径归属，01/02 提供题源及模板夹具后，03 再按定向命令取真实 Red 并实施。03 不持有 04 事务或 06 差集。
- FEAT-001/005 当前 UI04 后端增量、FEAT-017 的题面归类和判题限制，与 Behavior Catalog、Architecture、UI-001 及发布手册相符。全一册可作为偏好上下文但旧匹配器不能直接核实，需保留待核。尚无新事实写回。实现后请 10 核对替换 FEAT-001 教材出处及首次确认、FEAT-017 归类来源、BHV-003/004/005/014/022/032、Architecture 封闭词表与工具范围、UI 消费和发布开关段落。不能改写旧批准快照或宣称已部署。
- 03-TP-01..05 新测试、Red/Green、MySQL 5.7 和执行计划 NOT_RUN，合同与隔离环境待核。03-TP-06/07 真实 MCP、真实模型、66 图与三次评测 NOT_RUN，工具准入、独立金标、文档族/盲测、成本时限与实链待 00/10 组织。全量回归、静态检查、原生、真机、独立 critical_reviewer、部署和上传均 NOT_RUN，本轮仅基线与设计。无自动放行。
- 注册表配置 gpt-6.3-astra / high，未显式设置速度，未派子代理。用量明细不可见，收益 NOT_MEASURED。
