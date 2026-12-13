---
id: "ISS-20261212-EDUCATION-CONTRACT-COMPATIBILITY"
type: issue
created: "2026-12-12"
updated: "2026-12-12"
status: open
source: ai-review
owner: EDU-00 / EDU-04 / EDU-06 / EDU-07 / EDU-10
severity: MAJOR
disposition: unresolved
observed_revision: "25412ff2605562e52ea65b0aff6e299669c12f8b + EDU-CONTRACTS-02 frozen snapshot"
source_evidence: "specs/evidence/education-20261212/REVIEW-CONTRACTS-02-R1.md"
regression_case: "PENDING: EDU-C01..04 / existing REG-20261212-EDITED-DRAFT-VERSION"
closure_evidence: "PENDING"
observation_evidence: "N/A: 契约实施前设计核对，无本次云交付或生产访问"
prevention_control: "PENDING: 取消快照、精确选择、批次收据发现与版本身份消费回归"
closure_reason: "PENDING"
---

# Education 契约与既有确认、读取路径的兼容缺口

## Impact and reproduction

- Feature：FEAT-001/014/016/017，Education 公共合同、学习确认/补录/复习读取；设计发现，尚无新版本生产故障证据。
- 来源：新上下文只读 R3 契约核对 [R1](../../../specs/evidence/education-20261212/REVIEW-CONTRACTS-02-R1.md)，24 个既有调用文件绑定[有序快照](../../../specs/evidence/education-20261212/REVIEW-CONTRACTS-02-R1-SNAPSHOT.sha256)，冻结 OpenAPI `db495a26709333e99f0b5da56a8b35805f81b4874ef58bf018364bf36d2f2b0f`。
- EDU-C01：同一输入版本的新草稿编辑后，迟到取消只带输入 revision，无法区别旧请求；期望保留已有草稿冲突保护。
- EDU-C02：已批交互允许 124 项中排除 1 项，冻结 Select 不能表达精确 123 项，不能退成全选或重新选择余量。
- EDU-C03：自动提交的操作键在批次重开时不可发现，唯一收据 GET 要求预先知道键；期望原批可按权限、有界地找回逐项正式收据。
- EDU-C04：旧观察投影、规划读取和规范定义清理仅识别 cn:，未承接已批 cn2:；只读真实函数探针对 cn2: 返回空规范身份/考点投影。
- 具体前置、结构探针、原函数探针和首轮输出均在 R1；只检查结构有效或测试退出 0 不能证明上述交互与消费正确。

## Root cause and escaped controls

- 因果链：冻结 Schema 的局部合法性检查未覆盖跨操作编辑保护、已批 UI 大集合交互和批次重开发现；新身份设计未追到既有读投影与清理占用谓词。
- 应拦截层：设计/调用链 Review、协议消费测试及既有回归对照。原 27 正例/18 反例未包含这些跨操作序列和旧消费者。
- 归因：C01..03 为契约设计缺口，C04 为新协议与既有消费者的兼容缺口；不据此认定 UI05 引入，也不宣称线上已有新增错写/误删。

## Fix and verification

- 主范围及合同 02 已批准，见[执行记录](../../../specs/education/EDU-SESSION-EXECUTION-20261212.md)。00 已核证 C01..03 并制备[最小 03 修订](../../../specs/evidence/education-20261212/EDU-00/EDU-00-SPEC-03.md)，独立 [R2](../../../specs/evidence/education-20261212/REVIEW-CONTRACTS-03-R2.md) 认为方案覆盖。用户随后具名批准“上述03修订及对应接线，继续实施”，相关切片已恢复。02 原件保留，03 同版模型和后继迁移分别实现，不静默改旧协议。
- C04 必要落点已核：04 维护受核知识身份识别、观察投影及原清理保护谓词；10 仅适配规划读取，不改纯排期策略或新增删除权限。隔离数据回归，真实清理未授权。
- Required verification：迟到首次取消/原取消重放/双家长新编辑；124 排除首中尾和跨页后 100+23 原余量；自动保存超过 100 项、部分成功、丢键或换设备重开；cn/cn2 混合复习卡与双孩子共享/非共享私有定义清理保护。
- 03 实现 Red/Green、双库、相关 REG 和独立实现增量复评均 **PENDING**。设计修订、用户批准和设计核对已有记录，不能代替这些实际实施证据，也不等于关闭。
- Owner：00 契约；04 正式确认/知识身份；06 选择；07 交互消费；10 注册、规划读取与总集成。下一核对点为具体修订及对应实现快照准备完成时。

## Closure and recurrence

仅在具名修订已按实际权限批准、实现和必要回归绑定同版、文档同步且独立增量复评确认四项处理后评估关闭。未云交付时继续保留真实状态；未来发布观察按对应范围另记，不能使用历史发布证据。
