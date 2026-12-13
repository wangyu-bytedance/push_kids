"""Run only a fresh, loopback-bound MySQL 5.7 container with synthetic inputs."""

import os
import secrets
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from push_kids.material_analysis import service
from push_kids.material_analysis.contracts import ActorScope, InputBinding
from push_kids.material_analysis.models import Base, MaterialQuestion
from push_kids.material_analysis.queries import NotFoundError, StaleRevision
from push_kids.persistence.models import AgentJob, Child, LearningSubmission
from push_kids.platform.time import utcnow
from sqlalchemy import URL, create_engine, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


def main():
    password = secrets.token_hex(24)

    def docker(*args):
        return subprocess.check_output(
            ["docker", *args], env=dict(os.environ, MYSQL_ROOT_PASSWORD=password), text=True
        ).strip()

    owner = docker(
        "run",
        "--rm",
        "-d",
        "--platform=linux/amd64",
        "--pull=never",
        "-e",
        "MYSQL_ROOT_PASSWORD",
        "-e",
        "MYSQL_DATABASE=edu01",
        "-p",
        "127.0.0.1::3306",
        "--tmpfs",
        "/var/lib/mysql",
        "public.ecr.aws/docker/library/mysql:5.7.44",
        "--character-set-server=utf8mb4",
        "--collation-server=utf8mb4_general_ci",
    )
    try:
        port = int(docker("port", owner, "3306/tcp").split(":")[-1])
        engine = create_engine(
            URL.create(
                "mysql+pymysql",
                username="root",
                password=password,
                host="127.0.0.1",
                port=port,
                database="edu01",
            ),
            hide_parameters=True,
        )
        for _ in range(90):
            try:
                with engine.connect() as conn:
                    print("MySQL", conn.scalar(text("SELECT VERSION()")))
                break
            except OperationalError:
                time.sleep(1)
        else:
            raise RuntimeError("local ephemeral server unavailable")
        names = {
            "children",
            "subjects",
            "families",
            "family_members",
            "wechat_actor_bindings",
            "learning_submissions",
            "agent_jobs",
            "media_objects",
            "submission_media",
        }
        tables = [
            t
            for t in Base.metadata.sorted_tables
            if t.name in names
            or t.name
            in {
                "edu_inputs",
                "edu_questions",
                "edu_fields",
                "edu_books",
                "edu_pages",
                "edu_sources",
                "edu_runs",
            }
        ]
        Base.metadata.create_all(engine, tables=tables)
        family = "family-synthetic"
        now = utcnow().replace(microsecond=0)
        lease = now + timedelta(minutes=5)
        with Session(engine) as db:
            child = Child(name="合成", family_id=family)
            db.add(child)
            db.flush()
            actor = ActorScope(child_id=child.id, family_id=family, actor_id="local")
            sub = LearningSubmission(
                family_id=family,
                child_id=child.id,
                input_text="原文",
                intake_actor="local",
                state="queued",
                occurred_at=now,
                created_at=now,
            )
            db.add(sub)
            db.flush()
            batch = sub.id
            source = InputBinding(
                actor=actor,
                batch_id=batch,
                kind="learning",
                authorization="manual_confirm",
                revision=1,
                proposal_revision=0,
                occurred_at=now,
                created_at=now,
                digest="a" * 64,
            )
            iid = service.freeze_input(db, source, [], text="原文")
            sub.state = "analyzing"
            job = AgentJob(
                submission_id=batch,
                family_id=family,
                state="running",
                attempts=1,
                lease_until=lease,
            )
            db.add(job)
            db.flush()
            jid = job.id
            db.commit()

        def race(action):
            barrier = threading.Barrier(2)

            def update(i):
                with Session(engine) as db:
                    barrier.wait(5)
                    try:
                        action(db)
                        db.commit()
                        return "written"
                    except StaleRevision:
                        db.rollback()
                        return "stale"

            with ThreadPoolExecutor(2) as executor:
                responses = sorted(executor.map(update, range(2)))
            print(responses)
            assert responses == ["stale", "written"]

        race(lambda db: service.bump_cancel(db, actor, batch, 1, expected_cancel_revision=0))
        opts = dict(job_id=jid, attempt=1, lease=lease, shard=1, fingerprint="c" * 64)
        race(
            lambda db: service.reserve_shard(
                db, source, **opts, cost_fen=12, elapsed_ms=1000, input_tokens=30, output_tokens=10
            )
        )
        from push_kids.agent_processing.question_extraction import QuestionLocator
        from push_kids.material_analysis.contracts import LocateBinding

        binding = LocateBinding(
            batch_id=batch,
            revision=1,
            skill="identify-knowledge",
            stage="locate",
            schema_version="edu.2",
            prompt_sha="f" * 64,
            schema_sha="d" * 64,
            shard=1,
            page_keys=["text-1"],
            selection_digest="b" * 64,
        )
        locator = QuestionLocator(
            source, binding, [], "原文", selection_digest="b" * 64, subjects={}
        )
        nodes = [
            locator.locate(
                order=k,
                locator="1",
                statement="原文",
                subject=None,
                status="readable",
                parent=None,
                fragments=[dict(page_key="text-1", role="stem", start=0, end=2, quote="原文")],
            )
            for k in range(1, 21)
        ]
        nodes[1] = locator.locate(
            order=2,
            locator="1",
            statement="原文",
            subject=None,
            status="readable",
            parent=nodes[0],
            fragments=[dict(page_key="text-1", role="stem", start=0, end=2, quote="原文")],
        )
        with Session(engine) as db:
            assert service.publish_shard(db, source, **opts, nodes=nodes)
            db.commit()
            assert not service.publish_shard(db, source, **opts, nodes=nodes)
            assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 20
            assert service.batch_snapshot(db, actor, batch)[1].cancel_revision == 1
            try:
                service.current_batch(db, actor, batch.upper())
            except NotFoundError:
                pass
            else:
                raise AssertionError("collation mismatch")
            plan = (
                db.execute(
                    text(
                        "EXPLAIN SELECT id, reading_order FROM edu_questions "
                        "WHERE family_id=:f AND child_id=:c AND input_id=:i "
                        "ORDER BY reading_order,id LIMIT 21"
                    ),
                    dict(f=family, c=actor.child_id, i=iid),
                )
                .mappings()
                .one()
            )
            print("plan", plan["type"], plan["key"], plan["rows"], plan["Extra"])
            assert plan["key"] is not None
            db.get(Child, actor.child_id).deleting = True
            db.commit()
            service.purge_education(db, family, actor.child_id)
            assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 0
            db.rollback()
            assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 20
            service.purge_education(db, family, actor.child_id)
            db.commit()
            assert db.scalar(select(func.count()).select_from(MaterialQuestion)) == 0
            print("scoped removal rollback and retry verified")
        engine.dispose()
    finally:
        docker("rm", "-f", owner)


if __name__ == "__main__":
    main()
