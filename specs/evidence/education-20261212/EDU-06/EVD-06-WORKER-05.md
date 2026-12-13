---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-06
---

# EDU-06 与 10 的实际清理 worker 隔离联验

- Evidence ID: EVD-20261212-EDU-06-WORKER-05
- spec_revision: [EDU-06-SPEC-02](../../../active/EDU-06-TEXTBOOK-PROGRESS-BACKFILL.md)，[合同 §9.3](../../../education/EDU-CONTRACTS-01.md)，10-TP-03 的 SQLite 子集。
- subject_revision: HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，[已送审的 04 本域快照](review-local-04.sha256)，SHA-256 f071b44429f1ecb43ceed580178b8526c79f67a4c6dc7102596a1763a8c43f8f，22/22 复核一致。[联测直接依赖抽样](dependencies-05.sha256) 24 个文件在成功运行前后相同。05 只增加证据，未修改送审原件、产品、测试或 Spec。
- result: passed，限本合成演练。北京时间 2026-12-12 23:14–23:16，Python 3.12.11，测试应用内存 SQLite 和临时文件夹。使用 10 的原 worker 和真实 HTTP 管理员删除请求，数据仅为两户三个合成档案和测试目录。完全离线，不涉及真实清理、媒体或外部调用。

## 验证范围

每个受测档案都通过 06 服务创建进度、候选和选择，显式确认后通过 04 正式命令保存学习和复习。使用已有测试配置，手动在隔离测试应用中装配 10 的教育路由，双能力请求下 capabilities.progress 为 false，直接读进度返回 409。没有将该测试装配计入产品默认启用或用户端验收。

向原删除端点提交单孩子请求，在 10 worker 已执行教育清理、进入通知清理时注入 SQLAlchemyError。核对六张 06 表、事件、保存行、操作及分段、学习记录、复习、档案共 13 张表的受测孩子与行 ID 集合。失败后原有三名孩子各表集合均保持，重试后仅指定孩子退出，再通过原家庭清理入口移除同户其余内容，另一户各表 ID 集合不变。没有在测试中绕过原授权或修改业务冻结状态，只将已排队的测试重试任务设为当前可运行。

首次直接运行 uv run --no-sync python 退出 1，模块搜索路径缺少 apps/api/src。补 PYTHONPATH 后未发布的夹具未生成 request，退出 1。改用完整夹具后未显式装配 Education 的测试应用无 capabilities.data，退出 1。按 10 既有端到端测试的方式装配后，下列命令退出 0，输出 `PASS synthetic worker, 13 tables, 3 -> 3 -> 2 -> 1, progress closed`，有 TestClient 弃用警告。前三次为夹具或运行条件问题，未记作行为 Red。

[前一轮](EVD-06-PURGE-04.md) 的 MySQL、全量关联、生产、真实材料、原生与独立评审限制保留。此次仅增加 SQLite 下的 04/06/10 联验。公共文档合并归协调方，FEAT-006、行为、架构及发布事实未产生新增冲突，Spec 保持 APPROVED / active。

23:16 写证据期间，04 的 education_service.py 与联测文件、10 的 bootstrap/education.py 已变化。用[第二次依赖快照](dependencies-05b.sha256)重跑以下同一条命令，exit 0，输出相同。该次 24 份摘要运行前后一致。

## 可复现命令

在仓库根目录、仅使用仓库的隔离测试配置运行。无生产参数。

```bash
PYTHONPATH=apps/api/src uv run --no-sync python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from pytest import MonkeyPatch, raises
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from tests.conftest import app as make_app
from tests.integration.test_textbook_backfill import progress_db, setup_progress
from tests.integration.test_data_deletion import _actor, _family
from push_kids.curriculum_progress.service import ProgressService, BackfillSelection
from push_kids.curriculum_progress.contracts import BackfillConfirm, ProgressChange, Select
from push_kids.learning.backfill_commands import BackfillCommands
from push_kids.learning.education_models import CoverageClock
from push_kids.persistence.models import (
    Base, Child, DeletionRequest, FamilyMember, LearningRecord, ReviewItem, Subject, WeChatActorBinding
)
from push_kids.notifications.service import NotificationsService
from push_kids.platform.context import RequestContext
from push_kids.platform.time import utcnow

with TemporaryDirectory() as tmp, MonkeyPatch.context() as patch:
    app=make_app.__wrapped__(Path(tmp))
    from push_kids.bootstrap.education import install_education
    install_education(app,prefix="/api/v1",readable=True)
    assert str(app.state.database.engine.url)=="sqlite:///:memory:"
    with TestClient(app) as client:
        factory=app.state.database.session_factory
        worker=app.state.deletion_worker
        family=_family(client,"synthetic-manager","测试家庭")["family"]["id"]
        other=_family(client,"synthetic-second","另一家庭")["family"]["id"]
        fixture=progress_db.__wrapped__(app,client)
        db=next(fixture)
        template,_,state=setup_progress(db,patch,reconciled=True)
        fixture.close()

        def seed(actor,family,name):
            response=client.post("/api/v1/children", headers=_actor(actor),
                json={"name":name,"daily_budget_minutes":15,"subject_names":["数学"]})
            assert response.status_code==201
            cid=response.json()["id"]
            with factory() as db:
                assert db.info.get("education_schema_ready") is True
                member=db.scalar(select(FamilyMember).where(FamilyMember.family_id==family))
                binding=db.get(WeChatActorBinding,member.actor_binding_id)
                ctx=RequestContext(family,binding.subject_hmac,binding.app_id,None,
                    binding.id,member.id,member.role)
                subject=db.scalar(select(Subject.id).where(Subject.family_id==family,
                    Subject.child_id==cid,Subject.name=="数学"))
                book=state["book"].model_copy(update={"subject_id":subject})
                db.add(CoverageClock(family_id=family,child_id=cid,subject_id=subject,
                    revision=7,reconciled=True))
                db.commit()
                def current(session,scope,subject):
                    version=session.scalar(select(CoverageClock.revision).where(
                        CoverageClock.family_id==scope.family_id,CoverageClock.child_id==scope.child_id,
                        CoverageClock.subject_id==subject))
                    return book,"synthetic-material",version
                svc=ProgressService(db,ctx,cid,current=current,
                    coverage=BackfillCommands(db,operations=template.operations).coverage,
                    names=template.names,operations=template.operations,signer=template.signer)
                target=state["request"].targets[0].model_copy(update={"subject_id":subject})
                request=state["request"].model_copy(update={"book":book,"targets":[target]})
                pid=svc.publish(request,state["result"],state["pages"]).progress_id
                svc.decide(pid,"decide-"+cid,ProgressChange(expected_revision=1,
                    change={"action":"confirm","chapter_id":"ch3"}))
                page=svc.candidates(pid,2)
                choice=svc.select(pid,"choose-"+cid,Select(expected_revision=2,
                    snapshot=page.snapshot,scope={"mode":"items","candidate_ids":[page.items[0].candidate_id]}))
                db.commit()
                command=BackfillConfirm(expected_revision=1,expected_progress_revision=2,
                    confirmed_learned=True,occurred_at=state["now"],review_opt_in=True,
                    range_digest=choice.range_digest,selection_token=choice.selection_token)
                receipt=BackfillSelection(svc,pid,"confirm-"+cid,command).confirm()
                assert receipt.state=="committed" and len(receipt.items)==1
            return cid

        a=seed("synthetic-manager",family,"甲")
        b=seed("synthetic-manager",family,"乙")
        c=seed("synthetic-second",other,"丙")
        tables=["edu_"+n for n in ("directories","entries","progress","candidates","selections",
            "selection_items","events","save_lines","operations","operation_parts")]
        tables.extend([model.__tablename__ for model in (LearningRecord, ReviewItem, Child)])
        def image():
            with factory() as db:
                result={}
                for name in tables:
                    table=Base.metadata.tables[name]
                    key=table.c.id if name=="children" else table.c.child_id
                    result[name]=set(db.execute(select(key,table.c.id).where(
                        table.c.family_id.in_([family,other]))))
                return result
        before=image()
        assert all({r[0] for r in rows}=={a,b,c} for rows in before.values())
        def retain(allowed):
            assert image()=={k:{row for row in v if row[0] in allowed} for k,v in before.items()}
        def ready(rid):
            with factory.begin() as db:
                job=db.get(DeletionRequest,rid)
                assert job.state=="queued"
                job.available_at=utcnow().replace(microsecond=0)
        headers=_actor("synthetic-manager")|{"X-Client-Capabilities":"education-2,education-2.1"}
        base=f"/api/v1/children/{a}/education"
        assert client.get(base+"/capabilities",headers=headers).json()["data"]["progress"] is False
        assert client.get(base+"/progress",headers=headers).status_code==409
        resp=client.post(f"/api/v1/children/{a}/deletion-requests",
            headers=_actor("synthetic-manager","delete-synthetic-child"),json={"confirmation_name":"甲"})
        assert resp.status_code==202
        rid=resp.json()["id"]
        ready(rid)
        def interrupt(*args):
            raise SQLAlchemyError("synthetic after progress cleanup")
        with MonkeyPatch.context() as failure:
            failure.setattr(NotificationsService,"purge_data",interrupt)
            with raises(SQLAlchemyError,match="synthetic after progress cleanup"):
                worker.process_one()
        retain({a,b,c})
        ready(rid)
        assert worker.process_one()
        retain({b,c})
        resp=client.post("/api/v1/families/current/deletion-requests",
            headers=_actor("synthetic-manager","delete-synthetic-family"),json={"confirmation_name":"测试家庭"})
        assert resp.status_code==202
        ready(resp.json()["id"])
        assert worker.process_one()
        retain({c})
        print("PASS synthetic worker, 13 tables, 3 -> 3 -> 2 -> 1, progress closed")
PY
```
