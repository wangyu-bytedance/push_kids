# 已确认与未决聚合共用同一个内容 ID

2026-12-13 00:57。[C 版](PRE-CONTENT-READ-C-09.sha256)包含 04 的 education_service.py 56300f9c，16/16 前后相同。按 04 的 test_viewer_cannot_reopen_a_parent_edit_through_aggregate_reads 现有测试夹具另核内容分片。独立内存 SQLite 同一正式边和未决边共享内容。编辑者能看到两个聚合，降权后仅显示已接受的聚合。该已确认的精确内容 ID 仍应允许读取，不能因存在另一条未决边一律禁止。

```bash
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B - <<'PY'
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from tests.conftest import app, child, family_headers
from tests.integration.test_education_confirmation import _published,_draft_change,_confirm_body
from push_kids.knowledge.ordered_collections import read_content_part
from push_kids.bootstrap.education import EducationAccess
from push_kids.learning.education_service import aggregate_view,save_draft,confirm_learning
from push_kids.persistence.models import Family,FamilyMember,WeChatActorBinding,LearningRecord
from sqlalchemy import func,select
with TemporaryDirectory(prefix="edu02-viewer-") as tmp:
    api=app.__wrapped__(Path(tmp))
    api.state.education_access=EducationAccess(readable=True,allow_confirmation=True)
    make=api.state.database.session_factory
    with TestClient(api) as client:
        kid=child.__wrapped__(client,family_headers.__wrapped__())
        with make() as db:
            ops,actor,original=_published(db,kid,pair=True)
            if not db.get(Family,actor.family_id):
                db.add(Family(id=actor.family_id,display_name="合成家庭"))
                db.flush()
            db.add(WeChatActorBinding(id="edu02-binding",app_id="local-debug",
                subject_hmac=hashlib.sha256(b"local:v1:edu02-reader").hexdigest(),
                family_id=actor.family_id))
            db.flush()
            db.add(FamilyMember(id="edu02-reader",family_id=actor.family_id,role="editor",
                actor_binding_id="edu02-binding",active_actor_binding_id="edu02-binding",
                relationship_label="家长"))
            db.commit()
        headers={"X-Client-Capabilities":"education-2","X-Debug-Actor":"edu02-reader"}
        base="/api/v1/children/"+actor.child_id+"/education"
        def role(who):
            with make() as db:
                db.get(FamilyMember,"edu02-reader").role=who
                db.commit()
        def edit(detail,label,key):
            with make() as db:
                view=read_content_part(db,actor.family_id,actor.child_id,detail.content_id)
                change=_draft_change(detail,action="edit",name=detail.name,
                    goal=detail.goal,boundary=detail.boundary,subject_id=detail.subject_id,
                    content=view.content.model_copy(update={"representation":label}),
                    focus=view.observed_points)
                save_draft(db,ops,actor,"batch",original.aggregate_id,key,change)
                return aggregate_view(db,actor,"batch",1,original.aggregate_id)
        def get(key,detail,expected,marker=None):
            r=client.get(base+"/content/"+detail.content_id,params={"part":1},headers=headers)
            got=bool(marker and marker in r.text)
            print(key,r.status_code,"matched" if got else "no-marker")
            if expected=="deny":
                return r.status_code in (403,404) and not got
            return r.status_code==200 and (not marker or got)
        with make() as db:
            change=_draft_change(original,action="split",target_ids=["t"])
            save_draft(db,ops,actor,"batch",original.aggregate_id,"split-02-both",change)
            selected=aggregate_view(db,actor,"batch",1,original.aggregate_id)
            assert selected.content_id==original.content_id
            confirm_learning(db,ops,actor,"batch","confirmed-02-both",_confirm_body(selected))
        path=base+"/batches/batch/aggregates"
        def details():
            page=client.get(path,params={"revision":1},headers=headers).json()["data"]
            return [client.get(path+"/"+i["aggregate_id"],params={"revision":1},headers=headers).json()["data"] for i in page["items"]]
        rows=details()
        assert len(rows)==2 and {r["content_id"] for r in rows}=={original.content_id}
        assert sum(r["state"]=="accepted" for r in rows)==1
        print("editor sees both aggregates sharing one content")
        role("viewer")
        rows=details()
        assert len(rows)==1 and rows[0]["state"]=="accepted"
        assert get("viewer-shared-confirmed",original,"allow")
        print("viewer sees only accepted aggregate and shared confirmed content")
PY
```

退出 0，应用 TestClient 既有弃用提示。无网络或生产数据。输出如下。

```text
editor sees both aggregates sharing one content
viewer-shared-confirmed 200 no-marker
viewer sees only accepted aggregate and shared confirmed content
```

在该同版上再执行[未确认副本直接读取](CONTENT-READ-RED-09.md)的完整命令，退出 1。四次未授权场景仍然返回 200 与对应正文，protected 0 of 4。04 入口的权限修正不覆盖直接内容分片。该对照要求逐内容 ID 核实可读的真实关系，不能将“同聚合下其他内容已确认”或“只要有未决编辑就隐藏整个内容”作为授权规则。
