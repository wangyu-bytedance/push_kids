# EDU-03 independent implementation review — R2/3

- Reviewer: `/root/education_03_implementation_review`, independent fresh initial context, read-only `gpt-6.3-astra / high`; transcribed by primary, 2026-12-12.
- Policy: REVIEW-20261028-01; approved EDU-03-SPEC-02, EDU-MP-ARCH-01, frozen contracts 02/03. Baseline `25412ff2605562e52ea65b0aff6e299669c12f8b`.
- Previous: [R1](REVIEW-EDU-03-IMPLEMENTATION-R1.md). Related ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE; REG-20261212-TEXTBOOK-GRAMMAR / TEXTBOOK-BATCH-EDITION / MCP-HTTP-LOGS.
- Snapshot `EDU-03/review-local-04.sha256`: `a0b41e6db6714aeee14d4608a8469ef50d3629489311c139a9d64dca44189759` (65/65); implementation `4bd2008afaf784eb74304af478f352f03f4e8b27582904f77f2adfd6b12530f5` (6/6); dependencies `f76c050bfaeb8c2d9756f22b1c4e708e33173fc3d3f81790f4537df65129f81a` (36/36 at start).

## Verdict

**REQUEST_CHANGES: four unresolved MAJOR in the frozen snapshot, two recurring and two newly confirmed.** Two original findings are locally fixed. High confidence for local synthetic service/SQLite behavior. Real production wiring, MySQL, real content/models and delivery are outside this verdict. Newer 02 dependencies reject several bad identities in independent probes, but are not retrospectively part of the frozen candidate.

## Findings and dispositions

### EDU03-R1-01 — MAJOR, partially fixed / reopened

`agent_processing/textbook_chapter.py:723–746`, `material_analysis/nodes.py:111,272–281`. Direct same-question textbook conflicts now correctly yield scope_conflict/no eligibility and 06 ambiguous/no chapter, whether or not their source was selected.

An inherited parent stem remains unchecked. Put explicit fifth-grade lower-volume textbook marking in parent source h, make the child declare parent_question_id and shared_source_ids=[h], retain its own diagram and target, while freezing first-grade whole volume. Actual 01 insert_nodes→load_nodes, both full-parent-plus-child and child-only input, yields verified_new/coverage_eligible and then 06 proposed/ch1. Resolver checks local refs, not declared inherited stem.

03/01 must obtain authorized parent stem/diagram through checked parent edges, reject explicit conflicts and wait when inherited proof is unavailable. Do not inherit answers or teacher annotations. Test both input forms, cross-shard, unrelated neighbor, matching edition and 03→06 no erroneous progress.

### EDU03-R1-02 — MAJOR, original plural example fixed, broader root cause unresolved in frozen dependency

`textbook_chapter.py:750–760`, `knowledge/textbook_definitions.py:449–469`, frozen `content_templates.py:109–155`. Plural grammar now returns ambiguous/no definition; true apple meaning can be confirmed. Four other tasks still resolve and explicitly confirm to reviewed word/apple: reading an example sentence with its Chinese translation; choosing a/an before apple; changing to singular; explaining that apple means the company rather than fruit. No formal learning is written, but the private identity is wrong.

02 new dependency `ba2c47f3…` independently rejects all four and preserves the genuine meaning positive. Reconfirming a simulated older pending proposal also creates no wrong mapping. This is new-dependency local evidence, pending 02/03/04 same-version integration, not a reason for duplicate repairs or a frozen-candidate PASS.

### EDU03-R2-01 — MAJOR, introduced task/content mismatch

`textbook_chapter.py:707–713,757–791`, `textbook_definitions.py:437–475`, frozen content_templates.py from line 157. Same subject/kind, valid single-question source and stored content are insufficient: target recognizing 清 registers 晴; reciting 春晓 registers 春日; Can I permission registers ability; approaching-meeting target registers pursuit. Actual resolver and explicit first-definition confirmation create reviewed private maps, without formal learning.

02 new `ba2c47f3…` rejects these in independent probes, including simulated old pending proposals. 02 owns shared correspondence, 03 and 04 must consume the same version at resolution and confirmation. Preserve valid neighboring positives and treat unsupported contradictions as pending. Same-root 02 finding is tracked jointly.

### EDU03-R2-02 — MAJOR, introduced public-directory mathematical false rejection

`agent_processing/curriculum_kebiao.py:55–56,260–273`, related content_contracts.py:18–39. Actual DirectoryEntry/Page and 06 verify_directory accept correctly digested a<b，c>d, a<b>c, a < b，c > d, 2<3 and 2 < 3. KebiaoDirectory(proof,rows) rejects every one as invalid_evidence; full-width 2＜3 succeeds. Existing `<\s*/?\w` filter is reused in the new port and blocks a complete directory for a valid atom.

03 must align plain-text math semantics with 00, retaining instruction, address, markup and privacy defenses. Cover ASCII/full-width comparisons, tags, URLs, injection and actual 03/06 round trips. Same class as EDU00-I01 / EDU06-R1-04, not closed by fixes in another layer.

### Locally fixed original findings

- **EDU03-R1-03 MAJOR fixed:** resolver, definition confirmation and 04 _load_members consume same_observed_points. Point and source order changes pass; changed source, duplicates, missing point and altered rule reject. Persisted original order is preserved.
- **EDU03-R1-04 MINOR fixed:** old suggestion/confirmation recognizes edu-def-2 at textbook_definitions.py:269–272,384–385 and explicitly requires upgrade. Valid v2 no longer becomes history_unavailable; real storage-error handling remains. Complete legacy HTTP/receipt/rollback integration stays with 10.

## Necessity, placement and deletion audit

All six implementation files remain necessary, correctly placed, and have no accidental or safely deletable whole file:

| File | Change / frozen SHA prefix | Audit |
| --- | --- | --- |
| agent_processing/textbook_chapter.py | modify / d7c5f3f0 | Source-adapter scope checking; inherited parent gap remains. |
| agent_processing/curriculum_kebiao.py | modify / 7f45b92d | Public frozen snapshot, default unavailable; duplicate text semantics conflict as above. |
| knowledge/education_targets.py | add / 62dc5eb1 | Owns targets/support, bounded pages, ordinals and same-domain purge; no new cross-domain write. |
| knowledge/textbook_definitions.py | modify / a466f46e | Correct definition owner and shared-table compatibility; task guard dependency incomplete. |
| tests/contract/test_education_curriculum_resolution.py | add / a8da8c70 | Source, direct conflict, point order and basic word cases; add inherited conflict/math negatives. |
| tests/integration/test_education_textbook_resolution.py | add / 0799e5a5 | First confirmation, paging, history, purge/rollback/isolation; add cross-type mismatches. |

Other snapshot files are approval, retained originals, test/evidence and manifests. Old chapter tool and new snapshot port have different compatible contracts, so retain both. No migration or external tool added. No cross-domain ORM write or independent commit found; definition confirmation never writes learning/review/feedback.

## New paging, source, ordering and purge audit

- read_support_page/read_points_page: local PASS. Single-query proposal/scope/ID binding; exact family/child/subject/input and cursor guards; support stable-ID tie-break, DB point aggregation. 400 targets/1598 edges/1197 groups, limit+1 and SQLite first/continuation plans verified.
- aggregate_view consumer: actual 01 physical ownership and order checks, actor/input/proposal/cancel/aggregate/draft cursor binding, actual last item continuation, about 62KB item budget. Worst complete HTTP envelope and whole-stack SELECT budget not independently measured.
- read_occurrence_support: local PASS, 1..50 unique IDs, exact edges/digests/order; 04 first checks occurrence and receipt, then original input/members, 01 supplies narrowly authorized history. No arbitrary-history grant.
- read_ordinals: local 03 PASS, reversed/cross-shard/400 targets preserve order; stale/cross-family reject. Frozen 04 still numbers within shard. New 04 `6ba4e364…` independently handles 21 reverse targets beginning t001/1, pending final edit/split/merge/submit integration.
- purge_education: local SQLite PASS. Original worker holds authorized deletion scope and frozen-family/child locks; dependents removed first, support before targets. Two families/three children, unfrozen and cross-family rejection, repeat, rollback, family/child scope pass; readiness=false gives zero new-table SQL at 0035. No actual deletion run.
- Full dual-parent concurrency, cross-instance budget, cancellation, recovery and lock order remain unverified.

## Independent validation and immutable limits

- Initial and 306-test before/after hashes: 65/65, 6/6, 36/36. Original replay manifests 25/25,16/16,57/57; frozen 02 6/6 and 03 7/7 passed.
- `.venv/bin/python -B -m pytest -p no:cacheprovider` using EVD-03-RECHECK-04 line 31 neighborhood: **306 passed, 1 warning, 14.60s, exit 0**, all three manifests unchanged during execution.
- EVD line 30 local scope: **68 passed, 1 warning, 4.16s, exit 0**. This run had stable actual versions but only 32/36 historical dependency matches. One preceding shell assembly error exited 2 before pytest; corrected command then ran.
- Six-file Ruff check and format (no cache), architecture and git diff --check exited 0; **5 policies / 297 modules**. Git whitespace check excludes untracked; SHA and Ruff additionally checked task files. Mypy not independently rerun.
- Independent parent-edge→06, word/grammar/negation, task-content and math scripts exited 0 with synthetic memory SQLite; two frozen 02 dependencies SHA-verified then loaded from preserved bytes in memory.
- After neighborhood execution, final dependencies were 31/36: content_templates ba2c47f3…, ordered_collections 36e2472f…, learning/education_service a14449cb…, test_education_confirmation 7c62e5a6…, test_textbook_backfill 28439fd8…. During 68-run relevant services were 395af393… / 6ba4e364…. Do not extend 306/68 results to later versions.

## Documentation and re-review

FEAT001/017 UI05 local revisions, BHV003/004/005/014/022/032, textbook ADR and contracts distinguish authorization from cloud delivery. Existing approved policy already requires material conflict pending, task/type consistency and grammar/meaning separation: no new policy decision needed. Spec §16 statement that all four were fixed applies only to earlier examples; update with broader counterexamples. 10 must merge final Feature/BHV/Architecture/cleanup compatibility and references. No direct UI/FEC diff; no native approval inferred.

ISS stays open. Final R3 must bind updated 02 rules, 03 inherited-parent and text checks, 04 actual consumers, 06 progress/tests and all incremental multi-part content work. Preserve stable IDs and freeze actual dependency versions. Full HTTP budgets, MySQL, real materials/MCP/models/three gold rounds, production restoration and deployment remain NOT_RUN. Spec stays active / APPROVED / LOCAL_PARTIAL / NOT_DELIVERED.
