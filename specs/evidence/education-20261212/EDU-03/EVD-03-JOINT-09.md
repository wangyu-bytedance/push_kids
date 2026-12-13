---
created: "2026-12-13"
updated: "2026-12-13"
type: evidence
status: partial
owner: EDU-03
---

# 09 · 同题多目标、跨题图诗与编辑后确认

EVD-20261213-EDU-03-JOINT-09，R3，03-TP-02/03/05。[EDU-03-SPEC-02](../../../active/EDU-03-CURRICULUM-RESOLUTION.md) 41275b0f0076ec15d22fcd032e5bbb2a2edeaa46c009974e43845d0be1b934d0，基线 25412ff2605562e52ea65b0aff6e299669c12f8b 加 [08 本域快照](review-local-08.sha256) 4c27ebda6a6e5313b4f5998778ceb1f1dda0a9829c0067e4b435a45e245c5831，复核 139/139。仅补证据，无生产、测试套件、设计、权限和 Spec 改动。沿用[08 真实 Red 及其版本](EVD-03-SOURCES-08.md)，本次为新选择集的验证，未另造 Red。

## 本次结论

1. 下方 pytest 退出 0，29 passed、1 个既有 FastAPI/Starlette 弃用警告，4.45 秒。[依赖](dependencies-09.sha256)前后 50/50，与 08g 相同，02 为 76aff4da3049d2ad94a183862fdb13913e2f98c1f69392579a19112e21b53a34。包含同题双动作、图诗各题有据或缺证、相反指令漏选及全选、分离图源、“图一”无证、同源诗行与伪造、04 正式保存及回执重放。活跃档案的编辑路径保留原件，排除再恢复后内容版 2、草稿版 3，确认前零学习行，确认后 committed，正式来源绑定编辑后的内容。仅取 archived=False，不改变归档门禁。
2. 第二段先跑到 counts 断言，退出 0。此后 01 另一个集成测试文件 test_material_analysis.py 有更新，原清单为 49/50。增加目标边核对后，第二、三段在[扩展依赖](dependencies-09b.sha256) 6fcd8d7efb6e1034a3fd1f9f9b25689ed1af9037d0b532822e66b16eb8d29184 下各退出 0，均复核 53/53。命令均为内存 SQLite 合成资料，未访问任何真实数据、模型或目录。
3. 同一题“认读清”和“书写清”各有一处独立文本坐标。01 锁内回读，03 同次解析两目标均为 needs_confirmation、无教材覆盖。04 逆序传入合并为一个含两个成员的提案。确认前零定义、学习和复习。明确确认并重放后 1 定义、1 正式学习、1 复习、0 反馈。03 用真实 support_id 查回四个不同目标与来源对 (t1,s1)、(t1,s2)、(t2,s1)、(t2,s2)。04 的 LearnedEvidence 无 target_id，四条投影中只有两种不同值。已转交 10 和主会话核对展示语义，不能将四条边当作四个独立来源。未自行合并或扩展 DTO。
4. 两题都含任务，首题含完整图或有序两行诗，第二题分别缺正文、给错边或逆序、给完整原文。图与诗各三例。四个缺证或错误情形均 ambiguous，预检和旧待确认首次确认均拒绝，零定义和映射。两个完整正例为 needs_confirmation，预检成功，明确确认后各一份定义和映射。所有样例都无教材覆盖，零学习和复习写入，逐例回滚。测试只证明逐字可核文字图示，不能据框、角色、可读标志推断图像事实。

本次没有运行全仓、MySQL、云交付、真实图像或付费评测。归档新证明未获本轮授权，未实施，未将既有红项转绿。[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)仍将共享文本政策、语义依赖和最终独立审查列为待处理。共享文档无新增交付事实。EDU-03 仍为 APPROVED / LOCAL_PARTIAL，留 specs/active。

## 定向选择

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider 'tests/integration/test_education_confirmation.py::test_parent_content_overlay_survives_exclusion_and_confirm[False]' tests/integration/test_education_confirmation.py::test_confirm_one_new_definition_links_exact_occurrence_and_receipt tests/integration/test_education_confirmation.py::test_poem_formal_save_requires_ordered_lines_from_the_named_source tests/unit/test_knowledge_content_templates.py::{test_two_supported_actions_are_not_a_conflict,test_no_question_borrows_another_questions_supporting_material,test_full_selected_context_cannot_override_the_task} tests/contract/test_education_curriculum_resolution.py::test_selected_excerpt_cannot_hide_same_question_context tests/integration/test_education_textbook_resolution.py::{test_conflicting_instruction_cannot_authorize_an_old_proposal,test_math_instruction_requires_original_figure_facts,test_poem_body_requires_ordered_text_at_the_cited_source} -q --tb=short
```

## 同题双目标到正式保存及来源

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from tests import conftest
from tests.integration import test_education_textbook_resolution as t
from tests.integration.test_education_confirmation import _confirm_body
from push_kids.learning import education_service as learning
from push_kids.material_analysis.contracts import TextRef
from push_kids.material_analysis.service import get_evidence
from push_kids.persistence.education_operations import Operations
with TemporaryDirectory() as tmp:
    app=conftest.app.__wrapped__(Path(tmp))
    with TestClient(app) as client, app.state.database.session_factory() as db:
        child=conftest.child.__wrapped__(client,conftest.family_headers.__wrapped__())
        scope=t.scope_for(db,child,"语文")
        actor=t.ACTOR.model_copy(update=dict(family_id=scope.family_id,child_id=scope.child_id,actor_id="local"))
        seed=t.seed(db,scope)
        original="认读清\n书写清"
        db.get(t.LearningSubmission,"batch").input_text=original
        db.get(t.MaterialInput,"input").text_snapshot=original
        db.get(t.MaterialQuestion,"row1").statement=original
        ids=["s1","s2"]
        for index,sid in enumerate(ids):
            src=db.get(t.MaterialSource,sid)
            ref=TextRef.model_validate_json(src.source_ref)
            src.question_row_id="row1"
            src.ordinal=index+1
            start=index*4
            src.source_ref=ref.model_copy(update=dict(question_id="q1",role="instruction",start=start,
                end=start+3,quote=original[start:start+3])).model_dump_json()
        db.flush()
        db.delete(db.get(t.MaterialQuestion,"row2"))
        db.flush()
        iid,decision,nodes=get_evidence(db,actor,"batch",1,["q1"],lock=True)
        physical,node=nodes["q1"]
        assert (iid,decision,physical)==("input",0,"row1")
        _,req,_,args=t.sample(chinese=True,subject_id=scope.subject_id)
        items=[]
        contents={}
        for i,act in enumerate(["认读","书写"],1):
            value=t.validate_content(t.hanzi("清",act))
            cid=t.store_content(db,scope,value,source_ids=ids)
            contents[cid]=t.read_content_part(db,scope.family_id,scope.child_id,cid)
            items.append(seed["target"].model_copy(update=dict(question_ids=["q1"],target_id=f"t{i}",
                kind="hanzi",object="清",action=act,goal=act+"清",conditions=[],boundary="同一生字",
                focus=[],source_ids=ids,content_id=cid)))
        args.update(text=original,book=None,questions={"q1":node},contents=contents,
            binding=args["binding"].model_copy(update={"actor":actor,"proposal_revision":1}))
        req=req.model_copy(update={"targets":items,"book":None})
        results=t.TextbookResolver(**args).resolve(actor,req).items
        print("resolved",[(r.target_id,r.identity_state,r.coverage_eligible) for r in results])
        assert all(r.identity_state=="needs_confirmation" and not r.coverage_eligible for r in results)
        for i,(target,result) in enumerate(zip(items,results,strict=True),1):
            t.stage_target(db,scope,**dict(seed,ordinal=i,target=target,result=result,
                sources={s:("q1",physical,1) for s in ids}))
        (detail,)=learning.publish_aggregates(db,actor,input_id=iid,batch_id="batch",revision=1,
            proposal_revision=1,target_ids_by_subject={scope.subject_id:["t2","t1"]})
        assert detail.member_count==2 and t.count(db,t.DefinitionMap)==0
        t.assert_no_formal_writes(db)
        db.commit()
        ops=Operations({"confirmLearning"})
        body=_confirm_body(detail)
        def confirm():
            return learning.confirm_learning(db,ops,actor,"batch","same-question-09",body)
        receipt=confirm()
        assert receipt.state=="committed" and receipt==confirm()
        refs=learning.occurrence_sources(db,actor,receipt.items[0].occurrence_id).items
        print("members",detail.member_count,"receipt",receipt.state,"edges",[(r.question_id,r.source_id) for r in refs])
        assert {(r.question_id,r.source_id) for r in refs}=={("q1","s1"),("q1","s2")}
        counts=[t.count(db,m) for m in [t.DefinitionMap,t.LearningRecord,t.ReviewItem,t.ReviewFeedback]]
        print("definitions, records, reviews, feedback",counts)
        assert counts==[1,1,1,0]
        from push_kids.learning.education_models import OccurrenceSource as Edge
        support_ids=list(db.scalars(t.select(Edge.support_id).where(
            Edge.family_id==scope.family_id,Edge.child_id==scope.child_id,
            Edge.occurrence_id==receipt.items[0].occurrence_id).limit(5)))
        support=t.read_occurrence_support(db,scope,support_ids=support_ids)
        assert len(support_ids)==len(support)==4
        pairs=sorted((r[1],r[3]) for r in support.values())
        print("target/source",pairs)
        assert pairs==[("t1","s1"),("t1","s2"),("t2","s1"),("t2","s2")]
        assert len(refs)==4 and len({r.model_dump_json() for r in refs})==2
PY
```

## 两题各自的图示和有序诗行

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from tests import conftest
from tests.integration import test_education_textbook_resolution as t
from tests.integration.test_education_confirmation import _confirm_body
from push_kids.learning import education_service as learning
from push_kids.material_analysis.contracts import TextRef
from push_kids.material_analysis.service import get_evidence
from push_kids.persistence.education_operations import Operations
with TemporaryDirectory() as tmp:
    app=conftest.app.__wrapped__(Path(tmp))
    with TestClient(app) as client:
        child=conftest.child.__wrapped__(client,conftest.family_headers.__wrapped__())
        for kind in ("math","poem"):
            for mode in ("missing","wrong","complete"):
                with app.state.database.session_factory() as db:
                    scope=t.scope_for(db,child,"数学" if kind=="math" else "语文")
                    actor=t.ACTOR.model_copy(update=dict(family_id=scope.family_id,child_id=scope.child_id,actor_id="local"))
                    seed=t.seed(db,scope)
                    if kind=="math":
                        goal="以标记点为端点数线段"
                        body="图示 A──B（线段AB），A、B共线。"
                        wrong="图示 A──C（线段AC），A、C共线。"
                    else:
                        goal="背诵《合成诗》"
                        body="雨过小桥青\n云开山色明"
                        wrong="云开山色明\n雨过小桥青"
                    text=""
                    body_ids=[]
                    for i in (1,2):
                        row=db.get(t.MaterialQuestion,f"row{i}")
                        qid=f"q{i}"
                        sid=f"s{i}"
                        src=db.get(t.MaterialSource,sid)
                        ref=TextRef.model_validate_json(src.source_ref)
                        start=len(text)
                        text+=goal
                        src.source_ref=ref.model_copy(update=dict(role="instruction",start=start,end=len(text),quote=text[start:])).model_dump_json()
                        if i==1 or mode!="missing":
                            text+="\n"
                            s=len(text)
                            text+=wrong if i==2 and mode=="wrong" else body
                            bid=f"body{i}"
                            body_ids.append(bid)
                            evidence=ref.model_copy(update=dict(source_id=bid,role="diagram" if kind=="math" else "stem",
                                start=s,end=len(text),quote=text[s:]))
                            db.add(t.MaterialSource(id=bid,question_row_id=row.id,ordinal=2,family_id=scope.family_id,
                                child_id=scope.child_id,source_ref=evidence.model_dump_json()))
                        row.statement=text[start:]
                        text+="\n"
                    db.get(t.LearningSubmission,"batch").input_text=text
                    db.get(t.MaterialInput,"input").text_snapshot=text
                    db.flush()
                    iid,decision,nodes=get_evidence(db,actor,"batch",1,["q1","q2"],lock=True)
                    questions={qid:node for qid,(_,node) in nodes.items()}
                    facts={r.source_id:(qid,r.quote) for qid,(_,refs,_) in questions.items() for r in refs}
                    _,req,_,args=t.sample(subject_id=scope.subject_id)
                    if kind=="math":
                        value=args["contents"]["content"].content.model_copy(update={"diagram_source_ids":body_ids})
                        changes={}
                    else:
                        value=t.validate_content(t.poem(title="合成诗",excerpt=False,lines=[
                            dict(line_no=i,text=x,source_ids=body_ids) for i,x in enumerate(body.splitlines(),1)]))
                        changes=dict(kind="poem",object="合成诗",action="背诵",boundary="全诗",conditions=[])
                    cid=t.store_content(db,scope,value,source_ids=list(facts))
                    view=t.read_content_part(db,scope.family_id,scope.child_id,cid)
                    target=seed["target"].model_copy(update=dict(changes,content_id=cid,goal=goal,source_ids=list(facts),focus=[]))
                    args.update(text=text,subject_name=scope.subject_name,book=None,questions=questions,contents={cid:view},
                        binding=args["binding"].model_copy(update={"actor":actor,"proposal_revision":1}))
                    req=req.model_copy(update={"targets":[target],"book":None})
                    result=t.TextbookResolver(**args).resolve(actor,req).items[0]
                    accepted=mode=="complete"
                    assert not result.coverage_eligible
                    assert result.identity_state==("needs_confirmation" if accepted else "ambiguous")
                    for op,kw in [(t.definitions.prepare_education_definition,{}),
                        (t.definitions.confirm_education_definition,dict(result=result if accepted else seed["result"],confirmed=True))]:
                        try:
                            op(db,scope,target,view,target_sources=facts,**kw)
                        except t.ConflictError:
                            assert not accepted
                        else:
                            assert accepted
                    print(kind,mode,result.identity_state,t.count(db,t.DefinitionMap))
                    assert t.count(db,t.DefinitionMap)==t.count(db,t.KnowledgeConceptDefinition)==int(accepted)
                    t.assert_no_formal_writes(db)
                    db.rollback()
PY
```
