# 08 · 合成复现命令

仅在隔离内存 SQLite 与合成材料中运行。探针输出代表观察，退出 0 只表示脚本跑完。对应正式断言见 08d 两个测试文件。版本见[08 主记录](EVD-03-SOURCES-08.md)。

## 目录调用

首次未设 PYTHONPATH，导入 push_kids 失败，探针未执行。补路径后在 02 a0ae7c1d 退出 0。两种 instruction 不选均 ambiguous、无覆盖、零读，选入均 new、有覆盖、读一次。annotation 不选允许，选入拒绝。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from tests.contract.test_education_curriculum_resolution import sample, ACTOR, TextbookResolver
for role,phrase in [('instruction','不要数线段，只判断哪些点共线'),('instruction','另有一题'),('annotation','不要数线段，只判断哪些点共线')]:
    for include in (False,True):
        _,req,calls,args=sample()
        q,refs,_=args['questions']['q']
        start=len(args['text'])
        args['text']+=phrase
        note=refs[0].model_copy(update={'source_id':'note','role':role,'start':start,'end':start+len(phrase),'quote':phrase})
        args['questions']['q']=(q.model_copy(update={'source_count':2}),[refs[0],note],[])
        if include:
            req=req.model_copy(update={'targets':[req.targets[0].model_copy(update={'source_ids':['s','note']})]})
        result=TextbookResolver(**args).resolve(ACTOR,req).items[0]
        print(role,phrase,include,result.identity_state,result.coverage_eligible,len(calls))
PY
```

## 冲突指令

02 a0ae7c1d 退出 0，三个样例都返回 needs_confirmation、预检接受、首次确认接受、一个映射，均无学习和复习行，逐例回滚。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from tests import conftest
from tests.integration import test_education_textbook_resolution as t
cases = [
    ('语文',t.poem(title='合成诗',lines=[]),'合成诗','背诵',[],'背诵《合成诗》','不要求背诵，只读诗题'),
    ('语文',t.hanzi(),'清','认读',[],'认读清','不要认读清，只练习笔顺'),
    ('数学',t.sample()[3]['contents']['content'].content,'线段','数',['以标记点为端点'],t.LINE_MATERIAL,'不要数线段，只判断哪些点共线'),
]
with TemporaryDirectory() as tmp:
    app=conftest.app.__wrapped__(Path(tmp))
    with TestClient(app) as client:
        child=conftest.child.__wrapped__(client,conftest.family_headers.__wrapped__())
        for subject,value,obj,action,conditions,goal,extra in cases:
            with app.state.database.session_factory() as db:
                scope=t.scope_for(db,child,subject)
                sources={'s':('diagram' if subject=='数学' else 'stem',goal),'note':('instruction',extra)}
                target,view,result,old,*_=t._resolve_stored(db,scope,t.validate_content(value),obj,action,conditions,goal,material=sources)
                facts={k:('q',v[1]) for k,v in sources.items()}
                states=[]
                for op,kw in [(t.definitions.prepare_education_definition,{}),(t.definitions.confirm_education_definition,dict(result=old,confirmed=True))]:
                    try:
                        op(db,scope,target,view,target_sources=facts,**kw)
                    except t.ConflictError:
                        states.append("rejected")
                    else:
                        states.append("accepted")
                print(target.kind,result.identity_state,states,t.count(db,t.DefinitionMap))
                t.assert_no_formal_writes(db)
                db.rollback()
PY
```

## 两道独立题的图示归属

02 8d9ced55 的纯函数探针退出 0，只有 q1 有图和两题各有图均返回 True。无数据库和外呼。第一次返回提示仅看全组图源会让 q2 借用 q1。已交 02 统一核实。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from tests.contract.test_education_curriculum_resolution import sample
from push_kids.knowledge.content_templates import target_supported
_,req,_,args=sample()
v=args['contents']['content'].content
goal='以标记点为端点数线段'
target=req.targets[0].model_copy(update={'goal':goal,'question_ids':['q1','q2'],'source_ids':['s','a','b']})
facts={'s':('q1','图示 A──B（线段AB），A、B共线。'),'a':('q1',goal),'b':('q2',goal)}
print('q1 diagram only',target_supported(v,target,facts))
print('both',target_supported(v.model_copy(update={'diagram_source_ids':['s','d']}),target.model_copy(update={'source_ids':['s','a','b','d']}),dict(facts,d=('q2',facts['s'][1]))))
PY
```

## 错边与缺证

02 6c7a7732 退出 0。仅指令、只有 AB 无明示共线、完整原件均返回 needs_confirmation、预检和确认接受、一个映射。AC 错边为 ambiguous、均拒、零映射。未创建学习或复习，逐例回滚。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from tests import conftest
from tests.integration import test_education_textbook_resolution as t
cases = [
    ('数学',t.sample()[3]['contents']['content'].content,'线段','数',['以标记点为端点'],goal,'')
    for goal in ['以标记点为端点数线段','图示 A──B（线段AB）。以标记点为端点数线段','图示 A──C（线段AC），A、C共线。以标记点为端点数线段',t.LINE_MATERIAL]
]
with TemporaryDirectory() as tmp:
    app=conftest.app.__wrapped__(Path(tmp))
    with TestClient(app) as client:
        child=conftest.child.__wrapped__(client,conftest.family_headers.__wrapped__())
        for subject,value,obj,action,conditions,goal,extra in cases:
            with app.state.database.session_factory() as db:
                scope=t.scope_for(db,child,subject)
                sources={'s':('diagram' if subject=='数学' else 'stem',goal)}
                target,view,result,old,*_=t._resolve_stored(db,scope,t.validate_content(value),obj,action,conditions,goal,material=sources)
                facts={k:('q',v[1]) for k,v in sources.items()}
                states=[]
                for op,kw in [(t.definitions.prepare_education_definition,{}),(t.definitions.confirm_education_definition,dict(result=old,confirmed=True))]:
                    try:
                        op(db,scope,target,view,target_sources=facts,**kw)
                    except t.ConflictError:
                        states.append("rejected")
                    else:
                        states.append("accepted")
                print(goal,result.identity_state,states,t.count(db,t.DefinitionMap))
                t.assert_no_formal_writes(db)
                db.rollback()
PY
```
