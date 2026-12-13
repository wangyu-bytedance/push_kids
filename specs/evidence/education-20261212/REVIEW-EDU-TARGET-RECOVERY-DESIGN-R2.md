# TARGET-RECOVERY-SPEC-01 — independent design R2/3

- Reviewer `/root/education_contract_review`, independent read-only,2026-12-13. REVIEW-20261028-01, FEAT001/005/006/016 and contracts §7–9. Primary transcription.
- Base25412ff2605562e52ea65b0aff6e299669c12f8b. [Original R1 report](REVIEW-EDU-TARGET-RECOVERY-DESIGN-R1.md). Original DRAFT3dbb213294767e974b70a26bacb7b55e9e911e7d8f9848c1a0d2914551622814 and [R2 manifest](EDU-00/target-recovery-01-r2/DRAFT-TARGET-RECOVERY-01-R2.sha256)0143527bcf13020e706c8626a1d4e550babca9c43f669b6d3b0d18346a9256de each3/3. R2 bodyce66cbfbdef7519871d1503e6b4a0986607c857c25ddb397fb4690f451a87a10 unchanged.

## Verdict

**REQUEST_CHANGES:2 confirmed MAJOR,0 BLOCKER/MINOR.** Three original findings fixed in design, two partially fixed. High confidence in interface and query-formula counterexamples; no runtime implementation or user approval. Preserve all candidate originals and reassess the shared premises before the last default design round.

| Stable ID | Design disposition |
|---|---|
| TR-R1-01 | fixed: separately named local once-only worker/assembly and strict CompletedGeneration from real terminal response; old worker exclusion retained. |
| TR-R1-02 | fixed: original attempt/locate proof/source reconstruct B; recoverable actual configuration required, full original target/content/book references reconstruct resolution. |
| TR-R1-03 | partial/open: claim/reservation/accept/result separation and accumulated accounting sound, but next-ticket proof and verifiable cost inputs absent from signatures. |
| TR-R1-04 | fixed: explicit no-target separated from unknown; mixed input publishes only manual partial in same transaction, no automatic proof or partial curriculum inference. |
| TR-R1-05 | partial/open: current content, questions and definition mapping batched; sparse historical poems still N+1. |

## TR-R1-03 — next-call verification has no supplied proof

R2§3 lines51–72; MaterialRun models.py160–187. After page1 was accepted, a new short transaction for page2 must compare the host's actual accepted Ticket sequence and response digests. Both reserve methods accept only current Claim,ordinal,request_digest,Bound. Claim has no preceding tickets. Persisted accept fingerprint is H(reservation_id,reservation_fingerprint,response_digest), which cannot reconstruct the old digest or ordinal. Current parameters also cannot independently recalculate actual image/token/price bounds. Existing resolver has a real multi-page loop. As written, valid continuation must be rejected or the promised validation weakened.

Specify an immutable in-generation sequence of (original Ticket,response_digest), empty on first call, passed explicitly to next reservation and finalization. 01 locks and compares every item. 10's trusted adapter must produce typed bound evidence from actual outbound request, images and fixed price configuration, with a clear binding verified by01; alternatively provide all typed inputs needed for01's own recomputation. A bare digest or numeric bound cannot prove its own provenance. Preserve two-table design, stop the generation if volatile context is lost, never refund old reservations. TR2-03 must cover same-count wrong digest, reorder, missing previous ticket, cross-claim transplant, underreported image cost and a new Session between calls.

## TR-R1-05 — sparse poem history remains per-target reads

R2§5 lines87–92 and existing education_service._check_poem_history485–518. For20same-subject targets representing20different poems, each with one distinct historical draft, the specified formula1+2Σceil(Hk/20)=41SELECTs. Standard-library arithmetic gives3/41/44/820queries for1/20/21/400sparse keys. This is a design calculation, not a database measurement.

Keep per-key401overflow probe and Hk+current≤400, but merge the stable (key,content_id) reference stream across the current≤20-key group, fill each20-content batch across keys, then map each fully verified content back to its original key. Release completed-key working state promptly. Bound becomes1+2ceil(ΣHk/20), with further dedup permitted; the counterexample becomes3queries. No cross-transaction cache or weakened write-time eligibility. TR2-05 add20distinct sparse keys,19sparse plus one399-history key, batch boundaries, mismatched mapping rejection and actual peak memory.

## Necessity, boundaries and evidence

The two tables belong to01planned generation shards and03immutable unresolved originals. Terminal hash, volatile plan or already resolved targets cannot recover an unstaged second target for the same question. R2 body,baseline and manifest are all necessary and correctly placed. Preserve original fixed Q/shard/initial digest when splitting generated target output into atomic subpieces; max20per complete generation.100questions/400targets are capacity caps, not a guarantee that30total model calls including location can complete every batch.

Existing lock order, media revalidation, cancel versions, no replay of successful pieces, default-off, single successor migration, old-schema no-new-table access and child-before-parent purge direction remain viable. Explicit original text geometry only; new visual edge verification is a separately unapproved dependency.

Reviewer ran only read-only shasum,rg,nl,sed and standard-library hash/arithmetic probes. Original52-path baseline began49/52 and ended47/52; actual drift:

| Path | Actual SHA |
|---|---|
| EDU10 active Spec | 5fddf3f72a25c1de79f908a6c4063310147e576d155f838380a63f85aba00b43 |
| FEAT001 | dc758790ece746148eacfd8211ebbcd8ff3d16f2479651687b4532563d4c2dd8 |
| material_analysis/execution.py | 13c7f0dcd47d3e42756a916325a01e23830439d0c70d8bdd24b3aafd1f033609 |
| test_material_analysis.py | e40b316c625e6c01591cde178ae47539e7c9cb6d324e62e3692e22773a9a4226 |
| knowledge/content_templates.py | 76aff4da3049d2ad94a183862fdb13913e2f98c1f69392579a19112e21b53a34 |

The test file initially had97bd5a5c3e5c56b243a2c971ad1b81982600acfa5ea1909a56f9a4bd1ddfa6b1. Rebind before implementation. All runtime TP,dual databases,query plans,actual peak/cost,real trigger/cloud recovery,real images,independent implementation review and release NOT_RUN. Draft stays unapproved. Four-item REVIEW-PACKAGE02 is independent and still pending its own user answer.
