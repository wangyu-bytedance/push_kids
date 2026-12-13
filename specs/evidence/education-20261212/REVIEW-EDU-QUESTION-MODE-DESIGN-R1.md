# MISTAKE-QUESTION-MODE-01 独立设计评审 R1

**BLOCK，5 项确认设计问题。** 1 BLOCKER、3 MAJOR、1 MINOR。路径和投影判断信心高，MySQL 并发为待实库复现的静态时序风险。没有证据表明已经发生线上删除。

2026-12-13，独立只读 `/root/question_mode_design`，按 REVIEW-20261028-01 执行 R3 风险第 1/3 轮，主会话记录。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，[候选](EDU-00/mistake-question-mode-01/MISTAKE-QUESTION-MODE-01.md) 及[清单](EDU-00/mistake-question-mode-01/DRAFT-MISTAKE-QUESTION-MODE-01.sha256) `2797862216c139f176129f2005340c669d3c3e91acd2ff168ddc4a639eaf1372` 4/4。现场 59/62，platform/database.py、bootstrap/education.py、test_education_migration.py 用 05c 原件重核后 62/62。

对照[08 实现 R2](REVIEW-EDU-08-IMPLEMENTATION-R2.md)、FIX-06、EDU-05/08/10、冻结 02/03、FEAT-005/006/017、UI-019、错题前端 ISS 与核心 REG。沿用 FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03、DREV 源 2e69ecba 和批准清单 4e0a8421。

| 编号 | 独立证据 | 修订与验收 |
| --- | --- | --- |
| QM-R1-01 BLOCKER | platform/context.py 187–203 的普通读先于家庭锁。MySQL 可重复读下，A 新增手填 a2 未提交，B 先建立旧快照，等待 A 后撤唯一教育 a1。mistakes/service.py 454–475 取到当前题，521–541 解链，369–385 用普通读找剩余项，可能只见旧快照减 a1。误删题会经 models.py 74–76 级联删除 a2。assisted.py 214–237 共用此路径。 | 05 在题锁内当前读幸存作答，核 attempt_count 与零行一致才删。独立双连接先建旧快照，覆盖两种撤回、早日期补记与同秒作答，查 a2、题版、latest、库存、收据及独立学习。 |
| QM-R1-02 MAJOR | detail.js 150–205 及 service.py 284–297。真实控制器合成请求从 a1 的题版 1 编辑答案，409 后另一家长已追加 a2。重新应用仍向最新作答发出原答案和题版 2。两题版都可纯旧，未真实写库。 | 08 绑定原草稿题键及作答键。答案、参考、原因有改且作答键改变时保留草稿并阻止重应用。另验纯题字段、混合改动、晚回包和重试。 |
| QM-R1-03 MAJOR | 相同主体同键撤回，B 早期快照可在 service.py 419–449 见 a1，等锁后 454–475 已失关联，先 404 而未到 476–480。persistence/education_operations.py 346–387、464–475、521–525 的根与响应片也有普通读。 | 05、10 明确鉴权后同一当前视图核登记根和响应片，不能为不存在作答新登记。实测同键重放、异摘要、撤权、最后一项和仍有余项，库存只推进一次。 |
| QM-R1-04 MAJOR | detail.observation.js 92–119、detail.js 18–48、app.js 12–70。冷启动尚无角色时也满足非 viewer 判断。旧详情和拟定六字段缺档案活跃状态。汇总 writable 无法代表手填权限。后端仍锁内拒写。 | 08 绑定真实家庭、成员、档案、代际及清理状态，缺证只读，切换清窗，保留活跃档案手填。验证缓存回落、角色变化和归档。 |
| QM-R1-05 MINOR | jsonschema 4.25.1 Draft202012Validator 对 id、child_id、attempt_id 末尾各加 LF 仍判合法。 | 明确禁止白名单外字符，补三条反例及请求逐字节检查。 |

本轮五份设计材料均有用途。SQLite 3.51.0 执行 probe.py，1/100/10000 条纯旧作答的原 JOIN 为 41/833/80033 条虚拟机指令，新索引均为 20。归属与级联探针通过。后续应明确 0036/37 的兼容读版，禁止通过关闭 ready 放行旧写，回填双向核 saved Entry 和 Detail。未运行真实迁移、MySQL 双连接、原生、完整套件或外呼。EDU08-R2-03 仍开放。
