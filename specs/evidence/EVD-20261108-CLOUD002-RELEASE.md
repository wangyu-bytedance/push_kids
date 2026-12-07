# EVD-20261108-CLOUD002-RELEASE

绑定 [CLOUD-002-SPEC-02 / ARCH-RELEASE-AUTOMATION-20261108-02](../active/CLOUD-002-DETERMINISTIC-RELEASE-AUTOMATION.md) 与本地两个入口。实施前仓库已有分步工具，缺少两个端到端入口。首次新用例因入口模块尚不存在而无法收集，记录为入口缺失基线。

| 验收 | 结果和证据 |
|---|---|
| TP-REL-01 | PASS。前端默认预检与同源跳过，后端默认冻结 160 文件，均无生产写入。假前端命令验证默认不预览、不上传。 |
| TP-REL-02 | PARTIAL。真实冻结与批准差异、AppID、云配置和包体校验通过。270 组原生截图摘要与冻结源一致。未逐项注入全部错误候选及跨进程竞态。 |
| TP-REL-03 | PASS 上传路径。实际官方预览、0.1.20 开发上传和单次推进均有回执。同源复跑跳过。假命令覆盖未知回执及恢复。官方 SDK 密钥路径未实测。 |
| TP-REL-04 | PARTIAL。后端本地 head 和应用 revision 均为 `20261105_0027`。假用例验证仅接受精确灰度确认表和未知结果只读轮询。实际生产 Schema 两账号、隔离 MySQL、Docker、官方 dry run、灰度创建和目标 smoke 本轮未运行。 |
| TP-REL-05 | PARTIAL。假命令凭证哨兵无落盘或回显，回执恢复和零流量状态检查通过。实际 CLI 超时及跨进程中断未演练。 |
| TP-REL-06 | 370 项前端测试、专项 lint/format、架构、设计、Node 语法及后端 mypy 通过。全库 Ruff 在历史 DREV 导出脚本报 167 项 lint，9 个文件格式检查失败。独立 R3 Review 待执行。 |

后端预检产物 SHA-256 `2d6ced33e3ee76faf63639ee1540d4accfc20a295ef988c84cc410dde3467c69`。[结构化后端预检](client-0.1.20-upload/automation-backend-preflight.json)

全库 Python 首轮发现模拟灰度记录缺少可选备注，以及现有照片集成夹具未加载主题适配器。两处已修复。首次全库复跑有一项 Worker readiness 恢复分支等待超时，998 通过、56 条件跳过。包含该用例的专项复跑 19 通过，最终全库复跑 999 通过、56 条件跳过。[现有用例](../../tests/contract/test_worker_readiness.py)

生产写入仅发生于用户明确授权的 0.1.20 开发上传。生产后端仍为 040。前端界面 Spec 开发 DONE、验收 PARTIAL；本发布自动化 Spec 保持 VERIFYING。[前端回执与源清单](client-0.1.20-upload/README.md) · [发布手册](../../docs/deploy/README.md)
