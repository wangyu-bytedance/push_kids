# EDU mistake groups — independent design review R1

- Independent read-only reviewer: `/root/education_contract_review`, user-requested model/effort inherited; 2026-12-13. Primary transcription, no implementation approval.
- Base: `25412ff2605562e52ea65b0aff6e299669c12f8b`. Candidate [MISTAKE-GROUPS-SPEC-01](EDU-00/mistake-groups-01/MISTAKE-GROUPS-SPEC-01.md), DRAFT manifest SHA-256 `a1a1c2348254cd06a9dc3024771ff8afaf4e65a131b6ca4433fcad20b4af072e`, 4/4 before and after.
- Scope: new bounded group directory and member snapshots; opt-in Shanghai-day projection on existing question stream. Original approved DREV and existing API compatibility remain constraints. This candidate is outside [REVIEW-PACKAGE-02](REVIEW-PACKAGE-02.md).

## Verdict

**APPROVE_WITH_MINOR: 0 BLOCKER, 0 MAJOR, 1 MINOR.** Suitable for specific user approval after the small clarification below. No product code, API, or data implementation authorized by this review. EDU08-R1-04 remains unresolved until implementation and actual host verification.

## MG-R1-01 — MINOR — vanished group precedes cursor validation

When a concept's final question is withdrawn after the directory was read, existing `mistakes/education_queries.py` checks concept existence before cursor validation and returns `404 not_found`. The draft's blanket invalid-anchor rule could imply `422 invalid_cursor`, conflicting with original error priority and leaving the frontend retrying a vanished selection.

Keep existing priority: an existing filtered resource with an invalid anchor returns `422 invalid_cursor`; a selected group whose final association disappeared retains `404 not_found`. On either invalidated selection, 08 stops pagination, clears that selection and refreshes the directory. Authorization or child invalidation clears the private window. Only explicitly absent old-service capability permits fallback. Add MG-03 cases for last-question withdrawal before the first member page and whole-group disappearance before a later page. Existing §9 paths suffice; no new parameters needed.

## Design and evidence

The proposed filtered relation deduplicates question/concept pairs and global questions separately, retaining an unmatched group. Latest-attempt scope predicates must apply consistently to totals, groups and member pages; current old implementation applies that join only to card rows. Member snapshots must preserve normalized scope, filters, omitted-unmatched=false, both clocks, timezone and ordering. Time pages retain actual occurred_at/id anchors while projecting Shanghai day keys, avoiding day-label cursor ambiguity.

MG-02 must respect storage precision. Migration 0033 uses `DateTime()` and the MySQL dialect compiles `DATETIME` without fractional precision. Test representable windows, SQLite/pure-time microsecond boundaries, and actual MySQL stored timestamps with adjacent integral seconds. Do not promise recovery of original historical microseconds. Changing storage precision would require a separately approved migration.

The design can fit eight business SELECTs and a 64 KiB envelope, but no actual query-plan, latency or scale evidence was produced. DREV card fields including question number, source page, attempt count and vocabulary theme still lack complete projections; this group-only proposal does not establish full DREV acceptance.

Reviewer reran the offline OpenAPI overlay: 47 paths, 49 operations, 126 schemas; three positive, eight negative and 51-item overflow examples matched expectation. Three semantic-invalid examples remain structurally valid and require business tests. Original baseline ended 22/27 unchanged; drift: EDU08 Spec, UI-019, index.js, index.wxml and frontend test. Forty inspected paths, sorted relative-path SHA lines, aggregate `912d9e168afcf2d3b97a12495db4188000e216d6f843792bde298915116cff58`. 05 query implementation and approved DREV stayed unchanged.

## Limits and next step

MG-01…04 implementation, dual database, real HTTP, scale/latency, native, independent implementation review and cloud delivery: **NOT_RUN**. Preserve this candidate's original bytes, issue a clarified revision and obtain specific approval before implementation. New grouping semantics cannot be inferred from page-local row counts or synthetic grouped fixtures.
