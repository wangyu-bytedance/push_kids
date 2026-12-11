# FEAT-001 / FEAT-014 — 当前生产日另加三条待复习

- Status: DONE
- Spec revision: ADD-THREE-TODAY-SPEC-02
- Architecture revision: ADD-THREE-TODAY-ARCH-02
- Risk: R2；Owner / Implementer / Verifier: 主会话，实施后独立reviewer。
- Approval: 产品负责人（用户），本聊天明确回复“批准 Spec02 / Architecture02，另加这三条”（request_user_input_async call_885ce37f760c498f97e8d948695ac244）。批准在本修订生产编码前记录，授权下方精确日期、候选与保留原三条完成项的范围。
- Feature baselines: FEAT-STATE-20261207-REUSE-DETAILS-02 / FEAT-014-CURRENT-20261207-REUSE-DETAILS-02。
- Supersedes execution proposal only: [限定12月7日的Spec01](../rejected/OPS-20261207-ADD-THREE-REVIEWS-TODAY.md)，保留其批准及未交付历史。
- Frontend impact / engineering impact: no / no；复用现有卡片与题目页，无DREV/FEC增量。

## 1. 当前事实、范围与批准对象

生产上海日现为2026-12-08。显式READ ONLY查询：原计划3条complete、15分钟、预算30分钟。原Spec01没有生产提交，其限定日期已过，不能自动继续。

本建议仅把重新选择的语文、数学、英语各1条提前到2026-12-08，追加3条pending、15分钟，合计30/30分钟。原3条complete、所有反馈及题目选择逐字段保留。候选原到期日分别12月9日、9日、10日；ready、未曾提供/复习、无预约及已固定计划占用。精确身份/版本及名称在仓库外0600的replacement-proposal.private.json，SHA256 `0112792db9ceac0126312f55bfd18700356a39c16610f914f152e0ca1f7c7f52`。聊天展示具体三条供家长批准。

这只是候选只读采样；正式prepare必须再次核验材料题目、计划前像和预算。若日期、条目、家长反馈或题目选择变化则零写拒绝，重新明确范围。不得重置complete、记录假反馈或自动换其他候选；无通用“加入今天”接口。

## 2. 设计、替代与扩展

推荐沿用Spec01的planning owner维护合同及CLI，闭合日期改为12月8日，初始计划从1条complete/5分钟改为精确3条complete/15分钟；目标三条及完整前后像封套重新生成。其他家庭、非目标、旧picks/反馈保护保持。扩展点closed，不引入可任选日期/数量的通用产品能力。Schema/API/runtime配置/客户端不变；无运行时部署或上传。

替代：保留现有3条已完成项直接查看明细，不作数据变更；或仅改due_date，但固定计划不会追加，不能满足新待复习项的目标。重建计划和新前端按钮均不采用。ADR N/A：一次性维护，既有依赖方向不变。

```mermaid
flowchart LR
  U[家长批准Spec02] --> C[原维护CLI]
  C --> P[planning封闭三条合同]
  P --> Q[既有队列与库存owner]
  P --> D[(原计划与审计事务)]
  W[旧微信卡片与题目页] --> R[原读取服务]
  R --> D
```

```mermaid
sequenceDiagram
  actor U as 家长
  participant C as CLI
  participant P as planning
  participant D as MySQL
  U->>C: 明确批准Spec02/ARCH02及候选
  C->>D: 只读重新prepare与保护摘要
  C->>P: 完整dry-run并rollback
  C->>P: 独立评审通过后apply
  P->>D: 持锁重核并原子追加3项
  C->>D: 新连接复验与幂等
```

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Approved: 明确批准本修订
  Approved --> Prepared: 当前日及完整前像符合
  Prepared --> DryRun: 完整执行回滚
  DryRun --> Reviewed: 独立评审通过
  Reviewed --> Applied: 原子提交
  Applied --> Verified: 新连接复验
  Prepared --> Rejected: 日期或家长状态漂移
  Applied --> VerificationPending: 独立验证未完成
```

## 3. 数据及恢复合同

沿用Spec01 §4的家庭/孩子scope、Family→Child持锁、target版本、bounded读取、材料/题目哈希、原项/反馈/题单/其他家庭全库保护、原子/幂等/故障回滚、禁止覆盖家长操作及0600密钥边界。区别仅为封闭日期、精确候选和原计划前像3条/15分钟。rollback保留单调版本；有家长新操作时停止自动撤销。后续反馈政策仍由既有确定性规划负责。

首轮R2审查明确保护时机：apply与rollback都必须提供protect，取得Family/Child等scope锁后才读跨owner审计，CLI不能先做普通SELECT固定RR旧快照；写后仍复验。apply保留快速日期拒绝，并在持锁_collect及protect完成后、任何写入前再次核真实DAY，覆盖等锁或审计期间跨日。此为原A-02/A-03禁止覆盖及跨日零写要求的修复，不扩大产品行为。

备份沿用本聊天既有用户指令“不用备份了 已经备份过了”，不再次要求创建；来源见EVD-20261207-THREE-SUBJECT-CATALOG-APPLY及已完成清旧重建Spec的批准记录。没有新Schema/迁移；保留本次私有精确前像和受限逆操作。已有备份详情及实际隔离恢复仍NOT_RUN，不冒称已验证。

## 4. 文件与必需验证

预计修改：planning/catalog_today_arrangement.py及对应SQLite/MySQL/CLI测试；tools CLI若无语义差异不改。当前Feature001/014、Behavior、Architecture、UI数据状态、Spec索引和执行EVD仅合并真实结果。

A-05验证中另修正相邻test_catalog_reschedule.py的固定日期故障注入，使其使用原日期+1天，保证确有篡改；只修测试前提，不改原改期合同/预期拒绝或扩大生产操作范围。来源及首败见ISS-20261208-TODAY-APPEND-TEST-ORDER。

- A-01：3条complete逐字段保持，新增3条due/pending/15分钟，合计30/30；旧题单稳定且新题可读。
- A-02：跨日、scope、预算、反馈/预约/占用/前像漂移拒绝且无业务写。
- A-03：干跑/故障完整回滚、同封套幂等、已有家长新操作拒绝rollback；其他家庭摘要保持。
- A-04：SQLite及隔离MySQL5.7的并发current-read、投影/库存、唯一性及边界。
- A-05：Ruff/format、mypy、DAG、相邻合同及固定完整快照独立R2评审；此前默认全量2失败须诊断，不被孤立重测替代。
- A-06：生产Schema/触发器、prepare/dry-run/apply、新连接复验；旧微信/真机与数据库交付分别记录。

## 5. 当前状态

已按明确批准范围生产提交，并在独立新连接verify、同封套already_applied及显式READ ONLY的原规划/摘要/题目服务复读通过。原3complete逐字段保持，新增3pending，合计6项/30分钟、待复习15分钟；3张要点卡/14道完整题目可读，projection_drift0及其他家庭/非目标/反馈/旧题目选择保护一致。无Schema/API/运行配置/前端变更，无后端部署或小程序上传。

最终全量1492PASS/146条件SKIP，真实隔离MySQL15PASS，全库Ruff/format、mypy204、DAG204/5通过。独立R2首轮两MAJOR已按真实Red/Green修复，第二轮APPROVE/0未解决。按GOV-002，已核验云端数据交付覆盖本Spec实际范围，开发DONE并迁至completed。业务内容/HTTP/原生/真机与实际备份恢复NOT_RUN；旧404根因诊断PARTIAL不追认修复，均不改成通过。[交付EVD](../evidence/EVD-20261208-ADD-THREE-TODAY.md) · [评审](../evidence/REVIEW-20261208-ADD-THREE-TODAY.md)
