# UI-INTERACTION-SPEC-04 backend evidence

- Evidence revision: `EVD-20261212-UI-INTERACTION-04-BACKEND-01`.
- Date: 2026-12-12. Approved scope: `UI-INTERACTION-SPEC-04` / `UI-INTERACTION-ARCH-02`, user “落地”; backend-only assigned stage.
- Baseline commit: `25412ff2605562e52ea65b0aff6e299669c12f8b`.
- No frontend implementation, dependency, DDL, migration, release, commit or push in this slice. Other agents' design/frontend/Spec/index changes were preserved.

## Change and ownership

1. `agent_processing/curriculum_options.py` owns a closed public bibliography contract and the fixed `https://www.kebiao.org/api/v1/textbooks` adapter. Only `stage=primary`, preset public subject, confirmed grade integer, `resource_type=student_textbook`, `limit=101`, `offset=0` are sent. No child/family identity, images, answers, free query, model tools or arbitrary URL are accepted.
2. The adapter validates complete metadata/row scope, rejects source totals over 100, contradictory identities, malformed text, redirects and failures. It projects at most 100 options/64 KiB. Explicit publication revision/start grade are nullable; labels are never parsed to invent missing metadata. Consistent upper/lower books group by edition/revision/start; opaque option identity includes canonical public scope and source IDs, and is independent of process cache.
3. Transport performs one data GET, no retries, with an enclosing 15-second deadline, identity encoding, rejection of unexpected compression, 8 KiB chunks and a pre-append 256 KiB body limit. Public cache and pending keys are each bounded to 128; cache TTL is 600 seconds. Same-key requests share a Future, different keys fetch independently, followers wait at most 15 seconds, and all producer exits release followers/in-flight ownership. Failure is not cached.
4. `children/term_policy.py` owns the pure Shanghai-date policy: September 1–January 31 upper term; February 1–August 31 lower term. School-year rollover reuses the existing pure school-year policy. No grade is promoted or persisted by reads. Only an unambiguous whole book or a complete upper/lower pair supports derived volume; one-sided, missing or mixed metadata stays unknown.
5. `children/curriculum_options.py` authorizes child/subject scope, limits source calls to the requested supported subject/current confirmed primary grade, and projects effective preferences using cached evidence only. Preferences GET does not initiate public I/O and does not write. Custom subjects return unsupported; pending official grade returns grade_pending.
6. Existing versioned preferences gain optional catalogue credentials. Original request digest/idempotency receipt remains authoritative. Catalogue PUT replays a successful receipt before source validation, releases the read transaction before source I/O, resolves canonical values, and reacquires family/member/binding authorization followed by child/subject/revision checks before mutation. New selections clear stored manual grade/volume/term; old PUT behavior remains compatible and unverified.
7. `platform/context.py` extracts existing active family/member/binding validation into one identity-owned helper, reused by the original request context and post-I/O write revalidation. The primary agent explicitly extended this file ownership to implement approved §7.1 permission rechecks. The explicit local X-Family-ID behavior remains unchanged; no children↔families/learning dependency was added.
8. Bootstrap injects one disposable public catalogue into existing SQLAlchemy session-factory info. New learning batches consume children effective context at the occurrence's Shanghai date. Explicit old-client overrides remain separate and take precedence in the existing chapter consumer. Previously persisted batch context is never rebuilt. Mistakes currently have no curriculum consumer; none was invented.

## Integration response contract

`GET /api/v1/children/{child_id}/curriculum-options?subject_id=...`:

```json
{
  "source": "kebiao",
  "source_revision": "public-source-version-or-null",
  "status": "ok | grade_pending | unsupported",
  "total_count": 1,
  "items": [{
    "option_id": "64 lowercase hexadecimal characters",
    "label": "人教版",
    "subject": "数学",
    "edition_name": "人教版",
    "explicit_revision": null,
    "starting_grade": null,
    "available_volumes": ["上册", "下册"],
    "source_edition_ids": ["source-book-id"]
  }]
}
```

The JSON above describes types/status alternatives, not a literal receipt. `source_revision` is null for unsupported/pending scope; `available_volumes` may contain null when source volume is missing. `total_count` counts projected options, not source rows. Source errors are HTTP 503 `catalog_unavailable`; stale catalogue identity/revision is HTTP 409. No response includes raw public source fields beyond the declared projection.

Preferences retain `revision/items/total_count` and add:

- `academic_context: {school_year: number, term: 上学期|下学期, default_volume: 上册|下册, policy_revision: shanghai-term-20261212-01, as_of: YYYY-MM-DD}`. Old stored idempotency receipts without additive fields parse with null context/empty effective items; fresh GET always computes context.
- `effective_items: [{subject_id,publisher,edition,starting_grade,grade,volume,term,status}]`, where status is `ready|grade_pending|unsupported|needs_review`; volume is nullable. These fields do not rewrite `items`.
- PUT credentials: `catalog_option_id` plus `catalog_revision`, alongside original `subject_id/expected_revision/Idempotency-Key`. Both credentials are required together. Non-null handwritten context fields cannot accompany a catalogue choice. Canonical nullable source metadata is server-mapped; manual grade/volume/term are cleared only on this explicit save.

## Honest Baseline / Red

- Before production edits: `uv run pytest tests/unit/test_grade_policy.py tests/integration/test_curriculum_preferences.py tests/integration/test_textbook_intake.py -q` → **37 passed**, 1 existing Starlette/httpx deprecation warning.
- Before production edits: `uv run pytest tests/integration/test_curriculum_options.py -q` → **2 failed**, expected behavioral Red. Preferences lacked `academic_context` (`KeyError`), and requested custom-subject options endpoint returned 404 rather than explicit unsupported response.
- Intermediate implementation failures were corrected, not relabeled: bounded name projection initially used SQLAlchemy Result directly with `dict` (4 failures; fixed bounded `.tuples().all()`); duplicate unit/integration pytest basenames caused a collection error (renamed unit file); initial scale assertion required a specific redundant index name, while SQLite correctly chose its tenant-leading UNIQUE autoindex (fixed assertion to inspect actual search prefix and absence of temporary sort).

## Actual checks

| Check | Result | Evidence / limitation |
| --- | --- | --- |
| Term/catalog/API/preferences/grade/intake + original identity tests, before final transport hardening | PASS | 112 passed, 1 existing warning; includes single-subject writes, source503/stale409 no-write, old PUT, scope404/viewer403/archive/freeze, full/one-sided/missing volumes, original idempotent replay after cache expiry/source outage, cross-term new/old snapshots, five I/O-time authorization revocations, concurrent same-key receipt and stale writer rejection |
| Final catalogue/API focused tests | PASS | `uv run pytest tests/unit/test_kebiao_catalog_options.py tests/integration/test_curriculum_options.py -q` → 44 passed, 1 existing warning. Includes singleflight same-key success/failure, different-key parallel fetch, bounded waiter/pending capacity, transport deadline, no retries/redirects, exact public parameters, complete-set/100-row/64KiB/256KiB caps, 8KiB stream cutoff, compressed response rejected before body read |
| Complete final targeted set | PASS | `uv run pytest tests/unit/test_term_policy.py tests/unit/test_kebiao_catalog_options.py tests/integration/test_curriculum_options.py tests/integration/test_curriculum_preferences.py tests/unit/test_grade_policy.py tests/integration/test_textbook_intake.py tests/integration/test_family_onboarding.py tests/integration/test_cloud_runtime.py -q` → 117 passed, 1 existing warning |
| Full backend tests | PASS, exit 0 | `uv run pytest tests/unit tests/integration tests/contract -q` → 1949 passed, 194 skipped, 208 warnings / 418.72s. Loaded before the final identity-encoding/8KiB transport hardening; final changed paths are separately covered by the 117 final targeted tests (including 44 catalogue/API tests). Process completed normally after CPython finalization; no forced termination. Skips do not establish missing MySQL evidence |
| Targeted backend lint and formatting | PASS | `uv run ruff check <13 owned Python paths>` → All checks passed; `uv run ruff format --check <same paths>` → 13 files already formatted. Repeated after singleflight; final transport-only two-file check also passed |
| mypy / architecture | PASS | `uv run mypy apps/api/src` → no issues in 255 source files (one existing untyped-function note); `uv run python tools/check_architecture.py` → ARCHITECTURE_VALID policies=5 modules=255. Repeated after final transport hardening |
| Whole-workspace lint | Initial FAIL → final PASS | Initial `uv run ruff check .` found 13 E501 lines in the design generator; its owner corrected them. Primary subsequently ran whole-workspace `uv run ruff check .` → PASS and `uv run ruff format --check .` → 1555 files already formatted. The initial chained checks did not execute after failure; separate final checks did run |
| Scale / SQLite actual plans | PASS | 20 local preferences + 5,000 unrelated preferences. GET returns exactly 20 stored and 20 effective entries, under 64 KiB, fixed 4 SELECTs, bounded preferences/subject projections. EXPLAIN uses tenant-leading UNIQUE autoindex for `(family_id,child_id)` without temporary B-tree; receipt lookup uses UNIQUE `(family_id,child_id,key_hash)` search. Existing 20-item write cap remains covered |
| Real MySQL 5.7 affected-path/plan/concurrency | NOT_RUN | `PUSH_KIDS_TEST_MYSQL_URL` is absent. SQLite is not substituted for MySQL evidence; this remains a release/review limitation. No migration/DDL change |
| Real public catalogue adapter | PASS, capability sample only | Isolated `PYTHONPATH=apps/api/src uv run python` called production `KebiaoCatalog().read('数学',1)`: 200 source, 4 complete source books projected to 人教版/北师大版 (upper+lower), revision `2025r-874f0a3c07`, nullable publication/start metadata. Earlier exploration confirmed Chinese grade returns422 and stage小学 is not primary; final adapter uses official stage primary + integer grade. No business DB/config/child input or model calls |
| Frontend/native/device/design approval/release | NOT_RUN by this slice | Assigned backend only. Specific DREV approval and frontend implementation belong to primary; no cloud delivery receipt in this slice |

## Files delivered for integration and independent review

Production:

- `apps/api/src/push_kids/agent_processing/curriculum_options.py` (new)
- `apps/api/src/push_kids/children/curriculum_options.py` (new)
- `apps/api/src/push_kids/children/term_policy.py` (new)
- `apps/api/src/push_kids/children/curriculum_preferences.py`
- `apps/api/src/push_kids/children/router.py`
- `apps/api/src/push_kids/bootstrap/app.py`
- `apps/api/src/push_kids/platform/context.py`
- `apps/api/src/push_kids/learning/intake.py`

Tests:

- `tests/unit/test_term_policy.py` (new)
- `tests/unit/test_kebiao_catalog_options.py` (new)
- `tests/integration/test_curriculum_options.py` (new)
- `tests/integration/test_curriculum_preferences.py`
- `tests/integration/test_textbook_intake.py`

Evidence: this file. Primary owns current Feature/Behavior/Architecture/Spec/UI/release-document closure, exact review snapshot/hashes, independent R2 review and any later release gates. The primary set the Spec to IMPLEMENTING in active, with the exact Spec04/Architecture02 approval retained and no matching delivery; this backend slice supplies no DONE/cloud-delivery claim. Delegation cost comparison is NOT_MEASURED; no usage/token totals were available to this agent.
