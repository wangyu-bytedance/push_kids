# ISS-20261208-TODAY-APPEND-LOCK-GUARDS

- Status: CLOSED — TDAY001/002 fixed，第二轮独立复评APPROVE。
- Spec: ADD-THREE-TODAY-SPEC-02 / ARCH02；R2独立首轮REQUEST_CHANGES。
- TDAY-001 MAJOR：等Family/Child锁跨午夜后未重核DAY，可能向过去追加pending。真实内存Red见review-date-red.log，预期拒绝却DID NOT RAISE。
- TDAY-002 MAJOR：CLI锁前全库审计普通SELECT固定RR旧快照，等锁期间新picks不可见；rollback删除新增plan items可级联删真实新picks。真实隔离MySQL CLI apply/rollback与题单竞争Red两项均FAIL，已提交后报verification_pending且原状态改变，证据mysql-race-red.log。
- Fix plan: 去除全部mutation/dry-run锁前审计；planning apply持锁_collect后再次核日期并执行必需protect，rollback保留锁后protect；写后及新连接复验保持。无新API/Schema/运行设置，不扩大日期/目标。
- Verification: review-green76PASS；最后日期检查顺序加强后，mysql-reviewed最终15PASS/43.48s及python-final1492PASS/146SKIP/254.51s、exit0；mypy/DAG/全库Ruff/format通过。reviewer独立SQLite/CLI43PASS及protect期间跨日零写，第二轮APPROVE/0未解决。生产在通过后才apply，新连接verify/幂等/READ ONLY保护复验通过，原3complete、新3pending/30分钟，旧picks及反馈保持。
- Owner: 主会话；reviewer只读复评；不涉及新的人工语义裁决。
- [首轮报告](../../../specs/evidence/REVIEW-20261208-ADD-THREE-TODAY.md)

第三轮纯文档TDAY003 MINOR也已fixed并关闭：Architecture精确限定apply/dry-run重核DAY，rollback不新增日期门禁；新SHA e89a92da06f8529edd19cfb69f785030df3e8ed2000bce1f2f503d9f4afdc01b，reviewer同轮复核APPROVE/0未解决。无代码或批准范围变化，无需重跑测试。
