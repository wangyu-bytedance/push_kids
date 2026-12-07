---
id: ISS-20261114-WORKSHEET-PROVIDER-SCOPE
type: issue
created: "2026-11-14"
updated: "2026-11-14"
status: resolved
source: ai-review
owner: agent_processing maintainer
severity: MAJOR
disposition: confirmed
observed_revision: "FEAT-014-SPEC-01 / independent round 1 SHA manifest"
source_evidence: "specs/evidence/review-worksheet-20261114/REVIEW-ROUND-1.md"
regression_case: "docs/quality/regressions/REG-20261114-DAILY-REVIEW-WORKSHEET.md"
closure_evidence: "specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md"
observation_evidence: "N/A: pre-release local repro; cloud flag disabled and no user records used"
prevention_control: "tests/unit/test_worksheet_contact_boundary.py"
closure_reason: "Locally resolved; cloud observation and content acceptance still pending"
---

# 题单拟题脱敏与学段边界

R1-01：使用合成姓名、中文相邻邮箱、分隔电话或全角字符时，早期发送给 Ark 的输入可能保留可识别文字。根因是原始匹配只处理连续字面量和部分 ASCII 不相邻场景。请求级测试证明实际入参发生泄露，不能用 prompt 语言代替入参清理。按 Spec01 在发送前归一化及遮盖，并验证公共题型查找不携带这些输入。

[第二轮](../../../specs/evidence/review-worksheet-20261114/REVIEW-ROUND-2.md)重新打开 R1-01：全角拉丁姓名及邮箱、正常座机并未被首修覆盖。新的四例在工具关闭的实际请求入口测试宽度、零宽字符、国际区号及有标签的本地座机。入参先转常用显示宽度、去不可见格式，再按规范化姓名和联系方式匹配；不做会把平方标记折成普通数字的全面兼容转换。

R1-06：幼儿园/初中被回退为小学未知，正式学段与搜索开关脱节。沿用正式年级 canonicalization；只有小学标准年级可搜索闭集词条，其他标准年级保留在无工具的拟题请求，未知按确认知识难度。合成边界、真实引用、开关/超时降级见[实施证据](../../../specs/evidence/EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。没有生产事故或全体内容通过率结论。
