# EDU-02 长诗完整读取 · 增量 03

- Evidence ID: EVD-02-REASSEMBLY-03
- spec_revision: EDU-02-SPEC-02，TP-03、05、06。2026-12-12 23:13–23:16，R2。00 §4 和 §7 的完整拼接条款及 10 确认的内部读落点。环境同[本地实施](EVD-02-IMPLEMENTATION-02.md)。
- subject_revision: 25412ff2605562e52ea65b0aff6e299669c12f8b 加[本域增量快照](IMPLEMENTATION-03.sha256)。[02 原清单](IMPLEMENTATION-02.sha256)保留原件，四个旧文件字节位于 reviewed-02，已核对原 SHA。其[地址映射](REVIEW-02-ARCHIVE.sha256)复核 46/47，剩余为并行改动的 04 education_service.py，未擅自修改或覆盖。
- result: passed，仅对以下本地切片。尚未完成独立复评、03/04 消费整链、真实材料核验与发布。保持 active。未改公共 DTO、数据库或外部接口。

## Baseline 与方法

旧服务只提供按片读取，现场用隔离 SQLite 生成 80 行，每行 300 字，写读两片分别 48476、27717 字节。下面命令退出 0，人工组合可验证整篇相同、摘要相同、孩子隔离及越界拒绝。复用现有行为且缺内部统一入口，记录 Baseline，未用缺符号作为 Red。

```bash
PYTHONPATH=apps/api/src env -u PUSH_KIDS_TEST_MYSQL_URL uv run --no-sync python -B - <<'PY'
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from runpy import run_path
from sqlalchemy.orm import Session
from push_kids.knowledge.content_templates import content_parts, validate_content, semantic_key
from push_kids.platform.errors import NotFoundError
case=run_path("tests/integration/test_ordered_knowledge_collections.py")
unit=run_path("tests/unit/test_knowledge_content_templates.py")
lists=case["lists"]
with TemporaryDirectory() as tmp:
    fixture=case["engine"].__wrapped__(Path(tmp))
    try:
        engine=next(fixture)
        with Session(engine) as db:
            lines=[dict(line_no=i,text="春"*299+chr(0x4E00+i),source_ids=["s"]) for i in range(1,81)]
            poem=validate_content(unit["poem"](lines=lines))
            key=lists.store_content(db,case["SCOPE"],poem,source_ids=["s"])
            db.commit()
        with Session(engine) as db:
            first=lists.read_content_part(db,"f","a",key)
            assert 1<first.part_count<=80
            views=[first]+[lists.read_content_part(db,"f","a",key,part=i)
                           for i in range(2,first.part_count+1)]
            encoded=[p.model_dump_json() for p in views]
            digest=sha256(json.dumps(encoded,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
            assert digest==db.get(case["ContentRevision"],key).digest
            complete=validate_content(first.content.model_dump() |
                {"lines":[line.model_dump() for p in views for line in p.content.lines]})
            assert complete==poem and semantic_key("语文",complete)==semantic_key("语文",poem)
            assert tuple(views)==content_parts(complete,content_id=key,revision=1,source_ids=["s"])
            for child,i in (("b",1),("a",first.part_count+1)):
                try: lists.read_content_part(db,"f",child,key,part=i)
                except NotFoundError: pass
                else: raise AssertionError
            print("pages",len(views),"bytes",[len(s.encode()) for s in encoded],
                  "lines",len(complete.lines),"digest/equality/scope verified")
    finally:
        fixture.close()
PY
```

## 变更及复验

`knowledge.content_templates.reassemble_content(parts)` 在片数、顺序、元信息、考点、作品与行连续性校验后返回原模板，拒绝只读及无效分片。`knowledge.ordered_collections.read_complete_content(db, family_id, child_id, content_id)` 返回 (原首片, 完整模板)，按 S 和 ID 查询至多 80 片再探尾 1 片并复核存储摘要。仅内部使用，禁止把首片当完整正文或生成超大 ContentView。调用方仍须核实际目标全篇来源。未更改历史单片 GET。

```bash
env -u PUSH_KIDS_TEST_MYSQL_URL uv run --no-sync pytest --noconftest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py -k 'complete_template or complete_poem'
unset PUSH_KIDS_TEST_MYSQL_URL
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py; echo "combined $?"
uv run --no-sync ruff check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "ruff $?"
uv run --no-sync ruff format --check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "format $?"
uv run --no-sync mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{content_templates,content_models,ordered_collections,review_material_contracts}.py apps/api/src/push_kids/knowledge/education_router.py; echo "type $?"
uv run --no-sync python tools/check_architecture.py; echo "arch $?"
git diff --check -- apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py; echo "diff $?"
uv run --no-sync pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py -k 'word or point or order'; echo "impact $?"
```

聚焦 2 passed / 52 deselected。早期 mypy 缺 lines 类型退出 1，增加 PoemLine 注解后通过。最终合跑 54 passed（42 单元、12 SQLite 含受控路由），03 局部 16 passed / 47 deselected，Ruff 和 format 7 文件、mypy 5 文件、架构 297 模块、git diff --check 均退出 0。[同一隔离 MySQL 命令](MYSQL-REPLAY-02.md) 12 passed / 1 warning，5.7.44，9.01s，退出 0，临时实例已移除。应用测试的 Starlette TestClient 弃用提示保留。相邻全组未重新跑，引用历史证据不充当本版验证。

04 需用完整模板参与 _load_members，03 解析和确认在绑定输入及原题证据后再使用。旧 review_worksheets.bank.snapshot 与 BankWorksheetPick 仅有日计划和题目键，无字词表请求及实际片段键，10 确认未接持久取材，不修改题单。Feature/Behavior/Architecture 仍按主会话分工合并，整链不可写为已验。
