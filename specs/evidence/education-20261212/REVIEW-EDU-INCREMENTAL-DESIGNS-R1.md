# Education incremental designs — independent R1

- Reviewer `/root/education_contract_review`, independent read-only `gpt-6.3-astra / high`,2026-12-12; primary transcription. REVIEW-20261028-01 and code-review workflow; HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`.
- Two independent DRAFT scopes, no implementation approval. Neither replaces contracts02/03 history or implementation review.

## A — sample-review-04

**REQUEST_CHANGES: 1 MAJOR,0BLOCKER,0MINOR.** DRAFT-04.sha256 `2b47084d5a6868908e456f4355c87fbfd3aeddf82c63333fc3324a4dc343e64b`,6/6. Confidence high.

**SAMPLE-04-R1-01 — MAJOR: replay cannot distinguish truncated receipt from legitimate empty sample.** EDU-CONTRACTS-04.md requires damaged receipts rejected, but sample-04.delta.json StoredReviewSample only binds each remaining item. ExistingOperations claim/advance holds request digest/state and parts reader checks sequence/bytes/JSON, not original response count/digest. In-memory mutation of examples pass[4][1] from1item to empty retains required keys,upper9,anchor6 and valid array; zero remaining item digests to check. Removing last item similarly passes. Current members cannot reconstruct original because legitimate empty sample never redraws.

Add required **internal sample_digest** bound to operation identity,request_digest,list,snapshot,upper,anchor and complete orderedbindings; verify before current permission/member revalidation. Add trueempty,drop-tail,clear,changedanchor/crossreceipt transplant toTP04-03. No publicfield/table/general registration needed. Preserve original draft, fix and independently recheck before user presentation.

Other design appropriate: oldworksheet lacks group/member/requestkey; dedicatedPOST and restrictedledger,defaultoff,writepermission,shorttransaction,≤20items,cleanup and productionrate-limit gate necessary. No approvedUIentry. ThreepublicDTOs/onecommand/internalbinding and precise02/10paths necessary, no redundant alternative implementation identified.

## B — c04-count-01

**APPROVE for independent user presentation: 0 confirmed findings**, not implementation approval. DRAFT-C04-COUNT-01.sha256 `caf3b008ac383be9c0e4159803d977bc9a1efee4fd15124d03aacd7091ba3bdd`,3/3. Confidence medium.

Newcount restricted to samefamily/child/knowledge/point validformaloccurrence,exclude oldEvidence contribution,allows formal sources withoutReview. Existing_source_count onlyoldEvidence proves need. Fixedbootstrap-injectedScalarSelect preserves one read snapshot and3+3SQL,avoids shadowwrites and reverseimports. It is a new expression-level cross-domain contract requiring explicit approval.0035oldSQLonly,readywithoutport expliciterror.04/10paths andCNT01..06 cover boundaries; dualDB correlated scans,exactstringcomparison and allfactories still require actualimplementationevidence. No basis for extraindex/permission/shapechange or silently using alternative+1SQLbudget.

## Verification and limits

Python-B text/SHA/JSON/byteprobes executed, no file writes. Final referenced baselinesA20/22,B16/19: A10activeSpec/bootstrapeducation drift;Bbootstrapapp/confirmation/end_to_end tests drift. Rebind actualpaths before implementation. No pytest/MySQL/native/model/cloud/release;0 runtimeTPs established. Draftfacts/diagrams/alternatives/state/TP/owners reviewed;productiontruth/docs and independentimplementationReview remain later gates. No cloudDONE,commit or userapproval inferred.
