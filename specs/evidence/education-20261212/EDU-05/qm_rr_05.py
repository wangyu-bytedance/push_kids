"""Synthetic EDU-05 withdrawal probe. Run only with the local MySQL slot assigned."""

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from threading import Event

ROOT = Path(__file__).resolve().parents[4]
IMAGE = "sha256:4bc6bc963e6d8443453676cae56536f4b8156d78bae03c0145cbe47c2aad73bb"


def report(**fields):
    print("QM05 " + json.dumps(fields, sort_keys=True), flush=True)


def docker(*args, **kwargs):
    return subprocess.check_output(
        ["docker", *args], text=True, stderr=subprocess.DEVNULL, **kwargs
    ).strip()


def isolated():
    import pymysql

    assert not os.getenv("DOCKER_HOST") and docker("context", "show") == "desktop-linux"
    assert docker(
        "context", "inspect", "desktop-linux", "--format", "{{.Endpoints.docker.Host}}"
    ).startswith("unix://")
    password = secrets.token_hex(24)
    container = docker(
        "run",
        "--rm",
        "--pull=never",
        "--log-driver=none",
        "--tmpfs",
        "/var/lib/mysql",
        "--publish",
        "127.0.0.1::3306",
        "--env",
        "MYSQL_ROOT_PASSWORD",
        "--env",
        "MYSQL_ROOT_HOST=%",
        "--detach",
        IMAGE,
        env=dict(os.environ, MYSQL_ROOT_PASSWORD=password),
    )
    try:
        address = docker("port", container, "3306/tcp")
        assert re.fullmatch(r"127\.0\.0\.1:[0-9]+", address)
        for _ in range(90):
            try:
                conn = pymysql.connect(
                    host="127.0.0.1",
                    port=int(address.split(":")[1]),
                    user="root",
                    password=password,
                    connect_timeout=2,
                    read_timeout=3,
                )
                break
            except pymysql.MySQLError:
                time.sleep(1)
        else:
            raise RuntimeError("isolated instance not ready")
        with conn, conn.cursor() as cur:
            cur.execute("SELECT VERSION(), @@tx_isolation")
            version, isolation = cur.fetchone()
            assert version.startswith("5.7.44") and isolation == "REPEATABLE-READ"
            report(version=version, isolation=isolation)
        with tempfile.TemporaryDirectory(prefix="qm05-") as tmp:
            env = dict(
                HOME=tmp,
                TMPDIR=tmp,
                PATH=os.environ["PATH"],
                PUSH_KIDS_ENV="test",
                PYTHONPATH=f"{ROOT}:{ROOT}/apps/api/src:{ROOT}/tests/integration",
                PUSH_KIDS_AI_PROVIDER="test",
                PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
                PUSH_KIDS_RUN_WORKER="false",
                PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER="false",
                PUSH_KIDS_TEST_MYSQL_URL=f"mysql+pymysql://root:{password}@{address}/mysql?charset=utf8mb4",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-c",
                    "import runpy,sys; sys.exit(runpy.run_path(sys.argv[1])['run_cases']())",
                    str(Path(__file__).resolve()),
                ],
                env=env,
                cwd=tmp,
                text=True,
                capture_output=True,
                timeout=240,
            )
            for line in result.stdout.splitlines():
                if line.startswith("QM05 "):
                    print(line, flush=True)
            return result.returncode
    finally:
        docker("stop", container)
        for _ in range(30):
            if not docker("ps", "-a", "--filter", "id=" + container, "--format", "{{.ID}}"):
                report(removed=True)
                break
            time.sleep(0.25)
        else:
            raise RuntimeError("isolated instance removal unverified")


def race(engine, first, second):
    """Block A at DBAPI commit, observe B's real binding read and server-side lock wait."""
    from sqlalchemy import event, text

    ready, release, read = Event(), Event(), Event()
    threads = []

    def binding(conn, cursor, sql, params, context, many):
        if "FROM wechat_actor_bindings" in sql and "FOR UPDATE" not in sql:
            driver = conn.connection.driver_connection
            if driver.thread_id() not in threads:
                with driver.cursor() as monitor:
                    monitor.execute("SELECT @@tx_isolation")
                    assert monitor.fetchone()[0] == "REPEATABLE-READ"
                threads.append(driver.thread_id())
                if len(threads) == 2:
                    read.set()

    def pause(conn):
        if (
            threads
            and conn.connection.driver_connection.thread_id() == threads[0]
            and not ready.is_set()
        ):
            ready.set()
            assert release.wait(25)

    event.listen(engine, "after_cursor_execute", binding)
    event.listen(engine, "commit", pause)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(first)
            try:
                if not ready.wait(8):
                    report(first_before_commit=a.result(timeout=2).status_code)
                    raise AssertionError("A did not reach commit")
                b = pool.submit(second)
                assert read.wait(8)
                with engine.connect() as observer:
                    for _ in range(80):
                        waited = observer.scalar(
                            text("""
                            SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS w
                            JOIN information_schema.INNODB_TRX a ON a.trx_id=w.blocking_trx_id
                            JOIN information_schema.INNODB_TRX b ON b.trx_id=w.requesting_trx_id
                            WHERE a.trx_mysql_thread_id=:a AND b.trx_mysql_thread_id=:b
                        """),
                            {"a": threads[0], "b": threads[1]},
                        )
                        if waited:
                            break
                        time.sleep(0.05)
                    assert waited
            finally:
                release.set()
            return a.result(timeout=20), b.result(timeout=20)
    finally:
        event.remove(engine, "commit", pause)
        event.remove(engine, "after_cursor_execute", binding)


def seed(client, app, case, legacy):
    from tests.integration.test_education_mistakes import located, published, uploaded
    from tests.integration.test_mistake_assisted import begin
    from tests.integration.test_mistake_notebook import create
    from tests.integration.test_mistake_review import learn

    headers = {"X-Debug-Actor": "synthetic-" + case}
    family = client.post(
        "/api/v1/families",
        headers=headers | {"Idempotency-Key": "family-" + case},
        json={
            "display_name": "合成家庭",
            "relationship_label": "妈妈",
            "child": {"name": "合成", "grade": "小学二年级", "daily_budget_minutes": 15},
        },
    )
    assert family.status_code == 201
    child = family.json()["children"][0]
    cid = child["id"]
    control = create(client, headers, cid, question="8的分与合：8可以分成3和几？")
    assert learn(client, headers, control).status_code == 200
    if legacy:
        url, result = begin(app, client, headers, cid, "wrong")
        qid = result["saved_ids"][0]
        action_url = url + "/decisions"
        data = {
            "decision": "correct",
            "item_id": result["entries"][0]["item_id"],
            "expected_revision": result["revision"],
        }
    else:
        local = {"X-Family-ID": family.json()["family"]["id"]}
        with contextmanager(uploaded.__wrapped__)(app, client, child, local) as upload:
            _, _, batch, entries = published.__wrapped__(located.__wrapped__(upload))
            from push_kids.mistakes.models import MistakeAttempt

            entry = next(e for e in entries if e.child_id == cid and e.reading_order == 1)
            aid = entry.attempt_id
            attempt = upload[0].get(MistakeAttempt, aid)
            assert attempt.input_id == batch.batch_id
            qid = attempt.question_id
        action_url = f"/api/v1/children/{cid}/education/mistakes/{qid}/attempts/{aid}/actions"
        data = {"action": "withdraw", "confirmed": True, "expected_revision": 1}
    path = f"/api/v1/mistakes/{qid}"
    question = client.get(path, headers=headers).json()
    assert question["revision"] == question["attempt_count"] == 1
    return headers, cid, question, action_url, data


def check(app, client, case):
    from push_kids.mistakes.models import (
        MistakeAttempt,
        MistakeInventory,
        MistakeQuestion,
        MistakeSaveReceipt,
    )
    from push_kids.persistence.models import (
        LearningRecord,
        ReviewFeedback,
        ReviewItem,
        ReviewQueueEntry,
    )
    from sqlalchemy import select, text

    legacy = case.startswith("assisted")
    same_key = case.startswith("same") or case == "different"
    residual = case == "same-rest"
    headers, cid, q, url, data = seed(client, app, case, legacy)
    dbm = app.state.database
    qid, aid = q["id"], q["attempt_id"]
    when = datetime.fromisoformat(q["occurred_at"])
    if case.endswith("early"):
        when -= timedelta(days=1)
    append_data = {
        "subject_id": q["subject_id"],
        "question": q["question"],
        "answer": "追加",
        "occurred_at": when.isoformat(),
        "confirmed_wrong": True,
        "record_another_event": True,
    }
    action_headers = headers | {
        "Idempotency-Key": "withdraw-" + case,
        "X-Client-Capabilities": "education-2, education-2.1",
    }

    def append():
        return client.post(
            f"/api/v1/mistakes/{qid}/attempts",
            json=append_data,
            headers=headers | {"Idempotency-Key": "append-" + case},
        )

    def withdraw(**changes):
        return client.post(url, headers=action_headers, json=data | changes)

    def inventory(db):
        return db.scalar(select(MistakeInventory.version).where(MistakeInventory.child_id == cid))

    def protected(db):
        return [
            db.execute(select(model.__table__).order_by(*model.__table__.primary_key)).all()
            for model in (LearningRecord, ReviewItem, ReviewFeedback, ReviewQueueEntry)
        ]

    if residual:
        assert append().status_code == 201
    with dbm.session_factory() as db:
        before, guard = inventory(db), protected(db)
        assert guard[0] and guard[1]
    first = withdraw if same_key else append
    second = (lambda: withdraw(expected_revision=2)) if case == "different" else withdraw
    a, b = race(dbm.engine, first, second)
    replay = withdraw()
    original = a if same_key else b
    retry_ok = (
        replay.status_code == original.status_code == 200 and replay.json() == original.json()
    )
    conflict = denied = None
    if same_key:
        from push_kids.persistence.models import FamilyMember

        conflict = withdraw(expected_revision=2).status_code
        with dbm.session_factory.begin() as db:
            db.scalars(select(FamilyMember)).one().role = "viewer"
        denied = withdraw().status_code
    with dbm.session_factory() as db:
        question = db.get(MistakeQuestion, qid)
        surviving = list(
            db.scalars(select(MistakeAttempt.id).where(MistakeAttempt.question_id == qid))
        )
        receipts = list(
            db.scalars(
                select(MistakeSaveReceipt.result_json).where(
                    MistakeSaveReceipt.question_id == qid, MistakeSaveReceipt.save_mode == "manual"
                )
            )
        )
        manual_ids = [json.loads(r)["attempt_id"] for r in receipts]
        counts = db.execute(
            text("""
            SELECT COUNT(DISTINCT o.id), COUNT(p.id) FROM edu_operations o
            LEFT JOIN edu_operation_parts p ON p.operation_row_id=o.id AND p.role='response'
            WHERE o.child_id=:cid AND o.resource_id=:aid AND o.command='actOnAttempt'
            AND o.state='committed'
        """),
            {"cid": cid, "aid": aid},
        ).one()
        delta, intact = inventory(db) - before, protected(db) == guard
        rev = question.revision if question else None
        count = question.attempt_count if question else None
        latest = bool(question and manual_ids == [question.latest_id])
        need_manual = not same_key or residual
        expected = (200, 409 if case == "different" else 200) if same_key else (201, 200)
        status = a.status_code, b.status_code
        ok = (
            status == expected
            and (not same_key or (conflict, denied) == (409, 403))
            and retry_ok
            and intact
            and aid not in surviving
            and delta == (1 if same_key else 2)
            and len(manual_ids) == int(need_manual)
            and surviving == manual_ids
            and tuple(counts) == ((0, 0) if legacy else (1, 1))
            and ((rev == 3 and count == 1 and latest) if need_manual else question is None)
            and (not same_key or case == "different" or b.json() == a.json())
        )
        report(
            case=case,
            waited=True,
            http=status,
            sequential_conflict=conflict,
            revoked=denied,
            replay=retry_ok,
            manual=len(manual_ids),
            original_remaining=aid in surviving,
            survivors=len(surviving),
            revision=rev,
            attempt_count=count,
            latest_matches_manual=latest,
            delta=delta,
            root_parts=list(counts),
            protected=intact,
            ok=ok,
        )
        return ok


def run_cases():
    try:
        import pytest
        from fastapi.testclient import TestClient
        from push_kids.bootstrap.education import EducationAccess

        from tests.integration.test_supersession_mysql import app as fixture

        results = []
        for name in (
            "same-last",
            "same-rest",
            "different",
            "edu-early",
            "edu-equal",
            "assisted-early",
            "assisted-equal",
        ):
            report(start=name)
            with (
                pytest.MonkeyPatch.context() as patch,
                contextmanager(fixture.__wrapped__)(Path.cwd() / name, patch) as app,
            ):
                app.state.education_access = EducationAccess(
                    readable=True, allow_attempt_actions=True
                )
                with TestClient(app) as client:
                    results.append(check(app, client, name))
        report(cases=len(results), failed=results.count(False))
        return int(not all(results))
    except Exception as exc:
        report(
            error=type(exc).__name__,
            frames=[
                [Path(f.filename).name, f.lineno]
                for f in traceback.extract_tb(exc.__traceback__)
                if "/site-packages/" not in f.filename
            ],
        )
        return 2


if __name__ == "__main__":
    sys.exit(isolated())
