# 复用明细卡片与题目页 — 发布候选

- Date: 2026-12-07 Asia/Shanghai。
- Scope: [REUSE-DETAILS-SPEC-01 / Architecture01](../../../specs/rejected/FEAT-001-FEAT-014-REUSE-REVIEW-DETAILS-SPEC01.md)，用户已明确批准DREV02；两GET + 原页面/模板/导航接线，无Schema、内容回填或排期写入。
- State: **CANCELLED_BY_USER**。用户随后批准保留旧前端/旧接口，未发布代码已保存补丁并撤出；Spec01为CANCELLED/rejected。下文是取消前的冻结候选和失败尝试历史，不再作为待发布候选；后续见[旧路径核验](20261207-existing-review-paths.md)。
- [本轮实施与检查](../../../specs/evidence/EVD-20261207-REUSE-REVIEW-DETAILS-IMPLEMENTATION.md)；[独立评审](../../../specs/evidence/REVIEW-20261207-REUSE-DETAILS.md)。

## 冻结候选与实际尝试

Git基线`566d3d257f569aa715f6a985faddc3c9bfe43cc7`，工作树含本轮及先前已批准维护增量，未提交差异须与冻结清单一起评审，未还原他人改动。

与048的`ff716d51`已交付源码逐项比较，当前220白名单文件有18项变化：[完整路径/前后SHA清单](../../../specs/evidence/reuse-details-20261207/backend-delta-from-048.json)。本轮只有`knowledge/review_details.py`及`review_router.py`两个生产文件；其余16项来自此前已批准维护切片：13项清旧重建owner辅助代码及Schema0031校验对应[Clean Rebuild02](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)，`knowledge/catalog_detail_backfill.py`和`review_worksheets/catalog_details.py`对应[内容回填01](../../../specs/completed/FEAT-001-FEAT-014-CATALOG-REVIEW-DETAILS.md)，`planning/catalog_reschedule.py`对应[限定改期01](../../../specs/completed/OPS-20261207-REVIEW-PLAN-START-TODAY.md)。这些文件在固定实施评审快照中作为既有上下文保留；本次不执行其维护写入，不把它们写成新增GET功能。包与工作树再次逐项匹配，不能用未记录脏树替换冻结候选。

| 端 | 候选与结果 |
| --- | --- |
| 后端默认预检 | `dist/release/backend-2ipfgtfk`：PREFLIGHT，白名单220文件，源码`585861fe3cc65b281bc9d11840fcdc7f65d31dc688e9d6d1854afebbb195ced6`，唯一head/预期Schema `20261206_0031`；生产检查NOT_RUN |
| 后端实际发布入口 | `uv run python tools/release/backend.py --execute`，`dist/release/backend-gze3vnnx`：官方state、代码head/Schema head核验通过；**BLOCKED 缺少生产 Schema 两种只读核验身份**。尚未进入隔离迁移/容器/官方dry-run/灰度确认或创建，不复用历史证据越过门禁 |
| 客户端最终预检 | `dist/release/frontend-l85ktcnv/source-manifest.json`：候选0.1.24，源码`f27304ae611993e0fda2aa6b8058fd0b77d127a3849606272012007bb3baba8f`，1,454,030 bytes；**BLOCKED 缺少匹配候选摘要的前端发布取证**；没有preview或上传回执，版本基准仍0.1.23 |
| 客户端安全门禁复核 | 补同摘要设计/差异及真实REQUIRED_NOT_RUN声明后，`dist/release/frontend-z0tmbwk7`实际预检**BLOCKED 敏感边界变更需按发布手册完成双账号和图片 owner 验收**。未伪造PASS或NOT_APPLICABLE；原生最终结果独立补齐 |
| 官方只读当前状态 | 本轮再次读取048 normal/100%/1replica、PUBLIC=false；没有创建候选、切流、Schema/业务写入。本次新GET尚未云端验证 |
| 安全配置复用与继续 | 本机`.env`已有管理员配置；通过官方DescribeCloudBaseRunServerVersion只读获取048已有运行配置，两个不同账号仅在内存构造环境，未打印/写回凭据，未创建或授权新账号。首个安全launcher因here-doc非TTY在`backend-isnbnmqd`停止；随后绑定现有`/dev/tty`，`dist/release/backend-ilzqed7c`通过生产strict/runtime只读Schema、隔离MySQL5.7空库upgrade/current/check，继续全量检查。没有把TTY失败记为灰度发布 |
| 同冻结包独立容器/dry-run | 220文件与源码摘要再次匹配；复用现有container_checks，镜像非root UID、loopback 8000、live/ready 200及SIGTERM通过；官方`wxcloud deploy --dryRun`在临时副本通过，原包再次哈希核对通过。[步骤](../../../specs/evidence/reuse-details-20261207/backend-container-steps.jsonl)。这不是实际部署 |

新增材料读取涉及服务端资源授权边界，按FRONTEND-RELEASE §2触发真实双账号家庭隔离与图片owner smoke，当前NOT_RUN。SQLite/MySQL隔离测试不是两个真实微信账号；不把此项记为NOT_APPLICABLE。上传还需同摘要完整原生/设计/安全证据及匹配后端健康与主路径smoke。

## 当前停止点与恢复条件

`backend-ilzqed7c`全量backend_tests在20:16:08（上海时间）达到600秒，实际FAIL/TimeoutExpired；不是PASS，也没有取得用例完整终态。前置生产双身份Schema和本机空库upgrade/current/check通过。没有进入容器、官方dry-run/候选确认/创建，不影响048流量。发布测试进程已退出、隔离库finally清理。[安全终态](../../../specs/evidence/reuse-details-20261207/backend-publish-timeout.json) · [步骤日志](../../../specs/evidence/reuse-details-20261207/backend-publish-steps.jsonl)

最初两身份缺配置已通过现有安全配置复用解决，用户无需提供账号密码。首个独立诊断退出1：36FAIL/1579PASS/6SKIP/10ERROR，pytest763.38s、进程838.4s；[日志](../../../specs/evidence/reuse-details-20261207/python-full-mysql.log)、[结果](../../../specs/evidence/reuse-details-20261207/python-full-mysql-result.json)。该诊断launcher漏基础库迁移，实际71表但0版本表/0触发器，不能用于认定生产回归；其中新材料26项还依赖外部flag、3项grade要求专用前缀，另有共享worker候选失败待正确环境复核。没有删除或冒称这些失败通过。

已在批准R03范围修正新材料测试夹具自带能力开关，外层false时26PASS/0skip，snapshot05独立复评APPROVE；grade使用专用临时库另跑4PASS。迁移完整且已核验0031/17触发器的隔离全量已结束：**8FAIL/1617PASS/6SKIP/128warnings，754.37s；进程退出1，826.44s，含迁移总833.37s**。[日志](../../../specs/evidence/reuse-details-20261207/python-full-mysql-verified.log) · [结果](../../../specs/evidence/reuse-details-20261207/python-full-mysql-verified-result.json)。8项均为诊断全局关闭scheduler与本机wechat通知配置冲突，触发相同`PUSH_KIDS_NOTIFICATION_TRIGGER_TOKEN`启动校验；不是新材料接口失败。全部8项已在正确前提下实际复核：默认scheduler合同1PASS；新建0031/17触发器专用库、通知通道disabled且scheduler默认时，完整runtime模块9PASS/0skip/29.42s。默认通知单项及受控false的1FAIL/2PASS试跑均单独留档。[逐项覆盖/日志SHA](../../../specs/evidence/reuse-details-20261207/mysql-diagnostic-retest-coverage.json) · [runtime结果](../../../specs/evidence/reuse-details-20261207/mysql-runtime-green-result.json)。**原整轮保持FAIL，不改写为全量绿色**；生产代码、默认配置、发布工具及600秒时限未改，两次诊断基础库均已清理。

发布入口不能沿用其超时结果继续；手工恢复须按[后端手册§3/§6](../BACKEND-RELEASE.md)逐项引用相同候选的真实检查，不绕过必需门禁。当前另有旧发布单阻断：[官方只读任务](../../../specs/evidence/reuse-details-20261207/cloud-task-state.json)显示任务2859796、048、CODE/GRAY仍running，CreateVersion finished、GrayRelease running；[当前版本状态](../../../specs/evidence/reuse-details-20261207/cloud-state-final.json)为048 normal/100%/1实例、PUBLIC=false。未结束或修改旧单，未创建新灰度。先由发布负责人核对旧单与正式流量的对应及结单决策，再恢复新候选；本轮批准不代替旧发布单人工回执。客户端还须同摘要真实双账号家庭隔离与图片owner验收，后续仍需官方候选/normal/目标smoke。凭据和OpenID不进入聊天或仓库。

```text
【需要人工操作】核对并结束旧048发布单
原因：048旧灰度单仍在运行，正式流量已为100%；需发布负责人核对原发布决策及回执，不能由本次增量顺带确认。
操作入口：https://cloud.weixin.qq.com/
导航路径：prod-d2g14rwoycac6b45d → 云托管 → flask-ik19 → 部署发布 → 当前发布单
需要填写/选择：核对任务2859796、版本flask-ik19-048；若确认该旧单已完成，按控制台确认并结单。保持048 normal、100%及PUBLIC关闭；如界面状态不一致，保留现场反馈，不选择其他版本。
完成标志：旧单不再running，048仍正常承载100%，管理员确认原单回执；本轮候选尚未发布。
完成后回复：已核对并结束048旧发布单
```

人工入口尝试：CUA打开`https://cloud.weixin.qq.com/`被浏览器站点安全策略拒绝，未取得页面观察权限，未触发用户权限提示或Auto-review。没有改用其他浏览器、原始CDP或间接路径绕过，也没有完成自动打开/接管。操作人需自行打开上述官方链接；原发布单与流量未因该尝试改变。

体验版、审核、正式发布和发布后备份保留均未推进；先前数据库交付及6项原资料缺口PARTIAL不变。
