# EDU-00 — Independent implementation review R1

- Reviewer: `/root/education_00_implementation_review`, fresh context, read-only, `gpt-6.3-astra / high`; report transcribed by primary.
- Date: 2026-12-12. Policy: `REVIEW-20261028-01`, round 1/3.
- Approved scope: EDU-00-SPEC-03 / EDU-CONTRACTS-03 / ADR-EDU-00-03, frozen 02 and 03, EXEC approval and wiring record.
- Baseline: `25412ff2605562e52ea65b0aff6e299669c12f8b` + complete uncommitted task snapshot.
- Snapshot: `EDU-00/implementation-03.sha256`, SHA-256 `8148bc4613098245db1f77899a1bb95c7d19b12da77c469bbb8cc736743061b5`; before/after 33/33 match. Implementation evidence SHA `0e5f2ec8e0ad12b8dacb2408c999770f6e4c3fa9a5fba25d5a2987e881f5d316`.
- Related history: ISS-20261212-EDUCATION-CONTRACT-COMPATIBILITY; REG-20261212-EDITED-DRAFT-VERSION / INTAKE-IDENTITY / MISTAKE-EVIDENCE.

## Verdict and scope

**4 confirmed findings: REQUEST_CHANGES, 0 BLOCKER, 2 MAJOR, 2 MINOR.** High confidence for the reproduced local defects. This does not approve the complete Education implementation. C01–04 remain pending integration verification. No new approved protocol shape or product decision is required for the proposed fixes.

Reviewed six DTO modules, their contract test file, all 26 additional snapshot approval/evidence files, 118 base and 6 incremental schemas. Consumers were followed only for concrete probes. Actual HTTP integration, permissions, transactions, concurrency, databases, providers, native UI, deployment and restoration were not reviewed.

## Findings

All four are introduced, unresolved, and assigned to owners for repair.

| Stable ID | Severity | Evidence and trigger | Required repair / owner |
| --- | --- | --- | --- |
| EDU00-I01 | MAJOR | `knowledge/content_contracts.py:24–34` regex `</?[a-z][^>]*>` rejects valid Math conditions `a<b，c>d` and `a<b>c` through `decode_request(Learning.DraftChange, ...)`. `knowledge/content_templates.py:37–42` also rejects `a < b，c > d`. | 00/02 align plain-text semantics at DTO and reconstructed-content entrances; preserve mathematical relations verbatim and reject actual executable markup and remote resources. Test spaced/unspaced inequalities, intended tags and links. |
| EDU00-I02 | MAJOR | `material_analysis/contracts.py:107–122` accepts `0001-01-01T00:00:00+08:00` and `9999-12-31T23:59:59-01:00`. Both then raise unhandled `OverflowError` in `curriculum_progress/service.py:1176` while constructing BackfillSelection, before DB access. Mistake intake also converts to UTC. | 00 validate UTC representability and translate conversion failure to input-free ValueError / `422 invalid_input`; 05/06 consumer regressions. Preserve valid offsets and precision, test legal year boundary and ordinary dates. Future dates are a separate service guard: DTO acceptance of 2100 alone does not prove future facts can be written. |
| EDU00-I03 | MINOR | `mistakes/education_contracts.py:153–170` Observation accepts nonlegacy `outcome=excluded, mistake_id=m, attempt_id=null, attempt_revision=null`; `_project` returns it but `entry_summary` fails MistakeEntry validation at lines 97–105. No normal writer was proved to generate this state. | 00/05 reject formal references for non-saved observations and test detail/summary consistency. Retain internal saved-before-ID construction and supported legacy missing attempt revision; do not indiscriminately require complete saved references at every construction stage. |
| EDU00-I04 | MINOR | `material_analysis/contracts.py:26–32` and `knowledge/content_contracts.py:24–34` omit C1 controls. `LearningStart.input_text=abc\u009fdef` and Math conditions with U+009F pass; 02 rejects the latter. | 00/02 align forbidden C0/DEL/C1 rules while preserving permitted body newlines; scalar and string-array negative tests. |

Issue: [ISS-20261212-EDUCATION-DTO-VALIDATION](../../../docs/quality/issues/ISS-20261212-EDUCATION-DTO-VALIDATION.md). Repairs and R2 are pending; a passing 108-test suite is not closure.

## Necessity, placement and architecture audit

Paths below are relative to `apps/api/src/push_kids/` except tests.

| File | Change | Necessity / placement / result |
| --- | --- | --- |
| material_analysis/contracts.py | add | Necessary, correct material-domain transport/clock ownership; I02/I04. |
| knowledge/content_contracts.py | add | Necessary, correct six-template/content-point ownership; I01/I04 and semantic drift from 02. |
| knowledge/curriculum_directory_contracts.py | add | Necessary, correct public knowledge port and proof; no progress/provider reverse dependency. |
| learning/education_contracts.py | add | Necessary, correct learning selections/receipts/backfill commands; helper menu checks do not authorize writes. |
| mistakes/education_contracts.py | add | Necessary, correct mistake observation/decision/attempt DTO ownership; I03. |
| curriculum_progress/contracts.py | add | Necessary, correct bounded exclusions and default no-review behavior. |
| tests/contract/test_education_contracts.py | add | Necessary, correct frozen shapes, compatibility and boundary checks; misses four reproduced classes. |

All other 26 snapshot files are necessary approval, preserved historical originals, schema examples, scripts or evidence. No questionable, misplaced, accidental, unnecessary or safely deletable file found. Repeated leaf types have DAG isolation justification and equality tests. Old client shapes, catalog contracts and disabled compensation remain for approved compatibility. No ORM, router, external tool, UI change or side effect introduced here. No new ADR required.

## Validation actually executed by reviewer

- Frozen 02 6/6, frozen 03 7/7, implementation 33/33 SHA checks passed.
- Isolated `PUSH_KIDS_ENV=test`, in-memory SQLite, test provider, worker/notifications off, no bytecode/cache: `.venv/bin/python -B -m pytest tests/contract/test_education_contracts.py -q --tb=line -p no:cacheprovider`: **108 passed**, one existing Starlette deprecation warning.
- `.venv/bin/ruff check --no-cache` and `ruff format --check --no-cache`: seven files passed; `.venv/bin/mypy --cache-dir=/dev/null --no-incremental`: six source files passed.
- `.venv/bin/python -B tools/check_architecture.py`: **5 policies / 292 modules passed** at execution, not the author's historical 286-module revision.
- Four synthetic probes above reproduced. A 300-Han-character-per-line poem is rejected at line 52 when ContentView exceeds 48 KiB. Tests cover 64 KiB transport, duplicate JSON keys, NaN, bool-as-int, four-version cancellation, exclusion bounds and root receipt duplication. Actual body-limited HTTP, authorization and persistence remain consumer responsibilities.
- Historical Red narratives and fixtures reviewed, not independently replayed. Compilation/dependency/fixture failures are not accepted as behavioral Red.
- Author's 240 joint regression stays an observation: current `regression-end-03.sha256` mismatches test_material_analysis.py, test_education_textbook_resolution.py and material_analysis/service.py. 05 intake changed during review from `c62ba08a…` to `2b3e2926…`; consumer evidence is local probe evidence, not full immutable integration proof.
- Probe dependency SHA: 06 service `75cf0f9c93da5ff6b61dab46f914efdda717356b5511fd2fe129caaa1a70f166`; 05 queries `357b06cbc408fd8f79b895a4f01d66af9829425334675fd591d5f1d81256bed9`; 02 content_templates `88f762f5ec2da0d8c234c10fd10e661479928d2fd1a4725559d42ac1db578cdb`.

## Documentation and correctness limits

FEAT-001/017 UI05 local state, preceding 3456 / MISTAKES / INTAKE revisions, Behavior Catalog and Architecture do not describe this DTO candidate as cloud-delivered behavior. APPROVED / active / PARTIAL / NOT_DELIVERED is accurate. No new human policy ambiguity identified. 10/primary must merge actual integrated facts and remove contradictory current text after integration. Frontend DREV/native evidence is N/A to this DTO-only diff, not a frontend acceptance claim.

Local validation fails the two MAJOR cases; tenant, authentication, transaction, async, concurrency, storage migration, application logging, performance and rollback are NOT VERIFIED here. No DTO logging found, but application-wide privacy was not verified. Test success and architecture pass do not override these defects.

## Re-review

Round 2 must bind a new complete snapshot, retain the old one, trace I01–I04 with positive/negative tests and actual 02/05/06 consumers, and verify same-class boundaries. Default cap is three rounds. Remaining independent transaction, database, real content/model/MCP, native and release gates remain separate. Reviewer sign-off: REQUEST_CHANGES for this local scope only.
