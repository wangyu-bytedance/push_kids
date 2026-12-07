---
created: "2026-11-14"
updated: "2026-11-14"
type: evidence
status: recorded
owner: Codex
---

# EVD-20261114-GOV005-CODEX-HANDOFF

- spec_revision: [GOV-005-SPEC-01](../completed/GOV-005-CODEX-MODEL-HANDOFF.md)，覆盖 TP-01 至 TP-04。
- subject_revision: Git 基线 `760adeed5169c0ff53a8f145544c9de56499b497` 加下表文件内容。六个 `.codex` 文件为本任务新增，均纳入快照。
- 方法：本机 Codex CLI `0.167.0-alpha.4.1` 的 App Server、Python `3.12.11` 配置与样例检查、独立 Review。
- result: passed

## 配置快照

| 路径 | SHA-256 | 变更与评审依据 |
| --- | --- | --- |
| `AGENTS.md` | `5ff212d8b1b43f02f86479e1411f730ed4e8ddf68d8556f6f77c862136c4631d` | 修改。根工程指引承载批准、派发顺序、固定快照和交接。 |
| `.codex/config.toml` | `f9caaf0c19849f3ce6f8b3d273db20190b7a8e63375f8a7f641b321a2193186a` | 新增。项目层覆盖主会话默认模型和档位。 |
| `.codex/agents/spec_analyst.toml` | `d72c7fb06b4a9b79a0b4833618535b6bf4afe05aa46fe331ad847623bea53134` | 新增。主会话用其他模型或档位时，可调用高推理需求分析。 |
| `.codex/agents/local_implementer.toml` | `66a04856cf184bec8f4890d4dbb370077111bcc2c02406543b5dd3e802e5bf83` | 新增。为获批的 R1 实现提供 Luna High 和验证职责。 |
| `.codex/agents/boundary_implementer.toml` | `80264f6c089ab4b3139410d76330b299e5d5e2da60cf359b9b53ccbf7ab27a53` | 新增。为获批的 R2/R3 实现提供 Sol 6.1 Medium 和边界检查职责。 |
| `.codex/agents/reviewer.toml` | `4fc9160b0581f4835812ddec72f4b77ae8b4d33a1ce3f8c441e894a8464a0b84` | 新增。为 R1/R2 提供 Sol 6.1 High 的独立只读评审。 |
| `.codex/agents/critical_reviewer.toml` | `e6d55e9613a3cc86606dc36d5afdf9b415f8bb034ecd8cc7e25fc176c6431b5e` | 新增。为 R3 或关键设计复核提供 Astra Medium。 |

## 本地验证

| 测试点 | 方法与实际结果 |
| --- | --- |
| TP-01 | PASS。本仓库 `config/read` 的 `model` 和 `model_reasoning_effort` 来源均为仓库 `.codex` 项目层。`thread/start` 返回 `gpt-6.1-sol` / `high`，`instructionSources` 包含本仓库 `AGENTS.md`。`tomllib` 核对五个角色和说明中的模型、档位、链接。`codex debug models` 的本机目录包含三种配置所用模型和相应档位。 |
| TP-02 | PASS。最终样例在同一主聊天的首轮输出 `FIXTURE-001-SPEC-01` 与空昵称、纯空白和两个非空昵称的 4 项验收条件。审批前工作树无差异，`label.py` 的 SHA-256 保持原值。 |
| TP-03 | PASS。第二轮登记批准后，原主聊天的 `item/completed` → `subAgentActivity` 依次记录 Luna High 启动及完成、Sol 6.1 High 启动及完成，两个子代理 ID 不同。修改前验收脚本因空字符串断言按预期失败。修改后原验收脚本 4 项通过，协调者用 `python3.12 -B check_label.py` 独立复跑通过。主聊天回传了实现、实际验证和独立评审结果。 |
| TP-04 | PASS。`git diff --check`、TOML 与路径/空白检查及 `python3.12 -B tools/check_architecture.py` 通过，架构输出为 5 项策略、156 个模块。独立 Review 和变更后的复核结论见下。 |

样例由临时 Git 仓库承载，使用 ChatGPT 登录的本机 Codex。样例复制实际项目配置与工作指引，含 `label.py`、四项断言和约定的候选 Spec。会话临时运行，测试进程里的服务档位覆盖及集成开关随进程结束。真实仓库仅用只读会话检查配置来源和生效值。验证重点为具体修订、工作区和阶段事件。

最终样例基线为 `0f3798ec83b076583cb58fe496e3ab4dbc03ea52`，使用上表的 `AGENTS.md` 和六份 TOML。主聊天 `01a1d875-f45f-74d3-8ec1-09c87affae95` 的同一审批轮中观察到以下次序。

| 事件 | 子代理 | 启动时实际模型 / 档位 |
| --- | --- | --- |
| started | `/root/local_implementer`（`01a1d877-15d2-7d22-bb50-5387a0e55a8c`） | `gpt-6-luna` / `high` |
| completed | `/root/local_implementer` | |
| started | `/root/reviewer`（`01a1d877-d9e9-7230-b867-3e54dfc2eade`） | `gpt-6.1-sol` / `high` |
| completed | `/root/reviewer` | |

评审检查的样例 `label.py` SHA-256 为 `b1162199e678a53d98ce608d7a78026665e525829188ca051ad750c124d57181`，`check_label.py` 为 `4b362e0690a6158e3e053fe76b9831f4969d8d47e91330091b0bfbca75514f07`，后者与样例基线一致。主聊天完成后，脚本断言及独立回跑全部通过，进程退出码为 0。

### 首败和重试

前两次的验证脚本监听 `collabAgentToolCall.spawnAgent`。样例实现与评审有文字回传，但脚本未取得实际模型派发证据，两次 TP-03 检查均失败。第三次按当前 App Server schema 改读 `subAgentActivity`，实际模型、完成顺序和主聊天回传均通过。该次样例基线为 `e424856c62b8432d1038fe1f12ecf3ddbb0a3141`，当时 `AGENTS.md` 哈希为 `77b1e4f73e40cf5509c59292aba08b305b3331abd3017edd4d744243084e3483`。修订指引后的首次复验观测到实现和评审依序完成，收集器在主聊天完成回传前达到 240 秒超时。重试仅放宽收集器观察时限。脚本和样例存于任务临时目录，仓库证据保留已核验的事件摘要。

## 项目配置的独立评审

独立 `gpt-6.1-sol` / `high` Reviewer 依据 [REVIEW.md](../../REVIEW.md) 检查实际 diff、全部新配置、批准的 Spec 及项目配置加载规则。首轮为 `APPROVE_WITH_MINOR`，风险 R1，0 个阻断或重大问题，见以下处置。

| Finding | 处置 |
| --- | --- |
| `GOV005-R1-01` MINOR | 命名角色的 TOML 固定模型和档位。修正为使用支持显式选型的通用子代理回退，并带上原阶段约束和所需的新上下文。 |
| `GOV005-R1-02` MINOR | 修正 Spec 对基线的说明，指向本会话已有的工作副本，补齐原审批所指的方案。 |

第二轮复审为 `APPROVE`，风险 R1。Reviewer 核对两项修复的差异、上述文件哈希及归档前 Spec 的哈希 `3fee7983cc133dc06675c2673126e2fc697092d9db6943d0935f9003cdc28aee`，确认两项均已修复，0 个新增问题。独立复审的 `git diff --check` 通过。上表逐文件记录了修改的必要性，归档的 Spec 承载批准和验收合同。评审确认文件放置符合职责，无冗余或误改。实现范围限 Codex 配置，Feature、Behavior Catalog、UI、产品架构和发布文档无须同步事实。

## 验证边界

R2/R3 完整流程、不可用模型的实际回退、桌面界面的选择器、真实业务的评审质量和额度差异均未运行或测量。样例使用可读写的临时工作区。Reviewer 的只读职责由指令约束，权限按 Codex 的子代理规则继承。产品测试和发布门禁不适用于本次治理变更。
