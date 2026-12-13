# EDU-01 independent implementation review — R3/3

- Reviewer `/root/education_01_implementation_review`, independent read-only,2026-12-13; primary transcription. REVIEW-20261028-01,development§8,coding constraints,approved EDU01-SPEC02/MP-ARCH/contracts02/03/EXEC.
- Base codex/feat-001-kebiao-mcp@25412ff2605562e52ea65b0aff6e299669c12f8b. [R2](REVIEW-EDU-01-IMPLEMENTATION-R2.md) SHA33dfce29a5331f420b4168834bfdd72276148754cb1c92b7152643bf903a5b90. MATERIAL-COMPLETENESS/MISTAKE-INTAKE issues and CORE-BOUNDARIES REG apply.

## Verdict

**APPROVE, limited to implementation07 local repairs. 0 confirmed findings,0 BLOCKER/MAJOR/MINOR.** All original01findings fixed within independently reproduced scope.54passed/1deselected/1warning plus six mixed-failure permutations and three retry-range probes.48implementation/dependency paths stable before tests,after tests and after probes. High confidence in these repairs; real worker/generator/restart recovery/MySQL concurrency/real content/cloud NOT_VERIFIED. Automatic formal saving and real executor remain closed.

## Snapshot and necessity audit

| Artifact | SHA-256 / result |
|---|---|
| implementation-07.sha256 | 9c91c20060f1c9cd528822911e943402915badca8209ce2d8717da9bf769e2a4,24/24 |
| dependencies-07.sha256 | bc90f43ea40dabb5770e86267d28bdf0f2eb1827ce857ffaa3f84c259ab55ce8,24/24 |
| EVD-EDU-01-R2-07.md | 718d08e19e3e09501751796bd8d04f5698ccb793182006523702a5828ce0ff44 |
| reviewed-06 originals | 24/24 exact original hashes |
| FROZEN02/03 | 6/6,7/7 |

All24task paths explicitly include untracked files. Each [R2 inventory](REVIEW-EDU-01-IMPLEMENTATION-R2.md#snapshot-and-inventory) entry rechecked; all necessary and correctly placed. Only three06→07paths changed: execution.py13c7f0dcd47d3e42756a916325a01e23830439d0c70d8bdd24b3aafd1f033609; test_material_analysis.pye40b316c625e6c01591cde178ae47539e7c9cb6d324e62e3692e22773a9a4226; activeSpec8da3f86b61fd0074b94f4c4902bf72f90180229b1c4ec32f66f0a9a6ed80029b. Existing24-file audit retained, no unrelated change or removable complete file. Actual consumers04serviceaaf65304/intake5260703f,03targetsc1afa888,10completionde254f8e match complete hashes in the dependency manifest.

## Stable findings and independent counterexamples

| ID | Disposition and scope |
|---|---|
| EDU01-R1-01 MAJOR | fixed: direct-parent stem/diagram,cross-page child,20/21sourcecap and05consumer cases. |
| EDU01-R1-02 MAJOR | fixed: explicit blank boxed/unboxed,unknown and unauthorized controls. |
| EDU01-R1-03 BLOCKER | fixed original counterexample:hard-limit termination,no append,full global target proof,real04automatic positive and zero-side-effect negatives. Not full executor acceptance. |
| EDU01-R1-04 MAJOR | fixed: zero-question failure range before/during/after recovery,original fingerprints,generation,fees. |
| EDU01-R2-01 MAJOR | fixed: all locked failures classified,stable hard-limit priority,existing continuation retained,running/invalid states reject. |

R1-04,execution471–545: immutable original ledger scope replaces mutable issue/proposal predicates. Before reclaim,old generation establishes registered set; after all claims enter new generation,accumulated attempts retain restriction. Independent real04submit/Operations/queue_retry probes used service_failure in addition to author provider_timeout,reclaimed in reverse order and published in reading order. Original-success/failed-piece counts0/1,0/2,1/2 yielded ledgers respectively[(1,2,20)],[(1,2,20),(2,2,20)],[(1,1,10),(2,2,20),(3,2,20)] as(shard,calls,cents). Same-key only one enqueue. Before/during/after every publish and after full recovery,new shard or changed fingerprint rejects; successful replay no extra fee; first-run multi-shard still succeeds; expected question counts correct; LearningRecord/ReviewItem/ReviewFeedback all0.

R2-01,execution109–260: _failure_reason deduplicates all scoped unfinished states/reasons with enum-count+1bound; running/invalid states block finish. Existing valid continuation takes priority;otherwise explicit hard-limit order,keeping original per-piece reasons. Independent six permutations of provider_timeout/needs_split/budget_exhausted across pieces2–4,reverse failure reporting,explicit conflicting issue=needs_split,after real saved question1: every resultpartial/budget_exhausted,count1,continuation.order1/actual end-source/narrow_scope/remaining_unknown=true,ledger4calls40cents. Retry[] and automatic authorization reject; formal/review/feedback0. Existing continuation,zero-question,running piece and explicit timeout conflict also tested.

## Independent checks

Python3.12.11/pytest8.4.2,single-processSQLite. `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q --tb=short -k 'not mysql'` with explicit nodes:

```text
tests/unit/test_question_segmentation.py: shared_source_cap_includes_parent_but_not_parent_work
tests/integration/test_material_analysis.py: locator_to_mistake_check_preserves_authority;
 budget_boundary_is_terminal; continuation_stops_later_location;
 retry_unknown_location_via_learning_submit; location_proof_covers_exact_sequence_lease_and_input;
 unknown_location_rechecks_remaining_envelope; only_location_cannot_authorize_targets;
 target_completion_order_limits_rollback_and_attempt; explicit_zero_target_completion_never_grants_auto;
 mixed_failures_preserve_hard_boundary; zero_question_retry_never_grows_registered_set;
 running_then_mixed_failure_zero_or_existing_boundary; repeated_numbers_scope_and_bounded_pages;
 failed_shard_recovery_skips_successful_work; cancel_compares_four_original_versions_and_replays_after_stop;
 retry_lease_eligibility_and_clock; unsealed_ready_is_not_automatic;
 edit_rollback_replay_and_immutable_old_revision
tests/integration/test_education_confirmation.py: worker_only_auto_confirms_authorized_existing_equivalents;
 partial_analysis_is_never_auto_confirmed_without_complete_work;
 automatic_receipt_resume_must_recheck_unfinished_analysis;
 c01_cancel_cannot_leave_unreachable_pending_root;
 registered_target_cannot_disappear_from_complete_analysis;
 four_clock_cancel_preserves_accepted_first_twenty_after_second_slice_stops;
 auto_needs_target_completion_even_after_all_registered_members_match
tests/integration/test_education_mistakes.py: locator_chain_cross_page_parent_is_not_an_attempt;
 locator_chain_only_authorized_parent_diagram_can_enter_solver
tests/integration/test_education_end_to_end.py: http_cancel_finalizes_interrupted_receipt;
 resolution_questions_include_only_direct_parent_sources; target_plan_cannot_finish_a_staged_prefix;
 explicit_zero_target_plan_requires_the_full_sealed_input
```

Each listed suffix is prefixed test_ and selected as pytest::node. Exit0,**54passed,1deselected,1Starlette warning,13.88s**; MySQL excluded,not passed. Extra `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=apps/api/src:tests/integration .venv/bin/python -` memory probes: six permutations exit0; initial retry probe improperly reused one operation key across different batches and correctly failed409/exit1. Correct separate per-batch keys retained same-key replay within each batch,all three groups exit0. No probe scripts persisted; no source/test/index edits. Historical06Red not independently replayed; author22/Ruff/mypy not inherited.

Author genuineRed3failure/2control assertions use production reserve/fail/publish/finish/snapshot/04submit and distinguish both causes. No compile/fixture errors substituted for businessRed. Manifest,old originals and HEAD checks exit0,48paths unchanged at three observations.

## Architecture, documentation and residual risk

Finish and reservation remain material-owned and use original runs/input/job locks. Old first-failure limit1 and proposal-based scope inference removed; no new API,table,field,stage,authority or policy. Location and target proofs remain distinct real responsibilities. All original compatibility paths still have consumers; no early deletion,retain original delivery+7day review condition. No unnecessary abstraction or unrelated refactor found. Code-level bounded reads pass; MySQL plan/scale unverified.

FEAT001/016/017,BHV andArchitecture correctly state local integration,actual media,default-off,terminal digest unable to reconstruct lost originals. Spec§8/16 accurately says candidate pendingR3; coordinator must append this verdict without rewriting reviewed bytes. Contracts§7 two deviations fixed. ISS/REG should append version-bound evidence; overall related-domain issue cannot be closed from01alone. API48/deploy remain NOT_RUN. No new document-policy ambiguity or architecture exception.

TP02/03/04/05 targeted invariants pass; TP06 complete old-chain regression PARTIAL; TP07 real66images/human gold/three-run effect NOT_RUN. Scope/auth,privacy/media,externalfailure partialsynthetic; fullMySQL concurrency/migration,actualclaim/generator,unfinished-plan restart recovery,alltests,DAG,realMCP/model,capacity,monitoring,rollback,native/themes/two viewports,cloud delivery NOT_RUN. No new frontend diff/DREV,N/A for this repair.

Default three review rounds ended; no automatic fourth required or authorized. Any later new boundary/defect needs explicit scope,hypothesis and budget. **Final APPROVE limited07local repairs. Spec APPROVED/active/LOCAL_PARTIAL/NOT_DELIVERED.** No commit,push,release or permission to enable actual executor.
