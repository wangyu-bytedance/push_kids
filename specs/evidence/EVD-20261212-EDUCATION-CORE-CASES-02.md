---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: current
owner: Education需求与核心测试Spec协调session
---

# 两个核心Skill真实材料：测试Spec增补证据

- Evidence ID: EVD-20261212-EDUCATION-CORE-CASES-02
- Requirement: 用户补充4张照片、语文PDF和历史session，要求严格测试知识点识别/错题录入并整合为Spec测试case。
- spec_revision: EDU-MP-PLAN-02；EDU-01..08/10-SPEC-02；EDU-CORE-TEST-01 / EDU-CORE-CASESET-01。00/09、架构与公共合同仍01，实施批准状态未变。
- subject_revision: [本文档SHA清单](../references/education-20261212/CORE-DOCUMENT-MANIFEST-02.json)；[测试资产摘要](../references/education-20261212/CORE-CASE-ASSETS.json)。
- Scope: 仅文档规划、受控本机源文件清点/摘要、PDF截图与视觉盘点；未创建评测器或实施产品。
- Check result: 以[实际检查报告](../references/education-20261212/CORE-DOC-CHECKS-02.json)为准；文档检查不证明模型效果。

## 已执行

| 项目 | 方法与真实结果 |
|---|---|
| 本次照片 | 4个用户指定JPG实际可读，逐文件SHA/字节/尺寸已登记；完整附件已目视，模糊局部尚未做独立逐题金标 |
| PDF | `pdfinfo`：4页、A4、无加密；`pdftoppm -r 150 -png`生成4张1240×1755 PNG；每页全图目视检查，跨页题与重复页脚加入P-01..04 |
| 历史session | 通过read_thread读取指定对话，找到其保存目录；实际读取58张JPG，数学16/语文27/英语知识12/词句3；5张联系表盘点完成，尚未逐题原尺寸独立审定 |
| 重复 | 66图文件SHA各不同；历史临时2附件与本次数学图字节SHA不同，解码RGB像素完全相同，登记别名不增样本数；尚未完成所有文档族/近重复人工划分 |
| 用例 | K-01..10、P-01..04、M-01..06、H-01..04、B-01..08共32个具名case组，覆盖真实图与组合/反例；不是32份独立合成材料，10另需至少32份合成/对抗材料 |
| Spec映射 | 01..08/10逐份升SPEC-02并新增专用TP；10保留原合成要求，新增真实全量效果TP；总方案、两个索引、来源README同步 |
| 文档检查 | 本地链接存在、围栏闭合、revision/TP及caseID覆盖、JSON/哈希/尺寸与像素重复核对、入库无儿童图、变更文档空白；逐命令退出状态/计数见实际检查报告 |

文件只做本地读取/截图，没有向外部模型/MCP传送测试图片。历史工具回复/AI汇总只用来寻找原件和候选位置，未当作金标。卷头姓名、班级、学号、得分不进新文档；截图/联系表与完整本机路径映射在仓库外，映射权限为0600。

## 失败与修正记录

- 曾根据文件大小相同假设历史临时附件字节与本次附件一致，实际SHA断言失败（exit 1）。随后分别核对SHA与解码RGB：两个附件均`same_file_hash=false / same_decoded_pixels=true`。因此登记为像素重复，既不写成字节相同，也不计独立错证；该差异本身进入B-03。
- 大段批量读取Spec输出达到工具上限，JSON不能解析；改为提取每份revision和最后一条TP后用apply_patch定向更新，未依赖被截断内容做整文件覆盖。
- 文档检查如有首败/复验，报告保留尝试文件，不覆盖为“首次通过”。

## 未执行与限制

- 完整人工金标、文档族/近重复划分、开发/盲测划分与独立内容复核：PENDING。本文锚点是待核验预期，不能据此断言整卷错题数或完整知识点数。
- 当前/候选两Skill各三次实际模型/MCP评测、准确性/拒识/稳定性/耗时/成本：NOT_RUN。数值门槛是DRAFT待批准，无效果PASS结论。
- Python/JS产品测试、ruff/mypy、产品架构/设计检查、DB集成/迁移、原生节点/截图、真机/a11y、独立实现Review、部署/上传：NOT_RUN，本次未改产品/测试/设计代码。
- Red/Baseline/Green：N/A于本次文档；不能用文件清点/渲染代替行为Green。
- 主会话直接完成，未派子代理；其他session并行实施的代码/文档保留，不能从整工作区diff声称所有产品文件未变；仅说明本任务没有写这些文件。模型/档位以客户端为准，token及委派收益NOT_MEASURED。

## 文档冲突与生命周期

- 已核对总方案、各受影响Spec和索引的revision、32合成与66真实的区别、原答/订正、原始风格两档与当前父母确认规则；把旧“仅合成、待提出质量门槛”改为真实+合成及已提出但待批准门槛，没有把新效果写入当前事实。
- Feature、Behavior Catalog、Architecture、UI current-state和发布文档无本任务新增实施事实需要合并；不覆盖并行UI任务的当前正文。具体后续实现仍须重核它们最终版本。
- [旧SPECS-01证据](EVD-20261212-EDUCATION-SPECS-01.md)及其SHA/检查文件保持历史绑定，不能验证本次02修订。新的文档清单不包含旧清单，旧哈希因后续修订不再代表当前文件是预期行为。
- 11份实施Spec全部DRAFT并留`specs/active/`；核心测试附件DRAFT留`specs/education/`。无本轮生产实现/云交付，未改DONE、未发布；阈值及具名Spec/DREV的批准仍待后续。
