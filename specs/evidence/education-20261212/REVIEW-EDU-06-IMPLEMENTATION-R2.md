# EDU-06 independent implementation review — R2/3

- Independent `/root/education_06_implementation_review`,gpt-6.3-astra/high,2026-12-13,read-only; primary transcription. REVIEW-20261028-01, approved EDU06-SPEC02/MP-ARCH/contracts02/03/EXEC. Prior [R1](REVIEW-EDU-06-IMPLEMENTATION-R1.md) SHA200c0fe9b1146d1cd1021661251866bdfa534ec63eec87f7bc74d90a4c406320.
- Base25412ff2605562e52ea65b0aff6e299669c12f8b plus review-local-07.sha256e9e268094c9cd7aee7eb349aea54734aba8d0944054437088cb15b09da3493ef,42/42 before/after. Implementation3096cfcae81b19dfd392194362444bb98f1eb707a113ac7ff5c3ce6b396b4930,6/6. Frozen02/03 respectively6/6,7/7. No workspace edit or agent dispatch.

## Verdict and stable findings

**REQUEST_CHANGES:1 shared MAJOR remains,0 new findings,0 BLOCKER/MINOR.** Four local findings fixed at this revision; shared mathematical literal problem still prevents full approval. Confidence medium-high for local synthetic behavior, medium-low for final integration.

| ID | Disposition and independent evidence |
|---|---|
| EDU06-R1-01 MAJOR | fixed. Each04transaction projects actually accepted semantic identities to new snapshot; original choices/candidates remain.124 choose1 leaves123,choose123 via100+23 leaves24 then1. Cross-chapter same identity covered. External clock/binding stale until trusted republish;GET read-only. Throw after projection gives zero learning, clock7/no version8 candidates; original retry/replay recovers. |
| EDU06-R1-02 MAJOR | fixed. Current withdrawn book chapters readable but backfill blocked; new input does not silently restore. Explicit current-version confirm regenerates candidates. Old withdraw key read-only replay, old version/new key and old selections reject. Same directory across terms remains isolated. |
| EDU06-R1-03 MAJOR | fixed. Original committed selectBackfill scope from restricted registration bindsS/actor/progress/selection/path/request digest. Each slice recomputes complete contiguous ordered≤2000details, verifies digest and signature,continuation only original tail. Missing/reorder/replacement/101st and resumed-tail mutations reject. Additional same actor/progress/equal-request but different registered signing operation transplant rejects. No external detail-mutation endpoint found. |
| EDU06-R1-04 MAJOR shared | unresolved. Six old comparison examples on directory second page now pass. Current00content_contracts55b946ed equals [supplemental review](REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md) which independently proves compact1<x and x=2，y>0 rejected and spaced version accepted through03→06. Same root EDU00-I01/EDU03-R2-02, not a new duplicate. No unauthorized new00review started. |
| EDU06-R1-05 MINOR | fixed. Cancel returns actual signedrevision1, not inventedrevision2.101-choice first20 saved then cancel preserves20;old operation replay identical, new-key cancellation and further writes reject. Historical partial/20/remaining80 describes old operation, grants no continuation.04/10 consumer clarity still required. |

## Necessity, placement and documentation

All42manifest entries plus manifest necessary and correctly placed: active06Spec; curriculum_progress models/domain/service/router; integration backfill test; seven stagedEVDs; baseline/synthetic/dependency/implementation/review manifests;11preserved prior Spec/service/test/domain/router originals. No extra routes, permissions, sharedDTO, cross-domain table writes, independent mistake review, unrelated cleanup or safely deletable file found.04owns transaction/formal learning,10ledger/key/host,06derived progress;03source proof and06consumer checks protect distinct boundaries. Service long but coherent. No newADR required for these repairs.

FEAT001/006/014,BHV andArchitecture local/default-off claims do not contradict cloud delivery;10must merge explicit-current-confirm after withdrawal,each accepted slice coverage projection, independent backfill, cancel-only-unused and read-only old receipt. Existing source admission remains closed; no new policy ambiguity. UI/DREV/native N/A for this backend diff. Known frontend recovery display remains unverified, not assumed correct.

## Actual independent checks

With PYTHONDONTWRITEBYTECODE=1:

```bash
.venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_textbook_backfill.py tests/integration/test_education_confirmation.py tests/integration/test_education_operations.py -k 'latest_pages or withdraw_requires or signed_range or frozen_order or partial_retry or exact_exclusion or exclusion_boundaries or one_hundred_then or same_directory or all_covered or stale_unauthorized or pages_and_chapter or candidate_queries or router_dual or prior_review or backfill_parent_receipt_replay or (selection_scope and sqlite) or selection_expiry_binding or purge_only_frozen or synthetic_directory'
```

Exit0,27passed/91deselected,oneStarlettewarning,8.16s. Separate five named nodes in confirmation/backfill (parent_receipt_replay_and_chunk_rollback,explicit_conflict,farthest_direct_evidence,complete_directory,repeated_cursor):7passed,exit0,1.03s,overlap with first set; not additive independent count. `PYTHONPATH=apps/api/src:tests/integration .venv/bin/python -B -` SQLite probe,exit0,signature-operation transplant and projection-after-write rollback/retry passed. Owner64/static/worker results not inherited.

Prior originals resolved by checking all preserved directories:03=15/15,04=22/22,06=34/34; initial narrow-history script failed because domain was preserved in another version. Dependency07 began18/25/ended17/25;07b19/25→18/25. Actual27path hashes changed from9147cbd5 to9e5bb4e1 to01f23bfe across separate phases; changes include04service/tests,02templates,03tests.10operations5ac7ab31,04backfill23a2b853,03directoryd4e83473,signinge2514fb3 stable. Therefore no unified deployment-revision PASS. Fault probe and second test run individually sampled before/after their exact revisions.

## Limits and next boundary

No new local must-fix. TP01/02 partially verified with complete/missing proofs,2000inputcap,furthestchapter,terms andwithdraw; sharedtext FAIL. TP03–06 local pagination/signedscope/default-no-review/historyoptin/rollback/cancel/frozenpurge pass within above cases. TP07real full source NOT_RUN. Max2000rows copied per accepted slice:MySQL plan/lock latency/capacity/history retention,allcoverage-clock writers,wholeworker,dualparents,realMCP/model/materials/native/cloud/fullrepository NOT_VERIFIED. No full migration/cleanup/rollback replay in this review. New AI/count/archive/sample proposals excluded.

Remaining default third round must be limited to later specifically approved shared fix and changed final ledger/host dependencies; do not spend it on known unchanged I01. Before enablement verify same input/version/book full-batch publication,external-clock trusted republish,2000row capacity and client cancellation-history meaning. Issue remains open with four local fixed dispositions. Spec APPROVED/active/LOCAL_PARTIAL/NOT_DELIVERED; no release authority.
