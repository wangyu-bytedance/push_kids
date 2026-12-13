# MISTAKE-QUESTION-MODE-01-R3 · 先锁定撤回范围，再登记

Status: DRAFT · 2026-12-13 · R3。待独立设计复核及批准，批准人、日期、消息待填。ADR/PORT/ER-MISTAKE-QUESTION-MODE-01-R3 保留[原案](../mistake-question-mode-01/MISTAKE-QUESTION-MODE-01.md)、[R2](../mistake-question-mode-01-r2/MISTAKE-QUESTION-MODE-01-R2.md)与[补遗](../mistake-question-mode-01-r2/LOCK-ORDER-02.md)的原件。本文**替换 R2 §1.4–5、时序图和补遗第 2–3 步**。R2 §1.1–3 仅用于鉴权后终止探测、原收据匹配及验片规则。其它部分沿用 R2 与原案，包括六字段、TP、归属和禁写矩阵。无新增表、命令或跨域 port。

## §8 共同前提复核

[R2 独立意见](../../REVIEW-EDU-QUESTION-MODE-DESIGN-R2.md)指出，已锁题和 a1 不代表已锁其它作答或空范围。删除后再查 a2 FOR UPDATE 仍可能首次取锁，和补遗冲突。反过来，已有同一事务、同范围且实际锁住的行可以再检查，不能用函数名相同推定重入安全。[05 原版脚本](../../EDU-05/qm_rr_05.py)及[隔离结果](../../EDU-05/QM-RED-05.jsonl)记录 MySQL 5.7.44 RR 七场真实 Red。旧 assisted 和教育各两次手填与撤回并发误删，另三次并发重放返回 404。这是原版缺陷实证，未实证候选死锁。05 已在自有修复中引入 lock_survivor，当前读源码与旧版红例分开，不能用这项修复宣称同键或新接口通过。

- 旧入口 intake.decide 经 _lock 及旧 MistakeSaveReceipt 的 replay，进入 assisted.decide；旧 replay 是独立表的原键点查，当前实现先于题锁。不能把它误写成教育登记。旧流程不引入教育根或响应片，不改变旧回放协议。验证保持原家庭与孩子父锁串行，不把旧表锁带入任何教育命令。若要统一调整旧 replay 的顺序另案审议。
- 新入口 service.act_on_attempt 已先调 material.lock_batch 和 active_input，然后锁题、对应 Entry/Detail/Attempt。material_analysis/service.advance_decision 会再调上述两项，access.py:41–126 还按相同谓词重查 family、member/binding、child、同批 job（包括无行的范围）、submission 及 active input；_increment 以原 id、revision、cancel_revision 精确 CAS。ownership.bump 还会首次查库存 FOR UPDATE。只前移幸存者仍不足以证明完整锁序。

## 唯一执行顺序

1. 教育先按 R2 补遗第 1 步，鉴权后独立只读探测当前根与片，无根也彻底结束事务。随后 SQLite 先 begin_sqlite_write，重用同一 Session 的新根事务，原可信 RequestContext 调 revalidate_write_context，按 family、member/binding、child 重取当前写资格与 lock_scope，检查原 schema、身份、active、清理和角色。不得复用旧 ORM 或原普通读快照。无任何业务变更跨两事务。第二事务首个普通读必须在父锁后；原有 request_context 的先前快照已释放。
2. 以 S、qid、aid 标量定位 sid（仅提示）。已持父锁，按原序先取 material.lock_batch、active_input，再锁同 S 的题和指定作答关联，populate_existing，核字节身份、当前作用域和版本关系。缺失提示、题、作答、原批次或关联时，在权限仍成立下按补遗末端锁读 replay_attempt_action 一次，只能原结果、原冲突或无根 404，不能继续获取业务锁、登记或补写。遇授权变化仍优先拒绝。不得提前把主体或键冲突隐去。首探后若另一个请求已经提交，这里或第 4 步必须看到它。
3. **两条撤回共用** 05 题与指定作答已锁、逐字节核对且尚未解链或删除时，按 ix_mistake_attempt_page 对同 S、同题、id != aid，以 occurred_at DESC,id DESC 取标量 FOR UPDATE LIMIT 1。不许先 claim 再取。保护 N=1 时的空范围。核 N 为正整数、N=1 当且仅当无幸存者、命中时 S/题精确且 aid 不同。保留同事务不可变 (id,occurred_at) 或 None，N 的真实总量由同锁增减及迁移核账保证。旧 assisted 此后按原已锁输入与原流程执行第 5 步。教育不撤回的订正不查询幸存者。
4. 教育在 claim **之前**完成历史材料的限定核对（如适用）以及 S 的 MistakeInventory 唯一位置锁读，刷新同一行，含缺失位置。已存在题的库存缺失视为一致性异常并回滚，迁移需先核有题的库存行，不在登记后首次插入或查找库存。随后按原 claim 取登记根。其 Child 精确点查要求同事务已锁定相同 S 和 id。若已登记，按 R2 当前锁读片并终止，不能推进任何钟。首探后另一请求已完成且本次仍可见作答时，**先回放，后判已有动作造成的版本失效或 job_busy**。新根才执行最终业务判定，不合法则整退。无续查其它业务范围。
5. 仅真实首次操作执行写入。教育撤回对同一 active 输入执行 advance_decision 时，仅准同一 Session、同一根事务、同 S/actor/batch、同谓词、同已锁主键与原索引范围的复核。包括先前已锁且确认无 job 的相同范围和当前唯一 active input。不能改筛选条件、查新批次、按不同索引扩大范围、切 Session 或在中间提交。锁前已记录并比对原 job 标识或空、submission、input、revision、decision 与 cancel 版本，CAS 必须命中一行。若执行计划无法证明重入仅触及已锁集合，禁止启用并另报 01 窄化端口，不能跳过验证。旧输入走已在登记前核过的 historical_evidence 和原局部决策，不能推进当前输入钟。教育先解 Entry 反向引用并 flush，旧路径保留原解链方式。DELETE 指定 S、qid、aid 必须恰好一行。只消费第 3 步结果决定保留题、减计数、更新最新和题版，或删除真正空题。**绝不在删除后重新搜索作答**。教育库存使用已锁同一实例推进一次，旧入口沿原 bump；写入和声明的 FK 级联允许数据库维护关联和二级索引，不许借此跨题查锁。原 receipt、库存、关联和决策同事务成败。任何错配全退，独立学习不变。

```mermaid
sequenceDiagram
  participant B as 05教育动作
  participant D as 同库
  participant O as 10登记
  B->>O: 原鉴权下只读终止探测
  O-->>B: 匹配即终止，无根释放全部锁
  B->>D: 重新鉴权与父锁，原job和输入，题与作答
  alt 真实关联缺失
    B->>O: 终止核根和片，绝不新登记
  else 真实关联存在
    B->>D: 撤回先锁幸存者或空范围，核历史和库存
    B->>O: claim，已完成即回原件
    B->>D: 首次才复核已锁范围并CAS，解链及精确删
    B->>O: 仅按原幸存者结果更新，库存和收据一起提交
  end
```

## §9 增量与 TP

沿 R2 §9，05 ownership.py 支持预锁库存与原实例递增，service.py 校原锁集合、重取上下文并编排，assisted.py 调同一幸存者逻辑。01 material_analysis/{access,service}.py、平台鉴权均仅既有复用，无新增授权或实现归属。QM04–05 及补遗屏障加真实 SQL 轨迹。按连接、事务代际、表/谓词和计划核首次加锁顺序、已有锁重核、无 job/同 job、活动和历史输入、有/无幸存者、库存缺失、CAS 回滚、旧 assisted、首次订正及重放，覆盖原七场、首探后提交、第二事务撤权和错摘要。断言没有登记后新增作答/范围/库存锁读，检查同作用域持续有效与无外部调用。仅记录脱敏结构，不落值。新增投影与新收据方法不得在未批准时实施。

[本轮输入](baseline-03.sha256) 82 项，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b，shasum -a 256 -c --quiet 首验 exit 0。真实七场引用 05 的原版证据，00 未复跑。此修订的双库、HTTP、独立复核、原生与发布 NOT_RUN。
