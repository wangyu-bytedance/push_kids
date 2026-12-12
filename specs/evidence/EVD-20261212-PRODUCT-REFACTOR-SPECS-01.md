# EVD — 产品重构六份Spec编写与文档检查

- Evidence revision: PRODUCT-REFACTOR-SPECS-EVD-01
- Date: 2026-12-12，Asia/Shanghai
- Task: [产品重构计划](../PRODUCT-REFACTOR-20261212.md)
- Scope: 六份DRAFT Spec、产品计划、PROPOSED架构ADR、specs/README.md与specs/STATUS.md的本轮增补。
- Authorization: 用户“按照你拆解的……编写对应的spec”，要求交互、识别过程、保存防重。仅方案编写；无实施/新设计批准。
- Initial Git HEAD: b5f8ef8e10a5a7b50e078b85720baf622d3a4010，main。

## 1. 保护范围与并行会话

启动时specs索引和MCP草案/EVD/ADR已有未提交工作；编写过程中另一会话持续修改MCP源码/配置/测试/当前事实。它们不是本任务修改，也不纳入本任务产品验证结论。本轮apply_patch只新增本计划文件与最小增补共享Spec索引，保留另一会话现有内容；未编辑其MCP Spec、ADR、EVD、源码或测试，未执行MCP调用/模型/生产命令。

不能用本次git整体diff声称全部增量由本任务产生。下方六份内容哈希绑定本次草案，其他会话的后续事实不追认为本任务验收。

## 2. 六份Spec快照

均在specs/active/，Status DRAFT，implementation approval PENDING。

| 文件 | 行数 | SHA-256 |
|---|---:|---|
| FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md | 284 | 1daa43bbd0081c5481008951677791cffd31f635ce2202b274d8a31d39eead24 |
| FEAT-001-AUTOMATIC-INTAKE-SAVE.md | 192 | 675997428cd1bf458aa8c30c9d4802eea73e85a700e0ac094bbdceed7ad2c0d0 |
| FEAT-017-MISTAKE-NOTEBOOK.md | 192 | ccc8075649afedb7a953788768f1edebf6f6377a197f941e22bedb304090d9be |
| FEAT-001-FEAT-014-FOCUSED-REVIEW.md | 142 | f806aa9b3f80ad92d8b3568e2811296bf4920a6f5329d79f994195ca4c03e9b7 |
| FEAT-001-TODAY-SCHEDULES.md | 150 | ce9aa4720fc12b9992c0cfbba9550d26fefd22521bb883a073bf7f296a3271ae |
| FEAT-001-NAVIGATION-SIMPLIFICATION.md | 139 | c9303fd75ce6cd6d04c7bcb8556b4ee0313c57150fc447383e6a7d96312dc405 |

## 3. 实际检查

首轮内存Python文档检查：6份Spec metadata/交互/stateDiagram/sequenceDiagram/flowchart/验收/取舍/回退/未执行标识、fence配对、无TODO、无尾空白，以及六Spec/计划/ADR/两个索引的473个本地Markdown链接，exit0 / PASS。当时本EVD路径尚未创建，唯一允许待创建项为本EVD；最终必须消除该例外。

实际执行git diff --check -- specs/README.md specs/STATUS.md，exit0 / PASS。未跟踪新文档不在git diff --check覆盖内，已由上项Python逐行检查；不把git diff只覆盖tracked误当全范围通过。

一次最终全索引重放exit1：另一会话同时将specs/README.md新增链接evidence/EVD-20261212-MCP-IMPLEMENTATION-01.md，当时文件尚未创建。该失败不属于本任务Spec链接，不修改/等待其任务以制造全局绿；原失败保留，不将其称PASS。

最终按任务范围重放命令如下（在repo root运行）：六份Spec/计划/ADR/本EVD检查完整文件，共享索引只检查本任务新增行，避免把另一会话瞬时未完成的链接混为本任务结论；不允许本范围缺失链接。

~~~bash
python3 - <<'PY'
from pathlib import Path
import re
names = [
    'FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md',
    'FEAT-001-AUTOMATIC-INTAKE-SAVE.md',
    'FEAT-017-MISTAKE-NOTEBOOK.md',
    'FEAT-001-FEAT-014-FOCUSED-REVIEW.md',
    'FEAT-001-TODAY-SCHEDULES.md',
    'FEAT-001-NAVIGATION-SIMPLIFICATION.md',
]
specs = [Path('specs/active') / n for n in names]
paths = specs + [
    Path('specs/PRODUCT-REFACTOR-20261212.md'),
    Path('docs/architecture/decisions/ADR-20261212-LEARNING-IDENTITY-AND-INTAKE.md'),
    Path('specs/README.md'), Path('specs/STATUS.md'),
    Path('specs/evidence/EVD-20261212-PRODUCT-REFACTOR-SPECS-01.md'),
]
links = 0
for p in paths:
    s = p.read_text()
    if p == Path('specs/README.md'):
        s = '\n'.join(x for x in s.splitlines() if 'PRODUCT-REFACTOR-' in x)
    if p == Path('specs/STATUS.md'):
        s = '\n'.join(x for x in s.splitlines()
                      if 'PRODUCT-REFACTOR-' in x or '| active DRAFT' in x
                      or '本轮六份草案加入' in x
                      or any(n.removesuffix('.md') in x for n in names))
    assert all(x == x.rstrip() for x in s.splitlines()), p
    if p in specs:
        for marker in ('- Status: DRAFT', 'Spec revision:', 'PENDING', '交互',
                       'stateDiagram-v2', 'sequenceDiagram', 'flowchart',
                       'NOT_RUN', '取舍', '验收', '回退'):
            assert marker in s, (p, marker)
        assert s.count('~~~') % 2 == 0 and '[TODO]' not in s, p
    for m in re.finditer(r'(?<!!)\[[^\]]+\]\(([^)]+)\)', s):
        target = m.group(1).split('#', 1)[0]
        if not target or re.match(r'[a-z]+://', target):
            continue
        assert (p.parent / target).resolve().exists(), (p, target)
        links += 1
print('DOC_CHECK_PASS', 'files=', len(paths), 'specs=', len(specs), 'links=', links)
PY
~~~

最终任务范围重放：exit0 / PASS，输出 DOC_CHECK_PASS files=11 specs=6 links=67。范围与上方命令一致，不代表另一会话全量索引/运行时检查通过。

## 4. 语义核对与局限

- 六Spec分别覆盖识别/自动保存/错题/复习/日程/导航，前置和后续入口一致。
- 首份详细列出12步识别、四类特殊对象、结构化私有补充防重、六层防重、非空唯一约束、锁/事务/receipt、真实跨日发生、旧数据惰性关联及考点旧ID兼容。
- 交互包含入口/步骤/状态/失败/只读/上下文切换；原生DREV与设计导出/哈希manifest未生成，不伪造批准。
- 文档保持“当前需家长确认”为现行事实，“自动入库”等为待批准目标；新错题不冒充已学，报表口径保持。知识概念定义和孩子已学进度分离。
- 新架构明确现有learning→agent_processing依赖，Worker完成通过bootstrap注入sink；不以直接反向import制造环。
- 此项为主会话定向文档自查，不是R2/R3实现独立评审，不证明Schema/事务/模型语义或UI可用。实际实施后仍需固定快照独立review。
- 检查只验证Markdown目标文件存在，不证明锚点、Mermaid渲染、事实内容或视觉质量。Mermaid仅文本结构核对，渲染NOT_RUN。

## 5. 未运行、现状同步和生命周期

产品unit/integration/contract、mypy/ruff、架构代码扫描、设计validator、小程序validator、SQLite/MySQL迁移与并发、真实MCP/模型/多模态内容、设计导出/六主题原生/真机、云端部署/上传全部NOT_RUN：本轮没有获批产品实现或设计资产变化，且不验证另一会话运行时增量。

本轮同步Spec计划、索引及拟架构提案；Feature/Behavior/Architecture/UI/deploy当前事实未被改成新产品目标。上述事实层实施后的责任逐Spec写明。六份保持DRAFT/active，缺少具体产品/架构/DREV批准及真实实现/交付，不能标DONE或移completed；不产生新发布阶段结论。
