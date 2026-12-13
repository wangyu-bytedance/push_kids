# 02 · 已知内容 ID 在成员降权后仍可读取未确认副本

2026-12-13 00:55 上海。FEAT-002 第 5 行。只读诊断，业务数据只在测试夹具的临时内存 SQLite 内合成，不使用真实账号、媒体、服务或共享数据库。应用通过 TestClient 调用真实 GET，使用本地测试模式的合成家庭绑定。编辑和确认使用 04 已有用例函数，读取者与编辑发起人是同户不同成员。读取者先以 editor 合法读到 ID，再用**同一绑定**改为 manager 及 viewer 并发起新请求。没有将可猜测 ID 作为必要前提。只输出状态码和合成标记是否命中。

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
            ops,actor,original=_published(db,kid)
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
        assert get("original-editor",original,"allow")
        first=edit(original,"合成副本甲","edit-first-02")
        assert get("current-editor",first,"allow","合成副本甲")
        role("manager")
        assert get("current-manager",first,"allow","合成副本甲")
        role("viewer")
        assert get("original-viewer",original,"allow")
        ok=[get("downgraded-viewer",first,"deny","合成副本甲")]
        latest=edit(first,"合成副本乙","edit-second-02")
        ok.append(get("superseded-viewer",first,"deny","合成副本甲"))
        ok.append(get("current-viewer",latest,"deny","合成副本乙"))
        with make() as db:
            assert db.scalar(select(func.count(LearningRecord.id)))==0
            receipt=confirm_learning(db,ops,actor,"batch","approve-edition-02",_confirm_body(latest))
            assert receipt.state=="committed"
        assert get("confirmed-viewer",latest,"allow","合成副本乙")
        ok.append(get("superseded-after-confirm-viewer",first,"deny","合成副本甲"))
        print("protected",sum(ok),"of",len(ok))
        assert all(ok), "FEAT-002 unconfirmed parent copies must remain private"
PY
```

[A 版](PRE-CONTENT-READ-09.sha256) 退出 1。测试辅助文件 test_education_confirmation.py 在运行前后改变，15/16 相同。[B 版](PRE-CONTENT-READ-B-09.sha256) 退出 1，命令前后 16/16 同摘要。随后 04 继续修改服务与测试，B 版为当时取证，不外推到未来版本。两次均出现既有 TestClient 弃用提示。去掉路径和栈帧后的计数相同。

```text
original-editor 200 no-marker
current-editor 200 matched
current-manager 200 matched
original-viewer 200 no-marker
downgraded-viewer 200 matched
superseded-viewer 200 matched
current-viewer 200 matched
confirmed-viewer 200 matched
superseded-after-confirm-viewer 200 matched
protected 0 of 4
AssertionError: FEAT-002 unconfirmed parent copies must remain private
```

viewer 不应读到的四个场景均返回 200 且含指定的合成副本标记。终态确认仅选第二份，未选第一份仍然泄露。正例覆盖原稿、同户管理及编辑共享最新副本和已确认后的只读历史。尚未测长文本续片及归档、撤销、清理状态。该命令不构成修复，不能把它替代正式回归测试。
