# Catalog detail database service evidence — 2026-12-07

Scope: approved `CATALOG-DETAILS-SPEC-01` / `CATALOG-DETAILS-ARCH-01`, database service slice only. Implementer `/root/database_backfill`; no production database write, CLI execution, deployment, or frontend acceptance by this agent. Main owner handles content semantics, CLI integration, current-state documentation, independent review and release.

## Implementation and API

- `knowledge/catalog_detail_backfill.py`: transaction-neutral `prepare(db, family_id, child_id, source_digest, targets, *, expected_knowledge_ids)`, `apply(db, manifest, *, selection_guard=None)`, `verify(db, manifest)`, `rollback(db, manifest, *, selection_guard=None)`.
- Targets have `knowledge_id`, `material_id`, complete desired `exam_points`, explicit `questions` patches and `gap_codes`. Existing question patches require `id`, unchanged `exam_point_id` and ordinal; `id: null` inserts into ordinal 1/2. Omitted questions remain unchanged. Existing point IDs/rule IDs remain stable; added points use existing confirmed rule IDs. Original `rules_json` is immutable.
- Manifest contains family/child/source digest, exact expected knowledge IDs, full private knowledge/material/question preimages, proposed after-state, targets and SHA-256 `digest`. The digest is also the batch receipt ID. A re-sealed after-state is re-derived against the closed write contract. Receipt stores only kind/digest/state; no child content/preimages.
- Family/child/source and full set are validated. Current material/question preimages include all columns, revision/edit version and lease. Queued/running material or any lease is refused. Owner locks and `populate_existing` current `FOR UPDATE` reads prevent stale MySQL RR snapshots from overwriting new content.
- Existing question changes require a worksheet-owner `selection_guard(db, family_id, child_id, set[str])`. Rollback requires the same guard before removing this batch's inserted questions or reverting changed existing questions. No ordinary apply deletion is permitted.
- Ready requires every point to have a nonempty example and at least one structurally valid question, with no authored gap. Otherwise state is `needs_confirmation` / `catalog_detail_gaps`. Semantic correctness and whether an example is genuinely useful remain the separately required authored-content review.
- Conditional rollback requires the exact after-state. Content is restored, but revision/edit_version increase to original + 2 to avoid version ABA. Duplicate apply/rollback verify their respective resulting states. Caller owns commit/rollback; prepare performs no write.

## Honest Red and failures

Command: `uv run pytest tests/integration/test_catalog_detail_backfill.py::test_content_apply_preserves_source_and_progress_and_is_idempotent -q --tb=short`.

The initial fixture had two setup defects (`ReviewItem.subject_id`, then nonexistent `ReviewItem.created_at`). These were corrected and are not behavioral Red evidence. Against a deliberate no-op service stub the corrected test failed at `assert result["state"] == "applied"`, actual `unchanged`, exit 1. That is the behavioral Red baseline.

The first implementation run rejected a missing synthetic Family row; the fixture was fixed to create an active Family. First MySQL attempt produced 18 setup errors because the chosen dummy base database did not exist. No test behavior ran in that attempt; the corrected harness used the system `mysql` database only as the connection base and created/dropped a fresh random `coverage_case_*` database for each case.

## Green checks actually run

| Command / environment | Actual result |
| --- | --- |
| `uv run pytest tests/integration/test_catalog_detail_backfill.py -q --tb=short` | PASS, 26 tests, 2.30s |
| `uv run pytest tests/integration/test_catalog_detail_backfill_mysql.py -q --tb=short -x` with private process-only `PUSH_KIDS_TEST_MYSQL_URL` | PASS, 18 tests, 53.89s; each main contract case asserts real server version `5.7.*`; container image MySQL5.7.44 |
| `uv run pytest tests/unit/test_review_material_provider.py tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_catalog_reset.py tests/integration/test_catalog_reset_safety.py -q --tb=short` | PASS, 58 tests, 20.17s |
| `uv run ruff check apps/api/src/push_kids/knowledge/catalog_detail_backfill.py tests/integration/test_catalog_detail_backfill*.py` | PASS |
| `uv run ruff format --check apps/api/src/push_kids/knowledge/catalog_detail_backfill.py tests/integration/test_catalog_detail_backfill*.py` | PASS, 3 files already formatted |
| `uv run mypy apps/api/src/push_kids/knowledge/catalog_detail_backfill.py` | PASS, no issues in 1 source file |
| `uv run python tools/check_architecture.py` | PASS, `ARCHITECTURE_VALID policies=5 modules=203 (runtime/lazy DAG)` |

The MySQL runner obtains the existing disposable container's root password internally via Docker inspect, puts the URL only into subprocess environment, and runs the repository's existing random-database fixture. It does not print or persist credentials. The exact reproducible public command is the pytest command above after configuring that environment variable. No production database is selected by this harness.

The cases cover prepare zero persistent writes even after caller commit; full apply dry-run rollback; exact original rules, question IDs and progress/date preservation; missing original IDs remain absent; idempotency; family/child/expected-set rejection; target deletion; scope additions; material versions/full-content/question drift; queued/running/lease/deletion state rejection; invalid rules, changed rule IDs, removed point IDs and duplicate slots; content digest and re-sealed invariant rejection; selected question and missing guard rejection; new points with honest incomplete status; conditional rollback with monotonic versions; rejection after a parent edit; full rollback after a synthetic storage failure following flush. MySQL additionally establishes an old RR snapshot, waits behind the Child owner lock, then rejects newly committed content drift.

## Remaining integration / acceptance

- NOT_RUN by this agent: complete repository suite, whole-tree mypy/Ruff, npm/native tests, production dry-run/apply/readback, authored124-entry semantic acceptance, independent R2 review, deployment and runtime UI slices. Parent owns these checks and evidence.
- SQLite fixtures use three synthetic entries and a fourth absent original receipt ID; production exact124 coverage and absent A01/B50 are enforced by the caller's sealed expected set/content review, not claimed from synthetic test count.
- The service stores only a generic needs-confirmation error code. Concrete authored gaps live in private target manifests and must be retained in the content/report by the owning CLI/UI slice. No new schema is introduced.
- Existing selected question IDs may not be changed; root's worksheet-owner helper is provided as a callback. Tests verify the callback boundary and rejection; full helper integration is separately owned by root.
- Original point-rule changes do not silently rewrite omitted existing question metadata. Changing a point label requires explicit patches for affected existing questions, which then pass the selection guard.

No unrelated workspace edits were reverted. This evidence does not approve release or advance the full Spec lifecycle.

## Implementer handoff snapshot

Baseline HEAD: `566d3d257f569aa715f6a985faddc3c9bfe43cc7`. Assigned files are newly untracked and must be included in the primary agent's full review snapshot.

| Assigned path | SHA-256 |
| --- | --- |
| `apps/api/src/push_kids/knowledge/catalog_detail_backfill.py` | `9fa8894200be0e143a6a7c8a5efe1b5c4110492e4f3cf7f6e5d7eccff707f1fd` |
| `tests/integration/test_catalog_detail_backfill.py` | `81bbe67fa9b7d8865b471851d40560c3209eff06ad2c50a3ae05eb71d1234fe7` |
| `tests/integration/test_catalog_detail_backfill_mysql.py` | `34907bc9c463673bc3a4b2dcc9918661fc3839e335be21cb3a372787ca1c2452` |
