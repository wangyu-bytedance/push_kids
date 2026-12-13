# EXISTING-LEARNING-SPEC-01 — independent design R1

- Reviewer `/root/education_contract_review`, gpt-6.3-astra / high, read-only,2026-12-12; primary transcription. FEAT-005, BHV-025 and frozen contract§7 apply.
- HEAD25412ff2605562e52ea65b0aff6e299669c12f8b; DRAFT `b10889666c7c87740d97dd1fa181b7e9c0d6534fabf8a5f1f3535ad2d7e87a1d`,2/2. Baseline12/16 current;01service/execution,04education_service and10analysis_completion drifted. Additional intake SHA `9e15d4b9d52372ae5c6ab0a8f0d740c8e9c4c6d09237eefb2ad4f30cd6bd0caf` read.

**REQUEST_CHANGES: 1 confirmed MAJOR,0 BLOCKER,0 MINOR; high confidence.** ARC-R1-01: first finalizeLearning in learning/education_intake.py uses existing_learning=True. Ordinary learning lock_batch does not require active, and freeze_input can change uploading to queued. A pre-archive upload placeholder can therefore first freeze after archival. With no archived_at, later proof cannot distinguish this from allowed work. Current default-off assembly is not evidence of an online incident. Closing stage_content alone does not establish the required boundary.

After original-key replay has returned, first photo finalization must require exact child scope, active and not deleting under the existing child lock before snapshot/freeze. Preserve already frozen retry, original replay and existing drafts. Add this existing EDU-04§9 file as a required corrected dependency in the new Spec; no new HTTP or ER is needed. Regress archive-wins (zero freeze/job/proof) versus freeze-wins (finish/replay allowed), plus rollback and deletion precedence.

The remaining single-use proof design is viable:04 signs only original same-transaction targets and01 source authority;02 recomputes actual parameter digest and checks trusted object, session/transaction and purpose; append separately checks record.submission_id.10 fixed injection retains dependency direction. Missing proof keeps active requirement; deletion, subject, authorization and per-chunk checks remain. No verified host means stage_content stays closed.

All runtime TP, dual-database races, implementation review and delivery NOT_RUN. Owner must preserve original DRAFT and produce a bounded R2 before presenting as ready. This design finding neither authorizes the new port nor closes the archived-work implementation issue.
