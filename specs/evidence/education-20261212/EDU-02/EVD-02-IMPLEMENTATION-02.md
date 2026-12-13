---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: active
owner: EDU-02
---

# EDU-02 本地实现与交接

- Evidence ID: EVD-02-IMPLEMENTATION-02
- Requirement / acceptance: [EDU-02](../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md) §9、02-TP-01..07，R2。
- spec_revision: EDU-02-SPEC-02。绑定 00 的 EDU-CONTRACTS-02 / ADR-EDU-00-02，03 增量不改变本切片模板和三条 GET。按[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)已获准补入 knowledge/education_router.py，10 负责装配。
- subject_revision: codex/feat-001-kebiao-mcp，base `25412ff2605562e52ea65b0aff6e299669c12f8b`，以[逐路径 SHA-256](IMPLEMENTATION-02.sha256)为准。共享工作区，本切片仅 review_material_contracts.py 是修改的已跟踪文件，新增四个生产文件、两份测试、具名 Spec 与本目录证据。未操作 Git index。
- result: passed 仅覆盖下表列明的本地合成与定向检查。实材验收、独立 Review、全局集成及云交付均未完成。
- 环境为 2026-12-12 上海时间，首轮证据约 22:20 固定，第二轮首次整合约 22:57，清理兼容复验约 23:11 启动。uv 0.9.18，Python 3.12.11，pytest 8.4.2，SQLite 3.50.4，MySQL 5.7.44，Pydantic 2.13.5，SQLAlchemy 2.0.52。未访问真实儿童材料或调用外部模型。模型档位沿用委派记录 gpt-6.3-astra/high，速度和 token 明细未提供，未另派代理，收益 NOT_MEASURED。

## 行为、边界与证据

| TP | 本地结果及限制 |
|---|---|
| 01 | 合成通过。单字不随观察动作换键，清、晴、情独立，不补造笔顺。 |
| 02 | 合成通过。义项、词元、专名、NFC、中文句式、英语能力与请求分开，显式保留空格、标点和逐字分段。 |
| 03 | 合成通过。题名、作者、篇次、文本版决定身份，观察片段不参与。最长合成诗 80 行 × 300 字按完整行拆片，每片含观察和元数据 ≤48 KiB，来源和顺序不丢。重组后才能对完整正文执行校验。 |
| 04 | 合成通过。鸡兔、相遇、追及、数线段、数三角形、有据 general，角色、关系、必要条件和动作反例，缺图或未知边不作确定比较。规则只校验显式信息，不证明自然语言事实或图边正确，仍需题源与独立内容核验。 |
| 05 | SQLite / MySQL 的隔离表及独立路由验证见下。覆盖真实事务回滚、并发首次出现、复现和撤销恢复、v1/v2 已核定义、跨孩子/版本、归档只读、重复与过期游标、抽样尾段和复用。页长 20/50、51 项续页及每页 ≤8 条 SQL，1/100/10000 含撤销历史的成员查询用实际 SQL 做 EXPLAIN。未把该结果外推为整库迁移、长时间并发或端到端性能。 |
| 06 | 只读兼容投影、未知版本丢弃不可信摘要、可执行标记和链接、变更后的嵌套列表、错误来源、最大 12 个旧考点及无法无损显示时拒绝均合成通过。旧复习材料与工作表回归另列。独立 FastAPI 应用只替换 DB 和身份依赖，实际查询真实隔离表，检查只读、越权、开关、角色游标、严格参数、no-store 和 64 KiB。未验证生产注册、真实微信身份或全局异常处理。 |
| 07 | not_run。见[标注校验建议](GOLD-VALIDATION-02.md)、[52 条合成对照](SYNTHETIC-PAIRS-01.tsv)及[首轮覆盖缺口](ANNOTATION-GUIDE-01.md)。K、P、H 和 B-06 仍待 10 组织受控人工金标、独立复核、文档族划分、真实/固定两层和两版各三次。示例对不作为人审金标、盲测或 32 份独立合成材料。 |

## 首败、重试与版本

[首轮 Baseline](EVD-02-BASELINE-01.md)仅说明当时版本，旧 Spec 已按原 SHA 恢复为[只读存档](EDU-02-SPEC-02-before-contract.txt)。早期两组既有行为结果有重叠，此次未重跑或相加。命令均在仓库根目录执行，下面缩写 U、I、U0、F、T 对应顺序如下。

```bash
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/integration/test_ordered_knowledge_collections.py
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/integration/test_ordered_knowledge_collections.py -k filter_rechecks
uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/integration/test_ordered_knowledge_collections.py -k education_gets
```

1. U 真实 Red，退出 1，15 failed。公开类型可解析，缺少安全检查、等价键和分段约束。测试 `b54a335741a0d8ee2526f81c9812ce043eed81459efcee1a472ebe57f2451fa8`，模板 `c5524402f8fc11162c643ca2929debe75dfa7c3dec1f7da2f5a32b98bbc7a415`，00 内容 DTO `f9c4a07ef01c735584987eee701100b1539745505e753a863b749f6c85733208`。实现后模板 `d41fb76628ef89c6b08b4f72c9187623490e5a9d9a1244280ee3b09e5804ae25`，U 退出 0，15 passed。00 后续补了共同约束，02 删除重复校验。
2. 新增长诗和未知版本用例。漏导入 General 导致收集退出 2，输出管道截断退出 141，均不计 Red。正常重跑 U 退出 1，2 failed / 16 passed，分别是长诗超限和未知版本未安全降级。测试 `b8f8dc9dd722dac1bb21bd80b0b9eb49847e437dcbb8ba847b978ad795a0d047`，模板 `62d96a15752c81e11af5b8e697b6b9de6d39be29feabf73129c387e8925a461b`。补分片、回退及适配后 U 退出 0，19 passed。
3. I 首次追加和并发都没有成员，退出 1，2 failed。测试 `6303d016b01cbe64127ef957deae1cccb7e3e29901d5f3a6aa531a5b71b7ba9b`，服务 `c6751f6082e9ac26d9455103f75491d6d34284cb68cc5016946b1c6121bbec9a`。实现并补已核映射夹具后 2 passed。中途补分页时 flush 放置错误，F821 及 5 failed，修复后 SQLite、MySQL 各 5 passed。ORM 试导入缺 PYTHONPATH 失败，显式设置 PYTHONPATH=apps/api/src 后成功，五张表。mypy 对 Column 可空类型等先后报告 12、34、2 个问题，改用带 Mapped 的 mixin 和显式可空处理后清零，Ruff 的导入、格式、E501、SIM102 一并修复。接入 04 的 reviewed_identities 并校正 v1 映射夹具后合跑 24 passed。
4. I 增加大表 EXPLAIN 时 SQLite 先 6 passed / 1 failed。实际宽连接选首序唯一索引，改布尔谓词后 `-k page_query` 仍 1 failed。MySQL 初次 6 passed / 1 failed，捕获条件漏掉 INNER JOIN，修正后发现真实索引为 ix_edu_list_occurrences_member。改成先按可见前缀取有界成员 ID，再批量取详情，MySQL 指定分页及成员出现索引。SQLite 聚焦 1 passed / 6 deselected。加 v2 词条后 MySQL 8 passed。两处索引名属于迁移依赖，见下。
5. 相邻回归首轮退出 1，158 passed / 1 failed，00 并行测试中 scope 未定义。随后相邻及 02 合跑各退出 4，其他会话 material_analysis/service.py 缺 BatchSnapshot 导入，均不计 Red。隔离 `--noconftest` 的 02 合跑 27 passed。对应 owner 更新后普通合跑 27 passed，相邻 185 passed。未改其文件。
6. U0 退出 1，19 passed / 3 failed，实测嵌套列表变更绕过校验、summary_only 自带摘要被信任、远程链接考点写读不一致。模板 `c51e4fd2c53d6c187a0818c3609c150e2652a3a6f30a03132be03c72ceabfbca`，测试与最终清单相同。重校验嵌套数据、只读独立摘要、写读同样过滤后 U0 22 passed，普通合跑 30 passed，MySQL 8 passed，相邻 185 passed。
7. 已批 GET 的原应用基线见下一段，三项 404。F 退出 1，1 failed / 8 deselected，大小写错误的科目筛选未按资源拒绝。测试 `a1687f11c5846e338f5d14a243566a8504e2d873743cac2bf21651a104debbcc`，服务 `149c981f9eb83c9771143acc3715381a7ff4bd19cf82edc0afa9648b0234ff46`。补精确主体复核和归档守卫，同一 F 1 passed。新增 GET 适配后 T 1 passed / 9 deselected。游标异常与内容版本冲突分离后跑最终轮。

### 原应用接线前基线

退出 0，三个 GET 均返回 404，仅说明此前未从应用访问到对应资源。独立路由测试自行挂载并读取已存在的合成条目。

```bash
PYTHONPATH=apps/api/src uv run --no-sync python -B - <<'PY'
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from push_kids.bootstrap.app import create_app
from push_kids.platform.config import Settings
with TemporaryDirectory() as tmp:
    config = Settings(PUSH_KIDS_ENV="test",PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",PUSH_KIDS_MEDIA_ROOT=tmp,PUSH_KIDS_AI_PROVIDER="test",PUSH_KIDS_RUN_WORKER=False,PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False)
    with TestClient(create_app(config)) as client:
        for path in ("content/c","lists","lists/l/entries"):
            result = client.get("/api/v1/children/synthetic/education/"+path, headers={"X-Family-ID":"synthetic","X-Client-Capabilities":"education-2"})
            print(path, result.status_code)
PY
```

## 首次整合复验

```bash
shasum -a 256 --check specs/evidence/education-20261212/EDU-00/FROZEN-02.sha256
shasum -a 256 --check specs/evidence/education-20261212/EDU-00/FROZEN-03.sha256
unset PUSH_KIDS_TEST_MYSQL_URL
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py; echo "combined $?"
uv run --no-sync ruff check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "ruff $?"
uv run --no-sync ruff format --check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "format $?"
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{content_templates,content_models,ordered_collections,review_material_contracts}.py apps/api/src/push_kids/knowledge/education_router.py; echo "type $?"
uv run --no-sync python tools/check_architecture.py; echo "arch $?"
git diff --check -- apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "diff $?"
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_contracts.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_review_materials.py tests/integration/test_review_worksheets.py; echo "adjacent $?"
```

- 冻结 02、03 清单复验分别 6/6、7/7，退出 0。合跑 32 passed（22 单测、10 SQLite 和受控 GET），退出 0。Ruff、format、mypy、架构与 git diff --check 逐项退出 0。7 文件 lint/格式、5 个生产文件类型检查，架构输出 ARCHITECTURE_VALID policies=5 modules=287。成组应用测试伴 Starlette TestClient 的 httpx 弃用警告。
- [隔离 MySQL 命令](MYSQL-REPLAY-02.md)退出 0，5.7.44 运行同一集成文件 10 passed / 1 warning，24.91s。临时容器已移除。和上面 SQLite 有重叠。
- 同一版本相邻回归退出 1，184 passed / 1 error。test_parent_added_math_titles_without_evidence_retain_each_confirmed_number 在 conftest 的 POST children 初始化时出现 SQLite OperationalError。单测重放退出 0，1 passed。原相邻命令再次退出 1，184 passed / 1 failed，test_analysis_exposes_bound_review_material 在旧 POST submissions 期望 202 得 404。两处均发生在读取本次材料前，未将失败归因于特定并行会话。以下按顺序为两次单例命令和进一步隔离命令。

```bash
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/integration/test_review_materials.py::test_parent_added_math_titles_without_evidence_retain_each_confirmed_number
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/integration/test_review_materials.py::test_analysis_exposes_bound_review_material
PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_contracts.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_review_materials.py tests/integration/test_review_worksheets.py
```

第二个单例退出 0，1 passed。关闭通知调度后相邻四文件退出 0，185 passed / 1 warning。记录复跑环境，不认定通知调度就是根因，未修改既有用例、启动器或通知代码。建议 10 在整体验收中关注共享内存 SQLite 的间歇错误。

## 独立评审反馈后的修复与复验

上述 32 项指[修复前版本](PRE-REVIEW-FIX-02.sha256)。下列为主会话转交的同合同缺陷，未更改阈值和 DTO，本轮只修改本域模板和单测。独立复评由主会话安排。

1. [EDU03-R1-02 / 03](../REVIEW-EDU-03-IMPLEMENTATION-R1.md) 复核了旧 `knowledge.identity.is_grammar_task` 和新版解析、确认及载入的比较点。U0 加 `-k word_key_cannot` 退出 1，5 failed / 22 deselected（模板 88f762f5…，测试 `1d85099f29ea35c30ecac875f869ae1843943f2193f261dd6f115dfb50e0e65a`）。已改为 Word 目标先核对象并复用语法保护，公开 `word_target_supported(content: Word, target: TargetProposal, quotes: Sequence[str]) -> bool` 仅从调用方提供的已核真实引文检查同一目标、词元、义项、动作和条件。同一句无义项、借另一题的义项、改复数、造句不可通过。目标或正文不满足确定性支持时保留待核。纯比较不执行题源归属查询。补充“朗读例句”后同筛选退出 1，1 failed / 5 passed / 35 deselected，修复后 `-k 'word or point'` 10 passed / 31 deselected。
2. `same_observed_points(left: Sequence[Point], right: Sequence[Point]) -> bool` 以登记侧 (code, support_group) 逐对核 name、rule 和 source_ids 实际集合，不重排入参或更改原登记序。仅数组反序允许，重复组、缺边、重复来源、交换来源、改名称或规则均拒绝。03 解析、确认及 04 读取已在本地调用。中间版本模板 `9c3f5b997f34b5508f9126c4ac3f15b0c6a39df5e1583ff8d276325156778f1e`，测试 `1b2761e912116176934d881f1c118a3f880418f9da4d22483ed47af299e22303`，U0 29 passed，03 的 word / point / order 定向测试 16 passed / 45 deselected。Ruff 初检 E501 / import 排序已修。
3. [EDU00-I01 / I04](../REVIEW-EDU-00-IMPLEMENTATION-R1.md) 对同一数学内容走 DTO、模板和重组读。U0 加 `-k 'inequalities or unsafe_text'` 退出 1，6 failed / 4 passed / 29 deselected（测试 `31e00870ab37b9cef0c12c100313ffd474b2caa7d835a24c25ec00e1b9d7e45b`，模板 9c3f5b99…，DTO 03792449…）。加强为标量和数组内嵌 C1、保留 LF。00 提供公共校验后 02 尚有旧正则，仍 3 failed / 8 passed / 30 deselected。02 移除重复正则并调用 `knowledge.content_contracts.validate_plain_text` 后，U0 41 passed。保留 `a<b，c>d`、`a<b>c`、`a < b，c > d`，拒绝实际标签、远程资源和控制符。点的写入反例改为已构造 DTO 的不安全副本，确保实际进入内容重组。

最终版本执行下列命令，MySQL 使用上述同一隔离脚本。

```bash
unset PUSH_KIDS_TEST_MYSQL_URL
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py; echo "combined $?"
uv run --no-sync ruff check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "ruff $?"
uv run --no-sync ruff format --check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "format $?"
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{content_templates,content_models,ordered_collections,review_material_contracts}.py apps/api/src/push_kids/knowledge/education_router.py; echo "type $?"
uv run --no-sync python tools/check_architecture.py; echo "arch $?"
git diff --check -- apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "diff $?"
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -k 'word or point or order'; echo "impact $?"
PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_contracts.py tests/contract/test_education_curriculum_resolution.py tests/integration/test_review_materials.py tests/integration/test_review_worksheets.py; echo "adjacent $?"
```

- [增加清理兼容之前的快照](PRE-PURGE-02.sha256)，02 合跑 51 passed，MySQL 10 passed，03 词义和考点筛选 16 passed / 45 deselected，相邻四文件在调度关闭下 252 passed / 1 warning。各项退出 0。架构检查 modules=296。运行中测试文件 test_education_contracts.py 和 04 的 education_service.py 有其他会话更新，该轮结果不绑定二者后续版本。

## 原有删除事务兼容

按执行记录“原有档案和家庭清理的兼容落点”只在 `knowledge.ordered_collections` 增加 `purge_education(db, family_id, child_id)`。适用冻结范围由 10 的原 worker 验权，整户时明确传 None。空字符串拒绝，0035 不装配，Session 显式标记旧 schema 时跳过。通过 S 索引限定并对 MySQL 增加 BINARY 精确条件，依次移除 ListOccurrence、ListMember、KnowledgeList、ContentPart、ContentRevision。不清理旧发生、身份或全局映射，不提交，不调用外部服务。授权、锁、请求生命周期和其他领域顺序由 10 负责，不能从本测试推断全局删除已验证。兼容基线用临时目录和合成记录验证引用仍存在时删旧发生会被 FK 阻止，退出 0，回滚后仍有 1 行。

```bash
PYTHONPATH=apps/api/src env -u PUSH_KIDS_TEST_MYSQL_URL uv run --no-sync python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from runpy import run_path
from sqlalchemy import delete
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
case=run_path("tests/integration/test_ordered_knowledge_collections.py")
with TemporaryDirectory() as tmp:
    isolated=case["engine"].__wrapped__(Path(tmp))
    try:
        with Session(next(isolated)) as db:
            first=case["add"](db,1)
            case["lists"].append_occurrence(db,case["SCOPE"],**first)
            db.commit()
            event=case["KnowledgeOccurrence"]
            try:
                db.execute(delete(event).where(event.family_id=="f",event.id=="o1"))
            except IntegrityError:
                db.rollback()
                print("existing occurrence protected by FK",case["count"](db,event))
            else:
                raise AssertionError("missing FK protection")
    finally:
        isolated.close()
PY
```

新增隔离用例覆盖两组引用同一内容、另一孩子和另一家庭、大小写/尾部空格、缺范围、旧 schema 标志、回滚、幂等重放、整户与单孩子，核对旧发生、知识和映射计数不变。验证命令与上一段相同。

- 最终 02 运行 52 passed / 1 warning（41 单测、11 SQLite 与受控 GET），退出 0。MySQL 5.7.44 运行同一文件 11 passed / 1 warning，11.69s，退出 0，临时实例已移除。Ruff 检查及格式 7 文件、mypy 5 文件、架构 policies=5 modules=297、git diff --check 均退出 0。相邻四文件测试在调度关闭下 252 passed / 1 warning，33.25s，退出 0。后续据新提交复验时须检查共同依赖是否漂移。
- 03 的 word / point / order 筛选先 16 passed / 47 deselected，测试文件并行更新后复跑退出 1，15 passed / 1 failed / 47 deselected，test_member_pages_and_grouped_points_are_bounded_and_stable 的 EXPLAIN 执行错误，文件 SHA-256 `579d2cf7dd698130a73f6277fcc286840c2e56307a0c2c78c881b7dfd6603412`。该文件更新至 `0799e5a5528b862e3a39b0155aa063f98877166029b97b4b1081b15ecc70e9c3` 后同筛选两次 16 passed / 47 deselected，最后一次直接运行退出 0。03 的测试和查询由 03 自有，02 未修改。

## 责任、接线与门禁

- 02 的 `knowledge.content_templates` 只依赖 00 的知识 DTO 和本地确定性规则，`semantic_key` 产生比较摘要，不写定义，04 独占 `education_signature`、`education_identity_key` 和 `reviewed_identities`。`content_parts` 只消费调用方已核的来源菜单。来源的批、题、子问、字段、版本和当前权限由题源及用例 owner 先核。模板不能从来源键推导其真实性。非诗超容量拒绝，调用方需按合同处理 needs_split。
- 02 的 `knowledge.content_models` 含 `edu_contents`、`edu_content_parts`、`edu_lists`、`edu_list_members`、`edu_list_occurrences`，全部使用 Base、new_id、UTCDateTime，S 为 family_id + child_id。每表有 S+id 唯一和孩子 FK，其他旧表单列 FK 指向 subjects、knowledge_items、knowledge_occurrences。新表 S 复合 FK 为内容分片到内容、成员到列表、出现关联到成员和内容。只有内容分片 CASCADE，其余 RESTRICT。10 的统一注册源码已有 content_models 导入。请确认迁移保留 `ix_edu_list_members_page`、`uq_edu_list_occurrences_event` 原名，MySQL 服务查询显式引用。真实历史删除、撤销、孩子/家庭清理必须按依赖先处理关联并验证回退，未完成前不启用新写。
- `knowledge.ordered_collections` 拥有 store_content、read_content_part、append_occurrence、remove_occurrence、list_summaries、list_entries、sample_entries。只 flush，事务与重放收据归调用用例。04 在确认及撤销前复核家庭授权、子项归属、教材范围、事件状态和版本，按稳定提交顺序同步追加或解除出现关联。02 复核孩子/科目、正式 occurrence 与已核定义映射。当前服务级拒绝不替代全局身份校验。03/04 的部分读取代码仍要求 part_count=1，长诗需要消费方有界重组及重验，不能拿首片代整篇。
- `knowledge.education_router.build_router(*, enabled=...)` 仅注册相对 `/children/{child_id}/education` 的三条 GET，依赖 get_db 和 request_context。10 挂 /api/v1、能力开关和全局匿名错误封套，核对请求验证错误不回显原输入。未主动改应用入口或并行 UI。旧复习只读投影 `legacy_review_points` 需要实际材料调用方；抽样只支持同组随机锚点、有界后继与可信 previous 的复查。项目未提供能保存“本次取材请求 → 实际选项”的既有命令，10 已要求不新增表。最小缺口是指定持久请求的 owner、稳定键、范围及重放存储，现无跨请求持久复用。
- 已检查 FEAT-001、014、017，BHV-003/004/005/014/022/032/047，Architecture、UI 与发布边界。旧接口可读、题单和排期、错题判定、家长确认、归档只读语义保持。协调方合并时应将 FEAT-001 与 Architecture 中“受控旧类型”的适用范围限定为旧路径，补充 edu.2 六模板、定义映射与分组顺序的本地实现及启用条件。FEAT-014 / BHV-047 不能写成已经接入连续取材，FEAT-017 不扩大判题或回写权限。公用 API/Behavior/Feature/Architecture 正文由协调方统一合并，本轮只改自身 Spec 和证据。未发现本切片需更改 UI 或发布事实。无新增云部署。
- 全局迁移、生产/历史库、真实撤销与清理闭环、全仓回归、模型/MCP、实际儿童记录、真机和发布均 not_run。独立 R2 Review 由主会话用任务快照另派，当前自验不替代。Spec 保持 APPROVED 和 active。费用、部署、上传或生产迁库均未执行。
