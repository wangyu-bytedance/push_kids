# ARCH-20261207-CLEAN-REBUILD-02 — 删除旧学习存量并初始化分批首检目录

- Status: ACCEPTED。2026-12-07产品负责人在本聊天明确“执行02，删除旧存量，只保留126项，按新复习计划重建”，批准本修订；已生产verified并解冻，见[执行证据](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)。
- Date: 2026-12-07
- Spec: [SPEC-20261207-CLEAN-REBUILD-02](../../../specs/completed/OPS-20261207-CLEAN-REBUILD-LEARNING-CATALOG.md)，DONE/生产verified。
- Scope: 单一家庭/旺仔的学习业务，126项固定已确认内容；R3。

## 决策与理由

推荐data_management拥有跨域维护用例，各领域清理及创建由各自owner承担，CLI不直接跨域改表。先冻结限定档案的写入/迟到任务；按Family→Child→旧Jobs→全部旧Submissions→媒体行持锁，精确清理旧学习媒体，再在同一业务事务清理学习/规划/题单/旧缓存及恢复前像并建立3份新目录确认记录、126个知识与Occurrence和初始Review。逐项核验后提交pending_verify且保持冻结，官方对象存储及独立连接复验通过后，第三事务标verified并解冻。旧知识身份和进度全部丢弃。

02增加本次固定目录的纯首检释放政策，owner为planning，路径`planning/catalog_release.py`，扩展点closed。现有30分钟预算下，以7周42个普通日各释放3项、每第7天集中回顾的蓝图生成初始建议日；仅持久化确定性输出，不改变重建登记的真实occurred_at。普通学习初始化、curve_heat_v1和daily-plan-fair-v2保持现有合同。蓝图为建议释放顺序，实际入选受反馈、预算和材料约束，不能宣称7周完成全部轮次。具体每科配额、顺延及材料规则见Spec2.1。

复用现有purge、media store、学习确认与确定性规划合同；不调用会删除孩子及活动/相册的全档案worker，不循环调用自行commit的单知识删除入口。域不得反向依赖data_management，维护扩展点closed；不引入通用SQL执行器或公开重置API。具体调用图、顺序、状态机、失败及验证见Spec。

## 替代方案与代价

只过滤报表不删除存量；删孩子扩大作用域；单项循环有部分提交且遗留媒体。推荐方案需补齐少量域级清理/重建合同和真实MySQL、故障测试，但有一致的作用域与可验证终态。

媒体与数据库不是原子事务：媒体删除后SQL失败时仍保持失败冻结，不能声称自动恢复了照片。沿用用户已备份且不再备份的指令，实际云对象备份与隔离恢复未核验；不得承诺恢复成功。仅保留有界、无旧孩子正文的操作摘要，业务库不留完整旧历史回退前像。

操作摘要复用现有HistoricalReviewBatch，内容限定kind/digest/新IDs/阶段和时间，无旧学习内容，无schema扩展。pending_verify重试只复验、不重新purge；verified重复执行不重置家长新进度。冻结触发目标queue/early-slot派生变动，但权威事实和其他作用域投影必须保持；最终投影独立核验。长期终态孤立票据按Spec限定的时间/归属/无在途/两次稳定官方HEAD证据判定abandoned，不把expiry视为COS权限撤销，不改state绕过校验。

048后台兼容合同：knowledge owner先hold新材料的available_at，verified/解冻同事务activate；agent_processing coverage job owner对旧范围稳定暂停、对新固定126设置cancelled/parent_catalog_fixed，避免另行AI合并目录。prepare保存原/frozen双基线，freeze严格重现暂停结果。无child的全局单调扫描游标由runtime推进，作为内部元数据排除业务保留摘要，维护不写它；其他作用域业务及既有jobs继续完整保护。跨日未提交失败以旧sealed清单reconfirm，仅更新确认时间/未来T0、savepoint复验、仍冻结；已提交只复验。

## 兼容与当前事实

既有API/Schema/客户端合同预期不变；若实现发现需新表、持久状态或公开接口，先修订并批准。新目录登记使用家长确认重建时间，报表通过新126条Occurrence自然得到52/19/55，不修改通用统计语义，不伪造过去学习。普通新学习及人工反馈流程保持。

本ADR已获批并于2026-12-07生产执行verified，重建126项/3记录/126零进度Review，旧学习、反馈、历史链接、提交与学习媒体删除，独立保护摘要一致。首检T0为12月8日，固定日期逐项匹配。048/Schema0031/API/客户端保持；维护源码由本地限定入口实际执行，不声称部署进048。原[三科历史关联ADR](ADR-20261206-THREE-SUBJECT-REFRESH.md)解释此前保留历史的操作，现数据保留决定由本次用户批准范围取代。[交付证据](../../../specs/evidence/EVD-20261207-CLEAN-REBUILD.md)
