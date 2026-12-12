---
id: "ISS-20261211-MEMORY-SQLITE-NOTIFICATION-TEST-RACE"
type: issue
created: "2026-12-11"
updated: "2026-12-12"
status: open
source: test
owner: "主会话/后续测试维护者"
severity: MINOR
disposition: unresolved
observed_revision: "4d26b5056eeebcbbbadb3241a578b1e89872f555 and cleanup worktree"
source_evidence: "specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md"
regression_case: "tests/integration/test_review_materials.py; specs/evidence/cleanup-20261211/diagnostic-runner.py.txt"
closure_evidence: "N/A: 夹具未修复"
observation_evidence: "N/A: 仅合成测试数据，无发布影响"
prevention_control: "PENDING: 非通知测试显式隔离scheduler/连接事务"
closure_reason: "OPEN: 环境隔离只是验证处置，不是永久修复"
---

# ISS-20261211 — 内存SQLite测试继承通知调度导致事务竞争

- Status: OPEN（触发与基线复现已确认；测试夹具未修复，隔离环境不是修复）。
- Risk: R2，测试环境隔离及验证有效性。
- Owner: 主会话/后续测试维护者；产品负责人决定后续修订。
- Source: [CLEANUP-20261211-01](../../../specs/active/REFACTOR-20261211-UNUSED-CODE-CLEANUP.md)验证中的`CLEANUP-GAP-001`；[证据](../../../specs/evidence/EVD-20261211-UNUSED-CODE-CLEANUP.md)。
- Baseline: `4d26b5056eeebcbbbadb3241a578b1e89872f555`；当前清理工作区的生产代码保持性另有AST证据。

## 观察与影响

两轮完整测试均为1FAIL/1484PASS/146SKIP，分别是题单模块的姓名脱敏和原图可读性测试，POST `/api/v1/submissions`预期202而得到404。原断言、用例和日志全部保留。首轮独立评审为INCOMPLETE，未误报为删除增量缺陷。

新增观察插件只读取失败帧和数据库，不修改生产代码、夹具或断言。继承本机配置时，模块app的`run_worker=false`，但`scheduler=true`、`channel=wechat`，使用`StaticPool`；捕获到404正文“没有找到这个孩子”，请求后`child_exists=false`。不记录凭据、模型载荷、真实家庭内容或图片。

## 受控对照

使用无外部发送的recording通道、合成模板/测试密钥及相同调度开关，排除真实通知服务差异；源码与测试不修改，使用新进程回放同模块，遇到首个失败即停止（最多20次，不用于把重跑变绿）：

| 对象 | 条件 | 实际结果 |
| --- | --- | --- |
| 删除前Git归档源码/原测试 | recording available、scheduler=true、内存StaticPool | 第1轮10PASS，第2轮1FAIL/9PASS；孩子不存在，提交404 |
| 当前清理源码 | 同样recording合成配置、scheduler=true | 第1轮1FAIL/9PASS；孩子不存在，提交404 |
| 当前清理源码 | 同样配置，仅scheduler=false | 10PASS；单次阴性不证明并发问题已修复 |

对应日志及观察脚本保存在`specs/evidence/cleanup-20261211/controlled-*.log`、`diagnostic-runner.py.txt`。基线只从Git对象归档到临时目录，复用解释器，不复制秘密配置，结束后清理。

失败事务事件显示AnyIO请求线程与asyncio通知线程使用不同SQLAlchemy Connection，但同一个DBAPI连接，孩子INSERT前后交错另一线程的commit/rollback。`Database`给内存SQLite使用StaticPool，通知tick通过`asyncio.to_thread`另开Session；同一个底层事务被并发会话干扰，与孩子返回201后记录消失的现场相符。**该触发和失败在删除前基线也存在，不依赖本次清理。** 对前两轮未采样的具体失败，仍不补写逐条事务因果证明；更早历史404缺少现场，也不能借本次对照全部追认同一根因。

## 当前处置与恢复条件

- 本次清理不修改通知/数据库/测试夹具；保留原测试和失败。进程级`PUSH_KIDS_NOTIFICATION_CHANNEL=disabled`用于隔离本机默认通知配置，未改`.env`或产品默认值；完整验证结果见EVD。专门通知夹具显式指定recording/wechat，不能用关闭全部通知调度来替代其合同。
- 相同源码在上述进程隔离配置下完整unit/integration/contract为1485PASS/146SKIP，277.07s，exit0。原配置两轮FAIL保持，不能用本次隔离PASS关闭ISS或宣称原夹具已修好。
- 后续用独立测试维护Spec显式隔离非通知模块的scheduler，或选择不会共享单个底层连接的测试数据库；专门通知/并发测试继续验证真实行为。
- 关闭条件：批准的测试隔离修订、可失败的竞争回归或等效确定性验证、原始组合回放及独立复评，且不靠全局关闭通知绕过通知合同。当前尚未满足，不能因一次隔离全量通过关闭ISS。
- 本次证据限于测试内存SQLite；不推断生产MySQL存在相同数据丢失。无生产数据或平台发送操作。

## 漏检与后续

全局conftest的app显式关闭scheduler，但题单模块覆盖app夹具时只关闭run_worker，遗漏通知开关；本机可用通道因此影响测试。原错误断言未带响应正文，也未保存数据库/线程现场，历史失败只能记PARTIAL。后续维护者应在对应Spec中固化环境前提和可失败的竞争检查；本次不新增REG冒称已建立确定性回归。

2026-12-12独立复评APPROVE / scoped PASS，仅解除本次删除关联的证据阻断；CLEANUP-GAP-001的fixed指证据补齐，不是本ISS修复。本ISS的永久修复、复发观察及关闭仍待后续维护，保持OPEN，未规定未经用户批准的代码实施。后续跟进时间：下次测试夹具维护或发布验证前。
