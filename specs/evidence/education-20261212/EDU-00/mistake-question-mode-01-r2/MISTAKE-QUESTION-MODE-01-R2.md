# MISTAKE-QUESTION-MODE-01-R2 · 题级读与撤回并发

Status: DRAFT · 2026-12-13 · R3。批准人、时间及消息待填。本文叠加[原案](../mistake-question-mode-01/MISTAKE-QUESTION-MODE-01.md)，同名段落以 R2 为准。批准对象包括 ADR/PORT/ER-MISTAKE-QUESTION-MODE-01-R2、[修订 Schema](question-mode.schema.json)、原案未改部分和下列 §9 增量。[R1](../../REVIEW-EDU-QUESTION-MODE-DESIGN-R1.md) 为 BLOCK，未执行实库删题，未证实线上误删。不改冻结 02/03、AI 参考、题卡和组目录。

## 1. 当前读与收据

旧假设是“锁住题后，同一 Session 随后的读都能见到等待期间提交的修改”。MySQL RR 下 platform/context.py 在家庭锁前即可建旧快照，普通 SELECT 和 ORM 缓存均不足。B 先见唯一 a1，A 提交新 a2，B 获取当前题计数 2，删除 a1 后用旧快照查不到 a2。此时删题会级联。因此保留 RR 和原业务锁序，仅在撤回、重放决策链改用当前读。禁止另起 Session、全表计数、提交后补偿和用新开关绕过原鉴权。

1. 05 两个入口都保留原写授权。SQLite 首先 begin_sqlite_write，MySQL 同事务走 ownership.lock_scope 的 Family、Child、require_author 的成员和绑定重核。原家庭、孩子、角色、清理和归档保护优先，业务开关仍在路由守卫。旧 assisted.decide 还须 intake._lock 当前读原输入/归属、原 receipt/replay，加题与作答锁并 populate_existing。教育 act_on_attempt 保留 job、submission、input、题、Entry/Detail/Attempt 原业务锁序和逐字节 S、qid、aid、原输入版本校验。
2. 对教育版，授权后、任何“目标是否尚存”判断前，05 Registry 和 10 persistence/education_operations.Operations 增受限 `replay_attempt_action(db, *, family_id, child_id, actor_id, operation_id, question_id, attempt_id, payload) -> Receipt | None`。仅允许已装配 actOnAttempt，参数与原 claim 强类型校验相同，payload 为已验 AttemptAction.model_dump(mode="json")，服务端构造原 POST 及完整路径和原规范摘要。只查不插入。持父锁按原 (family_id,operation_id) FOR UPDATE 取唯一登记根，未命中立即返回 None。已命中须逐字节核家庭、孩子、主体、命令、aid、操作键、路径含 qid 的原 digest。异内容沿原 409，绝不返回其他主体收据。过期走原 Gone，非已提交或无完整响应拒绝，不转新操作。
3. 10 在同一事务保持根锁，按根 id、S 和响应角色取原 _response_scope 的有序响应片（片无独立版本列，版本取锁定根），FOR UPDATE LIMIT 4，1..3 片连续且每片 ≤32768 B，总响应 ≤65536 B，严格解码无重复键。根与片均读取真实列值。05 校 ActionReceipt.operation_id、attempt_id、revision=expected_revision+1、withdrawn 与动作、corrected_at 与动作相符，按原成功状态回放。原件不全或异常时整退，无补写。普通 lookup 保留旧读用途，不能混用。本命令 claim 发现已有根的兜底分支也必须用同一锁读片逻辑。其它命令仍按各自原合同，不为其新增公共登记能力。
4. 只有 None 才找新动作目标。父锁已串行同范围 writer。按 S,qid,aid 以原非锁标量查询提供 sid 提示，随后在 job→submission→input→题→作答锁链当前读核真。提示缺行时只在已持父锁下对精确键作当前锁读探测，确无才 404，有则回滚并以新事务重新鉴权从头一次，仍不一致返回冲突。此探测分支不持作答锁进入任何 job 或上游资源锁。核真实关联存在后才按现行 claim 登记。新命令不可凭已撤 aid 登记。原处理与 advance 一次同事务提交。无收据的非原键不靠旧输入或同题另一次作答补推授权。
5. 两入口共用 withdraw_attempt。锁内刷新当前 q、a，精确校验 S、qid、aid、a.question_id 与合法正整数 N=q.attempt_count。原解链后 DELETE 同 S、qid、aid 必须恰好 1 行并 flush。在 ix_mistake_attempt_page 上以 S、qid，按 occurred_at DESC,id DESC 做 **FOR UPDATE LIMIT 1** 当前读幸存者，返回标量，核字节归属。N=1 且无幸存者才准删题。N>1 且有幸存者才按原规则减一、取最新 id/时刻、revision 加一。其它组合全事务回滚，不能借级联清理矛盾数据。N 的完整性来自迁移核账与同锁所有追加/删除维护，在线不扫描长历史。原库存递增、收据、关联解除、决策钟一起成败。独立学习、排期和反馈不随撤回删除。幂等回放不重复推进。

```mermaid
sequenceDiagram
  participant B as 05撤回B
  participant D as 同库
  participant O as 10受限登记
  B->>D: 鉴权后等待父锁，重核权限
  B->>O: 当前读原登记和同版响应片
  alt 匹配
    O-->>B: 原收据，即使作答已撤
  else 首次
    B->>D: 核实关联，再登记和解链
    B->>D: 当前读幸存者，与锁定计数交叉核实
    B->>D: 一次提交或整体回滚
  end
```

## 2. 08 权限和编辑

- 不扩六字段。app.js 的 bootstrapReady 可吞异常，currentMember 初始 null，缓存孩子可能已回落。08 详情、历史、列表手填每次进入/回前台、冲突及上下文改变时先收起所有动作。等待本轮启动完成，用原 `api.request("/me",{actorOnly:true})` 的本代成功响应核 bound、family.id、member.is_self=true、member.id 和明确 manager/editor，children 中同 id、active=true 且唯一。FamilyService.bootstrap 只列活家庭成员与未归档未清理孩子。与全局家庭、成员、角色、本地 actor、selectedChildId、路由目标和详情 child_id 精确一致；携带递增代际，A→B→A、隐藏、卸载、登录变化都使先前响应作废。禁止把回落孩子替换原详情。缺角色、未知、缓存、离线、未绑定、无活跃档案均无动作。撤权/清理/切换清除私有窗口及未发送命令。归档仅沿原读授权，不恢复写。写前再验本代与原有服务端锁内重核，无额外常驻轮询。
- 纯旧手填与追加独立按上项和原手填权限，不依赖 education.writable 或作答版别。整题编辑、整理及删除还需要有效模式 false。原 can_decide 只管原指定作答。教育逐次命令必须有精确作答身份、版本、已有资格及受信 actOnAttempt 开关，汇总 writable 不能证明该开关。按动作能力独立呈审，未有独立信号不从只开学习推导教育作答可处理。另行学习仍需原独立资格。显示与所有 handler、确认弹窗返回后同守卫。
- 旧编辑草稿绑定代际、家庭/成员/孩子、qid、原 latest aid、初始题版和原字段基线。409 取新 latest 和模式后，不以新行重算原修改意图。按发起编辑时原值计算实际变更集（含清空值）。答案 answer、参考 reference_answer、原因 reason 任一变化且 aid 已换，**整份**重应用禁止，保留同主体原草稿可查看/放弃，禁止拆发纯题字段、替换 aid 或为旧命令续用键。新作答必须重新打开主动编辑。若同 aid 或确实只改题字段，当前仍为纯旧且同权限，用户明确重应用后仅送原变更集及新 expected_revision、新键。再次冲突同样重核。归档或权限变化不自动恢复。响应不明只按原键原请求核实，不能改键盲发。旧 PATCH 仍在题锁内核版本后才可写最新作答。

## 3. 兼容与索引

沿原组合 FK 与索引。停写后先核库内每题真实 count、latest_id 归属与最新时刻（同秒允许原 latest 是同秒真实成员，撤回后按既有 id 次序重选）。迁移前后对 **saved Entry→Detail 与 Detail→saved Entry** 双向反连接，按 S、entry_id、attempt_id、subject、观察中持久化身份及 Attempt→Question 精确核对，要求一对一，非 saved 不挂正式 Detail。缺失、重复、半保存或错挂不得推成纯旧。历史缺可选作答修订号不补造。扫描仅限停写迁移核账，按键分批，不做在线整题重数。

10 在精确已验纯 0035、0036/37 扩展兼容读、indexed_v1 与未知状态分开装配。0035 保持原案纯旧写与零 edu SQL。0036/37 仅匹配其列的历史兼容 reader，拒绝新 view 和所有相关 writer，包括旧 PATCH/DELETE/手填追加/旧 assisted、教育入口、worker 与清理，先停旧进程再装配。未知或半迁移不开 writer。禁止靠 education_schema_ready=false 绕过 _legacy_only、输入隔离或新列核验。indexed_v1 仍按索引锁读独立于 UI 总开关。若回退，只能回懂归属且匹配实际 schema 的兼容版。

## 9. 归属、测试与证据

原 §9 保留。05 加 mistakes/{assisted,ownership,intake}.py，service.Registry 限上述端口。10 加 persistence/education_operations.py、bootstrap/education.py 与 tests/integration/test_education_operations.py，原 platform/database.py 负责精确版本接线和禁写。08 加 pages/mistakes/{index.js,index.wxml,actions.js} 的同一权限核验。app.js、families、children、platform/context.py 和 learning/intake.py 仅读，原 /me 足用。无新 UI 样式、注册表、写命令或数据表。原图、状态和不变 TP 继续适用。

- QM04 双独立 MySQL RR 连接 A 持锁追加 a2，B 已建旧快照后阻塞，A 提交再由 B 撤 a1。分别测旧 assisted/教育、早日期/同秒、反顺序、N=1 真删除、计数高低错配回滚。查存活行、最新、题版、库存、关联、收据、独立学习。SQLite 验等价串行结果，不能代替 RR。
- QM05 两连接同主体同键撤最后一项及仍有余项，后到者早建快照。断言原收据相同、只推进一次。改摘要/题/主体、无关联新键、撤权、缺片、错版、过期、锁等待与重试，核错码、零孤登记。核父锁前置且无逆序锁循环。
- QM06 实控件与直接 handler 覆盖 a1→a2 三种字段逐项变化、清空、混改、纯题、同 aid、连续 409、新教育作答插入、迟到响应。冷启动角色空、缓存回落、A→B→A、归档/删除、只开学习、正常教育逐次与活跃手填各单验。
- QM07 旧扩展 ready=false 仍禁旧写，0035 纯旧零教育 SQL，错挂双向、迁移中断、回退、索引与级联沿 QM03。三个 ID 对请求和响应都禁任何白名单外字符，含末尾 LF，长度和大小写逐字节校验。

[本轮输入](baseline-02.sha256) 75 项初验 exit 0。保留[原 4 项](../mistake-question-mode-01/DRAFT-MISTAKE-QUESTION-MODE-01.sha256)。uv run --no-project --offline --with 'jsonschema==4.25.1' python 以 Draft202012Validator.check_schema、is_valid 验 2 正及 31 反，原 16 反加三 ID 各附 LF、CR、NUL、全角斜杠或空格，exit 0。代码、真实双库、迁移、原生与实施 Review 均 NOT_RUN。
