# EDU-02 independent implementation review — R1/3

- Reviewer `/root/education_02_implementation_review`, independent read-only `gpt-6.3-astra / high`,2026-12-12; primary transcription. REVIEW-20261028-01, approved EDU-02-SPEC-02 / MP-ARCH / frozen contracts02/03 / EXEC.
- Baseline `25412ff2605562e52ea65b0aff6e299669c12f8b`. Manifest47items `588838181e7839199640e2cf193e189b4a77996a09f8d76d707b6febf3c39df7`;EVD `f88dbabe1b74e3e0a1226b310721ae9e0a118cbb7f9887f6c2be537700f4409e`.
- Original four evolvingfiles in EDU-02/reviewed-02/{content_templates.py,ordered_collections.py,test_knowledge_content_templates.py,test_ordered_knowledge_collections.py}.txt;REVIEW-02-ARCHIVE.sha256 `0d24f0f4ff3c3a7b3cbea4e2500b502becb25dfc5e312f6d46c8653037d021d3`.

## Verdict and findings

**REQUEST_CHANGES: 5 MAJOR,0BLOCKER,0MINOR.** All local synthetic evidence; wrong private definitions/aggregation observed, formal learning through these probes not demonstrated. Later fixes are not part of the original snapshot.

**EDU02-R1-01 — MAJOR: word task inferred by cooccurrence rather than teaching action.** word_target_supported accepts “朗读”+translated I eat apple,冠词a/an前apple,改单数 as fruitmeaning. Actual store_content→TextbookResolver(book=None)→confirm gives reviewed samefruitkey82e5ae68 as genuineword meaning. Earlier plural negative alone insufficient. Shared target/content/quoted teaching-action correspondence must apply at resolver/prepare/confirm/reuse with valid positive contrasts. Joint EDU03-R1-02, ISS resolution.

**EDU02-R1-02 — MAJOR: same-kind target/content mismatch accepted.** Recognize清→register晴 key144699fc;CanIpermission→abilityd6109f53;meeting相向→pursuit同向491943ec;春晓→春日fc773584. Actual store/resolve/prepare/confirm creates reviewedprivate definitions. General “学习第一章” wholechapter and “背诵春晓全篇” also bypass dedicatedtype boundaries GE03/05. Subject/kind equality alone cannot establish object/action/condition correspondence.02 commonguard,03/04 all consumers; contradictory/unsupported pending, preserve valid neighbors, no universalabstention or literal-only arbitrarytext rule. JointISSresolution.

**EDU02-R1-03 — MAJOR: incompatible full poem texts silently group under identity.** Same title/author/text_version/excerptFalse,firstline青vs红. Both actualstore/resolve/prepare samekey;group_targets yields1group without incompatibility. Keep canonical identity stable; independently check verified fulltext/overlap and source-backed excerptposition. Unknown excerptposition does not meanline1. Don’t hashbodyintoidentity or automatically merge differenteditions.02/04 own semanticguard and formalconfirm.

**EDU02-R1-04 — MAJOR: shared text validator rejects legal relations.** Actual decodeDraftChange+validate_content rejects `a < b 且 c > d`, `5 < x ≤ 9，y > 3`;initialthreepass,C1fixworks. Track once as EDU00-I01 with03/06 dependencies;02 cannot bypass DTO. Later00classifier increment requires own review, not originalPASS.

**EDU02-R1-05 — MAJOR: legitimate new occurrence invalidates previous sample.** sample_entries initialo1content selected;addnew occurrencea0sameknowledge,originalListOccurrenceedge/order1retained. _members currentminimumoccurrence selects newcontent and previouscomparison409 though original authorization edge survives. Verify originalmember/contentassociation rather than currentdisplayprojection. Test IDs front/back,removeoriginal/new,forged/crossscope,≤20stablequeries. Purehelper has no productionpersistent requestentry in approved03; newpersistentcommand is separate unapproveddraft, not a repair by abusing oldworksheetstorage.

## File necessity and architecture audit

Seven code/test files necessary and correctly placed: content_templates.py pure6types/semantic/source/parts rules;content_models.py5tables;ordered_collections.py boundedcontent/member/sample/purge;education_router.py3strictGETs;review_material_contracts.py oldboundedprojectionlimits;unittemplates;integrationcollections. No safely deletablefile, extra cross-domainwriter or reverse import identified. Original read_content_part has03/04/routerconsumers; store/append/remove/sample productionorchestration not yet integrated. Oldquestionbank12limit/worksheets stay distinct. Other40itemsSpec/EVD/retainedhistory/manifests/annotationguides/syntheticpairs necessary;52proposedpairs are not all executable tests or human gold. Don’t claim continuous persistent sample reuse from purehelper.

## Independent verification and version evidence

- Initial template+orderedtest52passed1Starlettewarning.03word/point/order16passed47deselected.
- TemporarycachedMySQL5.7.44 loopback: originalarchived11passed;rollingnew12passed1warning separately, instancesremoved. No realdatabase touched.
- Firstarchiveprobe importbootstrapfailed because new04requiredread_complete_content missing inoldmodule: fixture/importerror, not behaviorRed. Corrected probes used real applicable services and confirmed findings.
- Sevenoriginalfiles Ruffcheck/format via stdin14checks exit0;scopedtrackedwhitespaceexit0. Mypy/fullDAG/neighbor252/fullsuite not independentlyrun.
- Memberpage1/100/10000 hiddenhistoryplans and≤8SQL pass. **Listsummary COUNT/SUM/associatedCOUNT equivalent-scale dualDBplans missing** (BE-PERF-READ006), retain as required gap. Routerrealcloudidentity not verified;testoverrides/crossscope/archive/cursor localpass.
- Purge frozen/child/parent/case/padding/isolation/rollback dualDBpass;readyFalse zeroSQL;full0035worker/migration not independentlyrun.48KiBsplit/64KiBGET partialpass;new wholecontentreader is additional R2 scope.
- Initial47/47,end41/47;archivedfour restore45/47, external04service+EXECdrift. Extra04batch_aggregation c8f368f439276bddeade07b4d14c1167f4f141c3dbb09d9f56d9f8b061967826 observed. No whole-tree stable claim.

## Documentation, closure and re-review

FEAT001 UI05 oldword/grammar text needs final version qualification;FEAT014/BHV047 actualworksheet unchanged, no persistentcontinuoussample;FEAT017 judge scope never expanded.10 merges6types/lists/readiness facts intoFeature/Behavior/Architecture without retaining contradictory currentbody.48linkschecked. Specactive/APPROVED/PARTIAL accurate. Firstfoursemantic issues jointly existingresolution/DTOISS;previoussample separateISS. R2 binds allfivefixes plusnewlongpoem reader and actual03/04consumers,dualDBprevious/summaryplans/realwire. Realgold/model/MCP/native/fullintegration/cloud notrun. No commit/release. No new product decision needed for these bugs; newER/API/extension gates separately apply.
