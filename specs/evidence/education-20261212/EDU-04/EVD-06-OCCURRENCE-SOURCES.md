# EDU-04 已学来源的边、计数及分页核证

2026-12-13 · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) §3、04-TP-01/07 · [EDU-07 消费场景](../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md) §3。主会话本轮决定沿用冻结 02。仅记录隔离 SQLite 核证与交接，无产品代码、字段、权限、SQL 或游标变动，无新 Red。

## 交给 07 的展示规则

- 聚合的 `source_count` 按不同 `source_id` 计数。成员数、支持边行数、当前页可见条数与总来源数分别计算。来源接口自身不返回总数，不能由一页推算。
- 服务器按支持边推进。取下一页只用返回的 `next_cursor`，到 null 停止。即使下一页展示字段与前页相同，也不能据此判定游标重复或到尾。已有有界保留窗口内可折叠七个公开字段完全相同的投影。不同 `point_id` 或 `support_group` 必须保留，不从文本或数组位置猜所属动作。
- 需要全量跨页去重或精确恢复目标归属时，现有响应不能承诺该能力。请回报具体页面、状态、保留窗口及缺失信息，不为算总数扫描全部页。本轮未批准新字段或跨域 SQL 投影。

## 合同与代码依据

[冻结合同](../../../education/EDU-CONTRACTS-01.md) 第 63、71、136、162、203–205、253、255、272 行规定成员按目标保留题源和考点边，未观察的考点不补造。正式发生以 occurrence_id 与 support_id 唯一关联，已学证据按题序、来源序、唯一行 ID 排序。[OpenAPI 02](../EDU-00/EDU-CONTRACTS-02.openapi.json) 第 148–149 行的 LearnedEvidence 仅含 batch_id、revision、question_id、source_id、occurrence_id、point_id、support_group，未承诺 items 唯一。相同七字段不等于同一物理边。

基线 25412ff2605562e52ea65b0aff6e299669c12f8b。[原快照](snapshot-06.sha256) 核对 19/19。learning/education_service.py aaf65304 第 549–550 行分别计算成员、来源，第 1173–1321 行先核授权发生链，再按实际行 ID 查询 limit+1，回查支持边、成员范围和物理题，按最后一条返回行签发游标。learning/save_results.py 1d32ce54 第 364–372 行按题序和源序拼接唯一行键。knowledge/education_targets.py c1afa888 的 read_occurrence_support 返回 target_id，04 核成员后按原 DTO fe8627fd 投影。02 content_templates.py 76aff4da。补录证据时对照[上次探针清单](dependencies-06-geometry.sha256) 19/20，01 material_analysis/execution.py 已变化，未覆盖旧清单。此次直接构造合成材料，不经生成执行器。

## 回放结果

同一题 q 对应两个独立文字区间 s1「认读清」和 s2「书写清」。两个目标均声明两条来源，01 核 owner，03 逐目标登记，04 按逆序入参发布，家长首次确认并以同一操作键重放收据。无考点及分设 p1/g1、p2/g2 两例均得到 2 个成员、2 个来源、1 条学习、1 次发生、1 个复习和 0 次反馈。03 读取的四条边为 (t1,s1)、(t1,s2)、(t2,s1)、(t2,s2)，均由夹具显式登记。无考点例的公开响应有 4 行、2 种不同投影。分设考点例有 4 行、4 种投影。此对照仅验证投影保真，不判定具体题目应提哪些点。

| limit | 各页按顺序返回的 source_id | 每页原始 SELECT 数 |
| --- | --- | --- |
| 1 | [s1] [s1] [s2] [s2] | 9、10、10、10 |
| 2 | [s1,s1] [s2,s2] | 9、10 |
| 3 | [s1,s1,s2] [s2] | 9、10 |
| 50 | [s1,s1,s2,s2] | 9 |

两例在每个页长下同页重读完全相等，单次遍历不重复游标，全页拼接序列和快照一致。local 鉴权的家庭和孩子两条 SELECT 单计，首、续页分别为 7、8 条业务 SELECT。仅记录本次小样本。未测非 local、MySQL 5.7、并发、规模计划、原生 UI 或云交付。独立复评与归档编辑问题仍见[第六版](EVD-06.md)，Spec 保留 APPROVED / active。

<details>
<summary>实际执行的合成探针（exit 0，Starlette 弃用提示，无真实材料）</summary>

```bash
PYTHONPATH=apps/api/src nice -n 15 .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from sqlalchemy import event,func,select
from tests import conftest as conf
from tests.integration.test_education_confirmation import _confirm_body
from tests.integration.test_education_textbook_resolution import scope_for
from tests.unit.test_knowledge_content_templates import hanzi
from push_kids.knowledge.content_contracts import Hanzi,TargetProposal,Point
from push_kids.knowledge.curriculum_directory_contracts import Resolution
from push_kids.knowledge.education_targets import stage_target,read_occurrence_support
from push_kids.knowledge.ordered_collections import store_content
from push_kids.learning import education_service as l
from push_kids.learning.education_models import OccurrenceSource
from push_kids.material_analysis.contracts import ActorScope,TextRef
from push_kids.material_analysis.models import MaterialInput,MaterialQuestion,MaterialSource
from push_kids.persistence.education_operations import Operations
from push_kids.persistence.models import LearningSubmission,LearningRecord,ReviewItem,ReviewFeedback,KnowledgeOccurrence
from push_kids.platform.time import utcnow
def probe(mode):
 with TemporaryDirectory() as tmp:
  app=conf.app.__wrapped__(Path(tmp))
  with TestClient(app) as client:
   child=conf.child.__wrapped__(client,conf.family_headers.__wrapped__())
   with app.state.database.session_factory() as db:
    scope=scope_for(db,child,"语文")
    S=dict(family_id=scope.family_id,child_id=scope.child_id)
    actor=ActorScope(**S,actor_id='local')
    text='认读清\n书写清'
    db.add(LearningSubmission(**S,id='batch',intake_actor='local',occurred_at=utcnow(),input_text=text))
    db.flush()
    db.add(MaterialInput(**S,id='input',submission_id='batch',revision=1,proposal_revision=1,decision_revision=0,actor_id='local',authorization='manual_confirm',digest='b'*64,phase='ready',text_snapshot=text,active=True))
    db.flush()
    db.add(MaterialQuestion(**S,id='row',input_id='input',question_id='q',reading_order=1,subject_id=scope.subject_id,subject_resolution='resolved',transcription_status='readable',statement=text))
    db.flush()
    for i,quote in enumerate(text.splitlines(),1):
     ref=TextRef(source_id=f's{i}',question_id='q',role='instruction',quote=quote,media_id=None,text_key='text-1',page_ordinal=None,coordinate_space='text',region=[],transform_version=None,start=text.index(quote),end=text.index(quote)+len(quote))
     db.add(MaterialSource(**S,id=f's{i}',question_row_id='row',ordinal=i,source_ref=ref.model_dump_json()))
    db.flush()
    links=['s1','s2']
    for i,action in enumerate(['认读','书写'],1):
     tid=f't{i}'
     points=[] if mode=='none' else [Point(code=f'p{i}',name=action,rule=action+'清',source_ids=links,support_group=f'g{i}')]
     cid=store_content(db,scope,Hanzi(**hanzi('清',action)),source_ids=links,points=points)
     target=TargetProposal(batch_id='batch',revision=1,subject_id=scope.subject_id,target_id=tid,question_ids=['q'],source_ids=links,object='清',kind='hanzi',action=action,conditions=[],goal=action+'清',boundary=action,focus=points,content_id=cid)
     result=Resolution(target_id=tid,question_ids=['q'],canonical_id=None,candidates=[],resolution='needs_definition_confirmation',identity_state='needs_confirmation',stage='local',coverage_eligible=False,origin=dict(kind='parent_manual',lookup='not_requested',citations=[],reason=None,difference=None,reason_code='not_requested'))
     stage_target(db,scope,input_id='input',proposal_revision=1,ordinal=i,target=target,result=result,semantic_key=None,sources=l.material.source_owners(db,actor,'batch',1,links,lock=True))
    (detail,)=l.publish_aggregates(db,actor,input_id='input',batch_id='batch',revision=1,proposal_revision=1,target_ids_by_subject={scope.subject_id:['t2','t1']})
    db.commit()
    reg=Operations({'confirmLearning'})
    def confirm(): return l.confirm_learning(db,reg,actor,'batch','probe-edges',_confirm_body(detail))
    receipt=confirm()
    assert receipt==confirm()
    oid=receipt.items[0].occurrence_id
    rows=db.scalars(select(OccurrenceSource).where(OccurrenceSource.occurrence_id==oid).order_by(OccurrenceSource.id)).all()
    found=read_occurrence_support(db,scope,support_ids=[r.support_id for r in rows])
    print('mode',mode,'member_count/source_count',detail.member_count,detail.source_count,'edges',sorted((v[1],v[3],v[5],v[6]) for v in found.values()),'record/occurrence/review/feedback',[db.scalar(select(func.count(m.id))) for m in (LearningRecord,KnowledgeOccurrence,ReviewItem,ReviewFeedback)])
    counts=[]
    event.listen(db.get_bind(),'before_cursor_execute',lambda c,cur,sql,*args:counts.append(1) if sql.lstrip().upper().startswith('SELECT') else None)
    baseline=None
    snapshots=set()
    for n in (1,2,3,50):
     cursor=None
     pages=[];seen=set();reads=[];items=[]
     while True:
      counts.clear()
      page=l.occurrence_sources(db,actor,oid,limit=n,cursor=cursor)
      reads.append(len(counts))
      assert l.occurrence_sources(db,actor,oid,limit=n,cursor=cursor)==page
      pages.append([i.source_id for i in page.items])
      snapshots.add(page.snapshot)
      items.extend(i.model_dump_json() for i in page.items)
      cursor=page.next_cursor
      if cursor is None: break
      assert cursor not in seen
      seen.add(cursor)
     if baseline is None: baseline=items
     assert baseline==items and len(snapshots)==1
     print('limit',n,'pages',pages,'distinct/public',len(set(items)),len(items),'raw SELECTs',reads)
for mode in ('none','points'):probe(mode)
PY
```
</details>
