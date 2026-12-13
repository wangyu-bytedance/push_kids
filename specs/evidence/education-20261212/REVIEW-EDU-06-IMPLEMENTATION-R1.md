# EDU-06 independent R3 implementation review — R1/3

- Reviewer `/root/education_06_implementation_review`, independent read-only `gpt-6.3-astra / high`; report transcribed by primary, 2026-12-12. REVIEW-20261028-01.
- Approved EDU-06-SPEC-02, EDU-MP-ARCH-01, contracts/ADR 02/03 and EXEC cancellation/exclusion and existing deletion boundaries.
- Baseline `codex/feat-001-kebiao-mcp @ 25412ff2605562e52ea65b0aff6e299669c12f8b` + `EDU-06/review-local-04.sha256`, SHA `f071b44429f1ecb43ceed580178b8526c79f67a4c6dc7102596a1763a8c43f8f`.

## Verdict and limits

**REQUEST_CHANGES: five confirmed findings, four MAJOR and one MINOR.** Four are local to 06, one is the 03 public adapter dependency. Confidence medium-high for isolated SQLite/services/synthetic tests. No cross-family leak, duplicate formal occurrence or unauthorized actual cleanup found. No real images/models/MCP, spending, production, native UI or delivery reviewed. No repository mutation by reviewer.

## Findings

### EDU06-R1-01 — MAJOR, introduced, unresolved: current candidates unusable after successful backfill

`curriculum_progress/service.py:324–336,552–591,631–744,755–762,819–820,1411–1467`. setup_progress(reconciled=True), 124 entries, confirmed chapter 3, progress revision 2, coverage 7. Real 04 BackfillSelection.confirm commits one selected entry. Latest progress reports confirmed/2/8/complete=true, but chapters and candidates with these latest values both 409 stale_revision; republishing the same batch remains version 2 and does not recover. Only redundant same-chapter decision to version 3 produces correct remaining 123.

_materialize runs only on decisions while queries use the new coverage clock. _require_snapshot has no current rebuild route. External learning/input binding changes have the same risk. Existing tests proved old selection rejection, not recovery of the current view. Update derived snapshots in an authorized existing transaction or explicit recompute path; no hidden GET writes, stale candidates disguised as current, expanded old remainder or unnecessary renewed parent confirmation. Test one item, 100+23, external learning and input changes through preview→chapter→candidate, keeping old tokens invalid and old receipts readable.

### EDU06-R1-02 — MAJOR, introduced, unresolved: withdrawal permanently locks the same book

`domain.py:180–189`, `service.py:270–283,302–336`, models uq_edu_progress_book. Withdraw version 2 yields withdrawn/3. New same-book batch, host binding and valid request/result still publish withdrawn. Current revision chapters and explicit reconfirmation both 409. Unique same-book row cannot be replaced, and publication only updates proposed/ambiguous.

Allow a new unconfirmed proposal from current verified input or an explicit current-book parent decision under the existing contract. Never automatically revive confirmation, old selections or learning. Test new same-book batch, old-key replay, late old decision, explicit reconfirmation and independent semesters.

### EDU06-R1-03 — MAJOR, introduced, unresolved: signed frozen range not recomputed from actual entries

`service.py:1097–1125,1270–1295,1376–1409,1421–1467`, contract §6.3–6.5 / C02. In a synthetic integrity-fault test, select the first valid item, commit selection, then replace both candidate_id and semantic_key in its only SelectionItem with the second valid same-snapshot item. Original selection/HMAC/range_digest/request remain. Real 04 commits and records the second, unselected item. Scope, edition, identity and coverage are otherwise valid.

**No external row-edit entry was found; this is not a demonstrated remote exploit.** Nevertheless each piece must verify the approved frozen range. Recompute from original mode/filter/exclusions and actual ordered rows under lock; include continuation and bounded queries. If original mode is lost when operation_row_id changes, 00/10 must verify a sufficient existing-ledger path or propose a precise increment. Test row replacement/deletion/reorder/swaps, next piece, 123-item original flow, zero learning/review/clock/receipt advancement on failed piece.

### EDU06-R1-04 — MAJOR, dependency, unresolved: public directory rejects mathematical comparisons

`agent_processing/curriculum_kebiao.py:55–56,244–269`, textbook_chapter.py:693. DTO and 06 complete proofs accept a<b，c>d, a<b>c, a < b，c > d, 2<3 and 2 < 3; KebiaoDirectory rejects each because `<\s*/?\w` treats variables/digits as markup. Full-width 2＞1 passes. Existing filter reused by new public directory affects all 06 candidates.

Owner 03, same root as EDU00-I01 / EDU03-R2-02; no duplicate issue. Align with 00 plain-text semantics, retaining independent instruction/tool/identity/privacy/URL defenses. Actual 03 construction/resolution and 06 read round trips must retain both math positives and malicious negatives.

### EDU06-R1-05 — MINOR, introduced, unresolved: cancellation returns a nonexistent revision

`service.py:1149–1165`. Interrupt after first real 20-item piece of a 124-item selection. Cancel returns revision=2/cancelled=true, DB state=cancelled but revision remains 1. Original confirmation retry correctly 409, saved 20 remain. Original confirmation receipt remains partial/20/remaining=80, while continueSaving returns 404 for this operation type. No saved history loss occurred.

Keep cancellation storage and receipt versions consistent without changing immutable signature inputs arbitrarily. 04/06 should also expose that cancelled remainder cannot continue on read-only old receipts; this is a coordination risk, not a separately counted defect. Retain saved pieces, original replay and token semantics.

## Scope, necessity and architecture audit

All snapshot files are additions over baseline. C=apps/api/src/push_kids/curriculum_progress, D=specs/evidence/education-20261212/EDU-06. Every listed file is necessary and correctly/acceptably placed; none is an unrelated or safely deletable change.

| Files | Purpose and result |
| --- | --- |
| active EDU-06 Spec | Approved scope, owner/TP/limitations, current unfinished stage. |
| C/models.py | Six tables, composite FK/indexes; unique-book recovery must work. |
| C/domain.py | Proof, proposal and decision policy; withdrawal gap. |
| C/service.py | Progress/selection/transaction participation/purge; large file acceptable now, future split by coherent responsibilities within approval. |
| C/router.py | Double capability, bytes/strict transport, compensation disabled. |
| tests/integration/test_textbook_backfill.py | Real synthetic 04 paths, lacks current-view, frozen-row and cancel-version cases. |
| D/EVD-06-BASELINE-01 / IMPLEMENTATION-02 / INTEGRATION-03 / PURGE-04 | Honest historical baseline/Red-Green/integration/purge evidence, not final whole-product proof. |
| D/synthetic-01.json | Nonprivate expectations, not human gold. |
| D/baseline-01.sha256; dependencies-02/03/04; implementation-02/03/04; review-local-03/04 | Versioned evidence and completeness. |
| D/reviewed-local-03/{Spec,service,test}.txt | Preserved historical bytes, not production execution copies. |

review-local-04 contains 22 entries plus the manifest itself. New EVD-06-WORKER-05, dependencies-05 and reviewed-local-04 are outside the original snapshot, not implicitly reviewed. No formal learning/planning/mistake/definition ORM writes, parallel formal transaction, extra route or duplicate planning policy found in 06. 03 source and 06 consumer proof checks have distinct trust-boundary reasons. DAG direction and same-domain ownership generally pass: 03 public port, 06 derived progress, 04 formal backfill transaction, 10 ledger/HMAC/worker. Router delegates; no self commit found.

## Requirement and risk audit

| Scope | Independent local result |
| --- | --- |
| TP01 | Progress is not learning, furthest valid target, AI excluded; withdrawal recovery FAIL. |
| TP02 | Missing/wrong/incomplete directory and repeated cursor rejection pass; math dependency FAIL. |
| TP03 / C02 | 124-minus-1,100+23, chapter de-dup, duplicate exclusion, stale/replay pass; current refresh and range integrity FAIL. |
| TP04/05 | Real 04 default-no-review, existing Review untouched, historical opt-in current check only, occurred/created distinct pass. |
| TP06 | SQLite two-parent one occurrence, wrong actor/old pending/old receipts/piece rollback pass; cancel-version FAIL, MySQL/compensation unverified and compensation closed. |
| TP07 | NOT_RUN, no human gold, real directory or authorized outbound. |
| TP10-03 local | Two-family/three-child/frozen/rollback/retry/0035 false zero-SQL pass; complete worker not independently rerun. |

Authentication and current family/child authorization, archived/frozen restrictions, old-receipt actor/selection ownership have local evidence; cloud identity and MySQL lock order not verified. Limits include 20×5 per request, 2000-entry/40-page directory, 50-item pages and response budgets, SQLite ix_edu_candidate_page/identity plans. Actual host name/current-book providers are fixtures, so real page query budget, MySQL plans and end-to-end latency remain unproved. Test gaps confused stale rejection with recovery and only altered token fields, not stored signed rows.

**Additional uncounted integration risk:** publishing same batch/revision/book with chapter-3 target then chapter-1 target changes ch3/t3 to ch1/t1. A ResolveRequest has 20 targets, whole batch up to 400. No real caller yet proves batch aggregation. 03/06/10 must own one batch-level furthest-chapter reduction, cover shard reorder/late results/new batch before enabling. Do not label this as an existing production defect.

## Actual validation and hash limits

- Initial shasum checks: review 22/22, implementation 6/6, dependencies 18/18, frozen 02 6/6 and 03 7/7, exit 0.
- `uv run --no-sync pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py tests/contract/test_education_curriculum_resolution.py` with filters `backfill or same_question_book_conflict or grammar or point_equivalence`: 40 passed/60 deselected. Expanded filters `backfill or same_question_book_conflict or point_order or source_order or word_proposal or correct_digest_cannot`: two runs 54 passed/48 deselected, final stable actual run 54 passed/50 deselected. All exit 0, one existing Starlette warning. Overlapping counts are not added.
- Ruff no-cache check and format on four C source files and test, architecture: exit 0, **5 policies / 297 modules** runtime/lazy DAG. Mypy, full repo, MySQL, complete worker, deployment and real effect tests not independently run.
- Synthetic heredoc probes with PYTHONDONTWRITEBYTECODE=1, PYTHONPATH source/integration tests, real setup_progress and FK-enabled memory SQLite exited 0 and reproduced all five findings.
- Final same-version test before/after local 22/22; historical dependency 16/18 with stable actual versions: education_service 6ba4e3648c57799494d398e2ee180d7cb912fdcc73ac1f505810a6b13be80492 and test_education_confirmation 7c62e5a60dd0a690bc020562b2629e06c6879696a61a8ca4d3cbb8df86bf1a87. Bootstrap became f0cba4b7162842447ce387fd4ee6d7c87790e46b2b4dcf94cb381c228bdd12c3. Directory adapter stayed 7f45b92d…, content DTO b4835d82….
- Report-end subsequent service/test changes are not reviewed: education_service a14449cb…, backfill test 28439fd8…, original paths then 21/22. Preserved original Spec/domain/service/test in reviewed-local-04 match the original bytes; original test SHA cb15e5ceaa8ac1e1aafe04f77dfa9253fca9703d05635473ae3970b1eb92a532. Four local implementation files still matched at that time.

## Documentation and re-review

FEAT001/014/006, BHV and Architecture need 10's final same-version merge describing local closed capabilities, independent backfill, 06→04 transaction and six-table cleanup. No false cloud delivery found. BHV025 permits original ordinary draft completion, not new backfill for inactive profiles. Existing textbook grammar/edition, intake identity and catalog reset ISS/REG and 00/03 related evidence were checked, without re-reviewing those entire domains.

Bootstrap progress=False, no real factory/books injected; real full-book source and compensation stay closed. No frontend diff; native/six-theme/UI evidence belongs to 07/10. Current Spec is active APPROVED / LOCAL_PARTIAL / NOT_DELIVERED.

R2 must bind repairs and consumers, all five IDs and same-class cases, candidate rebuild, partial cancel, signed rows, old receipts, dual parents, semesters, cleanup and batch/shard ownership. Future actual MySQL/scale/all-writer clocks and source authorization remain separate gates. No policy or production action authorized by review.
