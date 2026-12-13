# 03 合同 · I01 限定恢复

2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。[独立三轮结论](../REVIEW-EDU-00-IMPLEMENTATION-R3.md)仍为 REQUEST_CHANGES，I01 MAJOR。主会话本次明确给出元素须完整终止的新前提、仅同一内部分类与新增空白对照的边界、≤120 组×4 入口及只一次额外独立核对。未启动自动第四轮，[决策与反证](I01-RECOVERY-DESIGN.md)先于恢复修改记录。ISS 保持 open。

[旧 63 项](implementation-03-r3.sha256) SHA-256 `15294c7c40122cf3e40c5ed629cf0aab71ff9262fcbe5537de3915205bb08155` 修前核验 exit 0。三个改前原件在 reviewed-implementation-r3，等摘要[保全索引](preserved-r3.sha256) SHA-256 `9ac221fce9e50f55dfee9d575de2b4a82870630a1dea9ae1875d799651f587db`，`shasum -a 256 -c` exit 0，63/63。无冻结形状或其他域修改。

- `.venv/bin/python -B -m pytest tests/contract/test_education_contracts.py -q --tb=line --noconftest -p no:cacheprovider -k comparisons` 真实 Red 为 9 failed / 92 passed / 137 deselected，exit 1，修前生产 acc2b934，测试 SHA-256 `22decb2b5d6a62b04f3db97816a4ce68e3da95ef1bb9cf91263fa633ee6d2972`。三条独立反例均失败，另含英文命名量、括号、全大写几何量和赋值。新增一个大写标签保护反例后同命令 102 passed / 137 deselected，exit 0。最终共 102 个唯一组，原 72 个保留。
- 当前扫描记录赋值状态，待完整结束符才判定。带引号属性作为完整词法单元，赋值、自闭合和闭合标记优先。完整无赋值形状在操作数之间，才按单符号、两侧大写几何标签或有连接词的双比较子句判定。多字母命名量及连接词无词表。与任意 HTML 片段无法无歧义区分，只有纯文本渲染可用。多重布尔属性在两个表达式之间可能与无赋值连接式重合，不能把本函数用作 HTML 净化器。
- 前两入口为原始 DraftChange 与 02 内容重组/写读。03/06 补测限定原有矩阵中的三个紧凑形式与三个有空格对照，首次 Python stdin 缺模块路径 exit 1，未执行断言。仅补 PYTHONPATH 后以下命令 exit 0，6/6 经 unsafe_public_text、公开目录及 06 验证保持原文。[13 项版本](consumers-i01-recovery.sha256)运行前后相同，SHA-256 `7316020df14f147a6eadaf6abf8b586f5d5410fd63c816c72a27283814419ee1`。两文件 Ruff 检查与格式 exit 0。
- 按限载未跑重套、mypy、架构、外呼、真实资料、MySQL、原生、上传或部署。未提交、未派代理。已核 03 活动状态、Feature、Behavior、Architecture、UI 和发布事实无此次边界新增冲突。03 APPROVED / active，未云交付。独立增量合同稿不计入本次复核。

```bash
set -e
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from tests.contract.test_education_curriculum_resolution import test_math_public_text_is_preserved_through_progress as check
from push_kids.agent_processing.curriculum_kebiao import unsafe_public_text
for text in ['AB<CD and EF>GH','AB < CD and EF > GH','1<x and x=2','1 < x and x = 2','a<b and c=2','a < b and c = 2']:
    assert not unsafe_public_text(text)
    check(text)
print('03 and directory to 06: 6 matched')
PY
shasum -a 256 -c specs/evidence/education-20261212/EDU-00/consumers-i01-recovery.sha256 >/dev/null
.venv/bin/ruff check apps/api/src/push_kids/knowledge/content_contracts.py tests/contract/test_education_contracts.py
.venv/bin/ruff format --check apps/api/src/push_kids/knowledge/content_contracts.py tests/contract/test_education_contracts.py
```
