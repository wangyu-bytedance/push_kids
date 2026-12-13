"""Isolated SQLite or disposable MySQL cases for the ordered knowledge index."""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from push_kids.knowledge import ordered_collections as lists
from push_kids.knowledge.catalog_contracts import CanonicalDefinition, KnowledgeScope
from push_kids.knowledge.content_contracts import Hanzi
from push_kids.knowledge.content_models import (
    ContentPart,
    ContentRevision,
    KnowledgeList,
    ListMember,
    ListOccurrence,
)
from push_kids.knowledge.curriculum_directory_contracts import BookSnapshot, DirectoryScope
from push_kids.knowledge.identity import canonical_identity_key, definition_signature
from push_kids.knowledge.identity_models import DefinitionMap, KnowledgeConceptDefinition
from push_kids.persistence.models import (
    Base,
    Child,
    KnowledgeItem,
    KnowledgeOccurrence,
    LearningRecord,
    LearningSubmission,
    Subject,
)
from push_kids.platform.database import begin_sqlite_write
from push_kids.platform.errors import ConflictError, NotFoundError
from push_kids.platform.time import utcnow
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

SCOPE = KnowledgeScope(family_id="f", child_id="a", subject_id="zh", subject_name="语文")
BOOK = BookSnapshot(
    subject_id="zh",
    preference_revision=1,
    academic_year=2026,
    term="上",
    option_id="a" * 64,
    directory_revision="b" * 64,
    book=DirectoryScope(
        subject="语文",
        grade=1,
        edition_id="v1",
        edition_revision="1",
        volume="上",
        catalog_revision="1",
        publisher="合成",
        edition_name="合成册",
        starting_grade="一年级",
    ),
)


@pytest.fixture
def engine(tmp_path):
    # Only the database created here may be touched. The ordinary run never consults a live DB.
    mysql = os.environ.get("PUSH_KIDS_TEST_MYSQL_URL")
    if mysql:
        url = make_url(mysql)
        name = "edu02_" + uuid4().hex
        server = create_engine(url.set(database=None))
        with server.begin() as db:
            assert db.exec_driver_sql("SELECT VERSION()").scalar().startswith("5.7.")
            db.exec_driver_sql(f"CREATE DATABASE {name} CHARACTER SET utf8mb4")
        engine = create_engine(url.set(database=name))
    else:
        engine = create_engine(f"sqlite:///{tmp_path / 'lists.sqlite'}")

        @event.listens_for(engine, "connect")
        def fk(conn, record):
            conn.execute("PRAGMA foreign_keys=ON")

    try:
        models = [
            Child,
            Subject,
            LearningSubmission,
            LearningRecord,
            KnowledgeItem,
            KnowledgeOccurrence,
            KnowledgeConceptDefinition,
            DefinitionMap,
            ContentRevision,
            ContentPart,
            KnowledgeList,
            ListMember,
            ListOccurrence,
        ]
        Base.metadata.create_all(engine, tables=[m.__table__ for m in models])
        with Session(engine) as db:
            db.add_all(Child(id=c, family_id="f", name="合成") for c in ["a", "b"])
            db.flush()
            db.add(Subject(id="zh", family_id="f", child_id="a", name="语文"))
            db.add(
                LearningSubmission(id="batch", family_id="f", child_id="a", occurred_at=utcnow())
            )
            db.flush()
            db.add(
                LearningRecord(
                    id="r",
                    family_id="f",
                    child_id="a",
                    subject_id="zh",
                    submission_id="batch",
                    summary="合成",
                    source="manual",
                    occurred_at=utcnow(),
                )
            )
            db.commit()
        yield engine
    finally:
        engine.dispose()
        if mysql:
            with server.begin() as db:
                db.exec_driver_sql(f"DROP DATABASE {name}")
            server.dispose()


def add(db, i, char="清", *, event_id=None):
    knowledge_id = f"k{i}"
    if event_id is None:
        d = CanonicalDefinition(
            scope_key="public",
            subject_name="语文",
            kind="hanzi",
            code=f"h{i}",
            name=char,
            structured_identity={"character": char},
            source_kind="controlled_rule",
            source_reference="合成",
            revision="v1",
        )
        db.add(
            KnowledgeConceptDefinition(
                id=f"d{i}",
                scope_key="public",
                subject_name="语文",
                target_kind="hanzi",
                concept_code=d.code,
                definition_signature=definition_signature(d),
                structured_identity_json='{"character":"' + char + '"}',
                name=char,
                source_kind="controlled_rule",
                source_reference="合成",
                catalog_revision="v1",
            )
        )
        db.add(
            KnowledgeItem(
                id=knowledge_id,
                family_id="f",
                child_id="a",
                subject_id="zh",
                name=char,
                normalized_name=char,
                identity_key=canonical_identity_key(d),
            )
        )
        db.flush()
        sk = hashlib.sha256(f'["edu-sem-2","语文","hanzi",["{char}"]]'.encode()).hexdigest()
        db.add(
            DefinitionMap(
                scope_key="public",
                subject_name="语文",
                signature_version=1,
                semantic_key=sk,
                concept_id=f"d{i}",
                original_signature=definition_signature(d),
                reviewed=True,
            )
        )
    event_id = event_id or f"o{i}"
    db.add(
        KnowledgeOccurrence(
            id=event_id,
            family_id="f",
            knowledge_item_id=knowledge_id,
            learning_record_id="r",
            occurred_at=utcnow(),
        )
    )
    db.flush()
    content = Hanzi(
        kind="hanzi",
        template_version=1,
        character=char,
        pinyin=[],
        radical=None,
        words=[],
        observed_actions=["认读"],
        confusable_source_ids=[],
    )
    cid = lists.store_content(db, SCOPE, content, source_ids=["s"])
    return dict(
        book=BOOK,
        theme="自然",
        unit=None,
        knowledge_id=knowledge_id,
        occurrence_id=event_id,
        content_id=cid,
    )


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def test_append_replay_and_rollback(engine):
    with Session(engine) as db:
        first = add(db, 1)
        row = lists.read_content_part(db, "f", "a", first["content_id"])
        assert row.content.character == "清"
        with pytest.raises(NotFoundError):
            lists.read_content_part(db, "f", "b", first["content_id"])
        assert lists.append_occurrence(db, SCOPE, **(first | {"theme": None})) is None
        assert not count(db, KnowledgeList)
        lid = lists.append_occurrence(db, SCOPE, **first)
        assert lid and lists.append_occurrence(db, SCOPE, **first) == lid
        assert count(db, ListOccurrence) == 1
        lists.append_occurrence(db, SCOPE, **add(db, 2, "晴"))
        lists.append_occurrence(db, SCOPE, **add(db, 1, event_id="again"))
        assert db.execute(
            select(ListMember.knowledge_id, ListMember.first_order).order_by(ListMember.first_order)
        ).all() == [("k1", 1), ("k2", 2)]
        assert count(db, ListOccurrence) == 3
        db.rollback()
        assert count(db, ListMember) == count(db, ContentRevision) == 0


def test_concurrent_first_appearance(engine):
    with Session(engine) as db:
        a = add(db, 1)
        b = add(db, 1, event_id="again")
        db.commit()
    gate = Barrier(2)

    def write(args):
        with Session(engine) as db:
            gate.wait(timeout=10)
            begin_sqlite_write(db)
            result = lists.append_occurrence(db, SCOPE, **args)
            db.commit()
            return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(write, [a, b]))
    with Session(engine) as db:
        assert ids[0] == ids[1]
        assert count(db, KnowledgeList) == count(db, ListMember) == 1
        assert count(db, ListOccurrence) == 2


def entries(db, lid, **args):
    return lists.list_entries(db, "f", "a", lid, visibility="editor", **args)


def test_scope_revision_and_reactivation(engine, monkeypatch):
    with Session(engine) as db:
        assert not lists.list_summaries(db, "f", "a", visibility="editor").items
        first = add(db, 1)
        second = add(db, 2, "晴")
        lid = lists.append_occurrence(db, SCOPE, **first)
        lists.append_occurrence(db, SCOPE, **second)
        for foreign in (("other", "a"), ("f", "b")):
            with pytest.raises(NotFoundError):
                lists.list_entries(db, *foreign, lid, visibility="editor")
        for change in (dict(knowledge_id="k2"), dict(occurrence_id="o2")):
            with pytest.raises(NotFoundError):
                lists.append_occurrence(db, SCOPE, **(first | change))
        with pytest.raises(ConflictError):
            lists.append_occurrence(db, SCOPE, **(first | dict(content_id=second["content_id"])))
        assert count(db, ListOccurrence) == 2

        alt = BOOK.model_copy(update={"directory_revision": "c" * 64})
        other = lists.append_occurrence(db, SCOPE, **(first | {"book": alt}))
        assert other != lid
        groups = lists.list_summaries(db, "f", "a", visibility="editor", limit=1)
        more = lists.list_summaries(db, "f", "a", visibility="editor", cursor=groups.next_cursor)
        assert sorted(g.entry_count for g in groups.items + more.items) == [1, 2]
        assert more.next_cursor is None
        page = entries(db, lid, limit=1)
        assert page.items[0].canonical_id == "d1"
        with pytest.raises(ValueError):
            entries(db, other, cursor=page.next_cursor)
        with pytest.raises(ValueError):
            lists.list_entries(db, "f", "a", lid, visibility="viewer", cursor=page.next_cursor)
        with pytest.raises(ValueError):
            lists.list_summaries(
                db, "f", "a", visibility="editor", subject_id="zh", cursor=groups.next_cursor
            )
        for invalid in (0, 51, True):
            with pytest.raises(ValueError):
                entries(db, lid, limit=invalid)
        for bad in ("", "invalid", "x" * 1501):
            with pytest.raises(ValueError):
                entries(db, lid, cursor=bad)

        monkeypatch.setattr(lists.secrets, "randbelow", lambda top: top - 1)
        selected = lists.sample_entries(db, "f", "a", lid)
        assert [s.name for s in selected] == ["晴"]
        monkeypatch.setattr(lists.secrets, "randbelow", lambda top: 0)
        assert lists.sample_entries(db, "f", "a", lid, previous=selected) == selected
        lists.remove_occurrence(db, SCOPE, list_id=lid, occurrence_id="o1")
        with pytest.raises(ValueError):
            entries(db, lid, cursor=page.next_cursor)
        with pytest.raises(ValueError):
            lists.list_summaries(db, "f", "a", visibility="editor", cursor=groups.next_cursor)
        assert [s.name for s in lists.sample_entries(db, "f", "a", lid)] == ["晴"]
        assert [e.name for e in entries(db, other).items] == ["清"]
        lists.append_occurrence(db, SCOPE, **add(db, 1, event_id="again"))
        assert [e.first_confirmed_order for e in entries(db, lid).items] == [1, 2]
        assert count(db, KnowledgeOccurrence) == 3
        assert not db.deleted and not db.dirty


def test_real_page_budget_and_tail(engine):
    with Session(engine) as db:
        for i in range(51):
            lid = lists.append_occurrence(db, SCOPE, **add(db, i, chr(0x4E00 + i)))
        db.commit()
        statements = []

        @event.listens_for(engine, "before_cursor_execute")
        def received(conn, cursor, stmt, args, context, many):
            statements.append(stmt)

        for size in (20, 50):
            statements.clear()
            page = entries(db, lid, **({"limit": size} if size != 20 else {}))
            assert len(page.items) == size and page.next_cursor
            assert [e.first_confirmed_order for e in page.items] == list(range(1, size + 1))
            assert len(statements) <= 8 and len(page.model_dump_json().encode()) + 34 <= 65536
            statements.clear()
            last = entries(db, lid, cursor=page.next_cursor, limit=50)
            assert not last.next_cursor and last.items[-1].first_confirmed_order == 51
            assert len(statements) <= 8 and all(
                s.lstrip().upper().startswith("SELECT") for s in statements
            )
        db.rollback()
        lists.append_occurrence(db, SCOPE, **add(db, 51, "萤"))
        with pytest.raises(ValueError):
            entries(db, lid, cursor=page.next_cursor)


def test_content_integrity_and_no_guessing(engine):
    with Session(engine) as db:
        args = add(db, 1)
        assert (
            lists.append_occurrence(
                db,
                SCOPE,
                **(
                    args
                    | {
                        "book": BOOK.model_copy(
                            update={"book": BOOK.book.model_copy(update={"edition_revision": None})}
                        )
                    }
                ),
            )
            is None
        )
        with pytest.raises(NotFoundError):
            lists.append_occurrence(db, SCOPE.model_copy(update={"child_id": "b"}), **args)
        assert not count(db, ListMember)
        with pytest.raises(ValueError):
            lists.read_content_part(db, "f", "a", args["content_id"], part=True)
        with pytest.raises(NotFoundError):
            lists.read_content_part(db, "f", "a", args["content_id"], part=2)
        db.scalar(select(ContentRevision)).revision = 2
        with pytest.raises(ConflictError):
            lists.read_content_part(db, "f", "a", args["content_id"])


def test_issued_page_query_uses_index_even_with_hidden_history(engine):
    with Session(engine) as db:
        lid = lists.append_occurrence(db, SCOPE, **add(db, 1))
        group = db.get(KnowledgeList, lid)
        queries = []

        @event.listens_for(engine, "before_cursor_execute")
        def trace(conn, cursor, statement, params, context, many):
            if statement.startswith("SELECT"):
                queries.append((statement, params))

        for n in (1, 100, 10000):
            for start in range(group.next_order, n + 1, 500):
                indices = range(start, min(n + 1, start + 500))
                db.execute(
                    KnowledgeItem.__table__.insert(),
                    [
                        dict(
                            id=f"hidden{i}",
                            family_id="f",
                            child_id="a",
                            subject_id="zh",
                            name="历史",
                            normalized_name="历史",
                            identity_key=f"legacy:{i}",
                        )
                        for i in indices
                    ],
                )
                db.execute(
                    ListMember.__table__.insert(),
                    [
                        dict(
                            id=f"m{i}",
                            family_id="f",
                            child_id="a",
                            list_id=lid,
                            knowledge_id=f"hidden{i}",
                            first_order=i,
                            active=False,
                        )
                        for i in indices
                    ],
                )
            group.next_order = n + 1
            group.revision += 1
            db.flush()
            queries.clear()
            page = entries(db, lid)
            assert [e.name for e in page.items] == ["清"] and not page.next_cursor
            assert len(queries) <= 8
            page_sql, page_args = next(
                (s, p)
                for s, p in queries
                if s.startswith("SELECT edu_list_members.id ") and "knowledge_items" not in s
            )
            sql, args = next((s, p) for s, p in queries if "FROM edu_list_occurrences " in s)
            assert "LIMIT" in sql and "LIMIT" in page_sql
            explain = "EXPLAIN QUERY PLAN " if engine.dialect.name == "sqlite" else "EXPLAIN "
            seek = db.connection().exec_driver_sql(explain + page_sql, page_args).mappings().all()
            details = db.connection().exec_driver_sql(explain + sql, args).mappings().all()
            if n == 10000:
                if engine.dialect.name == "sqlite":
                    assert "ix_edu_list_members_page" in str(seek)
                    assert "TEMP B-TREE" not in str(seek)
                    assert "SEARCH edu_list_occurrences USING INDEX" in str(details)
                    assert "member_id=?" in str(details)
                else:
                    keys = {r["table"]: r["key"] for r in [*details, *seek]}
                    assert keys["edu_list_members"] == "ix_edu_list_members_page"
                    assert keys["edu_list_occurrences"] == "uq_edu_list_occurrences_event"


def _summary_fixture(db, n, skew):
    # Physical rows for this read projection only. Other tenants sort before the requested page.
    db.add(Child(id="z", family_id="other", name="合成"))
    db.flush()
    expected = []
    for family, child, subject, size in [
        ("other", "z", "aa", min(n, 100)),
        ("f", "b", "bb", min(n, 100)),
        ("f", "a", "en", 1),
        ("f", "a", "zh", n),
    ]:
        scope = dict(family_id=family, child_id=child, subject_id=subject)
        if subject != "zh":
            db.add(Subject(id=subject, family_id=family, child_id=child, name="英语"))
            db.flush()
        book = BOOK.model_dump()
        book["subject_id"] = subject
        book["book"].update(
            subject="语文" if subject == "zh" else "英语",
            publisher="出" * 80,
            edition_name="版" * 80,
        )
        raw = BookSnapshot.model_validate(book).model_dump_json()
        hot = size if skew and subject == "zh" else 1
        for start in range(0, hot, 500):
            db.execute(
                KnowledgeItem.__table__.insert(),
                [
                    dict(
                        **scope,
                        id=f"{subject}k{i}",
                        name="合成",
                        normalized_name="合成",
                        identity_key=f"legacy:{i}",
                    )
                    for i in range(start, min(start + 500, hot))
                ],
            )
        for start in range(0, size, 500):
            groups, members = [], []
            for i in range(start, min(start + 500, size)):
                lid = f"{subject}{i:05}"
                width = hot if i == 0 else 1
                visible = not skew or i in (0, size - 1) or subject != "zh"
                groups.append(
                    dict(
                        **scope,
                        id=lid,
                        group_digest=hashlib.sha256(lid.encode()).hexdigest(),
                        book=raw,
                        kind="hanzi" if subject == "zh" else "word",
                        theme="课" * 80,
                        unit="组" * 74 + f"{i:05}",
                        next_order=width + 1,
                        revision=width,
                    )
                )
                for j in range(width):
                    members.append(
                        dict(
                            family_id=family,
                            child_id=child,
                            id=f"{lid}m{j}",
                            list_id=lid,
                            knowledge_id=f"{subject}k{j}",
                            active=visible and j % 2 == 0,
                            first_order=j + 1,
                        )
                    )
                if child == "a" and visible:
                    expected.append((subject, lid, (width + 1) // 2))
            db.execute(KnowledgeList.__table__.insert(), groups)
            for k in range(0, len(members), 500):
                db.execute(ListMember.__table__.insert(), members[k : k + 500])
    return expected


def _summary_plans(db, queries, n):
    sqlite = db.get_bind().dialect.name == "sqlite"
    explain = "EXPLAIN QUERY PLAN " if sqlite else "EXPLAIN "
    plans = {}
    for sql, params in queries:
        if "FROM edu_lists" not in sql:
            continue
        phase = "clock" if "sum(" in sql else "page" if "LIMIT" in sql else "anchor"
        assert phase not in plans
        if phase == "clock":
            assert "count(" in sql and "max(" in sql
        else:
            assert sql.count("FROM edu_list_members") == 2
        rows = db.connection().exec_driver_sql(explain + sql, params).mappings().all()
        if sqlite:
            plans[phase] = [r["detail"] for r in rows]
            if n == 10000:
                assert "SCAN edu_list_members" not in str(rows)
                assert "SCAN edu_lists" not in str(rows)
        else:
            plans[phase] = [(r["table"], r["type"], r["key"], r["rows"], r["Extra"]) for r in rows]
            if n == 10000:
                for r in rows:
                    if r["table"] in ("edu_lists", "edu_list_members"):
                        assert r["key"] and r["type"] not in ("ALL", "index"), plans
    return plans


@pytest.mark.parametrize("n", [1, 100, 10000])
@pytest.mark.parametrize("skew", [False, True])
def test_list_summary_aggregate_plan_and_wire_budget(engine, n, skew):
    import tracemalloc
    from time import perf_counter_ns

    from push_kids.knowledge.education_router import _response

    with Session(engine) as db:
        expected = _summary_fixture(db, n, skew)
        queries = []

        @event.listens_for(engine, "before_cursor_execute")
        def trace(conn, cursor, statement, params, context, many):
            if statement.startswith("SELECT"):
                queries.append((statement, params))

        for subject in (None, "zh"):
            wanted = [row for row in expected if subject is None or row[0] == subject]
            for limit in (1, 20, 50):
                token = None
                position = 0
                page_no = 0
                # Walk sparse tails and small sets completely. Bound the dense 10k walk.
                while True:
                    queries.clear()
                    tracemalloc.start()
                    try:
                        start = perf_counter_ns()
                        page = lists.list_summaries(
                            db,
                            "f",
                            "a",
                            visibility="editor",
                            subject_id=subject,
                            limit=limit,
                            cursor=token,
                        )
                        size = len(_response(lambda page=page: page).body)
                        elapsed_us = (perf_counter_ns() - start) // 1000
                        _, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    # Local allocation regression canary, independent of the wire contract.
                    assert peak < 16 * 1024 * 1024
                    actual = [(i.subject_id, i.list_id, i.entry_count) for i in page.items]
                    assert 0 < len(actual) <= limit and size <= 65536
                    assert actual == wanted[position : position + len(actual)]
                    if limit == 50 and len(wanted) - position >= 50:
                        assert len(actual) < 50
                    assert len(queries) <= 8
                    if position == 0 or (limit == 1 and position == 1):
                        plans = _summary_plans(db, queries, n)
                        assert set(plans) == (
                            {"clock", "page", "anchor"} if token else {"clock", "page"}
                        )
                        if limit == 1:
                            print("EDU02-PLAN", n, skew, subject, bool(token), plans)
                    print(
                        "EDU02-PAGE",
                        n,
                        skew,
                        subject,
                        limit,
                        position,
                        len(actual),
                        size,
                        len(queries),
                        peak,
                        elapsed_us,
                    )
                    position += len(actual)
                    token = page.next_cursor
                    assert bool(token) == (position < len(wanted))
                    page_no += 1
                    if token is None or (not skew and (limit == 1 or n == 10000) and page_no == 2):
                        break


def test_reviewed_binding_and_replay_cannot_be_forged(engine):
    with Session(engine) as db:
        args = add(db, 1)
        mapping = db.scalar(select(DefinitionMap))
        mapping.reviewed = False
        with pytest.raises(ConflictError):
            lists.append_occurrence(db, SCOPE, **args)
        assert not count(db, ListMember)
        mapping.reviewed = True
        lid = lists.append_occurrence(db, SCOPE, **args)
        pick = lists.sample_entries(db, "f", "a", lid)
        lists.remove_occurrence(db, SCOPE, list_id=lid, occurrence_id=args["occurrence_id"])
        with pytest.raises(ConflictError):
            lists.sample_entries(db, "f", "a", lid, previous=pick)
        assert not entries(db, lid).items
        assert not lists.list_summaries(db, "f", "a", visibility="editor").items


def test_v2_word_uses_confirmed_order_not_sheet_order(engine):
    from push_kids.knowledge.content_contracts import Word

    with Session(engine) as db:
        for n, lemma in enumerate(("小河", "大山"), 1):
            payload = Word(
                kind="word",
                template_version=1,
                language="zh",
                lemma=lemma,
                sense="地貌",
                proper_name=False,
                part_of_speech=None,
                pronunciation=None,
                collocations=[],
                example=None,
                translation=None,
                unit="单元一",
                theme=None,
                order=3 - n,
            )
            key = hashlib.sha256(
                f'["edu-sem-2","语文","word",["zh","{lemma}","地貌",null,false]]'.encode()
            ).hexdigest()
            signature = hashlib.sha256(f'["edu-def-2","public","{key}"]'.encode()).hexdigest()
            db.add(
                KnowledgeConceptDefinition(
                    id=f"d{n}",
                    scope_key="public",
                    subject_name="语文",
                    target_kind="word",
                    concept_code=f"w{n}",
                    definition_signature=signature,
                    structured_identity_json="{}",
                    name=lemma,
                    source_kind="controlled_rule",
                    source_reference="合成",
                    catalog_revision="v2",
                )
            )
            db.add(
                KnowledgeItem(
                    id=f"k{n}",
                    family_id="f",
                    child_id="a",
                    subject_id="zh",
                    name=lemma,
                    normalized_name=lemma,
                    identity_key="cn2:" + signature,
                )
            )
            db.flush()
            db.add(
                DefinitionMap(
                    scope_key="public",
                    subject_name="语文",
                    signature_version=2,
                    semantic_key=key,
                    concept_id=f"d{n}",
                    original_signature=signature,
                    reviewed=True,
                )
            )
            db.add(
                KnowledgeOccurrence(
                    id=f"o{n}",
                    family_id="f",
                    knowledge_item_id=f"k{n}",
                    learning_record_id="r",
                    occurred_at=utcnow(),
                )
            )
            cid = lists.store_content(db, SCOPE, payload, source_ids=["s"])
            lid = lists.append_occurrence(
                db,
                SCOPE,
                book=BOOK,
                unit="单元一",
                theme=None,
                knowledge_id=f"k{n}",
                occurrence_id=f"o{n}",
                content_id=cid,
            )
        assert [(e.name, e.first_confirmed_order) for e in entries(db, lid).items] == [
            ("小河", 1),
            ("大山", 2),
        ]


def test_filter_rechecks_subject_and_archive_allows_history_only(engine):
    with Session(engine) as db:
        first = add(db, 1)
        lid = lists.append_occurrence(db, SCOPE, **first)
        db.commit()
        with pytest.raises(NotFoundError):
            lists.list_summaries(db, "f", "a", visibility="viewer", subject_id="ZH")
        for model, key in ((Subject, "zh"), (Child, "a")):
            db.get(model, key).active = False
            db.commit()
            assert entries(db, lid).items[0].content_id == first["content_id"]
            with pytest.raises(NotFoundError):
                lists.append_occurrence(db, SCOPE, **(first | {"theme": "另一个主题"}))
            assert count(db, KnowledgeList) == 1
            db.get(model, key).active = True
            db.commit()


def test_education_gets_scope_caps_and_wire(engine):
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse
    from fastapi.testclient import TestClient
    from push_kids.knowledge.education_router import build_router
    from push_kids.platform.context import RequestContext, request_context
    from push_kids.platform.dependencies import get_db
    from push_kids.platform.errors import AppError

    with Session(engine) as db:
        first = add(db, 1)
        lid = lists.append_occurrence(db, SCOPE, **first)
        lists.append_occurrence(db, SCOPE, **add(db, 2, "晴"))
        db.commit()

    def session():
        with Session(engine) as db:
            yield db

    enabled = False
    actor = RequestContext("f", None, None, None, role="viewer")
    app = FastAPI()
    app.dependency_overrides[get_db] = session
    app.dependency_overrides[request_context] = lambda: actor
    app.include_router(build_router(enabled=lambda req: enabled), prefix="/api/v1")

    @app.exception_handler(AppError)
    async def handle(_, exc):
        return JSONResponse({"code": exc.code}, status_code=exc.status_code)

    root = "/api/v1/children/a/education"
    content = f"{root}/content/{first['content_id']}"
    groups = f"{root}/lists"
    page = f"{groups}/{lid}/entries"
    with TestClient(app) as client:
        assert client.get(content).status_code == 409
        client.headers["X-Client-Capabilities"] = "empty-day-v1, education-2"
        assert client.get(groups).status_code == 409
        enabled = True

        def get(path, **params):
            response = client.get(path, params=params)
            assert response.status_code == 200
            assert response.headers["cache-control"] == "no-store"
            assert len(response.content) <= 65536
            assert response.json()["schema_version"] == "edu.2"
            return response.json()["data"]

        assert get(content)["content"]["character"] == "清"
        assert get(groups, subject_id="zh")["items"][0]["entry_count"] == 2
        token = get(page, limit=1)["next_cursor"]
        assert get(page, cursor=token)["items"][0]["name"] == "晴"
        for path in (content, groups, page):
            assert client.get(path.replace("/a/", "/b/")).status_code == (
                200 if path == groups else 404
            )
            assert client.get(path + "?family_id=f").status_code == 422
            assert client.post(path).status_code == 405
        assert get(groups.replace("/a/", "/b/"))["items"] == []
        for suffix in ("?part=0", "?part=81", "?part=1&part=2", "?part=1.0"):
            assert client.get(content + suffix).status_code == 422
        for suffix in ("?limit=51", "?limit=0", "?limit=1.0", "?offset=1"):
            assert client.get(groups + suffix).status_code == 422
        assert client.get(groups + "?subject_id=ZH").status_code == 404
        assert client.get(page + "?cursor=wrong").json()["code"] == "invalid_cursor"
        actor = RequestContext("f", None, None, None, role="editor")
        assert client.get(page, params={"cursor": token}).status_code == 422
        actor = RequestContext("else", None, None, None, role="viewer")
        for path in (content, groups, page):
            assert client.get(path).status_code == 404
    with Session(engine) as db:
        assert count(db, ListOccurrence) == count(db, KnowledgeOccurrence) == 2


def test_purge_education_only_removes_frozen_scope_in_callers_transaction(engine):
    with Session(engine) as db:
        first = add(db, 1)
        lists.append_occurrence(db, SCOPE, **first)
        lists.append_occurrence(db, SCOPE, **(first | {"theme": "共享内容"}))
        db.add(Child(id="c", family_id="other", name="合成", deleting=True))
        db.flush()
        for family, child in (("f", "b"), ("other", "c")):
            row = ContentRevision(
                id=f"extra-{child}",
                family_id=family,
                child_id=child,
                revision=1,
                kind="hanzi",
                template_version=1,
                digest="a" * 64,
                part_count=1,
            )
            db.add(row)
            db.flush()
            db.add(
                ContentPart(family_id=family, child_id=child, content_id=row.id, part=1, value="{}")
            )
        db.get(Child, "a").deleting = True
        db.commit()

        def counts():
            return tuple(
                count(db, m)
                for m in (
                    ListOccurrence,
                    ListMember,
                    KnowledgeList,
                    ContentPart,
                    ContentRevision,
                    KnowledgeOccurrence,
                    KnowledgeItem,
                    DefinitionMap,
                )
            )

        before = (2, 2, 2, 3, 3, 1, 1, 1)
        for wrong in (("other", "a"), ("F", "a"), ("f", "A"), ("F", None), ("f ", None)):
            lists.purge_education(db, *wrong)
            assert counts() == before
        for invalid in (("", None), ("f", "")):
            with pytest.raises(ValueError):
                lists.purge_education(db, *invalid)
        db.info["education_schema_ready"] = False
        lists.purge_education(db, "f", "a")
        assert counts() == before
        db.info["education_schema_ready"] = True
        lists.purge_education(db, "f", "a")
        assert counts() == (0, 0, 0, 2, 2, 1, 1, 1)
        db.rollback()
        assert counts() == before
        lists.purge_education(db, "f", "a")
        lists.purge_education(db, "f", "a")
        assert counts() == (0, 0, 0, 2, 2, 1, 1, 1)
        db.commit()
        lists.purge_education(db, "f", None)
        assert counts() == (0, 0, 0, 1, 1, 1, 1, 1)
        assert db.scalar(select(ContentRevision.id)) == "extra-c"


def test_load_complete_poem_checks_digest_in_one_bounded_page(engine):
    from push_kids.knowledge.content_templates import validate_content

    value = validate_content(
        dict(
            kind="poem",
            template_version=1,
            title="合成诗",
            author="甲",
            text_version="甲本",
            lines=[
                dict(line_no=i, text="春" * 299 + chr(0x4E00 + i), source_ids=["s"])
                for i in range(1, 81)
            ],
            work_part=None,
            excerpt=True,
        )
    )
    with Session(engine) as db:
        cid = lists.store_content(db, SCOPE, value, source_ids=["s"])
        db.commit()

    statements = []

    @event.listens_for(engine, "before_cursor_execute")
    def received(conn, cursor, stmt, args, context, many):
        if stmt.startswith("SELECT"):
            statements.append(stmt)

    with Session(engine) as db:
        head, complete = lists.read_complete_content(db, "f", "a", cid)
        assert complete == value and head.content != complete and head.part_count == 2
        assert len(statements) <= 3 and "LIMIT" in statements[-1]
        assert lists.read_content_part(db, "f", "a", cid) == head
        with pytest.raises(NotFoundError):
            lists.read_complete_content(db, "f", "b", cid)
        with pytest.raises(NotFoundError):
            lists.read_complete_content(db, "other", "a", cid)
        tail = db.scalar(
            select(ContentPart).where(ContentPart.content_id == cid, ContentPart.part == 2)
        )
        original = tail.value
        tail.value = original.replace("春", "冬", 1)
        assert tail.value != original
        db.flush()
        with pytest.raises(ConflictError):
            lists.read_complete_content(db, "f", "a", cid)
        db.delete(tail)
        db.flush()
        with pytest.raises(ConflictError):
            lists.read_complete_content(db, "f", "a", cid)
        db.rollback()
        assert lists.read_complete_content(db, "f", "a", cid)[1] == value


def test_replay_rechecks_original_content_link_after_new_occurrence(engine):
    with Session(engine) as db:
        first = add(db, 1)
        lid = lists.append_occurrence(db, SCOPE, **first)
        prior = lists.sample_entries(db, "f", "a", lid)
        assert len(prior) == 1 and prior[0].content_id == first["content_id"]
        later = add(db, 1, event_id="a0")
        lists.append_occurrence(db, SCOPE, **later)
        assert first["content_id"] != later["content_id"]
        assert lists.sample_entries(db, "f", "a", lid, previous=prior) == prior
        unrelated = add(db, 2, "晴")
        lists.append_occurrence(db, SCOPE, **unrelated)
        wrong = prior[0].model_copy(update={"content_id": unrelated["content_id"]})
        with pytest.raises(ConflictError):
            lists.sample_entries(db, "f", "a", lid, previous=[wrong])
        lists.remove_occurrence(db, SCOPE, list_id=lid, occurrence_id="o1")
        assert entries(db, lid).items[0].content_id == later["content_id"]
        with pytest.raises(ConflictError):
            lists.sample_entries(db, "f", "a", lid, previous=prior)
        assert count(db, ListMember) == count(db, ListOccurrence) == 2
