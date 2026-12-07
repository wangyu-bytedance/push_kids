---
id: REG-20261130-KG-MATH
type: regression
created: "2026-11-30"
updated: "2026-11-30"
status: active
kind: behavior
owner: "学习分析与确认维护者"
issue: "docs/quality/issues/ISS-20261130-KG-MATH.md"
bad_revision: "staged-20261101-13 及首个本地候选 staged-20261130-14"
fixed_revision: "KG-MATH-01 / KG-MATH-02 staged-20261130-20 已随 045 零流量灰度交付"
test_path: "tests/unit/test_math_decomposition_pipeline.py"
command: ".venv/bin/python -m pytest tests/unit/test_staged_proposal_recovery.py tests/unit/test_stage_provider.py tests/unit/test_grouped_proposal_correction.py tests/unit/test_math_decomposition_pipeline.py tests/integration/test_math_decomposition_qualified_title.py tests/integration/test_math_decomposition_identity.py tests/integration/test_math_decomposition_material_edits.py tests/integration/test_review_materials.py -q"
red_evidence: "specs/evidence/EVD-20261130-KG-MATH-01.md"
green_evidence: "specs/evidence/EVD-20261130-KG-MATH-01.md"
reviewer_fixture: "N/A（行为回归）"
reviewer_evidence: "N/A（行为回归）"
quarantine_reason: N/A
quarantine_until: N/A
retirement_reason: N/A
---

# 分合技能的知识生成、确认和复习

1. 复核指出一个目标的问题时，局部纠正只返回被授权的修改。核对其他目标逐字段保留、所有来源最终再次复核、缺少学习依据不能计作成功。
2. 让分析处理单个 6、既有 6 后的 7、同批 6 和 7，以及带独立运算或位值技能的混合输入。经过真正的 Runner，必须完成最终知识名的历史查询。确认后检查知识、复习 ID 和所有已确认范围。
3. 经真实确认入口提交同日及跨日分合范围、两个只有标题的手填点、含旧资料 ID 的编辑草稿；保持范围和编辑，超容量或过期请求保留草稿。用隔离 MySQL 5.7 和旧快照并发确认。查看今日清单及备选考点。

测试使用合成文本和本地数据。固定模型语料、线上照片与家长内容评阅分别验收。[本次验证记录](../../../specs/evidence/EVD-20261130-KG-MATH-01.md)
