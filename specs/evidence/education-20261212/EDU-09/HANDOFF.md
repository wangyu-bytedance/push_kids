---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-09
---

# EDU-09 独立错题复习延期回执

**给 EDU-10 与主会话：EDU-09 保持 DRAFT / DEFERRED，主范围 00–08、10 无需等待。** 本轮仅建档，无接线、迁移、设计、事实文档替换或后台等待请求。

- Evidence ID: EVD-20261212-EDU-09-DEFERRED-01
- spec_revision: [EDU-09-SPEC-01](../../../active/EDU-09-MISTAKE-REVIEW-POLICY.md) §3–6、§11–12、§17。保留在 active，未批准实施。
- subject_revision: 本地 `codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b` 加 [SHA256SUMS](SHA256SUMS) 中的工作树快照，含未跟踪的 Education 文档。仅写本目录。
- result: not_run（产品测试与验收）。开发 NOT_STARTED，云交付 NOT_DELIVERED。

## 延期依据与现有规则

[EDU-MP-PLAN-02](../../../EDUCATION-MINIPROGRAM-20261212.md) §2 Q1 记录用户选择“先保留当前规则，独立复习另列 Spec”。§6 和 §10 的 Q-REVIEW 仅影响 09。[EDU-SESSION-EXEC-01](../../../education/EDU-SESSION-EXECUTION-20261212.md) 明确批量启动不改变延期决定。EDU-MP-ARCH-01 的主范围批准未覆盖 09。[EDU-CONTRACTS-01](../../../education/EDU-CONTRACTS-01.md) 仍是草案，§5、§10 保留正常复习并推迟独立排期。Web 参考方案的五轮次数和日期均未定案。

核对 FEAT-001、017、014 与本地源码，相关规则一致。收录、整理或标记订正均不直接创建学习记录、复习或反馈。家长另行确认实际学习、日期和知识范围后，才沿用正常知识点复习。由 `mistakes/learning_link.py` 建立关联，`mistakes/review_queries.py` 经 `learning/mistake_queries.py` 和 `planning/effective_reviews.py` 查询同家庭、同孩子、本题存续作答关联的有效安排。有任一有效安排即为 `pending_review`，否则为 `recorded`。今天未入题单或已完成但仍有后续安排时，仍可显示待复习。仅知识点相同的其他题不会随之改变。

## 以后由产品负责人另行确认

1. 是否启动独立复习，谁能启动，何时起算，按题还是按次作答安排，重复收录如何处理。
2. 是否采用五轮，各轮间隔、时区和逾期规则。日期须由确定性政策计算，模型无排期权。
3. 完成、失败、跳过、取消、重开和订正的影响。同日到期的错题和知识点须分别完成，反馈和统计独立，明确每日预算、题单与提醒规则。
4. 历史错题是否迁入，撤销作答、删除、归档及回滚如何保护既有学习和反馈。明确作用域、关联、权限、幂等与并发冲突处理。本轮不补排。

用户另行启动后，由协调方补齐具体政策、数据与接口、验收和恢复方案，确认新 Spec 及架构修订。涉及可见界面时另定主题范围并批准 DREV。当前无 DREV，未修改政策、Schema、UI、测试、金标或批准状态。

## 核对与交接

- 2026-12-12，本地 Git 2.39.3。以下只读命令退出 0，核对到 Q1、Q-REVIEW、延期条目、三项 TP 与现有测试文件。初查时本目录尚不存在，具名 Spec 在 active 下，经文件检索定位。无产品测试首败或重试。

```bash
git branch --show-current && git rev-parse HEAD && git --version
rg -n 'Q-REVIEW|先保留当前规则|09 独立复习|独立错题排期 deferred|09-TP-|^[-] Status: DRAFT' specs/{EDUCATION-MINIPROGRAM-20261212,education/EDU-SESSION-EXECUTION-20261212,education/EDU-CONTRACTS-01,active/EDU-09-MISTAKE-REVIEW-POLICY}.md
rg -n '^def test_|^async def test_' tests/integration/test_mistake_review.py
shasum -a 256 specs/active/EDU-09-MISTAKE-REVIEW-POLICY.md specs/EDUCATION-MINIPROGRAM-20261212.md specs/education/{EDU-SESSION-EXECUTION-20261212,EDU-CONTRACTS-01,EDU-CORE-SKILL-TEST-PLAN-01}.md docs/domain/features/FEAT-{001,014,017}-*.md apps/api/src/push_kids/{mistakes/learning_link,mistakes/review_queries,learning/mistake_queries,planning/effective_reviews}.py tests/integration/test_mistake_review.py
shasum -a 256 specs/active/EDU-{05,08,10}-*.md
```

- 09-TP-01 / AC-01 为主范围实现后的保留行为回归。现有 `tests/integration/test_mistake_review.py` 已存在，本轮未执行。05 在 05-TP-06 验证纠正与正常排期，08 保持订正和复习分开显示，10 在联调及 [EDU-CORE-TEST-01](../../../education/EDU-CORE-SKILL-TEST-PLAN-01.md) B-08 核对越权写入及副作用。延期不豁免这些检查。
- 09-TP-02、03 / AC-02、03 仅待未来具体修订。Baseline、Red、Green、数据库、模型、真实材料、原生、独立评审及发布均 NOT_RUN。本轮只核对延期决定与静态依据，未访问真实资料，无法据此判断运行结果。
