---
created: "2026-11-14"
updated: "2026-11-14"
type: evidence
status: recorded
owner: Codex
---

# EVD-20261114-GOV008-CODEX-COST-ROUTING

- spec_revision: [GOV-008-SPEC-01](../completed/GOV-008-CODEX-COST-BASED-MODEL-ROUTING.md)，TP-01 至 TP-04。
- subject_revision: Git 基线 `760adeed5169c0ff53a8f145544c9de56499b497` 加下表配置快照，含全部未跟踪 TOML。
- 方法：Codex CLI `0.167.0-alpha.4.1` 的 App Server；Python 3.12 `tomllib`；旧规则和模型档位对照；隔离 Git 样例和结构检查。
- result: passed，覆盖项目配置、分流和本机派发；实际成本对照另记 `NOT_MEASURED`。

| 路径 | 最终 SHA-256 |
| --- | --- |
| `AGENTS.md` | `cd1d924b65e44d6f86b1ca4720b8a9054a6b9ad65c0783c60a007b9ab2847ec8` |
| `.codex/config.toml` | `788962d5fa64e982ff54e0d3635292584599a1bbf8a73b035b3c4b19266b9221` |
| `.codex/agents/boundary_implementer.toml` | `ba9f7c160bbfb4c121cae30eb299ed372adf9fb9ea728dbd43858cc4c23d2942` |
| `.codex/agents/critical_reviewer.toml` | `80e13e290c0604c67a3f6e16742cb2a2ffa74f9b41a30b4851ffac46539f15a5` |
| `.codex/agents/local_implementer.toml` | `f9d97eceb90d93f552297b35a7375c45063ed8388d514dbebca98033c75912ed` |
| `.codex/agents/reviewer.toml` | `4fc9160b0581f4835812ddec72f4b77ae8b4d33a1ce3f8c441e894a8464a0b84` |
| `.codex/agents/spec_analyst.toml` | `d72c7fb06b4a9b79a0b4833618535b6bf4afe05aa46fe331ad847623bea53134` |

## 配置加载和分流

- **Baseline：** 改动前在受信任项目通过 `config/read`、`thread/start` 观测到项目默认 Sol 6.1 Max。`tomllib` 验证两类实施角色为 GPT-6.0 Sol Max。无生产行为 Red；本地配置变化前保留实际旧值。
- **TP-01：** `python3.12 -B` 解析并核对主配置和五个角色、Standard 和被排除模型、角色链接、风险分流；`git diff --check`、`uv run python tools/check_architecture.py` 通过（5 项策略、161 个模块）。`codex debug models --bundled` 核对 Sol 6.1 的 Medium、High、Max，以及 Luna 的 High。审批/产品验证/独立评审要求仍来自 [开发协议](../../docs/ai/DEVELOPMENT-PROTOCOL.md) 与 [REVIEW.md](../../REVIEW.md)。
- **TP-02 配置生效：** 在真实项目启动单独的临时只读 App Server 聊天，`config/read` 的三项均来自仓库 `.codex`，`thread/start` 返回 `gpt-6.1-sol` / `high` / `default` 并加载 `AGENTS.md`。该探针未覆盖模型或速度。另一个临时只读线程显式指定 `max`，实测保留同模型和 Standard，证明可显式升档，未切换现有聊天。
- **TP-02 小修不派发：** 使用历史合成昵称样例，Git 基线 `b8c14fea024c918f280d4bfb885630f2bd3a6099`。`python3.12 -B check_label.py` 在空字符串断言预期失败，主会话直接修改后原四条断言通过，启动 0 个子代理。样例复制实际 `AGENTS.md`、项目配置和五份角色；此运行采用角色说明细化前的 `local_implementer`（`66a04856…`），未派发该角色。
- **TP-02 普通交接：** Git 基线 `e2f1532d8736d5c5e08da6f2d8021348c93408ba` 的同源合成样例明确要求派发。App Server `item/completed` / `subAgentActivity` 依次记录 `local_implementer` 启动（`gpt-6-luna` / `high`）和完成，再启动 `reviewer`（不同线程，`gpt-6.1-sol` / `high`）并完成。主会话回传 `APPROVE`、零确认问题。修改前空字符串断言失败，修改后四条原断言独立复跑，脚本 SHA-256 `4b362e0690a6158e3e053fe76b9831f4969d8d47e91330091b0bfbca75514f07` 不变。此运行的角色说明同上一行，模型和档位与最终版本相同。
- **TP-02/03 最终配置与 R3 切片：** Git 基线 `69f0df91e3f30045f6ba02b3edcc1276b1a584c8` 的合成父任务只授权一个独立夹具。样例的指引和六份 TOML 与本表哈希一致。事件依次记录 `local_implementer`（`gpt-6-luna` / `high`）启动和完成，再记录不同线程的 `critical_reviewer`（`gpt-6.1-sol` / `high`）启动和完成，主会话最终回传 `APPROVE`、零确认问题。合成产物只改 `label.py`，Red 为空字符串断言，原四条断言及只读评审复验通过。此探针验证高风险父任务中的低风险交接，不代替真实 R3 业务评审。合成样例按单文件范围未改写自己的 Spec 状态，批准记在样例会话和快照；本项只验角色、顺序和夹具行为。

### 首败与重试

两个临时样例首次未加载项目配置，`config/read` 回落到用户配置，在发起模型轮之前停止。隔离样例重试仅通过 `thread/start` 的嵌套 `projects` 设置授予该临时 Git 目录信任，未改写用户配置、也未覆盖模型或速度。真实信任仓库的单独配置探针已通过。普通交接样例主会话还报告首次继承会话历史失败，换新上下文后成功；成功的两个角色由事件单独验证。

## 验收范围与成本

- TP-03 以 R0 修改、小型 R1、教材类 R3 和明确推理卡点逐项核对。R0 用 diff/自动检查；R1 主会话可直接收口；教材类 R3 仍需冻结快照及独立审查、不能跳过容量和查询预算；明确卡点只升单个问题。命名角色缺失时继续同模型/档位显式派发；继续不可用时仅可选工作回主会话，必需独立评审标缺项。不可用条件为规则核对，未通过人为断开服务引发。
- TP-04 `NOT_MEASURED`。本轮样例是路径验证，派发样例另加独立评审，不能当同等验收的成本 A/B。下一组正常工作由主会话记录每个角色的三类 token、速度、总耗时、验收与返工。继续使用固定用量的历史回放作参考，无真实成本降幅结论。
- 此政策变更为 R1。主会话定向复核仓库配置、限制和文档一致性；样例的独立评审只覆盖其合成行为。Feature、Behavior、Architecture、UI、产品回归、设备和云部署与本任务无关。旧教材功能及其独立验收状态沿用自身记录。
