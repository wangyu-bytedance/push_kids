---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: current
owner: Education需求与Spec协调session
---

# Education 需求拆分与文档校验

- Evidence ID: EVD-20261212-EDUCATION-SPECS-01
- Requirement: [总方案](../EDUCATION-MINIPROGRAM-20261212.md)，EDU-00..10-SPEC-01；本轮只验证方案文档与参考来源。
- spec_revision: EDU-MP-PLAN-01 / EDU-MP-ARCH-01 / EDU-CONTRACTS-01 / EDU-00..10-SPEC-01
- subject_revision: [最终任务文档SHA清单](../references/education-20261212/TASK-DOCUMENT-MANIFEST.json)；源码发现基线HEAD为25412ff2605562e52ea65b0aff6e299669c12f8b，后续并行变更不当作本轮实施。
- result: passed（仅文档结构、引用、来源字节/哈希及任务范围检查；不证明实现或质量通过）

## 已执行检查

| 检查 | 方法 | 实际结果 |
|---|---|---|
| 参考包一致性 | Python hashlib + zipfile，对全部SOURCE-MANIFEST条目比对ZIP内容和展开文件 | 43/43 ZIP条目一致，24/24复制文本SHA一致，ZIP SHA一致 |
| 新方案/Spec引用与结构 | Python pathlib + re，检查14份手写文档的本地Markdown目标存在、代码围栏闭合、无未填占位符及旧错误页面路径，11份Spec的状态/图/边界/TP等关键段存在 | 14份，155个本地引用，11份DRAFT，0错误 |
| 所有任务文档空白 | Python检查手写文档尾部空白，git diff --no-index --check /dev/null对每份新增手写Markdown检查 | 收尾执行结果见FINAL-CHECKS.json，包含untracked新增文件；不对原样上游文本做格式化 |
| 两份共享索引 | git diff --check -- specs/README.md specs/STATUS.md | exit 0；仅增量插入Education入口，保留并行UI任务状态 |
| 语义核对 | 人工核对需求REQ-01..08→Spec映射、依赖无环、文件唯一owner、Q1/Q2决定、产品/参考包差异、R2/R3与设计门禁、当前事实/提案分离 | 需求均有owner；09延期且非前置；公开目录port归knowledge以免新增包级环；00具体API/字段ER/质量预算与DREV仍待细化批准 |

最终收尾检查再次对加入本EVD后的本地链接、全部任务文档哈希及引用执行验证，结果存FINAL-CHECKS.json。初次14/155计数保留为初次结果，最终计数以该文件为准。

新增文件的no-index空白首检失败：15份手写文档有多余EOF空行，且检查器把本EVD对占位符规则的文字描述当作未填占位。首败保留FINAL-CHECKS-ATTEMPT-01.json；去掉EOF空行并改写描述后复验，未改产品行为或放宽检查。

第二次校验没有空白诊断，但校验器误把git diff --no-index的正常“存在新增差异”exit 1视为错误，保留FINAL-CHECKS-ATTEMPT-02.json。单独复核命令确为exit 1且无诊断；最终按该命令的语义记录0/1及空诊断为检查完成，exit>1或任何空白诊断为失败，不将exit 1写成exit 0。

## 检查脚本方法（实际使用Python heredoc，无新增产品测试代码）

- 逐条读取SOURCE-MANIFEST.json，对imported=true文件用hashlib.sha256读取字节，验证24个原样文本；计算ZIP摘要并解包逐条比较43个文件摘要。
- 对总方案、公共合同、参考README、11个Spec及本EVD，用正则提取Markdown相对链接，解析相对文档父目录后检查文件存在；跳过URL与锚点本身，**不声称校验了锚点语义或渲染了Mermaid**。
- 检查每份手写Markdown代码围栏计数为偶数、无行尾空白；逐新增文件调用git diff --no-index --check /dev/null FILE保留exit code。
- 每份Spec须有DRAFT、具名revision、sequenceDiagram/stateDiagram-v2/flowchart、预期文件变更、Required Test Points、非目标、架构取舍与生命周期；该结构检查不替代设计审查。
- 记录最终任务文档每个文件的SHA-256及字节，已有README/STATUS只记录观察时版本；并行会话后续修改这些索引会使其对应哈希过期，不据此判断对方错误。

## 未执行与范围

- 产品代码修改：本协调session无。工作区同时有另一会话实施UI-INTERACTION-SPEC-04，未回退/修改其产品、测试或设计文件。
- Python/JS产品测试、ruff/mypy、产品架构检查、设计政策检查：NOT_RUN。本轮仅形成DRAFT，不用正在变化的其他会话实现充当本轮验证。
- 新Schema/模型/实际MCP/数据库迁移/真实模型识别/原生与真机/可访问性/质量阈值/Review与发布：NOT_RUN，产品尚未实现。
- 独立实现Review：N/A于本轮文档规划；R2/R3实施后独立审查仍是必需门禁。
- Red/Baseline/Green：N/A，未改产品行为；不能把本轮文档校验当新功能Green。
- 子代理：未派发；多个session的实现任务留给用户后续安排。模型token明细/并行收益：NOT_MEASURED。

## 文档冲突与生命周期

- 当前Feature、Behavior Catalog、Architecture、UI和发布正文继续描述真实已实现状态；本轮只改Spec索引和新增提案，没有将未来设计写成已落地事实。
- 来源版本、最初代码/文档哈希、后续并行UI任务变化均区分记录，不覆盖原批准或历史EVD。
- 11份Spec全部DRAFT，留specs/active/；09用户延期。未获得各实施Spec/Architecture/DREV批准；无云交付，不改为DONE。
