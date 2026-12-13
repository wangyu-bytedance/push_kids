---
id: "ISS-20261212-EDUCATION-RESOLUTION-EVIDENCE"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-02 / EDU-03 / EDU-04 / EDU-06 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2 + EDU-03 review-local-01 snapshot"
source_evidence: "specs/evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R1.md"
regression_case: "PENDING: EDU03-R1-01..04; existing textbook grammar regression"
closure_evidence: "PENDING"
observation_evidence: "N/A: 本地未交付实现，隔离合成数据复现，无生产访问"
prevention_control: "PENDING: 教材明示冲突、任务语义对应、考点集合等价、版本兼容回归"
closure_reason: "PENDING"
---

# Education 教材与知识定义证据对应缺口

## Impact and reproduction

FEAT-001/016/017，新教材解析和首次知识定义本地路径。独立 R3 [R1](../../../specs/evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R1.md) 确认 3 MAJOR、1 MINOR：同题明示教材错版仍有进度资格；复数语法任务可确认为水果词义；考点仅逆序会失效；合法 v2 定义使旧候选读取误报存储故障。具体位置、合成输入、SQLite 实际结果及固定快照见报告。

## Root cause and escaped controls

新解析仅验证表面目标/引文，没有复用原教材语法和范围守卫；比较使用列表相等而非登记语义；共表版本共存缺少明确分流。原正例、错目录范围、同序考点与结构校验未覆盖这些真实边界。均为新增路径实现缺陷，不归因 UI05，不据此声称已发生线上错误。

## Fix and verification

按既有批准行为修复，无需新增政策。03 负责教材范围及首次定义再次校验；02 提供稳定内容/任务对应及考点等价规则；04 消费同规则；06 联验禁止错误进度；10 做兼容接线和事实闭环。应保留语法真任务/真正词义、无教材标注、同源逆序、错源/缺边、旧 v1/v2 与真实存储故障正反例。

主会话已交对应 owner；独立 R2 已完成，处置见下节，最终修复与 R3 尚待固定快照复核。新增分页须与修复共同固定新完整快照，旧 37/263/268 通过不证明本问题已解决。相关 REG、实际 Red/Green、新版本和事实正文由 owner 接续登记。

## R2 处置

[独立 R2](../../../specs/evidence/education-20261212/REVIEW-EDU-03-IMPLEMENTATION-R2.md) 仍 REQUEST_CHANGES。原 R1-03 考点集合等价、R1-04 旧 v2 识别已局部 fixed；R1-01 直接题干冲突修好但父题共享来源仍绕过，重新打开；R1-02 复数例修好但朗读、冠词、单数与否定义项仍漏。新增 R2-01 同类型目标与实际字/诗/句式/数学内容不符仍能注册，R2-02 目录适配器误拒合法比较式，与 00 I01 和 06 R1-04 共同追踪，不重复视作独立根因。

02 后续模板在独立探针已拒部分误配，属于新依赖证据，未将旧冻结快照改成 PASS。主会话交 03/01 父边证据、02 任务与内容守卫、04 正式提交复核及 10 分片宿主接线；下一轮必须绑定完整同版新快照，包含多片贯通增量。默认 R3 为第三轮，若仍不能收敛按 REVIEW 和开发协议复核共同前提后再明确额外范围与预算，不自动开始第四轮。Issue 保持 open。

## EDU-02 同根补充

[02 独立 R1](../../../specs/evidence/education-20261212/REVIEW-EDU-02-IMPLEMENTATION-R1.md) 的 EDU02-R1-01/02 与上述任务/目标错配共同追踪；R1-03 补充同标题、作者、版本的两份全文有异文，却仅凭规范身份聚为一组。02负责教学动作与对象/条件、同键全文/节选兼容的统一校验，03解析/首次定义和04正式确认消费同版规则。不能把正文加入身份哈希掩盖冲突，不能用全拒绝替代正确准入。02新 IMPLEMENTATION-04 自验属修复候选，未独立复评，不在本issue追认通过。

## Closure criteria

仅在四 finding 有实证 fixed/false_positive/intentional/deferred 处置、回归和同版独立复评后评估关闭。未云交付保持 active 和实际质量状态，未来发布另按门禁验证。
