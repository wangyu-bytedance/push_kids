# EDU-00 · 2026-12-13 设计交接与当前验证范围

HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b` 及共享工作区。EDU-00-SPEC-03 仍 APPROVED / active / PARTIAL / NOT_DELIVERED。此页更新[实现快照](implementation-03-i01-recovery.sha256)中“待单次指定补充核对”的时间点，原件不改。生效范围仍为[冻结 02](FROZEN-02.sha256)与[冻结 03](FROZEN-03.sha256)。

[独立限定核对](../REVIEW-EDU-00-I01-RECOVERY-SUPPLEMENT.md)已经结束，120 组×4 入口中 119 组符合，紧凑式 `1<x and x=2，y>0` 在四处误拒。I01 仍 MAJOR / REQUEST_CHANGES，原实现复核预算耗尽，不再修分类器或运行额外矩阵。此前 102 组局部通过不替代上述结果。I02–04 沿独立 R2 原归属。原 issue 和共享文档由主会话归并。无新增授权或上线结论。

## 已交审的独立材料

- [取材 R2](sample-review-04-r2/DRAFT-04-R2.sha256)、[计数](c04-count-01/DRAFT-C04-COUNT-01.sha256)、[AI 参考](ai-reference-01/DRAFT-AI-REFERENCE-01.sha256)、[归档 R2](archive-learning-01-r2/DRAFT-EXISTING-LEARNING-01-R2.sha256) 交协调集中审议。原归档案已补首次照片冻结的锁内 active 与删除检查。不得以既有上传占位自动取得例外。
- [文本 R2](literal-text-01-r2/LITERAL-TEXT-SPEC-01-R2.md) 及[清单](literal-text-01-r2/DRAFT-LITERAL-TEXT-01-R2.sha256)。原案 2/2、新单 3/3。建议字面文字与受限字段及所有实际发送入口分开，保留历史匹配候选、旧草稿及原收据。改变正文标签政策需另批。
- [恢复 R2](target-recovery-01-r2/TARGET-RECOVERY-SPEC-01-R2.md) 及[清单](target-recovery-01-r2/DRAFT-TARGET-RECOVERY-01-R2.sha256)。原案 3/3、新单 3/3。已补 R1 五项的具体设计；真实生成器终态、物理调用预算、混合无目标、完整批读、重启与缩容仍未验。候选图边与真实图证据分离，不扩权。
- [错题目录 R2](mistake-groups-01-r2/MISTAKE-GROUPS-SPEC-01-R2.md) 及[清单](mistake-groups-01-r2/DRAFT-MISTAKE-GROUPS-01-R2.sha256)。原案 4/4、新单 2/2。叠加 03 的独立结构演算通过，原 05/08 实现尚非该协议，不能追认按组验收。
- 以上均为候选交接，不修改任何已呈用户文件。未获具名批准前不扩实现。当前 Feature/Behavior/Architecture/UI/API/发布正文不能把候选写成既有事实；沿当前关闭状态与 [协调执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md) 的已执行范围。无生产 diff，不改变 UI05、部署、发布或目录状态。

## 已学证据的只读核对

04 回报 SQLite 两目标各引用相同两个题源、无考点时显示投影重合。00 核对 learning/education_contracts.py `fe8627fd`、learning/education_service.py `aaf65304`、knowledge/education_targets.py `c1afa888`。原 §3 的 Member 保留目标与物理边；source_count 是去重后的来源数。正式的 LearnedEvidence 仅七项，不含 target_id，学过一次的同一来源可能有多条合法支持边。04 以题序、来源序和唯一行键续页，03 按 support_id 读回真实目标，04 已核成员归属。原协议不能凭七字段序列相同判断物理行重复，亦不能按 items.length 计发生、题源或复习次数。

建议先保持原边及游标。展示在相同 occurrence、batch、revision、question、source 下可合并来源外观，保留所有不同的 point_id / support_group，并在同快照跨页继续，不能仅页内去重、伪造考点或循环下载。此为建议，没有新增渲染、API 或计数权限。若需要家长逐目标辨认边，独立协商版加 target_id 可直接复用已读结果，需具名修订。若要求接口返回全局唯一七字段，则需要在锚点前做库内完整投影分组，不能把现有 50 项上限改为无界查询。未见原版声明 items 唯一。04 已报局部 SQLite 阅读和回放，00 未重跑，不推断 MySQL 或独立评审结果。

## 实际核查

- `shasum -a 256 -c --quiet` 逐个复核冻结 02/03、72 项实现快照与前四案清单均 exit 0。Python pathlib/hashlib 逐项重算本轮七个候选清单、解析 Markdown 本地相对链接，exit 0，清单原件全部一致，链接零缺失。新案明细以各自正文的实际命令和结果为准。
- 动态依赖与原件分开。交接采样时 archive-r2 16/21、groups 21/27、literal-r2 82/82、target-r2 46/52 与各自首次基线一致，其余为其它会话并行变更。实现/复评必须重绑实际依赖，不以本次文件校验冒充当前整合测试。未反复追逐其它 owner 的基线。
- `sed -n '440,469p' apps/api/src/push_kids/learning/education_contracts.py`、`sed -n '1217,1340p' apps/api/src/push_kids/learning/education_service.py`、`sed -n '665,723p' apps/api/src/push_kids/knowledge/education_targets.py` 和上述三文件 sha256sum 退出 0。未运行新增生产测试、双库、MySQL 计划、原生、真实素材、付费、云恢复、部署或上传。未提交、未操作 Git index。
