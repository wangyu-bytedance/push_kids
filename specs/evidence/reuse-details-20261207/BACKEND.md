---
created: "2026-12-07"
updated: "2026-12-07"
type: evidence
status: verified-local
owner: backend implementation slice
---

# Read-only material API evidence

- Evidence ID: EVD-20261207-REUSE-DETAILS-BACKEND-01
- Requirement: [approved Spec](../../rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md), REUSE-DETAILS-SPEC-01 / REUSE-DETAILS-ARCH-01, R-03/R-04/R-05 and backend part of R-07.
- Base: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`; unrelated existing maintenance code/docs and concurrent frontend edits preserved.
- subject_revision: final five-file SHA-256 snapshot below; result: passed for this local backend slice.
- Environment: local macOS arm64, Python 3.12.11, SQLAlchemy 2.0.52, SQLite 3.50.4; existing Docker MySQL 5.7.44, disposable fixture-created `coverage_case_*` databases migrated to head and dropped per case.
- Scope: local implementation/test evidence only. No production write, schema change, release/deployment or frontend operation.

## Changes and agreed wire contract

`knowledge/review_details.py` owns read-only material paging. The router adds exactly two GET delegates. Both return `{items, next_cursor, read_only, name, subject_name}`. Knowledge requests return zero or one material, a continuation token when another exists, and current resolved knowledge name/subject. Single-material requests return one material and null continuation. `read_only` follows the existing actor role and child-active rules. Both reuse `knowledge_scope` / `material_scope`, `material_view` and the platform cursor codec; the existing material content contracts validate rule/point count, field lengths, unique identifiers and retained-rule links. The serializer returns complete rule/example text or an explicit 409 content-unavailable error, including response byte overflow.

Knowledge material ordering is `created_at DESC, id DESC`, SQL `LIMIT 2`; cursors bind family, child, requested/resolved knowledge, page version and upper/current id/date/revision/edit_version. Both anchors are verified with a two-ID bounded lookup containing only anchor columns. Invalid transport/shape/scope is 400; missing/moved/edited anchors are 409. Newer insertions do not enter an existing window; unread material edits are read at their current version. No history total/count, generation, retry, edits, learning/progress/selection or writes are added.

## Red and Baseline

1. Before production editing, `uv run pytest tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_review_inventory.py -q` returned **29 PASS / 1 FAIL** in 6.14s. The old `test_review_selection_seeks_by_topic_and_rotates_with_growing_bank` failed while creating a submission (404 instead of 202). This is retained as a baseline failure; it is not the feature Red.
2. `uv run pytest tests/integration/test_review_details.py::test_material_details_http_paging_and_zero_writes -q --tb=short` returned **1 FAIL**: the new knowledge material endpoint returned routing 404 instead of 200. This was repeated with the material-enabled fixture before production editing, together with the prior baseline case: **1 expected new-feature FAIL / 1 old-test PASS**. The actual missing route is the honest Red.
3. Initial implementation run returned **16 PASS / 5 FAIL**. Four test assertions incorrectly addressed the existing nested error envelope; one purported oversize fixture was actually below the budget. Tests were corrected to assert `error.message` and use valid-length control characters whose JSON escaping really exceeds 65,536 wire bytes. These fixture errors are not counted as behavior Red. Subsequent new suite: **21 PASS**.
4. An intermediate combined run had **51 PASS / 1 fixture FK FAIL** in the new in-memory app. Its inherited notification scheduler remained enabled on a shared SQLite StaticPool connection. New fixtures now explicitly disable both workers and the unrelated scheduler. The adjacent old material fixture still inherits an enabled scheduler: a later unconfigured combined run had **55 PASS / 1 setup ERROR**, `sqlite3.OperationalError: not an error` during child creation in the old `test_preparation_masks_known_child_name_and_discards_returned_name`. No unrelated fixture or runtime code was changed. This failure is not hidden by later passes.

## Green / focused verification

| Command / environment | Actual result |
| --- | --- |
| `uv run pytest tests/integration/test_review_details.py tests/performance/test_review_details_scale.py -q -s --tb=short` | 26 PASS / 7.22s on the revision before the final explicit date-range/deep-page additions; full current revision rerun below |
| `uv run pytest tests/integration/test_review_details.py tests/performance/test_review_details_scale.py tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_review_inventory.py -q --tb=short` | 56 PASS / 13.33s before final date-range/deep-page additions; later unconfigured scheduler setup failure preserved above |
| `PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false uv run pytest tests/integration/test_review_details.py tests/performance/test_review_details_scale.py tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_review_inventory.py -q --tb=short` | Final current revision **56 PASS / 15.69s**, zero skips |
| Isolated MySQL URL injected in process memory; material capability true and scheduler false; `uv run pytest tests/integration/test_review_details_mysql.py -q -s --tb=short` | Initial 21 PASS / 72.58s, expanded 26 PASS / 84.51s; final date-range/deep-page revision **26 PASS / 138.68s**, zero skips |
| `uv run ruff check apps/api/src/push_kids/knowledge/review_details.py apps/api/src/push_kids/knowledge/review_router.py tests/integration/test_review_details.py tests/integration/test_review_details_mysql.py tests/performance/test_review_details_scale.py` | PASS |
| Same five paths, `uv run ruff format --check ...` | PASS, 5 files already formatted |
| `uv run mypy apps/api/src/push_kids/knowledge/review_details.py apps/api/src/push_kids/knowledge/review_router.py` | PASS, 2 source files |
| `uv run python tools/check_architecture.py` | PASS: policies=5, modules=204, runtime/lazy DAG; shared-workspace state at command time |
| `git diff --check -- apps/api/src/push_kids/knowledge/review_router.py` | PASS |

The MySQL launcher reads only the existing local container's internal environment and bound local port, builds the disposable test URL in memory, and passes it as a subprocess environment variable. No credential/connection string is printed or written to this evidence. Test fixtures upgrade and drop a distinct database for every case. Normal configured MySQL run has no skips.

## Contract / scale findings

- Actual HTTP routing, manager/editor/viewer, archived, deleting, foreign-family, same-family sibling exclusion, missing material, supersession resolution and stale old material, visible draft and hidden failed submission, disabled capability.
- Four material statuses, empty collection, one material/page, terminal page and stable equal-timestamp ID ordering; upper/current revision, edit_version, timestamp, deletion and scope changes all reject stale continuation. Malformed, empty, overlong, wrong-knowledge and malformed-anchor cursors reject with 400. New insertion and unread edit behavior are asserted independently.
- Invalid JSON/list shape, invalid field, 13 rules/points, dangling rule links and duplicate point IDs reject explicitly. Maximum valid 12-rule/12-point emoji content is returned intact. JSON-escaped valid-length content over the response budget returns 409 rather than truncating.
- Across all successful material GETs the engine event capture accepts SELECT statements only: zero application DML/DDL. Existing question APIs remain in the adjacent regression suite.
- Scale fixture adds 5,000 same-topic and 5,000 other-topic histories to three material records. Actual HTTP SELECT counts: first=2, continuation=3, single=2, independent of history size. Response bytes were 983/983/996/525 for baseline/large first/continuation/single; deep last page 381 bytes. These are local actor-path counts; shared authentication infrastructure remains unchanged.
- SQLite actual continuation `EXPLAIN QUERY PLAN`: `SEARCH knowledge_review_materials USING INDEX ix_kreview_knowledge (family_id=? AND child_id=? AND knowledge_id=? AND created_at<?)` and primary-key `learning_submissions` LEFT JOIN; no material scan or temporary B-tree. Anchor lookup is independently checked for absence of material scan.
- MySQL actual recent continuation: `knowledge_review_materials` uses `ix_kreview_knowledge`, `type=ref`, tenant/child/knowledge prefix key_len=615, no filesort; submission uses primary `eq_ref`, rows=1. The recent-page optimizer estimate is approximately 5,000 matching rows, not a measured materialization count; SQL LIMIT is 2. Final actual deep last-page EXPLAIN passes `type=range` / at most two estimated material rows; anchor lookup independently passes indexed access / at most two estimated material rows.

## Initial slice snapshot SHA-256

| Path | SHA-256 |
| --- | --- |
| `apps/api/src/push_kids/knowledge/review_details.py` | `dda5cedf9da604a6615214ac7c207f12f7e5417186285f1775bee48a848d6903` |
| `apps/api/src/push_kids/knowledge/review_router.py` | `77443e1805347f6db9b01f56894e28c313b8fbafd6db31ea8be16848beb8b7f5` |
| `tests/integration/test_review_details.py` | `79bb99d98c0adc9775ba4fbf7b9512b10f90ff2a5f683db2cc3c4a20205b1dfe` |
| `tests/integration/test_review_details_mysql.py` | `23c0976aa896a8628341474d7f3ca87031100d61780c1a5a546955d05bdd067c` |
| `tests/performance/test_review_details_scale.py` | `4f0da517bbe8c109f08d1ff8565797998546177ff841ea2a488e2a81c5177fbc` |

## Release diagnostic correction

The initial isolated MySQL command explicitly enabled the material capability in its process environment. The combined release run did not enable it, exposing that this new test module inherited the default-off fixture. A dedicated Red with the outer flag explicitly false reproduced HTTP 404 / `复习资料未启用` ([log](mysql-fixture-red.log)). An earlier attempt used a nonexistent base database and failed during setup; it is retained separately as [invalid setup trial](mysql-fixture-trial-unknown-db.log) and is not the Red.

Within the approved R03 test scope, `test_review_details_mysql.py::app` now enables the capability through its own monkeypatch and delegates to the existing disposable MySQL fixture. No assertions, production code, runtime default, database contract, or release timeout changed. With the outer environment explicitly false, all **26 PASS / 0 skip / 109.03s** ([log](mysql-fixture-green.log), [result](mysql-fixture-green-result.json)). Targeted Ruff check/format pass. Independent snapshot05 review **APPROVE**, zero new confirmed findings; the reviewer verified flag/yield/teardown restoration in memory and independently ran Ruff, but did not rerun MySQL. The original combined run remains a failed diagnostic; this targeted pass does not relabel unrelated failures or authorize release.

## Handoff and current closure

The reviewed test-only fixture revision SHA-256 is `5b836d21d375b17c6286b50d3b00ae9c81af0361a37a7b5c4e3bb885ca0570fc`; the initial table above remains historical. Both production files retain their initial hashes.

At the initial slice handoff, full suites, native evidence, review, documentation, and release were owned by the primary agent. Their current results are recorded in the [implementation EVD](../EVD-20261207-REUSE-REVIEW-DETAILS-IMPLEMENTATION.md), including the separate combined MySQL release diagnostic and remaining gates. The Spec remains APPROVED/active until matching cloud delivery. This backend slice made no production data or Schema writes. The pre-existing notification-scheduler race is outside this slice; later failures must remain visible.
