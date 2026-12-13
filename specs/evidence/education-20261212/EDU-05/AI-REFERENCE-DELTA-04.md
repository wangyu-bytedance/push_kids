# EDU05-R1-04 最小存储修订建议

状态为 PROPOSED。此件只记录 05 的容量与设计输入。具名修订以 00 的 [AI-REFERENCE-SPEC-01 草案](../EDU-00/ai-reference-01/AI-REFERENCE-SPEC-01.md) 为准，未获实施、迁移或上线授权。原任务 [EDU-05-SPEC-02](../../../active/EDU-05-MULTI-SUBJECT-MISTAKES.md) TP-02、04、05、06，[独立评审 R1](../REVIEW-EDU-05-IMPLEMENTATION-R1.md) 第四项。

## 已核边界

[原批准行为](../../../active/FEAT-017-AI-MISTAKE-CHECK.md) 要求分开显示孩子原答、卷面答案及独立 AI 参考和核验依据。[合同 02](../EDU-00/reviewed-02/EDU-CONTRACTS-02.txt) 的 FieldValue 已有 ai_reference 和 verified_reference，照片 edu_fields 仅保存 01 已核题源与家长编辑，家长不可自报这个角色。edu_attempt_details.snapshot 严格绑定 Observation，不能新增未登记键。mistake_attempts.reason 对应旧版家长记录，reference_answer 为卷面原文，不可借用。

旧 mistake_inputs.result_json 为 Text，旧 entries 存每次核验的 expected 和 explanation。旧 sources.detach 对非空 entries 会重排照片、更新 retained_ids。旧 queries._decision_metadata 同时派生旧决定权限。新输入在同一字段中保存冻结页、像素摘要、授权范围与重试。把新核验依据放入旧 entries 存在容量、跨版保留和旧读写耦合问题。

已执行下列无资料的轻量计算，退出 0。仅 4 个既有键，没计入冻结数据、历史和额外收据。20、21、100 项分别为 62693、65827、313413 字节。21 项已经超出 MySQL TEXT 65535 字节，同批授权最多 100 节点。强行截断、只保存前 20 项或转人工不能满足核实后可回看的验收。

```python
import json
entry = dict(item_id='i'*36,attempt_id='a'*36,expected='答'*500,explanation='析'*500)
for n in [20,21,100]:
    print(n,len(json.dumps(dict(entries=[entry]*n),ensure_ascii=False,separators=(',',':')).encode()))
```

## 交 00 和 10 审议

- 若 00 实核现有载体不能无损承载，建议仅在原 edu_attempt_details 增一列可空 ai_reference TEXT，内容为仅含 expected、explanation 的严格 JSON 对象。各 1..500 字符，拒空白、控制字符、额外键及超限。表中现有 attempt_id、entry_id、event_id、S 和原 Observation 已提供绑定。参考独立于 corrected_at 与 review_state，在原事务生成后不可改写，不存请求、提示、原始响应、凭据或图像。
- 仅已授权 assisted 有效租约、完整逐题证据、盲解与复核独立一致、判错且正式收录时写入。旧记录及所有其他路径留 NULL，禁猜测回填。新行无有效依据不能自动保存为 AI 判错。先复核录入时可序列化为既有 FieldValue，保存后 role 列表须包含 ai_reference。按原作用域和精确有效作答读取，author 为 verified_reference，source_ids 为空，不伪造卷面来源。value.text 显示结果与依据，原双文本保留以便兼容读取，不能从展示串反解析。既有旧详情只读投影 expected、explanation，不附旧写权限。
- 先由 00 锁定结构、版本与校验，10 独占扩表、schema readiness、迁移及 0035/旧版兼容门禁，05 在具名批准后写原三表中的明细、正式收录与回看。08 现有角色可显示，不新增公开路由和 UI。按原 FK 及清理顺序回收，撤销后不能继续读取该作答，取消未决不损已存历史。回退只停新写，不清新数据。
- 验收应含有无卷面参考、两字段上限和嵌入换行、非法 provider 值、跨题跨户拒绝、订正及清除、取消与旧版历史回看、撤回、重放、同图去重、全档或整户隔离、双库迁移与旧读。先跑现有 `test_locator_chain_verified_reference_requires_complete_diagram[False]` 真实失败，另验 01 题源和家长记录始终不变。独立复评归主会话。
