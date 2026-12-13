# EDU-05 撤回事务核证 05

2026-12-13，本地 R3 修复候选。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加本地并行工作树。依据[原批准件](EDU-05-SPEC-02-approved.txt) §9、05-TP-06、幂等与本域事务不变量，以及主会话对 [QM-R1-01 / 03](../REVIEW-EDU-QUESTION-MODE-DESIGN-R1.md) 的核证和 01 实施交接。仅实现 01。03 仍有并发 404，未新增重放端口、题级载体或 ER。无正式验收或线上事故结论。

## 复现与前后像

[脚本](qm_rr_05.py) SHA-256 `660e0059cdb3785306a54c8dcdb0ec4e1c8219fcc3b90b46aa5031795a33cdb0`。10 两次放行单槽，全部串行，实例清除后已回报。仅在获分配该槽、具备 10 [本机固定镜像](../EDU-10/REPLAY-02.md) 的环境运行。脚本仅用本地 Docker、随机回环端口、临时内存卷、随机凭据、独立临时目录和测试 provider。每例复用 test_supersession_mysql 的真实 Alembic 迁移夹具，新建独立库至 0037，结束清除。无外呼、用户资料、真实配置或模型。操作由同一合成家庭管理成员的两个真实 HTTP 请求触发。新批种子沿用 05 本地 X-Family-ID 夹具，旧批用合成 assisted 提取。仅比较独立确认的另一题学习、复习项、反馈、队列四表全部字段，未做同题所有学习交互组合。

A 在实际提交前停住。B 经过 platform/context.py 的普通绑定读后尝试锁家庭。监测连接从 INNODB_LOCK_WAITS 和 INNODB_TRX 按 A/B 服务器线程号确认等待，再释放 A。两写连接都实核 REPEATABLE-READ。只记录脱敏状态与数量。锁等待、建库或环境失败退出 2 或报错，业务断言失败退出 1。

- 第一次准备脚本 ed419dde 在首例复现丢作答，第二例复用库时 IntegrityError，退出 2。未据此判定产品回归。改为每例独立库，补同键之后的串行异摘要、降权控制。三次启动均确认 removed=true。
- 修前[输入 33 项](QM-RED-05.sha256)与[输出](QM-RED-05.jsonl)，退出 1，7/7 失败。修后[输入 33 项](QM-POST-05.sha256)与[输出](QM-POST-05.jsonl)，退出 1，4/7 通过，3/7 失败。两次各自运行前后 SHA 全一致，跨轮只变 service.py、assisted.py、test_education_mistakes.py。
- [评审 04](REVIEW-04.sha256) 改前 37/37 一致。复核 04 与修前输入时将变更的三文件及 active Spec 按文件名映射到 [reviewed-04](reviewed-04) 下同名加 .txt 的原件。修后输入只需将稍后更新证据的 active Spec 映射到该处。最终提交评审范围见 [REVIEW-05](REVIEW-05.sha256)。

| 时序 | 修前 MySQL 5.7.44 | 修后同脚本 |
| --- | --- | --- |
| A 追加手填，B 撤唯一 edu 作答，早一天及同秒两例 | 各 201/200，题消失，余 0，手填收据仍 1 | 各 201/200，余 1 且为该收据作答，latest 匹配，题版 3，库存 +2 |
| A 追加手填，B 用旧 assisted 改原题为正确，早一天及同秒两例 | 同上 | 同上，旧决定不写 edu 操作根 |
| 同成员同键撤最后一个，或已另有手填 | 两例均 200/404 | 仍 200/404。有余项例保留手填，题版 3 |
| 同成员同键并发不同 expected_revision | 200/404，期望 200/409 | 仍 200/404 |

每例撤原作答成功且独立学习与复习前后像一致。新撤回操作的 committed 根和响应片各 1。最后三例库存均只 +1，串行同键同请求返回原收据，异摘要 409，改为 viewer 后 403。未尝试对不存在作答新建登记。证据证明并发结果错误，不能据此断定 10 的响应片读取已在本条失败路径执行。

## 改动与边界

- 原版 auth 普通读可在 A 提交前建立 B 的旧快照。旧版在删 a1 后以普通读找余项，可误判无余项并删题，作答外键级联。原版与新版所有生产调用仅 service.act_on_attempt 和 assisted.decide 两条。整题 remove 属独立确认命令，保留 _legacy_only，不改权限。
- mistakes/service.py 的 lock_survivor 在当前题与待撤作答锁内，按家庭、孩子、题过滤并排除待撤 ID，按 occurred_at、id 倒序 FOR UPDATE LIMIT 1，核字节归属与计数是否应有余项。复用 ix_mistake_attempt_page。不扫描全历史重算正数总量。act_on_attempt 在 claim 前完成此读。后续 material_analysis/service.py advance_decision 重核已锁批次及输入并单次推进，未增跨域调用。解链后 withdraw_attempt 仅删除指定同域作答，受影响行数必须为 1，使用锁内值维护最新和计数。无余项才删题。
- mistakes/assisted.py 旧决定锁读强制刷新题、作答并核对原输入和主体，复用相同余项锁与删除。两路径仍由原事务统一提交。未修改 00/10、历史回看、投影、迁移、复习或学习写入。
- tests/integration/test_education_mistakes.py 新增四例，三种不一致必须拒绝且回滚，两个同秒余项按 ID 稳定取最新。观察真实 SQLAlchemy 语句以 MySQL 方言编译的 FOR UPDATE / LIMIT 及登记 INSERT 次序。SQLite 仅核语句构造与行为，真实锁由上表实测。

## 实际命令

在项目根目录运行。pytest 使用一次性工作目录及绝对测试路径，环境由 env -i 设置 PATH、临时 HOME/TMPDIR、PYTHONDONTWRITEBYTECODE=1、PYTHONPATH 为仓库根和 apps/api/src、tests/integration，PUSH_KIDS_ENV=test、PUSH_KIDS_DATABASE_URL=sqlite:///:memory:、PUSH_KIDS_AI_PROVIDER=test、PUSH_KIDS_RUN_WORKER 与 PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER 均 false。下方以根目录相对路径列命令。

```bash
.venv/bin/python -B specs/evidence/education-20261212/EDU-05/qm_rr_05.py
.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/integration/test_education_mistakes.py::test_withdraw_locks_survivor_before_claim_and_rejects_contradiction
.venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short tests/integration/test_education_mistakes.py tests/integration/test_mistake_assisted.py tests/integration/test_mistake_notebook.py tests/integration/test_mistake_review.py
.venv/bin/mypy --follow-imports=silent --cache-dir=/dev/null apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/assisted.py
.venv/bin/ruff check --no-cache apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/assisted.py tests/integration/test_education_mistakes.py specs/evidence/education-20261212/EDU-05/qm_rr_05.py
.venv/bin/ruff format --check --no-cache apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/assisted.py tests/integration/test_education_mistakes.py specs/evidence/education-20261212/EDU-05/qm_rr_05.py
.venv/bin/python -B tools/check_architecture.py
git diff --check -- apps/api/src/push_kids/mistakes/service.py apps/api/src/push_kids/mistakes/assisted.py tests/integration/test_education_mistakes.py
```

- SQLite 单节点测试文件 148fd498，修前 4 failed，退出 1，其中三种矛盾均未拒绝。修后同节点 4 passed，退出 0。仅格式化测试后 eeaea4d4，四文件 84 passed / 1 failed，退出 1，唯一失败是原 R1-04 test_locator_chain_verified_reference_requires_complete_diagram[False] 缺 ai_reference。各轮有 Starlette 弃用提示，未修改门槛。
- 初稿脚本 Ruff 的行长和导入、测试新增调用格式已处理。上述定向 mypy 两文件、Ruff 四文件、DAG 299 模块 / 5 策略及 git diff --check 均退出 0。未跟踪文件另入清单。
- 核对 FEAT-017、BHV-048、Architecture、UI-019、部署 README，按次撤回、独立学习和未交付的既有语义不变。混合题整题操作入口和并发重放仍有缺口，已交主会话和 10 汇总，不能用本项通过覆盖。批准 Spec 保持 [active](../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md)。本次无 API、架构边界、UI、DDL 或交付变更。仅更新本域 Spec 和 EVD，公共现状文档归协调会话。
- NOT_RUN 包括独立复评、全仓套件、真实素材/费用、原生、生产和云交付。需 00/10 协同决定 03 鉴权后的当前收据读与响应片一致性，批准后再接续。05 未派代理，速度和用量无独立计量。
