# ISS-20261208-TODAY-APPEND-TEST-ORDER

- Status: CLOSED
- Risk: R2测试有效性；生产实现不受此修正影响。
- Scope: ADD-THREE-TODAY-SPEC-02 / A-01；tests/integration/test_catalog_today_arrangement.py。
- Finding: 合成计划从一条扩成三条原completed项后，A-01仍用无排序scalar选一个ID，再假定它就是ordinal0。MySQL按主键返回其他原项时误报“原项被改变”；SQLite插入顺序暂时掩盖了问题。
- Reproduction: specs/evidence/add-three-today-20261208/mysql-checks.log，首项失败、其余12PASS，68.20s；两ID都属于原项，没有生产数据参与。
- Fix: 明确ordinal顺序读取原三条全部列，apply后筛回原IDs并按ordinal逐字段比较；同时保留新三条状态/版本/估时/队列断言。不删失败日志、不放松保护。
- Verification: mysql-current13PASS；无效篡改修正后targeted-final75PASS/43.34s，后续最终真实MySQL15PASS/43.48s、完整全量1492PASS/146SKIP/254.51s、exit0。独立第二轮确认两项测试修复有效、无断言放松或生产范围扩张，APPROVE。
- 同类检查：相邻test_catalog_reschedule.py的old_date用固定2026-12-09覆盖任意首个UUID绑定，若该项本就12月9日，则没有实际篡改却要求拒绝，随机误报。改为读取原日期并加1天，保证故障注入生效，不改变生产合同或拒绝断言。失败原日志保留；属于Spec02 A-05相邻合同验证修复。
- Owner: 主会话；来源为真实隔离MySQL测试失败。无人工语义歧义，无须改变Spec批准行为。
