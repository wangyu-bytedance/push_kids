# 规范身份、一次保存及复习展示独立评审记录

2026-12-12 · 第 1 轮 · R3 · REQUEST_CHANGES · 4 MAJOR。协调者根据独立评审 `/root/review124` 的回传整理。依据 [REVIEW.md](../../../REVIEW.md)、[三个任务修订、设计与验收点](../EVD-20261212-INTAKE-01.md)。基线 `960bb9e2b0c1cc1ca9cf369910f4659749b8294d`，对象为[快照 02](implementation-02.json)。独立核对 83 个路径，包括新增文件。范围限学习、教材和复习。导航、日程、错题和后续联合复核各自独立。

## 文件必要性及位置

路径清单以 02 的 SHA-256 映射为准，按共同职责归纳逐文件核对结果。

| 路径组 | 必要性、位置与风险 |
|---|---|
| `.env.example`、platform、persistence、migrations、bootstrap、agent_processing | 需要能力开关、数据兼容、依赖装配和分析完成回调，分层合理。旧名称唯一约束有缺口。 |
| children、data_management、knowledge | 教材版本、归属校验、私有清理、考点登记及分页均有对应需求。需修复直接证据串用。 |
| learning、planning、reporting | 意图、事务、兼容、历史与卡片投影必要。旧确认存在两处缺口。 |
| 小程序 settings、records、submission、record-detail、cloud-media、today、todo-card | 实际宿主和状态消费位置合理。共享宿主只审本轮变化。未引用图标等字节转移到设计区以满足包体。 |
| 对应 unit、integration 及 frontend 测试 | 覆盖模型、嵌入式及 MySQL 数据、客户端协议和展示。应追加混合客户端及单字边界。 |

## 已确认发现

本轮四项均由本次增量引入，Owner 为学习录入维护者。位置按 02 路径。后续处置见[第二轮](REVIEW-02.md)与[复现索引](../../../docs/quality/issues/ISS-20261212-INTAKE-IDENTITY.md)。

| 编号 | 位置及复现 | 预期与风险 |
|---|---|---|
| R124-01 | learning/commit.py、service.py。新客户端登记 apple，旧客户端换类别确认同一词。 | 同一结构身份须复用。实际产生另一份进度。旧接口也能绕过未登记知识的待核处理。 |
| R124-02 | persistence/models.py、迁移 0032。家长登记两个同名 bank，分别为金融机构和河岸。 | 两个义项应独立保存。旧名称和类别唯一约束使第二次插入失败。 |
| R124-03 | knowledge/catalog_repository.py、observed_points.py。录入“清认读，晴书写”。 | 原实现把两种动作同时分给两个字，正式范围超出证据。 |
| R124-04 | learning/service.py 的 confirm。新版先保存一部分，旧端再确认该批。 | 直接返回冲突，未返回原收据和剩余可保存片段。 |

## 覆盖与限制

独立执行 25 项前端定向测试通过。后端复跑中发现共享工作区哈希已变化，未将不一致版本的结果记为通过。具体验证与失败样例见联调记录。真机、读屏、键盘、真实内容、云部署及微信发布不在本轮证据内。FEC 和双档验证的最终结果按对应固定版本单列。未发现应删除的无关改动。本报告不批准发布。
