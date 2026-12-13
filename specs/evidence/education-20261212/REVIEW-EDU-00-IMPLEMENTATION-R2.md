# EDU-00 independent implementation review — R2/3

- Reviewer: `/root/education_00_implementation_review`, independent read-only `gpt-6.3-astra / high`; transcribed by primary, 2026-12-12.
- Policy: REVIEW-20261028-01; approved EDU-00-SPEC-03 / EDU-CONTRACTS-03 / ADR-EDU-00-03, frozen 02/03 and EXEC. Baseline `25412ff2605562e52ea65b0aff6e299669c12f8b`.
- Current `EDU-00/implementation-03-math.sha256`: `147ed0075834d41ba4a767e5270fd95b459baeb523d0e5f4299472129803d838`, 55/55 before and after. IMPLEMENTATION-03-MATH.md: `365de6f68442ce856fbc4faf57f808619cd968e3ee81b8b7fbe5d61971808ece`.
- History: [R1](REVIEW-EDU-00-IMPLEMENTATION-R1.md); preserved-r1 33/33, preserved-r2 45/45, frozen 02 6/6 and 03 7/7. Related ISS-20261212-EDUCATION-DTO-VALIDATION remains open. No sample-review-04 draft implementation reviewed.

## Verdict and findings

**REQUEST_CHANGES: 1 unresolved MAJOR, 0 BLOCKER, 0 unresolved MINOR.** I02–04 locally fixed; no new independent root-cause finding. Confidence high for DTO/local probes, medium for integration under dependency drift.

**EDU00-I01 — MAJOR, introduced, unresolved.** `knowledge/content_contracts.py:23–63`, consumed by `content_templates.py:43–51`. Actual decode_request(DraftChange) → validate_content → content_parts → read_content_view rejects legitimate `a < b 且 c >= d`, `AB < CD 且 EF > GH`, `0 < a 且 a+b=10，b > 2`; also rejects English conjunction and decimal `.5` variants. Initial examples and Unicode ≥ pass. The ASCII >= suffix is mistaken for an operand, multi-letter segments for tag names, and an intervening equality for an attribute assignment. Conversely ordinary `<img alt="1<2">` is accepted because the markup expression cannot handle < within quoted attributes. No rich-text execution observed. Existing 47 examples miss these distinctions. Same root as EDU02-R1-04 / EDU03-R2-02 / EDU06-R1-04, not four independent issues. Revisit the shared premise under Development Protocol §8 before another patch; preserve allowed pure-text ambiguity and require exact round trip. Third round must bind the final classifier and consumers, not add isolated whitelist cases indefinitely.

**EDU00-I02 — MAJOR, locally fixed.** `material_analysis/contracts.py:107–129` checks UTC representability, keeps legal offsets, and converts overflow to validation failure. Four independent requests to actual 05/06 routers using original two endpoint timestamps return422, no500. 06 invalid_input hides raw input. Independently mounted 05 returns framework422 including timestamp; composed bootstrap has separate safe envelope, but actual opened composition was not executed.10 must verify it. DTO acceptance of a future timestamp does not authorize business writes.

**EDU00-I03 — MINOR, locally fixed.** `mistakes/education_contracts.py:153–174` consistently forbids three formal references in non-saved observations. Actual education_queries projection: three clean states succeed, nine invalid combinations reject. Internal saved construction and legacy compatibility retained; full persistence tests were fixture-blocked.

**EDU00-I04 — MINOR, locally fixed.** Both material and knowledge validators reject C0 except LF, DEL and C1. Independent 64-codepoint × two-shape matrix (LearningStart / Math),128 negatives plus LF positives, matches policy.02 reuses it on reassembly.

## Necessity, placement and deletion audit

All seven product/test files are necessary and correctly owned: material_analysis/contracts.py (transport/time); knowledge/content_contracts.py (content/plain text); knowledge/curriculum_directory_contracts.py (unchanged public directory port); learning/education_contracts.py (unchanged confirmation/receipts); mistakes/education_contracts.py (observation invariants); curriculum_progress/contracts.py (unchanged selection); tests/contract/test_education_contracts.py (behavioral matrix). Other48 files are Spec, contract, originals and evidence. No misplaced file, unrelated cleanup, safely deletable whole file, new ORM/router/permission/shape/extension or reverse import identified. Existing ports and deferred compensation stay as approved. No UI implementation reviewed.

## Independent verification and limits

- Read-only synthetic math/tag,05/06 HTTP,05 projection and control-character scripts exited0, with the failures above observed; script exit0 is not acceptance PASS.
- Four-domain command: `.venv/bin/python -B -m pytest tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py tests/integration/test_education_mistakes.py tests/integration/test_textbook_backfill.py -q --tb=line -p no:cacheprovider`: exit1,310 passed /12 fixture errors (`ForbiddenError: 学习授权不可用`) /1 failed (06 partial-cancel expected1 got2 at line1621) /1warning. Not attributed to00.
- Separate contract/static serial command stopped under load>200 per resource coordination: exit143; no result, subsequent Ruff/format/DAG/mypy NOT_RUN. Implementer47/253/321 and static results remain historical EVD, not independent reruns.
- consumers-math-final-03 manifest `aae53ecb0af80c1dec768b959f38f86ede954efd570f5aff4c698135195026b6`: initially17/17, four changes before combined run, five by end;12 stable. Do not claim old321 reproduced.05 query `6784e1b9…`,05router `c0202298…`,06router `be03deaf…`,02template `a795e082…` observed.03 now uses shared validator, full03 not retested here.

## Documentation, risk and re-review

Active APPROVED/PARTIAL/NOT_DELIVERED state is accurate. IMPLEMENTATION-03-MATH disclosed ambiguity limits but tag-protection claim needs the new quoted-attribute evidence.10 merges verified Feature001/014/016/017, Behavior, Architecture and API facts after final integration; no cloud DONE. ISS stays open. C01–04 actual transactions, privileges, leases, MySQL, cleanup, models/MCP, real materials, native devices and release/rollback remain outside this review. Next is round3/3 on fixed snapshot and affected consumers; no automatic fourth round.
