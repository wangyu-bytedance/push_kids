# GOV-005 — Codex 项目模型分工与交接（Spec Lite）

模型及档位现行规则见 [GOV-008](GOV-008-CODEX-COST-BASED-MODEL-ROUTING.md)。本文保留原修订和原运行证据。

- Status: DONE
- Risk: R1，限 Codex 项目配置和工程指引，局部可逆。
- Owner / Implementer / Reviewer: 产品负责人（用户） / Codex / 独立 Codex Reviewer
- Date: 2026-11-14
- Spec revision: `GOV-005-SPEC-01`
- User confirmation: 产品负责人（用户） / 2026-11-14 / “好的 落地这个方案”。此前用户请把分工写入 `AGENTS.md` 并询问能否免手动切换。获批方案在同一主会话按风险分配模型，确认 Spec 后依次派发实现和独立 Review。
- Affected Feature IDs / current state / merge: N/A，变更针对工程任务编排。
- Frontend impact / frontend engineering impact: NO。UI、FDB、Design Revision、FEC 和设备证据均为 N/A，配置用于 Codex 工程会话。

## 1. 问题与目标

本会话先在 `AGENTS.md` 工作副本写入模型分工。本修订把分工接到 Codex 的项目配置，使主会话在用户确认具体 Spec 修订后，按风险派发实现和评审。人在原会话继续确认需求、审批与接收报告。

## 2. 范围

- 在受信任的本地项目中配置主会话的默认模型、需求分析子代理、两类实施子代理及两类 Reviewer。
- 通过一个隔离的 R1 示例验证配置加载、Spec 确认前后的行为、实际派发模型和评审回传。
- 产品运行时、外部发布、CI 强制门禁和额外调度程序属于其他任务。风险分级、测试证据、Review 与人工授权继续引用现有规则。

## 3. 影响地图与必需视图

- Link/call graph — `AGENTS.md` → Codex 本地会话 → `.codex/agents/*.toml` → 已批准 Spec、实现与测试证据、`REVIEW.md` 和评审报告。
- Architecture diagram — N/A，使用 Codex 的现有主代理和子代理边界，产品架构无涉及。
- State machine — 澄清 → 待审批 → 实现与验证 → 评审 → 收尾。实现问题回实现，范围或验收变化回 Spec，复审轮数沿用 `REVIEW.md`。

```mermaid
sequenceDiagram
  actor U as 用户
  participant M as 主会话
  participant I as 实现代理
  participant R as Reviewer
  M->>U: 确认具体 Spec 修订
  U->>M: 确认修订
  M->>I: Spec、基线、验收点
  I-->>M: 变更、验证记录
  M->>R: Spec、固定版差异、证据
  R-->>M: 结论、风险和发现
  M-->>U: 验证和评审结果
```

| 方案 | 取舍 | 决定 |
| --- | --- | --- |
| 项目配置与原生子代理 | 同一主会话协调，模型和角色随仓库加载，流程依赖代理执行指引 | 采用 |
| 每个阶段手动选模型 | 便于直接控制主模型，依赖人工逐轮设置和交接 | 适合临时使用 |
| 外部 App Server 调度 | 可以检查状态和强制阶段边界，需要维护调度、会话及权限 | 需要硬门禁时另议 |

## 4. 预计变更

| 文件 | 变更 |
| --- | --- |
| `AGENTS.md` | 用角色链接接上已确认的模型分工和顺序 |
| `.codex/config.toml` | 项目主会话默认 Sol 6.1 High |
| `.codex/agents/` | 需求分析 Sol 6.1 High，R1 实现 Luna High，R2/R3 实现 Sol 6.1 Medium/High，常规 Review Sol 6.1 High，高风险 Review 或方案复核 Astra Medium |
| 本 Spec、`specs/STATUS.md`、`specs/evidence/` | 记录审批、状态和实际验证 |

`AGENTS.md` 负责阶段和角色选择。可执行的模型默认值在 Codex 项目配置和角色文件中维护。回退时撤销本任务的治理增量。

## 5. 验收与测试点

| 测试点 | 验收 | 验证 |
| --- | --- | --- |
| TP-01 | 新项目会话能加载主会话默认值，角色与风险矩阵对应 | 解析 TOML、检查角色路径，并核对本机 Codex 启动的有效模型和推理档 |
| TP-02 | 待确认阶段列明具体 Spec 修订，现有实现保持在基线 | 在隔离样例执行审批前一轮并核对工具事件、工作区和回复 |
| TP-03 | 确认后原主会话依次委派 Luna 实现和 Sol 独立评审 | 读取 Codex 实际派发事件，核对模型、推理档位、先后顺序、实现验证结果和回传 |
| TP-04 | 文档规则相容且改动局限于治理范围 | 复核差异、Spec 与证据链接、当前规则冲突和 `git diff --check` |

## 6. 交付与归档

- 本地交付完成。项目层的 Sol 6.1 High 默认值已加载，五个角色已配置。低风险样例在具体 Spec 修订获批后，主聊天按序委派 Luna High 实现和 Sol 6.1 High 独立评审。
- TP-01 至 TP-04 本地通过。独立 Review 风险 R1，第二轮为 `APPROVE`，首轮两项轻微问题已修复，0 个新增问题。[版本化证据](../evidence/EVD-20261114-GOV005-CODEX-HANDOFF.md)
- 已同步 `AGENTS.md`、项目与角色配置、Spec 状态索引。核对开发协议、`REVIEW.md`、Feature、Behavior Catalog、UI、架构和发布规则的适用范围，相关指引与配置一致。
- R2/R3 角色通过配置和可用模型目录校验，完整流程未实测。模型不可用回退、桌面选择器、真实业务质量及额度差异待实测。小程序及后端测试、发布不涉及本地治理范围。
