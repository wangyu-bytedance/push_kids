---
id: REG-20261114-DAILY-REVIEW-WORKSHEET
type: regression
created: "2026-11-14"
updated: "2026-11-14"
status: active
kind: behavior
owner: FEAT-014 maintainers
issue: "docs/quality/issues/ISS-20261114-WORKSHEET-SAVED-STATE.md"
bad_revision: "round1/round2 manifests and isolated byte-budget Red"
fixed_revision: "specs/evidence/review-worksheet-20261114/review-supplemental-sha256.txt"
test_path: "tests/integration/test_review_worksheets.py"
command: "uv run --no-sync pytest -q tests/unit/test_worksheet_provider.py tests/integration/test_review_worksheets.py tests/integration/test_review_worksheet_planning_flow.py"
red_evidence: "specs/evidence/review-worksheet-20261114/REVIEW-ROUND-1.md"
green_evidence: "specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md"
reviewer_fixture: "N/A: behavior-only, not a labelled Review benchmark"
reviewer_evidence: "N/A: behavior-only"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 今日题单专项回归

相关 [Provider ISS](../issues/ISS-20261114-WORKSHEET-PROVIDER-SCOPE.md)、[持久化 ISS](../issues/ISS-20261114-WORKSHEET-SAVED-STATE.md)、[客户端与原生 ISS](../issues/ISS-20261114-WORKSHEET-CLIENT-SCOPE.md)。仅 SQLite 临时数据、隔离 MySQL 5.7、原生合成接口及可控 provider 响应。回归禁止真实儿童数据、线上授权变更与输出正文日志。

| 切片 | Red / Baseline | 当前可执行消费者与必须保持 |
|---|---|---|
| R1-01、06 | 发送边界 3 个脱敏 Red；实际请求标准年级和小学工具 4 Red / 2 正常对照。 | `uv run --no-sync pytest -q tests/unit/test_worksheet_provider.py`；真实 mock 请求只含有限公共词，经正规学段判定；已知姓名/联系方式不外发，合法大小比较、日期不误遮。 |
| R1-02、07 | 停用后恢复空行 2 Red；无出处但 `used` 为 Red。 | `uv run --no-sync pytest -q tests/integration/test_review_worksheets.py -k 'reenable or search_status_tracks'`；仅可用题，真实坏数据失败；失去出处如实更新，重新可见的成题允许恢复原出处。MySQL 专项复验两阶段。 |
| R1-05、09、10 | 外部锁 550 ms 带来约 620 ms 心跳停顿；真实 actor 快照预约/重试旧科目或旧计划；安全成功/失败指标缺失。 | `uv run --no-sync pytest -q tests/integration/test_review_worksheets.py -k 'heartbeat or metrics'`；`PUSH_KIDS_TEST_MYSQL_URL=<隔离服务器> uv run --no-sync pytest -q tests/integration/test_review_worksheet_mysql.py`。当前读拒绝旧项目；安全日志无身份/提示/出处而含次数和结果；新引擎可接手，并发显式重试只接受一次。 |
| R1-03、04 | [旧范围渲染 Red](../../../specs/evidence/review-worksheet-20261114/feat014-r1-03-red-confirm.log)；[预约断线 Red](../../../specs/evidence/review-worksheet-20261114/feat014-r1-04-red.log)，成功未应答为对照。 | `node --test tests/frontend/review-worksheet.test.js`；失权后清除题目、旧答案和操作；同范围 503 保留草稿；第一次未送达允许恢复，已排队保持一个预约。 |
| R1-08 | 保存首轮 [midnight](../../../specs/evidence/review-worksheet-20261114/first-native-failure/midnight-ready.png) 与 [space](../../../specs/evidence/review-worksheet-20261114/first-native-failure/space-ready.png)：正文几何通过而没有标题/返回。 | 按实施证据的 DevTools 重放命令和 `check-navigation.py` 查看截图像素，而非只检查 WXML；两个原生视口各 90 个详情通过、无误把任何浅/深主题豁免。 |
| BUDGET-01 | [HTTP 字节 Red](../../../specs/evidence/review-worksheet-20261114/max-payload-red.log) 25,474 B；正常四字节标签通过。坏实现 `service.py` SHA-256 `ff3fb83bab1f60063b8cca52c2c472832323eff85f464ec4d9d0505ece535540`，对应测试 `e4fa4c459993fea85b3bc53853ec45485e787b99dcdee760ee1fba3f2299b520`。 | `uv run --no-sync pytest -q tests/integration/test_review_worksheets.py -k max_length_questions`，[Green](../../../specs/evidence/review-worksheet-20261114/max-payload-green.log) 2/2：六题保留两个出处，正常 Unicode 标签不变、控制字符移除，实际 HTTP 回复 ≤24 KiB。 |

第二轮重现 R1-01、03 并新增 R2-01、02、03。具体坏版本、触发和执行命令见[第三轮修复复验](../../../specs/evidence/review-worksheet-20261114/round3-regression-results.md)。新用例分别回放联系方式、三种前台访问撤回、连续查询失败、关闭功能的内存事务、四种 MySQL 旧成员写入。

[第三轮](../../../specs/evidence/review-worksheet-20261114/REVIEW-ROUND-3.md)保留两处遗漏：R3-01 前台题单过上海零点和 R2-03 SQLite 持久库两种权限写入顺序。用 `TZ=America/Los_Angeles node --test --test-name-pattern=midnight tests/frontend/review-worksheet.test.js`（东京再对照）和 `uv run --no-sync pytest -q tests/integration/test_review_worksheets.py -k file_sqlite_serializes` 回放。第三轮页面 3 Red，SQLite 四 Red / 四合法对照；本地修复后为 3 PASS 与 8 PASS。原生额外 `day-rollover` 用 Timebox 到期确认实际控件撤回，不代替真实设备时区检验。

按实际版本及证据使用本 REG，不把合成语料、原型、simulator 或研究时的引用响应当作真机、家长、云端验收。后续回放追加版本历史。
