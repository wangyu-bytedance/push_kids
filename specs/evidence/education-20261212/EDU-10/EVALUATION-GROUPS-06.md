# EDU-10 离线评测固定分组复验

2026-12-13，主会话。EDU-10-SPEC-03 §9.1、10-TP-09 和 [EDU-CORE-TEST-01 §8](../../../education/EDU-CORE-SKILL-TEST-PLAN-01.md) 中的匿名分组检查。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [05c 原件](REVIEW-05c.sha256)。本次[清单](evaluation-06/implementation.sha256)共六项，摘要 `4d520885b9534123388446e0f0a5a7f362804ce90d2c02100d520419e5df0707`。原工具及原测试文件在 05c 副本分别核对到 ed2ecd54 和 36d580e5。

## 问题与处理

每个试验覆盖同一批资产总数，不能证明翻页次序、实际分批和计分的阶段及分层一致。原工具逐批验摘要，但即使只对一次试验逆转两页顺序并重算摘要，仍进入待评。换运行编号再送同一有序批次时，24 个试验单元被计作 25 批。改动一个阶段也不阻断。

在 [tools/evaluate_education.py](../../../../tools/evaluate_education.py) 中，先沿用资产校验，再按版本、技能和固定或真实层分别核三次试验。比较已核有序页摘要与阶段、分层的组合，日志到达顺序无关。同一单元和同一有序批若出现两个运行编号，现有字段无法确认是否重复计分，报告 BLOCKED 并保留两次用量供核查。同一批同一运行编号的多个投影仍只累计一次费用。违规或超预算的 FAIL 优先。

## 实测

- [定向用例](../../../../tests/integration/test_education_end_to_end.py)使用两条虚构资产。仅加用例后，原两例通过，三条新例因得到 PENDING_QUALITY_REVIEW 而失败。修改工具后，同一命令 5 passed，14 deselected，1 条 Starlette 弃用警告。工具和测试前后分别为 e7e4ac01 和 4e591fd7。Ruff check 和 format --check 对两文件退出 0。
- 空输入 CLI 退出 2，BLOCKED，66 个待独立人审输入、24 个缺失单元。没有读取图片、个人信息、金标正文或原始响应。没有发出网络请求。

```bash
PUSH_KIDS_ENV=test PUSH_KIDS_DATABASE_URL='sqlite:///:memory:' PUSH_KIDS_AI_PROVIDER=test PUSH_KIDS_RUN_WORKER=false PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=false .venv/bin/python -B -m pytest -q -p no:cacheprovider --tb=short tests/integration/test_education_end_to_end.py -k test_evaluation
.venv/bin/ruff check tools/evaluate_education.py tests/integration/test_education_end_to_end.py
.venv/bin/ruff format --check tools/evaluate_education.py tests/integration/test_education_end_to_end.py
PYTHONPATH=apps/api/src .venv/bin/python -B -m tools.evaluate_education
```

## 独立复评与最终版本

[独立评审](../REVIEW-EDU-10-EVALUATION.md)发现只核每个版本内部三轮仍允许两版本整组换页序或拆批，另有未知费用掩盖已知超限。原送审代码和测试以 evaluation-06 内同名 .txt 保留，测试在 10 追加其他用例后按评测段与原 05c 余段还原并核同 SHA。新增两条回归，修前 2 failed、5 passed、23 deselected，修后 7 passed、23 deselected，1 条原弃用警告。初次 Ruff 指出测试一行超长，换行后两文件检查和格式均通过，git diff --check 通过。

最终[复评清单](evaluation-06/recheck.sha256) `024cda239a1a516aea938fb369b0ab2f5b923e129ac65a4c822e8ff6ebcdd01c` 前后 6/6。工具 c502d5a7，测试 ae0544d5 原件另留 test_end_to_end-r2.py.txt。两版本在同一技能和层须输入相同的有序批次集合，阶段和分层仍按各自版本检查。总额不全时按唯一运行编号核已知支出下界，已知超限仍 FAIL，总额继续显示未知。两项复评通过。

## 证据边界

同组三轮同时遗漏的内容仍须与受控清单和独立金标核对。attempts 未绑定实际模型请求票据，不能推断调用次数。费率、分母、盲测划分、真实效果、三次端到端、人工审核与云交付均未验证。工具最高状态仍为 PENDING_QUALITY_REVIEW。无公开接口、持久化、权限、用户界面或部署行为变更。FEAT-001、FEAT-017、行为目录、架构、UI 与发布说明均无需改变业务口径。Spec 保持 APPROVED、active。
