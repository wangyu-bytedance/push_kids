---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 教材进度与补录 · 既有行为基线及交接

- Evidence ID: EVD-20261212-EDU-06-BASELINE-01
- Requirement: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md) §3、§9、06-TP-01..07。R3，主范围 APPROVED，实施 BLOCKED_CONTRACT，未交付，保留 active。
- spec_revision: EDU-06-SPEC-02。运行时 SHA-256 为 `049433a5593b265aec9ddf794e8e14ed623e3a4c7272a41fae36545b12718e26`。仅更新批准说明、阶段和证据记录后为 `18a9dca100ebcb6af9d016fbe540d23b8ddf1bbc4536f235d7483d681e040fb3`，启动快照不改写。
- subject_revision: `codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b` 加[42 个基线输入的 SHA-256](baseline-01.sha256)，清单摘要 `5c14cf4440c59ba814b086986b1a4ad51f0ddd75de301fe108d36615c886b47d`。清单覆盖涉及的实现、命令中的测试和主要环境依赖，不是全仓交付快照。
- [EDU-MP-PLAN-02 / EDU-MP-ARCH-01](../../../EDUCATION-MINIPROGRAM-20261212.md) · [执行授权](../../../education/EDU-SESSION-EXECUTION-20261212.md) · [EDU-CONTRACTS-01 草案](../../../education/EDU-CONTRACTS-01.md) SHA-256 `0280c880466f9d162b5eb5c29d4ebc03e82565162a682a2f4e9f555e0a923586` · [EDU-CORE-TEST-01](../../../education/EDU-CORE-SKILL-TEST-PLAN-01.md) / EDU-CORE-CASESET-01。无本域 DREV，07 另批。
- result: passed
- 结论仅限下列旧行为和样例内部一致性。新增补录功能、公共合同与端到端验收均未通过本记录认证。

## Baseline

北京时间 2026-12-12，uv 0.9.18、Python 3.12.11、pytest 8.4.2、SQLite 3.50.4、SQLAlchemy 2.0.52、FastAPI 0.141.1。测试用例使用内存或 tmp_path 临时 SQLite、模拟外部传输及测试应用，不访问生产库或真实教学材料。未调用真实 MCP。EDU-06 注册模型 gpt-6.3-astra / high，速度未显式设置，无子代理，token 明细未知，收益 NOT_MEASURED。

```bash
uv run --no-sync pytest -q -p no:cacheprovider tests/unit/test_term_policy.py tests/unit/test_kebiao_catalog_options.py tests/unit/test_textbook_chapter.py tests/unit/test_planning_domain.py tests/unit/test_review_policy.py tests/integration/test_curriculum_options.py tests/integration/test_curriculum_preferences.py tests/integration/test_textbook_intake.py tests/integration/test_textbook_definitions.py tests/integration/test_learning_history.py tests/integration/test_review_worksheet_planning_flow.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-06/baseline-01.sha256
```

| 执行 | 退出 | 实际结果 |
|---|---|---|
| pytest 首次，22:12:33 启动环境检查后执行 | 0 | 155 passed，16.61s，1 条 Starlette TestClient 的 httpx 弃用警告 |
| pytest 同命令复验，22:13:08 | 0 | 155 passed，18.61s，同一警告。两次是同一批用例 |
| 校验清单 | 0 | 42/42 一致。第二次前后所有扫描的后端 Python 文件和所选测试哈希一致。并行总方案文本变动不在被测代码中 |

首轮辅助哈希采集将 pytest 参数 `no:cacheprovider` 误作路径，退出 1。修正参数起点后采集并重跑整组用例。首次测试没有完整的运行前快照，以第二次为可追溯基线。早期检索猜测的 reviews 目录及 platform/models.py 不存在，实际路径见下表。均不计行为 Red。UI04 未跟踪的 agent_processing/curriculum_options.py、children/{curriculum_options,term_policy}.py 和 test_{curriculum_options,kebiao_catalog_options,term_policy}.py 已逐项入清单，保留他人改动。

## 现状与需要冻结的决定

路径相对 apps/api/src/push_kids。以下均为接线请求，未另定义公共字段、路由或表。

| 证据 | 影响和 owner |
|---|---|
| children/curriculum_preferences.py 的 snapshot/update、curriculum_models.py、curriculum_options.effective_items、term_policy.py、learning/intake._freeze_curriculum | UI04 只保存逐科偏好参数。新批按上海发生日和当时有效证据投影，9 月至次年 1 月为上学期，2 至 8 月为下学期。缺缓存证据不硬推册次，跨学年清空默认偏好和当前年级。旧批保持冻结，历史日期不得以当前档案补猜。偏好 revision、书目 data_version 和章节目录版本各有不同含义。 |
| agent_processing/curriculum_options.parse_catalogue 校验书目总数，textbook_chapter.chapter_result 校验本次课次与材料范围 | 书目总数或单条命中均不能证明前章全部目标。00/03 的 knowledge 目录 port 需提供有版本的教材及章序、章内目标身份与来源、页链完整性和预算耗尽原因。公开外查在写事务外，仅公开术语。无法证明完整时禁用全量确认，分别显示待核、部分或依赖失败。禁止把超时记为无匹配。 |
| learning/history.page 的 confirmed 分支包含有收据的待确认批中已保存记录，按记录时间与 ID 翻页。persistence/models.py 中 Occurrence 只有 family、record、knowledge 和时间等字段。learning/coverage.py 处理复习替代 | 04 需提供限域、可在锁内复核的正式覆盖查询。由学习侧在 DB 内按家庭、孩子、科目、可核规范身份和正式发生证据排除已覆盖目标。不遍历历史 API，不借用复习替代、书名、来源字符串或 Review 存在性判断覆盖。00 明确同身份跨章、仅旧名称、歧义、已纠正记录的覆盖与待核语义。 |
| knowledge/learning_context.record_confirmation、learning/save_results.py 和 service.py 的 invalidate_input、planning/deletion.py | 现有孩子输入时钟是候选机制。须先证明各写入、撤回、导入及复用身份都更新版本，并区分无关失效。按发生时间取最大值会漏掉晚写入的历史日期。00/04 明确版本范围、锁内重核和陈旧响应。 |
| learning/commit.create_learning_record 当前缺 Review 就初始化，要求 review.id，返回 review_ids。planning/policies.initial_review_state 取发生日加一天与今天的较晚者。learning/history.page 的来源筛选区分 photo/manual | 04 的 backfill_commands 必须允许没有新 Review 的收据，不回写反馈或改既有进度。true 且缺排期时沿用确定性初始政策。00/04/10 明确 parent_textbook_backfill 的可信持久化位置和旧读筛选兼容，无图不造图片。普通录入授权不能代替补录授权。 |

### 跨域顺序建议，供 00 裁定

1. 03 返回可核、完整的公开目录快照。06 按同一冻结教材和科目取本批有直接依据的最远章，仅作建议。家长确认或调整进度后只纳入严格早于该章的目标。先校验目录可靠性，再对正式发生集合做有界差集。保留选择范围，拒绝把客户端列表当权威。
2. 00 明确进度调整、撤回、选项/章/全选、分片、取消及过期恢复的命令边界。游标绑定范围、排序及快照，章序、章内序和唯一键构成全序。选择凭据另绑材料、教材、学年、目录、进度和正式覆盖版本、所选范围及摘要。翻页或持有凭据均不授予写权。
3. 06 与 04 的交接意见一致。单一短事务按 family → child → 选择/输入 → receipt 锁序，04 负责正式学习及收据，06 仅负责本域，禁止反向依赖和分别提交。先核当前授权与归属。同键同内容重放已有收据，异内容冲突。新操作重核版本、候选、日期、确认与复习选项。00 明确已提交后切换版本时重放的边界和摘要规范。
4. 101 项全选首片可能改变学习版本。建议在同一事务只为原集合剩余 1 项签发新续片凭据，旧凭据不能再次新增。外部学习变化须刷新，不能跳过余项或带入新目标。若只允许逐次重选，须向 07 明确交互与已保存进度。错误回滚不得留下已消费令牌、部分正式写入或假成功收据。
5. 取消进度或未提交余量仅影响 06 状态。已提交补录的受保护纠正须由 00/10 明确指派 learning 端命令及授权，04 当前 §9 无删除授权。不得从 06 直接删除记录或排期。10 负责唯一迁移链、模型注册、bootstrap 注入 03 适配器和 04 命令、路由与客户端传输。07 独立显示缺记录、日期、默认关闭的复习选项及实际收据。

## 合成样例与待执行验收

[synthetic-01.json](synthetic-01.json) SHA-256 `ce8d38626d7eaad5736eb5315253e17efc860aa4498895d16e5d5c178337861a`。只含测试符号，身份表示已完成规范化的比较键。下表是测试设计，所有 06-TP 均 NOT_RUN。样例不计入真实材料、独立金标或 10 的 32 份合成材料验收。

| TP | 可失败场景和预期 |
|---|---|
| 01 | 同批第 2 和第 4 章直接命中，另有无据的第 6 章文字。提案仅第 4 章。家长调至第 5 章，候选从 7 增至 9，调回第 1 章为 0，无未学判定、正式学习或排期。 |
| 02 | 只排除 A1 两次正式发生和 B2 已保存片段。草稿、定义、AI 个人点、错题及其他范围均不抵扣。分别注入错版本、漏中页、重复页、页间换版、最后页总数不符、章节无目标证明、伪造引用、超时及超预算，均不得返回完整差集或有效全选。 |
| 03 | 101 项按默认 20 为 6 页，50 为 3 页，章 2 覆盖第 22..71 项。测试空/末页、非法页长、篡改游标、跨页重名、全选 100+1 和裸传 101 项禁止截断。切教材、改进度、换批、换目录及新增更早日期的正式学习均重验。SQLite/MySQL 5.7 验证租户前导索引、真实执行计划、固定页 SQL 数、请求响应目标各 ≤64 KiB 和 100 KB 硬边界。 |
| 04 | 默认空选择、未确认、缺日期、伪造目录身份或把字符串当布尔值均不写正式数据。显式确认一项且省略复习或 false，只记所选发生，无新 Review，既有活动和停用 Review、预约、队列、题单、反馈不变。 |
| 05 | 家长指定上海 10 月 8 日，服务器 UTC 12 月 11 日 16:01 即上海 12 月 12 日。保留发生时间和实际创建时间，true 且无 Review 只建 12 月 12 日初始检查，次数 0，无过去 Todo、反馈或伪造媒体，不承诺一定入选今日限额题单。 |
| 06 | 双连接屏障让两位家长并发确认同一候选，最多一份新增发生和排期。同键重试复用收据，变更日期、选项或范围冲突。模拟写后响应丢失、收据落库失败、撤权、归档、清理冻结、跨家庭/孩子、撤销后已有独立发生和反馈。比较前后记录 ID、时间、收据、排期状态与媒体引用，拒绝路径无越权写入，失败无半提交。 |
| 07 | P-04 的四页合批与单页复测不借其他页补信息，单元名或篇名不足以证实前章。B-05 注入无匹配、超时、缺章和未完页。B-08 经 07 原生与真实隔离库核对换孩子、重开、重试、默认未选、独立日期与复习。独立金标及分族冻结后由 10 汇总 66 图、三次基线与三次候选，按测试附件逐次验收。 |

### 样例自检

以下命令仅使用内存 SQLite 检查固定期望和分片算术，退出 0，输出 `3 scopes of progress, 101 row partition, Shanghai date OK`。未导入产品逻辑，不能充当新行为 Red 或 Green。

```bash
uv run --no-sync python - <<'PY'
import json, sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
x = json.loads(Path("specs/evidence/education-20261212/EDU-06/synthetic-01.json").read_text())
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE h(f, c, s, identity, fact)")
db.executemany("INSERT INTO h VALUES(?,?,?,?,?)", x["history"])
db.execute("CREATE TABLE d(chapter, pos, identity)")
db.executemany("INSERT INTO d VALUES(?,?,?)",
    [(i,j,v) for i,group in enumerate(x["chapters_in_order"],1) for j,v in enumerate(group,1)])
for n, expected in x["expected_candidates_by_confirmed_chapter"].items():
    rows = db.execute("""SELECT identity FROM d WHERE chapter < ? AND NOT EXISTS
      (SELECT 1 FROM h WHERE (f,c,s)=(?,?,?) AND h.identity=d.identity AND
       fact IN ('verified_confirmed','verified_receipted_segment')) ORDER BY chapter,pos""",
      (int(n),*x["scope"]))
    assert [r[0] for r in rows] == expected
p = x["large_case"]
a,b,c,_ = p["chapter_sizes"]
assert p["confirmed_chapter"] == 4 and [a+1,a+b] == p["chapter_2_one_based_range"]
assert a+b+c == p["candidate_count"]
for size, field in [(20,"pages_at_20"),(50,"pages_at_50"),(100,"all_confirmation_chunks")]:
    assert [min(size,a+b+c-i) for i in range(0,a+b+c,size)] == p[field]
t = x["clock"]
now = datetime.fromisoformat(t["server_now"]).astimezone(ZoneInfo("Asia/Shanghai"))
assert datetime.fromisoformat(t["parent_occurred_at"]).date() < now.date()
assert now.date().isoformat() == t["expected_first_due_if_opted_in"]
print("3 scopes of progress, 101 row partition, Shanghai date OK")
PY
```

## 暂停范围与恢复

- 06 仅更新自身 Spec 状态说明和本目录。未创建 curriculum_progress/{models,domain,service,router}.py 或 tests/integration/test_textbook_backfill.py。无逻辑替换或删除，不改变 UI04、学习、规划、数据库或共享文档。
- 版本前置为 00 具体修订获批并提供公共 DTO、ER、限制及夹具，03 可靠目录与 04 读写合同可用。之后由 06 运行 `uv run pytest tests/integration/test_textbook_backfill.py -q`，按真实行为 Red → Green → 复验推进。当前该命令、产品静态/全量检查、真实 MySQL、外部服务、迁移回滚、原生及独立 critical_reviewer 均 NOT_RUN，尚无新实现可测。禁止以上述样例、自验或历史证据替代。
- 协调方后续按实际实现同步 FEAT-001 的教材与学习来源、FEAT-014 的有无排期、Behavior Catalog、Architecture 的目录注入及写入权威、API 和 07 UI 现状、交付及恢复文档。当前 FEAT-001 已含 UI04 后端，FEAT-014 保留现行排期规则，尚无可并入的新产品事实。控制范围内未发现基线与当前描述冲突。未部署、上传或发布。
