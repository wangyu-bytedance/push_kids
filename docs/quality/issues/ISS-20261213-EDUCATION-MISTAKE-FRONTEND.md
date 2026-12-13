---
id: "ISS-20261213-EDUCATION-MISTAKE-FRONTEND"
type: issue
created: "2026-12-13"
updated: "2026-12-13"
status: open
source: ai-review
owner: EDU-08 / EDU-05 / EDU-00 / EDU-10
severity: BLOCKER
disposition: unresolved
observed_revision: "25412ff2 + EDU-08 HOST-04"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R1.md"
regression_case: "docs/quality/regressions/REG-20261212-EDUCATION-CORE-BOUNDARIES.md (draft)"
closure_evidence: "PENDING"
observation_evidence: "独立Node内存控制器及批准设计/实际投影交叉核证"
prevention_control: "PENDING: 最终上下文恢复、attempt快照、上海日、真实分组、两宿主依据"
closure_reason: "PENDING"
---

# Education 错题前端状态和证据

[独立R1](../../../specs/evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R1.md)确认 EDU08-R1-01..05：档案自动回落到乙后列表失败仍显示甲题及游标；历史/新增人工作答使渲染与命令attempt错配；上海日与设备日混用；扁平即时筛选偏离批准分组/应用交互；两个edu宿主隐藏已有收录依据与答案/过程结论。1BLOCKER、4MAJOR；未声称跨户写入或后端接受错误动作。

HOST04原10/10及91/91证据已08保全。08原范围修复继续；日期group_count和知识组目录缺具体API语义，00/05须另具名冻结有界读取，不用页内数伪造全组或无界扫题卡。不以新DREV文字掩盖旧实现偏差。05AI-reference载体另待批，不与已有依据显示遗漏混为同根。

稳定版本真Red/Green、所有上下文/attempt边界与实际投影、两宿主和旧兼容复评后才评价关闭。原生双视口/主题分阶段、真实图片和HTTP、全包预算及云交付独立记录。当前30项Node通过不等于上述边界通过；Spec APPROVED/active，未交付。

[独立R2](../../../specs/evidence/education-20261212/REVIEW-EDU-08-IMPLEMENTATION-R2.md)对FIX05的11/11同版复验：原档案BLOCKER、作答快照、上海日、依据显示均fixed；分组仍partial。67项Node通过之外新增真实控制器反例：EDU08-R2-01 MAJOR历史精确读失败后重试误走分页并重复记录；EDU08-R2-02 MINOR第二页筛选返回后名称丢失但ID继续筛选；EDU08-R2-03 MAJOR混合题的最新手填作答legacy被误当整题可旧编辑/删除，实际旧请求会被后端题级守卫拒绝，非越权成功证据。08修前两项，05/00先核可靠题级权限事实；若现DTO缺失须具体批准投影，不放宽后端或无界扫历史。整体REQUEST_CHANGES、3MAJOR1MINOR，旧severity保留历史最高BLOCKER不表示原阻断仍未修。待实际新依赖与最后限定R3，不能用作者FIX05说明关闭ISS。
