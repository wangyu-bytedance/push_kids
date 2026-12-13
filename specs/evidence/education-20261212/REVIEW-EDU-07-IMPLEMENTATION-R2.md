# EDU-07 HOST-04 独立复评 R2/3

2026-12-13，REQUEST_CHANGES。独立只读评审 education_07_implementation_review，主会话整理。依据 REVIEW-20261028-01、EDU-07-SPEC-02、SHARED-UI-01、学习 DREV、合同 02/03 与 FEC。基线 25412ff2605562e52ea65b0aff6e299669c12f8b，[HOST-04](EDU-07/host-04/EVD.md) a878eb3a，final 756c4936、inputs 446821a8、app e6664089 首尾 18/18、28/28、234/234。HOST-03 旧包 02331848 在内存重验 18/18、25/25、234/234。

[首轮](REVIEW-EDU-07-IMPLEMENTATION-R1.md) 01 隐藏时清理预览、05 考点独立分页、08 上海日展示的原反例已修复。剩余五项 MAJOR，均部分修正。以下行为在实际页面控制器配合合成响应下核实，行号相对 pages/submission/intake.education.js。

| 稳定 ID | 复现及修正要求 |
| --- | --- |
| EDU07-R1-02 | 372–375、407–409、548–567、619–631 及模板 14–15。A 修改遇 409 后打开 B 仍显示 A 旧修改。A 后续成功存为版本 2 仍显示旧文及冲突提示。按原批次、聚合和版本限制对照，成功或明确放弃即清除。补跨页、目标、理由、降权。 |
| EDU07-R1-03 | 442–481、522–528、562–566、643–651。123 项超时后 GET 100 已存余 23，无选择凭据。原键 POST 遇过期也合法无凭据，反复重试与隐藏恢复仍无法重选。另有取消余量超时后隐藏丢失原取消键。区分 GET 待核和 POST 已核失效，保留历史，重新取差集并主动选择。取消未知时保留原键，禁止直接续写。 |
| EDU07-R1-04 | 173–195、378–387、442–458、472–476。先返回 20 项，重放 100 项将首项 c001/o0 换为 other/changed，仍显示成功。普通续存保留发生 ID 但更换提交、记录、知识 ID 也显示成功。核同操作已见前缀、顺序、正式引用及摘要，测缩短、换序和合法新选择。未证明后端真实生成错行。 |
| EDU07-R1-06 | 246–259、291–294 已拒错版图片。material_analysis/queries.py 123–149 历史读限错题，普通已存来源尚缺历史窄读。保留不可用保护，待核异版、取消余量、重号、撤权与跨户。 |
| EDU07-R1-07 | records/intake.js 28–68 和 records/index.wxml 97 支持查看者入口。bootstrap/education.py 108–184 仅返回汇总 writable，321–325、612–616 据此显示写动作。只开错题与归档已有草稿均缺准确事实。服务端仍拒越权，后续须消费真实分动作权限。 |

## 范围与验证

七份变更均必要。records/index.json 清理未实例化注册，index.wxml 和 intake.js 补查看入口，submission/confirm.js 处理生命周期，intake.education.js 及模板处理恢复、回执和考点，education-learning.test.js 覆盖回归。其余 11 项未变，无新增持久化旁路。Node v22.22.0 执行 `TZ=UTC node --test --test-concurrency=1 tests/frontend/education-learning.test.js`，73 passed，无跳过。额外 VM 反例独立于此结果。234 文件 1,539,174 字节，超 39,174。其他时区仅核执行方证据。六主题、原生两档、真机、无障碍、实际识别、数据库和发布未在独立评审执行。保留 [ISS](../../../docs/quality/issues/ISS-20261213-EDUCATION-LEARNING-HOST.md) 与 active。置信度高，收益 NOT_MEASURED。
