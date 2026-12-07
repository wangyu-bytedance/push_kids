# 第二轮反例与第三轮实现的复验

使用[第二轮冻结版本](review-round2-sha256.txt)重放，再在第三轮实现上运行相同消费者。不使用真实档案、网络输出或凭据。此处是主会话复验，独立裁决另列。

| finding | Red，第二轮实现 | Green，第三轮实现 |
|---|---|---|
| R1-01 | `pytest -q tests/unit/test_worksheet_contact_boundary.py`：四个合成变体的实际无工具拟题请求中，仍有至少一项姓名、邮箱或带分隔符电话。 | 四例通过；平方符号和分数仍在实际请求内，公共检索词发送边界及首次发现的学段/脱敏例也通过。 |
| R1-03 | `node --test tests/frontend/review-worksheet.test.js`：401、410 回应及真正的 App bootstrap 角色更新，各重现一次已打开数据留在详情。 | 同三例通过；同范围 503 仍留草稿，退出、换档、迟到回复、复制入口与重复预约按原合同。前端专项 36/36。 |
| R2-01 | `pytest -q tests/integration/test_review_worksheet_worker_runtime.py -k poll_failure`：实际题单查询持续异常后，期望就绪撤回的条件未达，最后一次读取仍把 worker 作为就绪。 | 相同文件数据库及 SQL 故障下就绪 200 → 503 → 200，探活始终 200，异常载荷未记录。 |
| R2-02 | 同文件 `-k disabled_memory`：关闭题单、同一 SQLite 内存物理连接下，实际轮询介入另一会话事务，`commit` 后查询不到合成档案。 | 同一测试成功提交档案，周期工作在此配置省略。 |
| R2-03 | `pytest -q tests/integration/test_review_worksheet_mysql.py -k current_editor`：实际认证调用的首次预约与重试 × 并发降级与移除四例，原实现均返回 200，预期 403。 | 隔离的 MySQL 5.7.44 上四例均为 403，检查题单没有被创建或重试。同套环境题单 MySQL 专项 12/12。 |

命令使用 `uv run --no-sync` 执行 Python。无 MySQL 环境变量时仅跳过数据库专项，通过隔离库指定 DSN 的命令才算 MySQL 实测。Python 六文件聚焦套件 81/81，未包含需要隔离 MySQL 的那 12 例。
