# 02 本轮实测命令

全部在仓库根目录执行，ENV 仅限本地合成输入。版本依次见[EVD-02-REVIEW-FIX-08](EVD-02-REVIEW-FIX-08.md)。测试选择与退出状态分别登记。历史命令不可在新版本上重跑后替换历史结论。

## 纯函数轮次和静态检查

```bash
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k 'merely_mentioning or diagram_facts'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k 'full_selected_context or verified_figure or extra_instruction'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k 'two_supported_actions or caption_alone'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k copied_target
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py -k no_question_borrows
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py -k 'not list_summary_aggregate_plan_and_wire_budget and not issued_page_query_uses_index_even_with_hidden_history'
.venv/bin/mypy --follow-imports=silent apps/api/src/push_kids/knowledge/{content_templates,content_models,ordered_collections,review_material_contracts,education_router}.py
.venv/bin/ruff check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py
.venv/bin/ruff format --check apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/check_architecture.py
git diff --check -- apps/api/src/push_kids/knowledge/content_{templates,models}.py apps/api/src/push_kids/knowledge/{ordered_collections,review_material_contracts}.py tests/unit/test_knowledge_content_templates.py tests/integration/test_ordered_knowledge_collections.py apps/api/src/push_kids/knowledge/education_router.py specs/active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md
```

## 03/04 定向接线

```bash
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py -k 'word_proposal_requires_supported_sense_before_supplement or math_public_text_is_preserved_through_progress or public_text_still_rejects_unsafe_data_after_math_change'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'word_proposal_requires_supported_sense_before_supplement or unproved_word_cannot_become_reviewed_definition or word_sense_requires_exact_sources or every_question_requires_direct_support_before_definition or old_pending_cannot_register_different_task or poem_body_requires_ordered_text_at_the_cited_source or poem_formal_save_requires_ordered_lines_from_the_named_source or unillustrated_text_is_not_a_physical_diagram or selected_excerpt_cannot_hide_same_question_context or test_open_targets_use_only_frozen_public_scope'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'test_unillustrated_text_or_unproved_claim_is_not_a_physical_diagram or test_diagram_role_alone_cannot_prove_the_proposed_geometry or test_conflicting_instruction_cannot_authorize_an_old_proposal'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'word_proposal_requires_supported_sense_before_supplement or unproved_word_cannot_become_reviewed_definition or word_sense_requires_exact_sources or every_question_requires_direct_support_before_definition or old_pending_cannot_register_different_task or poem_body_requires_ordered_text_at_the_cited_source or poem_formal_save_requires_ordered_lines_from_the_named_source or unillustrated_text_or_unproved_claim_is_not_a_physical_diagram or selected_excerpt_cannot_hide_same_question_context or test_open_targets_use_only_frozen_public_scope or test_diagram_role_alone_cannot_prove_the_proposed_geometry or test_conflicting_instruction_cannot_authorize_an_old_proposal or test_math_instruction_requires_original_figure_facts or test_source_order_within_same_point_does_not_change_scope'
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/contract/test_education_curriculum_resolution.py tests/integration/test_education_textbook_resolution.py tests/integration/test_education_confirmation.py -k 'word_proposal_requires_supported_sense_before_supplement or unproved_word_cannot_become_reviewed_definition or word_sense_requires_exact_sources or every_question_requires_direct_support_before_definition or old_pending_cannot_register_different_task or poem_body_requires_ordered_text_at_the_cited_source or poem_formal_save_requires_ordered_lines_from_the_named_source or unillustrated_text_or_unproved_claim_is_not_a_physical_diagram or selected_excerpt_cannot_hide_same_question_context or test_open_targets_use_only_frozen_public_scope or test_diagram_role_alone_cannot_prove_the_proposed_geometry or test_conflicting_instruction_cannot_authorize_an_old_proposal or test_math_instruction_requires_original_figure_facts or test_source_order_within_same_point_does_not_change_scope or test_group_cannot_borrow_matching_quote_from_another_question or test_each_question_must_support_goal_before_formal_creation or test_parent_content_overlay_survives_exclusion_and_confirm'
```

## 编辑覆盖与事务回滚

```bash
env -u PUSH_KIDS_TEST_MYSQL_URL PYTHONDONTWRITEBYTECODE=1 PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL=sqlite:///:memory: PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false PYTHONPATH=.:apps/api/src .venv/bin/python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from sqlalchemy import func,select
from fastapi.testclient import TestClient
from tests.conftest import app, child, family_headers
from tests.integration.test_education_confirmation import _published,_draft_change
from push_kids.knowledge.content_models import ContentRevision,ContentPart
from push_kids.knowledge.identity_models import DefinitionMap
from push_kids.knowledge.ordered_collections import read_content_part
from push_kids.learning.education_service import save_draft,aggregate_view
from push_kids.learning.education_models import AggregateEdit
from push_kids.persistence.models import LearningRecord,KnowledgeOccurrence,ReviewItem
from push_kids.platform.errors import ConflictError
with TemporaryDirectory(prefix="edu02-edit-") as tmp:
    api=app.__wrapped__(Path(tmp))
    with TestClient(api) as client, api.state.database.session_factory() as db:
        kid=child.__wrapped__(client,family_headers.__wrapped__())
        ops,actor,detail=_published(db,kid)
        original=read_content_part(db,actor.family_id,actor.child_id,detail.content_id)
        def state():
            rows=[db.scalar(select(func.count()).select_from(m)) for m in
                  (ContentRevision,ContentPart,AggregateEdit,DefinitionMap,
                   LearningRecord,KnowledgeOccurrence,ReviewItem)]
            return (aggregate_view(db,actor,"batch",1,detail.aggregate_id).draft_revision,rows)
        def write(key,boundary):
            change=_draft_change(detail,action="edit",name=detail.name,goal=detail.goal,
                boundary=boundary,subject_id=detail.subject_id,content=original.content,
                focus=original.observed_points)
            save_draft(db,ops,actor,"batch",detail.aggregate_id,key,change)
        before=state()
        try:
            write("copy-bad-02","https://example.invalid")
        except ConflictError:
            assert state()==before
            print("copy rejected, draft revision and seven row counts unchanged")
        else:
            raise AssertionError("invalid overlay admitted")
        write("copy-good-02","a < b 且 c > d")
        after=state()
        assert after[0]==before[0]+1 and after[1][3:]==before[1][3:]
        print("legal comparison saved, no new definitions or formal records")
PY
```

退出 0。使用真实合成学习提案、教育草稿保存函数和 SQLite 事务。拒绝覆盖后原草稿版本、内容、分片、草稿修改、映射、学习、发生、复习共七个计数不变。合法比较式新增一版草稿，未新增映射、学习、发生或复习。未对外通信。

## 共享文本规则的局部复现

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from push_kids.knowledge.content_templates import validate_content,content_parts,read_content_view
from tests.unit.test_knowledge_content_templates import math
for expr in ("AB<CD and EF>GH", "1<x and x=2", "a<b and c=2", "1<x and x=2，y>0", "1 < x and x = 2，y > 0"):
    try:
        value=validate_content(math("比较",[expr]))
        part,=content_parts(value,content_id="c",revision=1,source_ids=["s"])
        assert read_content_view(part.model_dump()).content.conditions==[expr]
    except ValueError:
        print("rejected",expr)
    else:
        print("preserved",expr)
PY
```

退出 0。顺序为保留、保留、保留、拒绝、保留。第四项仍是 EDU00-I01，脚本仅报告现象。
