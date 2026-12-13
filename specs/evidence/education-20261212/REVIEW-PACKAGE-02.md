# Education 第二次集中审阅包

Status: AWAITING_USER_APPROVAL。以下是已批功能在具体实现中发现的四个独立合同缺口，不改变原02/03批准历史。只有四项新增切片待批，其他修复、宿主接线继续。基线25412ff2605562e52ea65b0aff6e299669c12f8b加各自完整清单。

## 1. AI判错依据按次保存

批准对象：[AI-REFERENCE-SPEC-01 + ADR-AI-REFERENCE-01 + ER-AI-REFERENCE-01](EDU-00/ai-reference-01/AI-REFERENCE-SPEC-01.md)及§9的05/10接线。

只新增edu_attempt_details.ai_reference可空TEXT列，严格保存已核参考结果和简短解释，各1..500字、合≤4096B；原授权主动assisted错误首次保存同事务写入。原题答案、家长错因分离；NULL历史不补判。按原ai_reference只读角色和旧详情双字段回看，无新可见UI。10唯一后继0038及精确就绪/旧writer停写/拒绝有历史丢失的降级；0036/37不重写。真实云迁库未授权。

最终清单c71511c09a7af8f5f51f3142782ec01befbe0d5e1ea2c469cb4251ffd6bc76e4，4/4；R0仅修FEAT链接，原审稿acee675a留存。旧result_json21题即超64KiB且清理会改页，不能可靠复用；家长错因和卷面字段语义错误。

## 2. 已观察考点来源计数

批准对象：[EDU-00-C04-COUNT-SPEC-01 + ADR-EDU-00-C04-COUNT-01 + EDU-C04-COUNT-PORT-01](EDU-00/c04-count-01/EDU-00-C04-COUNT-SPEC-01.md)及04/10§9接线。

固定只读SQL表达式port经bootstrap注入；同户/孩子/知识/考点的有效正式发生去重，旧新来源同次不重复。保留原3+3SQL预算、0035旧SQL、ready缺装配报错，不写影子证据或改变学习/排期。无新表、公开API或UI。若双库计划不达标回报，不自行调预算或加索引。

清单caf3b008ac383be9c0e4159803d977bc9a1efee4fd15124d03aacd7091ba3bdd，3/3。

## 3. 同组取材跨请求重放

批准对象：[EDU-00-SPEC-04-R2 + EDU-CONTRACTS-04-R2 + ADR-EDU-00-04-R2](EDU-00/sample-review-04-r2/EDU-00-SPEC-04-R2.md)，继承其链接原04稿/合同/ADR及02/10§9接线。

新增唯一POST /lists/{list_id}/review-samples，命令sampleReviewList、≤20连续成员；只在新键抽样，丢响应同键精确复用，整份摘要防止损坏截短，不重抽不补位。复用原操作登记/分片，无新表列。独立默认关闭、editor/manager权限，原每日题单/学习/反馈/排期不变。此项仅交付受限后端能力，目前没有已批小程序触发入口，不冒称已接入每日题单；可见入口另有需要时再定Spec/DREV。

R2清单4f88cb910f32f635a944dcf67f2d794bc283aed542597d8f1396785fc8b59fc2，4/4；继承原2b47084d5a6868908e456f4355c87fbfd3aeddf82c63333fc3324a4dc343e64b，6/6。原题单表无list/member/request字段，不能借用。

## 4. 归档前普通学习的受限收尾

批准对象：[EXISTING-LEARNING-SPEC-01-R2](EDU-00/archive-learning-01-r2/EXISTING-LEARNING-SPEC-01-R2.md)，叠加原案 ADR-EXISTING-LEARNING-01、PORT-EXISTING-LEARNING-01及02/04/10具名接线。

02仅store_content/append_occurrence接受04同事务、单次、绑定真实内容/来源/目标/原提交的内部证明；10固定装配，默认仍拒归档新写。保留已批准的归档前普通草稿修改、确认与历史读取，不扩大新图、错题、补录、一般知识编辑或删除权限。首次照片冻结须在原键重放之后、取快照之前同孩子锁核active/非deleting；未冻结占位不能归档后首次入队，无法证明的旧批次不签发。追加发生还核record.submission_id精确等于原批。没有可核宿主活租约时stage_content分支关闭。无新HTTP/ER。

R2清单28dcd856338fa5dbdd15363c880c2241f1bfea60946d2eec5e2c23a7d3b06eaa，3/3；原b10889666c7c87740d97dd1fa181b7e9c0d6534fabf8a5f1f3535ad2d7e87a1d，2/2保留。独立R1发现的首次冻结漏洞已在设计R2覆盖，实际实现仍需核锁读、两种竞态及旧键回放。

## 核对与后续

[独立设计R1](REVIEW-EDU-INCREMENTAL-DESIGNS-R1.md)：取材原1MAJOR、计数0问题；[取材R2/AI参考R1](REVIEW-EDU-INCREMENTAL-DESIGNS-R2.md)：原设计缺口已覆盖，两项各0确认问题。[归档设计R2](REVIEW-EDU-ARCHIVED-LEARNING-DESIGN-R2.md)亦0确认问题，四项均可呈审。主会话实际读取四稿及所有清单，6+4+3+4+3项文件摘要符合；AI链接修正后再次核。设计核对不是产品TP、实施Review或发布通过。

若用户具名批准，owner先记录APPROVED并冻结原件、更新本人具体实施路径/TP，再实施真实Red/Green/双库/独立评审/事实正文。新增stage计划持久恢复及纯文本边界尚在发现，未混入本包。批准本包不授权真实儿童图片外发、实际模型消费、生产迁库、真实删除、部署、上传或发布。Spec仍按实际开发/交付留active，不把准备工作或局部通过计作DONE。请求这次确认来自AGENTS.md对具体API/数据/跨模块合同修订的显式批准要求，不重复索取已批02/03授权。
