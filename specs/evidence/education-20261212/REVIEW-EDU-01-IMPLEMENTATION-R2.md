# EDU-01 independent implementation review — R2/3

- Reviewer: `/root/education_01_implementation_review`, independent read-only, 2026-12-13. Primary transcription. REVIEW-20261028-01, approved EDU-01-SPEC-02, EDU-MP-ARCH-01, contracts02/03 and existing EXEC integration scope.
- Base: `codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b`. Prior [R1](REVIEW-EDU-01-IMPLEMENTATION-R1.md), SHA `dbd1b4e0c23512d025c3d9416e8c6d7a6ee64009dba947549489356b364dfcac`.
- Scope: material segmentation, source/blank evidence, bounded execution ledger, retries, terminal proofs, real 04/05/10 synthetic consumers. No real child data, external calls, paid inference or production writes.

## Verdict

**REQUEST_CHANGES: 2 unresolved MAJOR, 0 unresolved BLOCKER, 0 MINOR.** R1-01/02 and original R1-03 formal-write counterexample fixed. R1-04 ordinary retry fixed but zero-question branch remains unsafe. New R2-01 loses a hard-limit continuation in mixed failures. High confidence for reproduced defects; limited confidence for the unassembled full executor. Do not enable automatic formal saving or model execution.

## Snapshot and inventory

[implementation-06.sha256](EDU-01/implementation-06.sha256) SHA `78d80b72d92ae689db877650742ebd9dae1d21c16b2b79dca2113dd804390241`: 24/24 before/after. EVD TARGETS06 SHA `341d8f8ac958f9f52f7b80623e48a776a996d8ff5148346443c1f25cef109c67` unchanged. All 24 task paths were untracked and included explicitly. Preserved 03c/04/05 originals verified 21/21,23/23,23/23. Frozen02/03 verified 6/6,7/7.

All 24 paths necessary and correctly placed, no removable whole file:

| Paths relative to push_kids unless specified | Necessity / placement |
|---|---|
| material_analysis/__init__.py | Domain package boundary. |
| material_analysis/models.py | Seven scoped tables, versions, sources, ledger; migrations remain 10-owned. |
| material_analysis/evidence.py | Role and explicit-blank validation. |
| material_analysis/service.py | Public transaction participants and authorization. |
| material_analysis/queries.py | Bounded reads and cursors. |
| material_analysis/edits.py | Input revisions, stale drafts, original batch callback. |
| material_analysis/router.py | Transport and named injected callbacks. |
| material_analysis/cancellation.py | Four-clock cancellation. |
| material_analysis/access.py | Actor, input, media and lease guards. |
| material_analysis/nodes.py | Physical questions and direct-parent links. |
| material_analysis/execution.py | Reservations, accumulated fees, retry and publish; two defects below. |
| material_analysis/books.py | Original trusted book snapshots. |
| material_analysis/location.py | Independent location sealing with actual consumers. |
| material_analysis/target_completion.py | Terminal target digest, distinct from resumable plan storage. |
| agent_processing/question_validation.py | Provider output and coordinate boundary. |
| agent_processing/question_extraction.py | Locator adapter, keys and independent field evidence. |
| tests/unit/test_question_segmentation.py | Shared-source capacity contracts. |
| tests/integration/test_material_analysis.py | Real service and cross-domain cases; add new counterexamples. |
| EDU-01/mysql_probe_03.py | Historical database evidence only. |
| specs/active/EDU-01-QUESTION-SEGMENTATION.md | Approved scope and unfinished state. |
| EDU-00/FROZEN-02.sha256; FROZEN-03.sha256 | Immutable original approvals. |
| EDU-01/handoff-03.md; handoff-04.md | Versioned interfaces and historical corrections. |

The 06b dependency manifest SHA `1539fdebcaba39937da90de9731b8aa2283e771344df7ecab26572f4b919692c` matched only 16/23. Recomputed actual dependencies, in original manifest order, aggregate `0e066c58a6e2714c11640b0f5f65ecb3d0b6941c85813c9fd381afac16a3af24`, stayed stable before/after tests and probes. Changed actual files:

| File | Actual SHA-256 |
|---|---|
| learning/education_service.py | aaf65304870ed9af6ea5f83c871c91ee3a987124059593808b7b3bc2b43315cb |
| learning/education_intake.py | 5260703f5252bc49463886feb4827628148007bb0d1298b8f7a74cce80040e29 |
| test_education_confirmation.py | e76fcb061f63ae2edbb770530dcf64c57114d1c61b3d7b686d5e60fb7f59d460 |
| test_education_end_to_end.py | 36d580e5151dd714b6d2ac8c78cb5a88925d571dcc9884e29a93051cf8065413 |
| agent_processing/textbook_chapter.py | af27715505d9ca2085194e2bbe3cee5740f914595e0bf3f45809a7eea29fd087 |
| knowledge/education_targets.py | c1afa888760ab66ad8dddc4e0bb9ed3a9c188caf21ae9c464ebc4fc204420783 |
| bootstrap/analysis_completion.py | de254f8e592d65c822ba6b37f55c5ef0d840fd55ef4c4f5c8e27f2b77532d0b0 |

## Stable findings

| ID | Disposition |
|---|---|
| EDU01-R1-01 MAJOR | Fixed original cases. Own plus direct-parent stem/diagram key and page projection agree; actual05 preserves cross-page child, excludes parent answer/annotations; wrong parent, missing image/page and 20/21 source limits reject. |
| EDU01-R1-02 MAJOR | Fixed. Explicit blank with/without a box passes actual Locator→05; unknown/conflict still restricted. |
| EDU01-R1-03 BLOCKER | Fixed original automatic-write counterexample. Hard limit denies auto, continuation forbids append/late publish, location proof verifies real sequence/input/lease/ledger. 04 every automatic slice checks full ordered target proof; missing/tampered/only-location cases create zero formal facts. Valid full case passes. Full executor remains unverified. |
| EDU01-R1-04 MAJOR | Partially fixed; zero-question retry can expand original work, below. |
| EDU01-R2-01 MAJOR | New confirmed mixed-failure continuation omission, below. |

### EDU01-R1-04 — zero-question retry loses original allowed range

`material_analysis/execution.py:269–283,486–504`. Spec §3.6 permits rerunning only registered failed slices. Actual in-memory SQLite, original material fixture, 01 ledger/services, 04 submit and Operations:

1. Only slice1 registered, fails provider_timeout without any stored question; finish yields failed, proposal_revision=0.
2. Normal `Retry(question_ids=[])` succeeds and queues original work. A valid second-attempt lease is simulated.
3. Reserving unregistered slice2 initially rejects with StaleRevision.
4. Reclaim original slice1 with its fingerprint and publish success; now reserving unregistered slice2 succeeds.

Observed ledger `(shard,generation,state,attempts,reserved_cents)`:

```text
[(1, 2, 'succeeded', 2, 20), (2, 2, 'running', 1, 10)]
```

No accumulated reservation was reset and no external call occurred. Publishing the last failure clears issue, while zero-question failure never advanced proposal_revision; both predicates used to infer a restricted retry disappear. Bind the retry allowlist to original registered slices and generation, independent of mutable issue/proposal presence. Preserve normal first-run multi-slice discovery. Test zero-question one/multiple failure and prior-success cases before, during and after recovery; changed fingerprint/new slice always reject, successful work never recharged, original failed work accumulates fees.

### EDU01-R2-01 — earliest transient failure hides later hard limit

`execution.py:110–156,179–208,360–389`. Real finish_analysis→batch_snapshot→queue_retry, no caller-supplied override:

| Successful slice1 | Slice2 | Slice3 | Actual snapshot and recovery |
|---|---|---|---|
| One saved question | provider_timeout | needs_split | partial/provider_timeout, continuation=None; retry rejects unlocated slices. |
| One saved question | needs_split | provider_timeout | partial/needs_split, order1 split_material/remaining_unknown=true; hard-limit retry rejects. |
| One saved question | provider_timeout | budget_exhausted | partial/provider_timeout, continuation=None; retry rejects. |

Finish takes only the earliest incomplete ledger row; retry reads all failures and correctly blocks hard limits. Thus identical failures reordered produce incompatible recovery guidance and omit contract §7's continuation. Existing work survives; no automatic formal write was observed. First reject unfinished running slices, then evaluate all bounded failures with stable hard-limit priority. Preserve valid continuation and real source anchor, handle explicit transient issue conflicting with ledger hard limit. Test both hard limits, permutations, caller issue, existing continuation, zero questions and running slices; retain successful results and zero learning/review side effects.

## Independent checks and effectiveness

Single-process `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q --tb=short` with explicitly named segmentation/material/confirmation/mistakes/end-to-end nodes: shared source cap; locator_to_mistake_check; budget_boundary; continuation_stops; retry_unknown_location_via_learning_submit; location_proof; remaining_envelope; only_location; target_completion order/limits/rollback/attempt; explicit_zero; worker_only_auto; partial_analysis; automatic_receipt_resume; C01 root; registered_target; first_twenty cancellation; target_complete requirement; cross-page parent; authorized parent diagram; HTTP cancel; resolution parent sources; staged prefix; sealed zero plan. **Exit0,40 passed,1 MySQL-condition skipped,1 Starlette warning,9.84s.** Skipped condition is not PASS.

Two separate `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=apps/api/src:tests/integration .venv/bin/python -` in-memory probes exited0 and produced the above failed business expectations. No script was persisted; zero exit means probe completed, not that product behavior passed. Hash checks and preserved-original replay passed; old dependency-manifest verification exited1 and drift is explicitly recorded. No author Ruff/mypy/MySQL counts were inherited.

TP01/02 local producer→consumer cases pass; TP03/04 fail on recovery; TP05 original formal authorization/C01 passes within actual synthetic cases; TP06 old chain partial, TP07 real66-image/human gold/three-run evaluation NOT_RUN. Existing happy paths lacked all-failed-zero-question and mixed-transient/hard-limit order cases. Add those meaningful regression cases before the final review round.

## Architecture, documentation and limits

Read paths preserve domain ownership and no cross-domain formal table write by01. Location sealing and target digest have different real consumers and cannot replace each other. Terminal digest cannot reconstruct lost generation originals; TARGET-RECOVERY remains a separate draft and is neither a new duplicate defect nor a verified capability. Real claim/generator and cross-restart unfinished-plan recovery remain closed.

FEAT001/016/017, Behavior and Architecture correctly qualify local/default-off and legacy compatibility but must incorporate this R2 result. Contracts02/03 §7 remain authoritative: success preserved, hard-limit continuation, only failed-slice retries. No new product-policy ambiguity or public API/table is needed for the two current repairs. If chosen repair expands such a boundary, obtain specific revision approval. Old worker/media/learning/mistake paths have active compatibility consumers; no whole file can safely be deleted. Main duplication risk is inconsistent independent finish/retry failure classification.

Frontend and DREV changes N/A for this backend diff. Native/two viewports/themes/accessibility, complete API48 replay, global DAG, MySQL concurrency/migrations, capacity/query plans, all production writers, trusted media, real provider/MCP/materials, human gold, logging/monitoring/rollback and cloud delivery NOT_VERIFIED. No source/index mutation by reviewer.

ISS MATERIAL-COMPLETENESS and REG CORE-BOUNDARIES remain open. Fix two proven branches with genuine Red, preserve this snapshot, then use the default third round for these two findings, original full-authorization guard and C01 plus affected adjacent cases. If the same premise fails again, reassess state/range ownership under protocol §8 rather than continue local predicates. Spec remains **APPROVED / active / LOCAL_PARTIAL / NOT_DELIVERED**. No commit, push or release evidence.
