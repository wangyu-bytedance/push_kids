# EDU-04 本地复现记录 01

归属 [EVD-EDU-04-BASELINE-01](EVD-01.md)。仓库根目录 Bash，独立进程，合成输入，测试 provider。以下为实际执行的命令，按顺序分别运行。SQL 只读写临时测试库。每次仅打印状态、计数、比较和合成动作。探针返回 0 代表完成观察，不能据此宣告验收成功。

## A　描述式分合与公开考点重验

首次省略 PYTHONPATH 时导入 push_kids 失败，退出 1。修正环境后退出 0。题库关闭和开启各做两次独立确认对照。原进度先提交一次真实反馈，比较旧 Review 的 step、due_date、interval_days、review_count、heat_milli、lapse_count 和 state_version。第二段仅调用现有公开定义的纯复核分支。

```bash
PYTHONPATH=apps/api/src uv run --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from tests.integration.test_math_decomposition_identity import app, confirm_math
from tests.unit.test_knowledge_identity import scope
from push_kids.knowledge.catalog_contracts import EvidenceFragment, IdentityTarget
from push_kids.knowledge.catalog_repository import verify_resolution
from push_kids.knowledge.identity import resolve_targets
from push_kids.knowledge.textbook_definitions import merge_textbook_targets
from push_kids.persistence.models import KnowledgeItem, KnowledgeOccurrence, ReviewItem, ReviewFeedback
from push_kids.platform.errors import ConflictError

for bank in (False, True):
    for title in ("数的分与合：7的分解与组成", "数的分与合：6、7分成两部分并合回原数"):
        with TemporaryDirectory() as tmp:
            application = app.__wrapped__(Path(tmp), SimpleNamespace(param=bank))
            headers = {"X-Family-ID": "synthetic-04"}
            with TestClient(application) as client:
                child = client.post("/api/v1/children", headers=headers,
                    json={"name":"示例","grade":"小学二年级","daily_budget_minutes":15})
                child.raise_for_status()
                _, first = confirm_math(client, headers, child.json(), ["6的分与合"], days=3)
                first.raise_for_status()
                rid = first.json()["review_item_ids"][0]
                client.post(f"/api/v1/reviews/{rid}/feedback", headers=headers,
                            json={"action":"complete"}).raise_for_status()
                def snapshot():
                    with application.state.database.session_factory() as db:
                        row = db.get(ReviewItem, rid)
                        return (row.step, row.due_date, row.interval_days, row.review_count,
                                row.heat_milli, row.lapse_count, row.state_version)
                before = snapshot()
                _, second = confirm_math(client, headers, child.json(), [title])
                second.raise_for_status()
                with application.state.database.session_factory() as db:
                    counts = [db.scalar(select(func.count(m.id))) for m in
                              (KnowledgeItem, KnowledgeOccurrence, ReviewItem, ReviewFeedback)]
                print("bank", bank, "descriptive", "两部分" in title, "same_review",
                      second.json()["review_item_ids"] == [rid], "preserved", before == snapshot(), counts)
            application.state.database.engine.dispose()

s = scope("语文")
def observed(action):
    fragment = EvidenceFragment(key=action, source="parent_text", detail=action+"清")
    target = IdentityTarget(kind="hanzi", structured_identity={"character":"清"}, evidence=(fragment,))
    return resolve_targets(s, (target,)).ready[0]
for pair in (("认读","书写"), ("书写","认读")):
    merged = merge_textbook_targets(*(observed(a) for a in pair))
    with Session() as db:
        try:
            verify_resolution(db, s, merged)
            outcome = "accepted"
        except ConflictError:
            outcome = "conflict"
    print("point_order", [p.code for p in merged.points], outcome)
PY
```

输出顺序为知识、发生、复习、反馈。
```text
bank False descriptive False same_review True preserved True [1, 2, 1, 1]
bank False descriptive True same_review False preserved True [2, 2, 2, 1]
bank True descriptive False same_review True preserved True [1, 2, 1, 1]
bank True descriptive True same_review False preserved True [2, 2, 2, 1]
point_order ['recognize', 'write'] accepted
point_order ['write', 'recognize'] conflict
```

## B　同一账号并发首确认与手填对照

临时文件 SQLite，退出 0。前两行是同一待确认槽的两条并发请求（排序后的状态）和一次改内容再用第一把键。不同键竞争的胜者未记录，第三个状态也可能来自陈旧版本。相同键场景直接覆盖冲突。后两行在手填单目标中改变动作顺序。

```bash
PYTHONPATH=apps/api/src uv run --no-sync python - <<'PY'
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from types import SimpleNamespace
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from tests.integration.test_automatic_intake_mysql import app
from tests.integration.test_canonical_knowledge_intake import setup, post, version
from push_kids.knowledge.identity_models import KnowledgeConceptDefinition
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import KnowledgeItem, KnowledgeOccurrence, ReviewItem, ReviewFeedback
from push_kids.knowledge.identity_models import KnowledgeObservedEvidence

for mode in ("same-key","two-keys","forward","reverse"):
    with TemporaryDirectory() as tmp:
        fixture = app.__wrapped__(SimpleNamespace(param="sqlite-file"), Path(tmp), None)
        application = next(fixture)
        headers = {"X-Family-ID":"synthetic-04"}
        with TestClient(application) as client:
            child = client.post("/api/v1/children", headers=headers,
                json={"name":"示例","grade":"小学二年级","daily_budget_minutes":15})
            child.raise_for_status()
            if mode in ("forward","reverse"):
                data = setup(client, application, headers, child.json(), "语文")
                data.update(kind="hanzi", input_text="清认读，清书写" if mode=="forward" else "清书写，清认读")
                codes = [post(client, headers, data, "/manual-learning").status_code]
            else:
                data = setup(client, application, headers, child.json(), "英语")
                data["input_text"] = "bank 河岸"
                view = post(client, headers, data, "/manual-learning").json()
                command = {**version(view), "slot_id":view["resolutions"][0]["slot_id"],
                    "supplement":{"kind":"word","name":"bank","structured_identity":{"lemma":"bank","sense":"河岸"},
                                  "evidence":"bank 河岸","independent_from":"仅指河岸","confirmed":True}}
                path = "/" + view["id"] + "/knowledge-resolutions"
                gate = Barrier(2)
                def save(key):
                    gate.wait(10)
                    return post(client, headers, command, path, key).status_code
                with ThreadPoolExecutor(2) as pool:
                    codes = sorted(pool.map(save, ["confirm-key-1","confirm-key-1" if mode=="same-key" else "confirm-key-2"]))
                changed = {**command, "supplement":{**command["supplement"], "independent_from":"仅为河流的岸"}}
                codes.append(post(client, headers, changed, path, "confirm-key-1").status_code)
            with application.state.database.session_factory() as db:
                print(mode, codes, [db.scalar(select(func.count(m.id))) for m in
                    (KnowledgeConceptDefinition, KnowledgeItem, KnowledgeOccurrence, ReviewItem, ReviewFeedback,
                     LearningCommitReceipt, KnowledgeObservedEvidence)])
        fixture.close()
PY
```

输出顺序为定义、知识、发生、复习、反馈、收据、考点证据。
```text
same-key [200, 200, 409] [1, 1, 1, 1, 0, 1, 1]
two-keys [200, 409, 409] [1, 1, 1, 1, 0, 1, 1]
forward [200] [1, 1, 1, 1, 0, 1, 2]
reverse [200] [1, 1, 1, 1, 0, 1, 2]
```

## C　同字分为两条提案的对照

临时文件 SQLite，退出 0。只在 worker 调用 make_plan 时给定两条合成目标，走真实计划、自动提交、事务、读取和计数。未模拟真实模型出稿频率。

```bash
PYTHONPATH=apps/api/src uv run --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from tests.integration.test_automatic_intake_mysql import app
from tests.integration.test_canonical_knowledge_intake import setup, post, auto, URL
from push_kids.agent_processing.contracts import AnalysisProposal, EvidenceReference, KnowledgeProposal
from push_kids.learning import service
from push_kids.learning.intake_models import LearningCommitReceipt
from push_kids.persistence.models import KnowledgeItem, KnowledgeOccurrence, ReviewItem
from push_kids.knowledge.identity_models import KnowledgeObservedEvidence

original = service.make_plan
for pair in (("清认读","清书写"), ("清书写","清认读")):
    with TemporaryDirectory() as tmp:
        fixture = app.__wrapped__(SimpleNamespace(param="sqlite-file"), Path(tmp), None)
        application = next(fixture)
        headers = {"X-Family-ID":"synthetic-04"}
        with TestClient(application) as client:
            child = client.post("/api/v1/children", headers=headers,
                json={"name":"示例","grade":"小学二年级","daily_budget_minutes":15})
            child.raise_for_status()
            data = auto(setup(client, application, headers, child.json(), "语文"))
            data["input_text"] = "语文，" + "，".join(pair)
            def inject(db, sub, intent, proposal):
                two = AnalysisProposal(summary="汉字练习", subject_name="语文", knowledge_points=[
                    KnowledgeProposal(name="清", subject_name="语文", category="汉字",
                        direct_evidence=[EvidenceReference(source="parent_text",detail=value)])
                    for value in pair])
                return original(db, sub, intent, two)
            sid = post(client, headers, data).json()["id"]
            with patch.object(service, "make_plan", inject):
                assert application.state.worker.process_one()
            view = client.get(URL+"/"+sid, headers=headers).json()
            with application.state.database.session_factory() as db:
                print(pair, view["save_state"], [db.scalar(select(func.count(m.id))) for m in
                    (KnowledgeItem, KnowledgeOccurrence, ReviewItem, LearningCommitReceipt,
                     KnowledgeObservedEvidence)])
        fixture.close()
PY
```

输出顺序为知识、发生、复习、收据、考点证据。
```text
('清认读', '清书写') saved [1, 1, 1, 1, 2]
('清书写', '清认读') save_failed [0, 0, 0, 0, 0]
```

## 并行文档观察

以下 SHA-256 仅记录相应取样时的文档版本。以首次 pytest 前为起点，后两个时间点仅列变化或新增采样。不是当前文档校验清单。04 后续证据登记不改变本次测试对象。无未提交产品文件内容复制。

```text
首次 pytest 前
424298b814625b6df8fa584c5b1d5e7a1f50f939dc3b33ad30aac33db0af8dcc  specs/active/EDU-00-CONTRACTS-AND-DATA.md
15c5011578ac000e574bfae1a0467b43d47a43c03a13d02a6aba78647cc0c7c0  specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
964622a07380274eb0c72aaf3152645debd42d087ad198facc6dd56a03eb64b0  specs/active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md
a9900abc3f1fcd8cb2b7be20b7adf62116f4f4eedc254e0dfaeba8103a967ad0  specs/EDUCATION-MINIPROGRAM-20261212.md
0280c880466f9d162b5eb5c29d4ebc03e82565162a682a2f4e9f555e0a923586  specs/education/EDU-CONTRACTS-01.md
aa8e73b9f1c41df277d802aa2745224287529608c301eccdfa02cb6df782e560  specs/education/EDU-SESSION-EXECUTION-20261212.md
6f9278ce963f445e8f870eeef04baf2d44ad3dd0abacdd6812fe3a04fa1e9963  specs/education/EDU-CORE-SKILL-TEST-PLAN-01.md
第二组 pytest 前
0744a0cc262b07d85376fb0c783b41eb89ddb5490a6b67a1eb383387cc049e14  specs/active/EDU-00-CONTRACTS-AND-DATA.md
6b58bb4abfc007195a13a2b3754ae043b52f1520e522d17cfdb6657837076f92  specs/active/EDU-04-AGGREGATION-AND-CONFIRMATION.md
049433a5593b265aec9ddf794e8e14ed623e3a4c7272a41fae36545b12718e26  specs/active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md
e3c18b5ad9e1951f04866289ec30daf92e0fdc6543d685ec47a56addf30dab24  specs/EDUCATION-MINIPROGRAM-20261212.md
b9aab71760b8538ecfe5eb5cf91010e724a7ca9234fd1b4d34bf055434933a07  specs/education/EDU-CORE-SKILL-TEST-PLAN-01.md
21a8c661588f0340412086325d0fecb8f0c33b045c650b93b76c7d0086949fbe  specs/education/EDU-SESSION-REGISTRY-01.json
探针 B 后
18a9dca100ebcb6af9d016fbe540d23b8ddf1bbc4536f235d7483d681e040fb3  specs/active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md
ec3ffa728e1e2bd10dc6242788736ebecf6b6b3166a7fe0f612ed953cd9aa5a5  specs/EDUCATION-MINIPROGRAM-20261212.md
```
