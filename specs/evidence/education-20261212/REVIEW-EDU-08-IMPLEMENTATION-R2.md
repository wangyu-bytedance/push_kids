# EDU-08 FIX-05 — independent implementation R2/3

- Reviewer `/root/education_08_implementation_review`, independent read-only,2026-12-13; primary transcription. REVIEW-20261028-01, EDU08-SPEC02/MP-ARCH,contracts02/03,SHARED-UI01,FDB-20261107-05,FEC-20261107-AGENT-DEVICE-MATRIX-03 and read budgets001–004.
- Base25412ff2605562e52ea65b0aff6e299669c12f8b. [R1](REVIEW-EDU-08-IMPLEMENTATION-R1.md). FIX05 [manifest](EDU-08/fix-05/final.sha256)0bca3f427ca717a5ef98892f4b7cd775bd84d9d16d279cebe1bc123c584f8119,11/11 before/after; EVDf8af33a8,Spec0c892248.

## Verdict

**REQUEST_CHANGES:4 unresolved findings,0 BLOCKER,3 MAJOR,1 MINOR.** Original cross-profile blocker fixed. Original grouping remains partial; three additional recovery/compatibility findings confirmed. High confidence in actual controller probes; backend/native combined behavior unverified.

| ID | Disposition |
|---|---|
| EDU08-R1-01 BLOCKER | fixed. Clear old scope before startup waits; rebind actual child after syncSelection. Archive fallback/no-child/failure/equal digest new child/late page tested. |
| EDU08-R1-02 MAJOR | fixed original cases. Same attempt observation/version atomic; different attempts separated; withdrawal clears; append re-reads actual receipt; failed reads block stale actions. New mixed question-level capability issue below is distinct. |
| EDU08-R1-03 MAJOR | fixed. actions.js Shanghai-day helpers and both hosts consistent across UTC/Shanghai/LosAngeles year boundary; display2027-01-01,write2026-12-31T16:30:00.000Z. |
| EDU08-R1-04 MAJOR | partial/unresolved. Panel draft/apply/clear/date-window restored. Knowledge directory/drill/member paging,Shanghai day headings/full-day unique counts remain absent. Specific new contract stillDRAFT, no fake counts or premature approval. |
| EDU08-R1-05 MAJOR | fixed. Shared facts template in independent/history/record hosts distinguishes teacher,parent,assisted and answer/process verdicts; unknown remains unknown. Separate05AI-reference carrier remains a known dependency. |

## New findings

### EDU08-R2-01 — MAJOR — history detail retry runs pagination

detail.js117–132 and detail.wxml44–50. Actual controller has history[a1,a0]; exact GET /mistakes/m1/attempts/a0 fails. Visible Retry sends an event into history(id), takes non-string branch and requests /attempts?limit=20 instead of re-reading a0. History becomes[a1,a0,a1,a0], original detail not loaded, error cleared; an existing next cursor may advance a page. Also exists in preserved HOST04. Violates TP05 restoring the failed operation.

Track failed exact attempt ID separately from list-page error/cursor; retry that operation only. Clear on success/exit/scope change. Cover first/tail page,existing cursor,repeated failure and child switch, with no duplicate rows,unexpected pagination or writes.

### EDU08-R2-02 — MINOR — selected second-page filter loses name

index.js65–82,90–118,127–143; index.wxml25,70–78. Actual05-shaped50item concept pages: select page2c51“分数”,apply,open detail,return,reopen filter. draft.concept remainsc51 but label becomes generic“知识点”; applying still sendsconcept_id=c51. First-page rebuild forgets selected name. Keep selected scopedID+name in bounded state; clear on scope/selection reset. Test page2select/detailreturn/morepages/empty result. No new directory API required.

### EDU08-R2-03 — MAJOR — manual latest attempt incorrectly grants whole-question edits

detail.observation.js105–119;detail.js39–48,148–195;detail.wxml32,37–42. Backend reference:mistakes/service.py140–157,176–226,263–265,307–325,344–357;education_queries.py274–334.

Question already has education attempta1. Parent appends newer manuala2,server updates latest_id; exacta2Observation returnslegacy=true. Actual controller now hasq.attempt_id=a2,q.revision=3,observed=null,canWrite=true,showing old edit/organize/delete. Edit emits legacy PATCH /mistakes/m1. Backend _legacy_only checks any edu detail for the whole question; a1 remains, so PATCH/DELETE reject. Frontend request reproduced; rejection established from server code, not real HTTP. No unauthorized successful write claimed.

An attempt's legacy status cannot establish whole-question legacy capability. 08/05 must use reliable existing question-level authority; proven mixed questions suppress unsupported question-level actions while retaining per-attempt actions, pure old questions retain original manual/edit/delete. If current approved DTO cannot identify this on cold reopen, submit a specific permission-projection revision, never scan all history or expand backend authorization.

## Inventory, placement and current facts

All11paths necessary/correct; no complete file safe to delete:

| Path relative pages/ except test | Duty |
|---|---|
| mistakes/index.js | Profile window/filter/pagination;R2-02. |
| mistakes/index.wxml | Filter panel/states;group design incomplete. |
| mistakes/index.groups.js | Unchanged bounded window/cursor helper. |
| mistakes/detail.js | Attempt snapshot/retry;R2-01/03. |
| mistakes/detail.wxml | Detail/history/actions;R2-01/03. |
| mistakes/detail.facts.wxml | Shared two-host evidence template. |
| mistakes/detail.observation.js | Per-attempt role/source binding;R2-03. |
| records/mistakes.js | Batch detail and Shanghai learning day. |
| records/mistake-detail.wxml | Unchanged UI05-transferred child template. |
| mistakes/actions.js | Existing domain date entry, same ownership. |
| tests/frontend/education-mistakes.test.js | Behavior/negative tests;new gaps above. |

Transport reuse,domain ownership and two-host template reuse appropriate. Old manual/legacy/default-off consumers remain; no early deletion. No new framework,external call,ER,schedule or feedback. Approved DREV source2e69ecba/approval4e0a8421 verified. FEAT017-EDU-20261213-02,BHV-EDU-20261213-02,UI019-EDU-LOCAL05 correctly qualify local fixes/default-off/incomplete grouping; coordinator must add these three new boundaries and actual verdict. DREV253–269 cannot be satisfied by null/null/1 flat cards. No new-DREV waiver or unapproved group API.

## Independent evidence

`TZ=UTC node --test --test-concurrency=1 tests/frontend/{mistake-notebook,ai-mistake-check,education-mistakes}.test.js`,Nodev22.22.0: **67passed,0failed/skip**. Small in-memory actual-controller probes reproduce above and verify three timezone dates; no writes. Existing tests cover save-followup read failure, not clicking Retry after historical exact read failure. Author staged Red30/36,core36/36 and expanded failures retained. Three author67/67timezone runs are repeated same suite, not independent additive coverage.

Prior10/10 and91/91 originals; currentSHA256SUMS163/163;FIX05production/test11/11. Dependency45a2226c started26/26,ended25/26: records/index.wxmld18b29bd→cc642b16 due07mount. EDU07/host03/prior original restores26/26. Do not call drifted host a fixed-version acceptance. Author six-theme static/package1497209B evidence inspected, not independently rerun; later07changes not covered.

Native390×844/430×932/theme/44px/accessibility/keyboard/contrast/longcontent,realHTTP/database,actualmedia/model,fullsuite/migrations/deploy NOT_RUN. No source/index/asset mutation or external call. Cost benefit NOT_MEASURED.

## Next boundary

PreserveFIX05,fix R2-01/02 under approved behavior, investigate question-level authority with05/00 before new fields. Specific grouping remains pending approval. Final defaultR3 should focus these new defects and changed filters/legacy compatibility, not repeatedly exercise unchanged unapproved grouping. ISS remains open; Spec APPROVED/active/NOT_DELIVERED, no commit/push/release or complete acceptance.
