# FEAT-014 — 第一次独立评审及修复交接

- Reviewer: `/root/worksheet_review`，只读新上下文，派发 `gpt-6.1-sol/max`；2026-11-14。本文是主会话依据独立评审回传整理的记录。
- 对象：FEAT-014-SPEC-01 / ARCH-20261114-REVIEW-WORKSHEET-01 / DREV-20261114-REVIEW-WORKSHEET-01 / FEC-20261107-AGENT-DEVICE-MATRIX-03，按 [REVIEW-20261028-01](../../../REVIEW.md) 第一次审查。
- Base `760adeed5169c0ff53a8f145544c9de56499b497`；[首轮逐文件清单](review-round1-sha256.txt) SHA-256 `0b8471109614d7cdcd208cd86271c7cd5b5d51e3633ea080c6bbd939e2c4e76c`，独立校验 301/301 路径（61 非 PNG 文件及 240 张批准的设计导出）。工作区并行教材、治理与发布改动未纳入裁决。
- **REQUEST_CHANGES**：0 BLOCKER、8 MAJOR、2 MINOR。逐文件覆盖新规划投影、owner/worker、provider/DTO、配置和报表契约、迁移/清理、今日及题单页面、测试、批准设计与受影响文档。server/session 授权、旧客户端默认关闭、无反馈副作用、限制资源和样式复用的方向与批准范围一致。下表中的版本为坏快照；修复另按下一轮裁决。

| ID / 严重性 | 触发、实际影响和首轮证据 | 修复及复验目标 |
|---|---|---|
| R1-01 MAJOR | `agent_processing/worksheet_provider.py`：空格分隔的档案姓名、紧邻中文的邮箱和带分隔符的电话可到达工具关闭的拟题请求；检查实际 mock 请求内容复现。 | 只处理短已确认范围，先做 Unicode 和分隔规范化再遮盖已知姓名及联系方式；同时检查不误伤日期、算式与公开词条。 |
| R1-02 MAJOR | `review_worksheets/worker.py` 和 `service.py`：跨科部分成功，另一科在领取或回写前停用后再启用，成功题单尝试读到空预约行而返回 500。 | 成功写回中清理本次未生成的无效占位；保留完成题，真实损坏仍报错。SQLite 和隔离 MySQL 分别跨领取、回写验证。 |
| R1-03 MAJOR | `pages/review-worksheet/index.js`：已展开的答案、来源、计数或编辑草稿在 403/404/409、已换档案/权限或迟到响应后可继续渲染和被操作。 | 绑定家庭、成员/角色、孩子、日期与计划；失去范围先清空，动作/异步回调统一受约束；临时同上下文故障保留合法输入。 |
| R1-04 MAJOR | 同页自动预约途中断网，POST 未到达服务端，`ensured` 却一直禁止再发，刷新/回来仍空闲。 | 使用读回的实际状态恢复一次预约，保留同范围请求去重，并测服务端已经接收、应答丢失的反例。 |
| R1-05 MAJOR | `review_worksheets/worker.py`：获取 SQLite 写锁期间在 API 事件循环执行同步数据库操作；550 ms 外部写锁导致调度心跳最大延迟约 620 ms。 | 移出 claim/commit/fail/purge 数据库阶段；仍单次处理，清理时等待在线程中已开始的事务退出。查看实测心跳。 |
| R1-06 MAJOR | `worksheet_provider.py`：幼儿园/初中正式年级被当作未知，提示词默认小学，仍可能检索小学题型。 | 复用年级归一化，原学段用于拟题，只有规范小学年级能搜索；未知输入用中性年级，测试实际请求。 |
| R1-07 MINOR | `review_worksheets/service.py`：已有一条出处失效后可继续显示搜索已采用，但当前仍有效的题目均无出处。 | 从当前可见子行核对 `used`；没有有效关联时 `no_reference`，保留真实关闭/不可用及恢复后确有出处的状态。 |
| R1-08 MAJOR | 390 原始原生截图中，space/midnight 的题单可见日期压住上方区域，没有原生返回或标题；矩形与 WXML 检查自身未能发现。 | 明确本页使用原生栏。先回到今日并等待导航完成再采集；用实际胶囊坐标与像素验证标题和返回，不能由正文节点或 HTML 替代。独立重测两视口。 |
| R1-09 MAJOR | `planning/worksheet_projection.py` / `review_worksheets/service.py`：MySQL `REPEATABLE READ`，身份读取先建立快照，等家庭锁时另一个事务停用科目/固化计划失效，旧快照仍允许预约。 | 家庭/档案锁之后，在预约、重试、领取和回写的当前计划查询中用锁定读；普通 GET 仍读取一致快照。真实认证 actor 与第二会话确定性重放。 |
| R1-10 MINOR | `review_worksheets/worker.py`：只报异常类型，成功/降级与引用等批准可观测字段未实现。 | 只输出 bounded duration、attempt、search_calls、generation_calls、citations、outcome 与受控 failure_code；不知的次数写 `unknown`，无家庭/孩子 ID、姓名、提示、URL。 |

放置与冗余复核：规划模块负责已有计划读取；首轮将题单科目分配放入投影，收回到题单服务。移除以 `family_id` 为唯一字段而被当日唯一键前缀覆盖的索引，使用 50,000 行 MySQL EXPLAIN 核对家庭和孩子清理查找。补了真实今日到期/提前/手工计划、同时重试、新 app/连接恢复以及接近上限的实际 HTTP 字节验证。后者在首轮交接后另发现控制字符放大，见总证据与回归；它不计入第一轮独立 finding 数。

首轮独立运行了架构/设计政策和合成权限/API 复验（viewer 发起与重试 403、兄弟/外部家庭 404、editor 排队、viewer 读题、归档 409）；读取经验证的本机资料，没有以历史全量执行代替最终验证。未独立直连 Ark、操作真机、验收实际儿童内容或发布。缺项及发布边界见[总证据](../EVD-20261114-FEAT014-IMPLEMENTATION-01.md)。
