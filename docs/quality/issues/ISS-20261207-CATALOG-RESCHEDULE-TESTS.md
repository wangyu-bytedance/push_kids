# ISS-20261207-CATALOG-RESCHEDULE-TESTS

- Status: resolved（local）；disposition: confirmed。
- Owner: 本次Spec主会话；reviewer核对；复查日2026-12-07。
- Affected version: `SPEC-20261207-REVIEW-START-TODAY-01` / snapshot01，生产尚未执行。
- Source: [独立Review RCST-001/002](../../../specs/evidence/REVIEW-20261207-REVIEW-START-TODAY.md)。
- Root cause: 一次性固定日期维护测试使用真实系统时钟；把旧初始化入口的跨scope测试错误当成新改期入口的充分证据。
- Expected interception: fixture确定性、逐TP覆盖核对和独立R2 review。独立review在生产写入前拦截；现有16PASS不能单独证明TP-03已完成。
- Fix within approved Spec: 统一platform.time时间源；模拟2035宿主后固定回2026-12-07并运行真实整链；补新apply跨家庭/兄弟逐字段、重封非法scope/ID/数量/蓝图/旧日期拒绝，及CLI写前/写后保护漂移回滚、提交后失败状态测试。
- Evidence / regression control: [EVD](../../../specs/evidence/EVD-20261207-REVIEW-START-TODAY.md)、`tests/integration/test_catalog_reschedule*.py`；SQLite20、CLI3、真实MySQL5.7.44三项PASS，snapshot02独立增量复评APPROVE，RCST-001/002 fixed。未新增定时回放或自动审批。
- Closure: 修复定向验证及增量review通过后记resolved；独立REG及长期回放未配置时不冒称closed或已全量防复发。
