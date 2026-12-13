# LITERAL-TEXT-SPEC-01 — independent design R2/3

- New-context read-only reviewer `/root/education_literal_design_r2`, user-requested gpt-6.3-astra/high,2026-12-13. REVIEW-20261028-01. Primary transcription. No reopening of old I01 implementation matrix or additional implementation-review budget.
- Base25412ff2605562e52ea65b0aff6e299669c12f8b unchanged. [R1](REVIEW-EDU-LITERAL-TEXT-DESIGN-R1.md). [R2 manifest](EDU-00/literal-text-01-r2/DRAFT-LITERAL-TEXT-01-R2.sha256)fb7d7e246270a1ee008f018569b013cdf68f27b7b2dd2ec6ed8ffcae1e77b418,3/3; original00467f5d94be1706a95bd87407439252414dcbfcb486938e4e6b4ee42b727729,2/2. R2 body57047e379279f109e51895212da0b23ebd2df914b47083e4fa8fcc214fc65dbd.

## Verdict

**REQUEST_CHANGES:1 confirmed MAJOR,0 BLOCKER/MINOR.** LT-R1-01 partially fixed, actual SystemOne final transport omitted. LT-R1-02 fixed in design only, implementation not approved. High confidence from real static data flow; no actual outbound or execution observed.

## LT-R1-01 — still open: default-enabled SystemOne HTTP

R2 names major match/reuse/coverage/FEAT004/014/textbook routes but misses another provider:

1. agent_processing/contracts.py529–540,554–569 replaces proposal/review names with actual confirmed knowledge names.
2. worker.py479–500 calls accept_proposal after review.
3. proposal_acceptance.py97–124,151–162,199–215 builds state.final_items.i*/r*.name and calls provider.evaluate.
4. stage_provider.py47–49/platform/config.py125 show SystemOne enabled by default. system_one_provider.py82–100 uses its own httpx.AsyncClient.stream POST, outside generate_stage/responses.create.

FEAT001current§322 documents this owner. Existing test_proposal_acceptance.py168 and test_system_one_provider.py33,119 cover review targets,dedicated HTTP and default switch; none are in R2's allowed change inventory or LT06. Upstream restrictions can block normal bad names but cannot establish the draft's explicitly required final-field mutation defense at an unlisted real transport. No actual data egress claimed.

Add10-owned proposal_acceptance.py/system_one_provider.py plus their two unit test files. Validate confirmed-knowledge-derived final_items names before sending; preserve original parent-input policy. Deterministic rejection uses existing proposal_acceptance240–248 advisory unavailable/manual path:zero requests,no target deletion,false-new classification or changed formal proposal state. Isolated HTTP transport tests:normal,post-match mutation,final payload mutation,with/without images,disabled switch and zero-call rejection. Do not add outbound authorization.

Same-root implementation constraint: history_search.py254–255 truncates evidence to4000characters before runner receives it, while R2 demands validating original persisted fields before derivation. Name _contexts pre-slice validation, or explicitly refuse matching when complete provenance cannot be proven. Checking only a previously truncated value is insufficient. Not separately counted.

## LT-R1-02 — fixed at design boundary

Actual education_contracts208–229,education_service817–833/1338–1378/1488–1528/1758–1779 and edit_drafts272–335 support authorization→same-key replay→new-command validation→anonymous422rollback. Old patch remains readable; only a corrected legal new edit can be used; confirm/reuse/merge must reconstruct complete target dictionary and reject old invalid state. Preserve same-key same-body replay,other-body409,new invalid command zero writes/versions/receipts and old-invalid-read/edit-but-no-direct-confirm tests.

content_templates298–306/492–500/546–560 already provides full target revalidation under existing contract repairs. Reuse that authority; do not create another duplicate validator or treat its bugfix as approval of the new literal policy. AI-reference fields retain strict old validation and independent migration/approval. No new tables,queries,external quota or reverse dependency needed for this design.

## Inventory, current-state and evidence

R2 body,baseline andmanifest necessary/correctly placed. Preserve old approved artifacts and ISS/REG. No production file recommended for deletion. Confirmed-name outbound handling belongs in existing send/queue owners, plaintext classification in knowledge contracts. FEAT001/004/014/017 do not claim this policy approved; DTO-VALIDATION ISS/CORE-BOUNDARIES REG remain open. Next candidate must add named missing paths,FEAT001 and actual mounted-host baseline.

82-path baseline initially82/82,ended80/82: only frontend education-learning.test.js and education-mistakes.test.js drifted to40725871…/06b2c158…. Nine supplementary read paths aggregate7827abd82a6d690f581b3adc0bac41c0605f882e44969ca4a513f5fa92f04d77. Hash/text/static call tracing only. Original draft's “registered only” is historical: current submission/confirm.wxml6,20 includes intake.education.wxml22–29 with both components. Actual resources,native two viewports/six themes and noninterpretation still NOT_VERIFIED.

LT01–07 implementation tests,dual databases,native,real provider/network,cloud delivery and release NOT_RUN. No file mutation or subagent dispatch. Before final default design round, recheck the finite set of real transports,not only responses.create/generate_stage, and resolve upstream slicing provenance. All original policy revisions remain DRAFT pending specific user approval.
