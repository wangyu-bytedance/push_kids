# EVD-20261116 — 现有云托管服务备题

[获批 Spec](../completed/FEAT-001-FEAT-014-IN-SERVICE-REVIEW-RUNNER.md) · [架构决定](../../docs/architecture/decisions/ADR-20261116-SAME-SERVICE-REVIEW-PREPARATION.md)

## 快照

- Git 基点 `760adeed5169c0ff53a8f145544c9de56499b497`，042 冻结基线 source SHA-256 `125f5aff` 前缀。
- 最终候选 199 个运行文件，source SHA-256 `daa4598e746c0e1da91c4c0c7cfba540c2808276171ab263224e6b0fcccf2d21`，文件清单 SHA-256 `2bf135425524d680034df0e60b35cb55ae7d2c01aecb2ba6f763352814458439`。
- 与 042 同白名单逐文件比较，仅 `agent_processing/worker.py`、`agent_processing/review_material_worker.py`、`bootstrap/app.py` 三个运行文件变化。Schema 仍为 `20261115_0030`，与两种生产身份的只读核验一致。发布包不含本地或生产凭据及样本。

## 实施、评审与验证

| 检查 | 实际结果 |
| --- | --- |
| 首轮 Red | 开启组等待备题启动超时，关闭组通过。首次夹具尝试因云环境 DB 和测试 provider 检查失败，修正夹具后取得真实 Red。 |
| 独立 R3 首轮 | `REQUEST_CHANGES`。SRR-01 限流只延后一项、同实例仍可紧接着领其他题。SRR-02 备题取消要等在途分析返回。两项均独立复现。 |
| 修正 Red 和复评 | 新增用例首次失败 2 个，关闭对照通过。两处修正后，独立评审绑定最终冻结 SHA，同实例提前暂停领取，停机即时取消，已进入的 DB 阶段完成后退出。独立复跑 5 项通过，新增确认问题 0。 |
| 完整本地后端 | `uv run pytest tests/unit tests/integration tests/contract -q --tb=short`，1166 通过，83 跳过，其中包含未配置到该次命令的 MySQL 专项。首次启用统一 MySQL 夹具的完整运行 1237 通过、3 失败、3 夹具错误、4 跳过。旧分析终态用例改用独立库后通过；readiness 与日志捕获修正测试夹具后通过。具 `grade_` 命名保护的 3 项用独立库重跑通过，1 项因原条件跳过。 |
| 隔离 MySQL 5.7 | 空库迁到唯一 0030、`alembic current/check` 通过，题库与历史相关 11 项专项通过。补充 MySQL 题库 5 项通过，覆盖两个实例同时看见同一候选时一个领取，过期接管后旧结果丢弃，以及基本题库读写。旧分析终态在独立库复跑通过。 |
| 容器 | 最终冻结容器构建、非 root、8000、live／ready 和 SIGTERM 通过。按生产上限 0.25 vCPU／512 MiB 运行实际 worker，使用隔离 MySQL 和本地 Ark 兼容响应。保存响应返回后没有追加客户端调用，约 6.74 秒进入备题。停机后在隔离库模拟过期，重启同库恢复并写入 1 道题。备题请求共 3 次，包含被取消后重跑的那次。单次测量 141.4 MiB，短读样本 15 次测得 off p95 41.66 ms、in-flight p95 27.20 ms；仅记录该次样本。见 [容器回执](same-service-review-20261116/container-verified.json)。 |
| 冻结前端 | 逐文件校验 0.1.18、0.1.19、0.1.20、0.1.21 四个上传包。旧版开关双态的今日卡、原始内容和记录详情通过，0.1.20 旧请求保存、草稿确认和复习反馈通过，0.1.21 要点、考点、建议题和今日抽样通过。见 [兼容回放](same-service-review-20261116/overlap-verified.json)。`npm test` 424 通过，Mini Program lint、源码与设计证据校验通过。 |
| 静态检查 | 183 模块 mypy、架构及 `git diff --check` 通过。完整活跃工作目录的 Ruff lint／format 对无关竞赛原型 `render.py` 失败。逐路径确认候选运行源码与发布包完全一致，在临时验证树排除该未批准原型后全树 Ruff lint／format 通过。活跃原型未改动。 |
| 官方部署前检查 | `wxcloud deploy --dryRun`、包清单复核与生产只读 Schema 两身份均通过。控制面核对 `flask-ik19-042` 为 `normal`、100%、公网关闭。核对时已到期或待释放的备题队列为 0，`queued` 和 `running` 均为 0。 |
| 云端交付 | 043 版本于 11:21:44（北京时间）创建，构建 2612861148，`normal`、0% 正式流量。官方解包记录的 200 个路径与 199 个源文件和发布清单逐一一致。资源与运行变量均与 042 相同。公网入口关闭，042 保持 100%。目标版本业务探活、真实启用和放量待验。[部署回执](same-service-review-20261116/production-gray.json) · [配置及上传核对](same-service-review-20261116/gray-release-verified.json) |
| 真实云端启用 | `NOT_RUN`。开关留在关闭，随后从同服务候选验证照片、手动录入、响应结束后的备题、真实缩零恢复及资源，再人工切流。 |

## 文档核对

Architecture／ADR、FEAT-001／014、运维约束、发布门禁和前端发布记录均反映同服务候选。Behavior Catalog 和 UI-001 目前描述的是现有录入、确认及题库展示合同，代码没有改变该业务顺序或交互。前端源码、API、数据库迁移未改动。真实云启用和线上真机验收独立于本地结果。
