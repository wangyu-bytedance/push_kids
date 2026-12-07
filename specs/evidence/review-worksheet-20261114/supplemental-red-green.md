# 题单跨日与 SQLite 当前权限

坏版本：[第三轮冻结清单](review-round3-sha256.txt) / [独立报告](REVIEW-ROUND-3.md)。复核假设及预算见[定向范围](SUPPLEMENTAL-REPLAY-SCOPE.md)。只用测试控制器和合成用户；没有使用真实儿童数据。

| 用例 | 版本和可观察结果 |
|---|---|
| `TZ=America/Los_Angeles node --test --test-name-pattern=midnight tests/frontend/review-worksheet.test.js` | 第三轮页面 3 Red。真实页面在 `2026-11-14T15:59:59Z` 有有效资料，跨 `16:00:00Z` 应在无操作下清空；定时器晚到时复制仍应被拒，跨日晚到的成功回应不得写回。修复后 3 PASS；`TZ=Asia/Tokyo` 同三例 3 PASS，整个题单文件 39 PASS。 |
| `uv run --no-sync pytest -q tests/integration/test_review_worksheets.py -k file_sqlite_serializes` | 在独立副本用第三轮 `context.py` 的精确哈希重放并发，四个合法对照通过（撤权在检查前已提交），四个写锁反例失败（管理员在旧 editor 路径暂停时已经写完）。最终文件使需要授权的入队/重试在 SQLite 写入事务里重新检查权限：`editor→viewer` 或移除、首次或重试、当前授权或撤权先发生，八例通过且确认持久状态。 |

首次修复版本中 SQLite 测试的监听只观察成员更新；降级会先尝试写审计行并等待锁，测试未看到后续成员 UPDATE。将探针改为观察管理员第一个实际数据写入后，以相同用例复验 Red 与 Green，未修改生产事务修复。前端首次 ESLint 报 2 个比较运算符，改为严格空值检查，同样的用例再次通过。

本机同一最终源码的 Python 聚焦 89 PASS，隔离 MySQL 5.7.44 12 PASS，完整 Node 416 PASS；证据和不同阶段的状态见[综合台账](../EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。
