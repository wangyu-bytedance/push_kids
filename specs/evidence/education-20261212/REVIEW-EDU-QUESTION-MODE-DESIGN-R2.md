# MISTAKE-QUESTION-MODE-01 独立设计评审 R2

**1 个新增 MAJOR，0 BLOCKER、0 MINOR，REQUEST_CHANGES。** 2026-12-13，独立只读 `/root/question_mode_design`，依据 REVIEW-20261028-01，[R1](REVIEW-EDU-QUESTION-MODE-DESIGN-R1.md)后第 2/3 轮。主会话记录。原 EDU08-R2-03、错题前端和撤回快照 ISS、核心 REG 仍开放。

基线 25412ff2605562e52ea65b0aff6e299669c12f8b。[含补遗清单](EDU-00/mistake-question-mode-01-r2/DRAFT-MISTAKE-QUESTION-MODE-01-R2-INCLUSIVE.sha256) 8fb5c3584fd64bb3659b930406b059d67b69828f0889d6dacce2d05b2a265ea3 核 2/2，主体 0d7b0f76 与原稿 27978622 各 4/4。现场 72/75，EDU-10 Spec、FEAT-017 和 UI-019 以 05c 保存版核回 75/75。六项新增设计及证据材料归属正确。

## QM-R2-01

[锁序补遗](EDU-00/mistake-question-mode-01-r2/LOCK-ORDER-02.md)禁止持登记根或间隙锁回取业务资源。[主体](EDU-00/mistake-question-mode-01-r2/MISTAKE-QUESTION-MODE-01-R2.md)第 12–13、25–26 行仍要求先 claim、再删 a1 并 FOR UPDATE 取另一个 a2。a2 或未命中范围均可能是新锁。mistakes/service.py 454–476、499–541 在登记后还会经 material_analysis/service.py 325–340 重入 lock_batch、active_input。独立设计检查对锁序矛盾有较高信心，未实证该新方案死锁。

05 应在持题锁并确认指定作答后、登记前依索引锁定排除该作答的最新幸存者，核归属和计数。区分已持有资源的重核与新加业务锁。双库验首写、同键重放、有无幸存者、首探后另一提交、撤权及 SQL 顺序。

## 前轮处置

原 01 的幸存者交叉检查、02 的作答键绑定、03 的独立探测事务和终止查根、04 的当前身份与档案状态均已有设计回应。01 和 03 仍依赖上述锁序修订。05 的 Schema 用 jsonschema 4.25.1 独立检查 2 正 31 反通过。0035 纯旧、0036/37 兼容、拒绝未知结构、迁移反连接与核账已有要求。未验证迁移、HTTP、原生、MySQL 或云交付。

**与评审分开的实施侧证据。** 05 随后提供[旧实现双连接脚本](EDU-05/qm_rr_05.py) 660e0059。隔离 MySQL 5.7.44 七个独立库均复现旧版问题。新旧两条撤回各有同秒、早日期两例误删，另三例同键同摘要或异摘要并发返回 404。此证据不证明修订后已解决。
