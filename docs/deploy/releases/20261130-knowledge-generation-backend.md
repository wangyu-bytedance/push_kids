# 2026-11-30 知识生成后端灰度 045

微信云托管于上海时间 11:10:49 创建 `flask-ik19-045`，11:13:50 查得版本与服务均为 `normal`。045 承载 0% 流量，回退版本 `flask-ik19-044` 继续承载 100%。镜像标签为 `flask-ik19-045-20261130111051`，构建 ID 为 `2615207997`。平台流程停在灰度阶段，定向测试配置待完成。[官方状态核验](../../../specs/evidence/backend-045-kg-math/cloud-proof.json) · [发布回执](../../../specs/evidence/backend-045-kg-math/receipt.json)

## 范围与冻结包

以 044 实际镜像对应的 199 个哈希为基线，只加入 staged-20 的 14 个已评审文件，覆盖 [KG-MATH-01](../../../specs/completed/BUG-20261130-KNOWLEDGE-GENERATION-AND-MATH-REVIEW.md) 与 [KG-MATH-02](../../../specs/completed/BUG-20261130-COMPLEX-PHOTO-GENERATION.md)。工作区 Git 参考点为 `185b2d9b`。九个独立于本次需求的工作区文件沿用 044 的字节。部署时复用仓库发布工具的冻结校验、同目标锁、确认表和回执轮询，官方 CLI 2.3.3 命令采用 `GRAY`、显式 `Dockerfile`、目标目录 `.` 和端口 `8000`。[范围和排除路径](../../../specs/evidence/backend-045-kg-math/scope.json)

白名单含 202 个源码和运行时资源文件，共 2,028,510 字节。源码摘要为 `04e8807d849ac64708c190f599603c23bbacd5cd4b877d33469ba99c14519044`。官方打包器生成的 203 个文件逐项核过内容哈希，平台实际解包日志记录同一组路径，包含发布清单。已对冻结包扫描现网运行配置中的敏感值。[发布清单](../../../specs/evidence/backend-045-kg-math/release-manifest.json)

## 门禁与生产核验

| 检查 | 结果 |
| --- | --- |
| 依赖与静态检查 | uv、npm、Ruff、格式、mypy、架构、设计证据和小程序校验均 PASS。 |
| 回归 | 冻结发布源码后端 1301 通过、94 条按环境条件跳过。前端 435 通过，ESLint PASS。首轮隔离副本缺少两项容器合同夹具，补齐后原用例和全套复跑通过。 |
| 本地 MySQL 5.7.44 | 空库迁移到 `20261115_0030`，`current`、`check` PASS。知识、并发确认、租约、生成恢复及题库专项 28 通过。身份、幂等、Schema、图片领取等专项 14 通过。 |
| 本地容器和官方 dry run | UID 10001，`live`、`ready` 均 200，SIGTERM 正常，镜像内可加载四组运行时 Skill，官方 dry run PASS。Docker Hub 请求超时后，从公开镜像源拉取按摘要固定的 Docker 官方 Python 基础镜像，完成本地构建。发布包摘要一致。 |
| 生产 Schema 与队列 | 迁移账号严格核验和运行账号只读核验均为 `20261115_0030`。迁移前备份门禁 N/A。本次无需运行迁移。发布前和 045 启动后均未发现待处理照片分析、备题或发送中的通知。 |
| 云配置与入口 | 045 与 044 的运行参数一致。0.25 vCPU、0.5 GiB、0～5 实例、端口 8000，复习题库开启。入口设置为 MINIAPP 和 OA，PUBLIC 关闭。正式入口经微信专用链路执行 `live`、`ready` 均为 200。 |

[检查结果](../../../specs/evidence/backend-045-kg-math/checks.json) · [上线前只读证据](../../../specs/evidence/backend-045-kg-math/production-preflight.json) · [上线后队列复查](../../../specs/evidence/backend-045-kg-math/production-queue-after.json)

交付状态为 `DONE`，验收为 `PARTIAL`。staged-20 已冻结的真实模型评测为最终 40/40，30 张合成照片均首轮出稿。该评测使用相同的 14 个变更文件，独立评测版本与灰度包的完整源码清单分别留存。普通 6→7 的隔离确认保留原复习 ID 和日期。同批包含两数的描述式标题仍有另建进度的回归反例。两笔历史原图及家长内容评阅沿用各自已经取得的证据，生产历史未执行回填。[生成和数学复习证据](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)

045 的微信定向健康与业务 smoke、缩零唤醒、灰度指标、真实设备及线上生成成功率均待验。后端身份、家庭归属、私有传输和媒体权限沿用 044，额外双账号专项、前端视口与设计验收为 N/A。全量切流与数据库备份实存数量核对走各自管理员门禁，回退点为 044。[后端验收与切流](../BACKEND-RELEASE.md#7-灰度验收与全量) · [备份保留](../README.md#数据库备份保留)
