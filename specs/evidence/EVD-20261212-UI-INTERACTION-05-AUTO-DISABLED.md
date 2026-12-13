# UI05-R1-02 — 自动录入关闭的确定零接受错误合同

- Date: 2026-12-12；owner: learning后端窄修正，`/root/curriculum_backend`。
- Scope: 已获批[UI-INTERACTION-SPEC-05](../active/UI-20261212-INTERACTION-SIMPLIFICATION.md) TP-013人工/错误/幂等闭环；独立review finding `UI05-R1-02` MAJOR，主会话明确指派实现。前端仅消费此精确code，由主会话负责。
- Historical slice state: 后端交接时已本地实现并定向验证，彼时尚待主会话固定快照、联调及复评；此为历史阶段。最终检查及独立第三轮APPROVE见[主EVD](EVD-20261212-UI-INTERACTION-05.md)。主Spec保持active、APPROVED，Implementation LOCAL_VERIFIED / DELIVERY_PENDING；无部署、上传、提交或Schema/依赖变更。本报告不修改或重解释已冻结的[04后端证据](EVD-20261212-UI-INTERACTION-04-BACKEND.md)及其[独立评审](REVIEW-20261212-UI-INTERACTION-04-BACKEND-R2.md)范围。

## 最小生产差异与语义

只改`apps/api/src/push_kids/learning/intake.py`：在learning owner内新增窄异常`AutomaticIntakeDisabledError(ConflictError)`，`code = "automatic_intake_disabled"`；原`options.save_mode == "auto" and not enabled`分支改抛此异常。继承原409及相同文案，复用既有AppError序列化；没有修改平台错误抽象、API路由或Schema。

错误响应为HTTP409及`{"error":{"code":"automatic_intake_disabled","message":"当前未启用识别并保存，请使用手动确认"}}`。此分支仍在Family/Child锁及`LearningIntakeRequest`原键replay之后、任何新submission/intent/request登记之前；自动命令已接受时优先返回原submission，指纹冲突仍是generic `conflict`。没有把所有409或网络超时解释为零接受。

`tests/integration/test_automatic_intake.py`增加文字提交与照片draft两种路径的行为回归：capability读到true后关闭服务端开关，409同文案且`LearningSubmission / LearningIntent / LearningIntakeRequest / SubmissionRequest`四表均零行，返回专属code；另验证已接受原键在关闭后仍202且原ID，改payload仍409 `conflict`，没有新建第二份submission/intent/replay登记。该测试文件原有两项保持。

本轮只新增该异常和替换一次raise；intake.py已有的04发生日教材快照差异及其他Education工作区增量保留，未编辑Education文件。没有改变自动保存授权、Worker关闭后处理、人工写入或确定性排期规则。

## Honest Red / Green 与实际检查

| 实际命令 | 结果 | 说明 |
| --- | --- | --- |
| 首次 `uv run pytest tests/integration/test_automatic_intake.py -q` | BLOCKED，exit4 | conftest被并行Education的`material_analysis/service.py`缺失BatchSnapshot导入阻塞，未进入测试，不计Red；已回传对应owner，本切片未修改该域。 |
| 环境恢复后同命令，生产仍未改 | RED：2 FAIL / 4 PASS，1 warning | text/photo两例均先通过cap true→false、409同文案及四表零写断言，仅code实际`conflict`而期望`automatic_intake_disabled`失败。原键关闭后重放与指纹冲突例已通过。 |
| `uv run pytest tests/integration/test_automatic_intake.py tests/integration/test_intake_guards.py -q` | GREEN：44 PASS，1 warning，14.19s，exit0 | 包含新增4例、既有自动录入及授权/锁/幂等相邻回归；warning为已有Starlette/httpx弃用提示。 |
| `uv run ruff check apps/api/src/push_kids/learning/intake.py tests/integration/test_automatic_intake.py` | PASS，exit0 | 两owned文件。 |
| `uv run ruff format --check apps/api/src/push_kids/learning/intake.py tests/integration/test_automatic_intake.py` | PASS：2 files already formatted | 开发中首次新增测试一行超长，已用手写补丁整理；不把格式失败算行为Red。 |
| `uv run mypy apps/api/src/push_kids/learning/intake.py` | PASS：1 source file | 仅定向文件，不冒称全库mypy。 |
| `uv run python tools/check_architecture.py` | PASS：policies=5 / modules=285，runtime/lazy DAG | 当次实际共享工作区。 |
| `git diff --check -- apps/api/src/push_kids/learning/intake.py tests/integration/test_automatic_intake.py` | PASS，exit0 | 本修正路径。 |

未重复执行全后端/全前端、真实MySQL/云端或原生操作：改动为单一错误码分支，已执行两种创建路径及相邻44项；完整前后端联调与复评由主会话在固定快照后执行。此处不把44项或原后端review写成新前端人工恢复已通过，也不将本轮修正冒称已交付。

## 主会话前端联调补证

前端仅在 `statusCode===409 && code==='automatic_intake_disabled'` 时将该批标记为未接受、去除自动授权、换新幂等键，保留材料和原发生时刻，允许原人工入口或待确认草稿；不以同文案或generic409推断安全重建。上传入口复用既有responseError保留HTTP状态/机器码，云容器JSON路径原已保留。

`node --test tests/frontend/automatic-intake.test.js tests/frontend/api-error.test.js`：生产未改时真实 **17PASS/3FAIL**，分别是零接受后人工不可达、待确认重试仍自动授权、photo upload丢失机器码。修正后首次19PASS/1FAIL仅因harness固定返回fixture-key，不能检验“换新键”；只为该行为测试提供递增key生成器，没有弱化断言。最终 **20PASS/0FAIL/0SKIP**，包含generic409相同文案仍原payload/key恢复且零导航、原时刻保留及新请求无自动授权。日志 `ui-interaction-05-checks/disabled-red.log` / `disabled-green.log`。

隔离UI05任务版本全前端最终 **560PASS/0FAIL/0SKIP**；完整后端和独立复评结果由[主EVD](EVD-20261212-UI-INTERACTION-05.md)记录，旧后端评审不覆盖这次错误码增量。真实HTTP响应丢失、私有云媒体并发及真机仍NOT_RUN。
